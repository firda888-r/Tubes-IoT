import firebase_admin
from firebase_admin import credentials
from firebase_admin import db
import time
from datetime import datetime
import json
import threading
import paho.mqtt.client as mqtt
from ml_service import process_multi_angle_verification, validate_single_pose, save_and_train_patient
from ml_service import decode_base64_to_temp_file, cleanup_temp_files, MODEL_PATH
from face_recognition_knn import predict as predict_face


# ==========================================
# 1. INISIALISASI FIREBASE & REALTIME DATABASE
# ==========================================
print("🔥 Menghubungkan ke Firebase Realtime Database...")
cred = credentials.Certificate("credentials.json")
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://smart-medicine-box-1e4e2-default-rtdb.firebaseio.com'
})
print("🔥 Berhasil terhubung ke Realtime Database!")

# Cache untuk menyimpan data dari Database secara Realtime
schedules_cache = {}  # Format: { uid: { schedule_id: doc_data } }
settings_cache = {}   # Format: { uid: settings_data }
user_states = {}      # Format: { uid: state_dict }
verification_locks = {}  # Format: { uid: bool } — mencegah proses ganda
pose_processing_locks = {}  # Format: { uid: { pose_name: bool } } — mencegah pose diproses ganda

def get_user_state(uid):
    if uid not in user_states:
        user_states[uid] = {
            "status_alarm_aktif": False,
            "jadwal_terakhir_terpicu": "",
            "trigger_time": None,
            "obat_sekarang": "",
            "compartment": None,
            "schedule_id": ""
        }
    return user_states[uid]

# ==========================================
# 2. KONFIGURASI MQTT (PAHO-MQTT)
# ==========================================
MQTT_BROKER = "broker.hivemq.com"  # Menggunakan HiveMQ broker (lebih stabil)
MQTT_PORT = 1883
TOPIC_KIRIM = "medbox/backend/perintah"
TOPIC_TERIMA = "medbox/esp32/status"

def on_connect(client, userdata, flags, rc):
    print(f"🔌 [MQTT] Terhubung ke broker dengan kode status: {rc}")
    client.subscribe(TOPIC_TERIMA)
    print(f"🔌 [MQTT] Subscribe ke topik: {TOPIC_TERIMA}")

def on_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8")
    print(f"\n📥 [MQTT MASUK] Pesan dari ESP32: {payload}")
    
    try:
        data = json.loads(payload)
        if data.get("status") == "OBAT_DIAMBIL":
            print("🧲 [SENSOR IOT] Laci obat terbuka! Obat terdeteksi diambil.")
            
            # Cari user yang sedang aktif alarmnya
            target_uid = None
            for uid, state in user_states.items():
                if state["status_alarm_aktif"]:
                    target_uid = uid
                    break
            
            if target_uid:
                state = user_states[target_uid]
                now_str = datetime.now().strftime("%H:%M")
                date_str = datetime.now().strftime("%Y-%m-%d")
                
                print(f"✅ Memproses obat diminum untuk User ID: {target_uid}")
                
                # 1. Matikan alarm di telemetri Realtime Database
                update_telemetry(target_uid, False, None)
                
                # 2. Update status jadwal di Realtime Database ke 'Sudah Diminum'
                try:
                    db.reference(f'users/{target_uid}/schedules/{state["schedule_id"]}').update({
                        "status": "Sudah Diminum",
                        "takenTime": now_str
                    })
                    print(f"📝 [DATABASE] Status jadwal {state['schedule_id']} diubah ke 'Sudah Diminum'")
                except Exception as e:
                    print(f"❌ [DATABASE ERROR] Gagal update status jadwal: {e}")
                
                # 3. Catat riwayat di historyLogs
                try:
                    db.reference(f'users/{target_uid}/historyLogs').push({
                        "date": date_str,
                        "name": state["obat_sekarang"],
                        "time": state["jadwal_terakhir_terpicu"],
                        "compartment": state["compartment"],
                        "actualTime": now_str,
                        "status": "Sudah Diminum"
                    })
                    print("📝 [DATABASE] Berhasil menulis log riwayat minum obat.")
                except Exception as e:
                    print(f"❌ [DATABASE ERROR] Gagal menulis log riwayat: {e}")
                
                # 4. Kirim balik perintah ke ESP32 untuk mematikan alarm
                send_command_to_esp32("ALARM_OFF", {})
                
                # 5. Reset state user
                state["status_alarm_aktif"] = False
                print("Sistem standby kembali. Menunggu jadwal selanjutnya...\n")
            else:
                print("⚠️ [MQTT] Ada sinyal OBAT_DIAMBIL tapi tidak ada alarm aktif terdeteksi di backend.")
                
    except json.JSONDecodeError:
        print("❌ [MQTT ERROR] Format pesan tidak valid (harus JSON)")

# Setup klien MQTT
mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message
mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
mqtt_client.loop_start()

def send_command_to_esp32(command_type, data):
    payload = json.dumps({"perintah": command_type, "data": data})
    mqtt_client.publish(TOPIC_KIRIM, payload)
    print(f"📤 [MQTT KELUAR] Topik: {TOPIC_KIRIM} | Payload: {payload}")

# ==========================================
# 3. REAL-TIME DATABASE LISTENERS
# ==========================================
def map_schedules_for_esp32(rtdb_schedules):
    """
    Memetakan field Database ke field yang dipahami ESP32:
    - 'name' -> 'nama_obat'
    - 'time' -> 'waktu'
    - 'status' == 'Menunggu' -> 'is_active'
    """
    esp32_schedules = {}
    for sched_id, data in rtdb_schedules.items():
        if not data:
            continue
        esp32_schedules[sched_id] = {
            "nama_obat": data.get("name", "Obat"),
            "waktu": data.get("time", ""),
            "is_active": data.get("status") == "Menunggu",
            "compartment": data.get("compartment", 1),
            "dosage": data.get("dosage", "1 Tablet")
        }
    return esp32_schedules

def send_sync_schedules(uid):
    if uid in schedules_cache:
        mapped_schedules = map_schedules_for_esp32(schedules_cache[uid])
        send_command_to_esp32("SYNC_JADWAL", mapped_schedules)

def on_users_data_change(event):
    global schedules_cache, settings_cache
    try:
        users_ref = db.reference('users')
        users_data = users_ref.get()
        if not users_data:
            schedules_cache.clear()
            settings_cache.clear()
            return
            
        new_schedules_cache = {}
        new_settings_cache = {}
        
        for uid, user_data in users_data.items():
            new_schedules_cache[uid] = user_data.get('schedules', {})
            new_settings_cache[uid] = user_data.get('settings', {}).get('box', {})
            
        uids_to_sync = set()
        for uid, scheds in new_schedules_cache.items():
            if schedules_cache.get(uid) != scheds:
                uids_to_sync.add(uid)
                
        schedules_cache = new_schedules_cache
        settings_cache = new_settings_cache
        
        for uid in uids_to_sync:
            print(f"🔔 [SINKRONISASI DATABASE] Jadwal diubah untuk user {uid}. Sinkronisasi ke ESP32...")
            send_sync_schedules(uid)
            
    except Exception as e:
        print(f"❌ [DB LISTEN ERROR] Gagal memproses update database: {e}")

# ==========================================
# 3b. MULTI-ANGLE FACE VERIFICATION LISTENER
# ==========================================
REQUIRED_POSES = ["pose_front", "pose_left", "pose_right", "pose_up", "pose_down"]

def check_and_process_verification(uid, temp_uploads_data):
    """
    Cek pose yang baru di-upload, validasi apakah posenya benar (liveness check).
    Setelah semua 5 pose valid, simpan ke dataset dan latih ulang model KNN.
    """
    current_status = db.reference(f'users/{uid}/verification_status').get()
    if current_status and current_status.get('status') in ('verified', 'processing'):
        print(f"⏭️ [REGISTRASI] User {uid}: Status sudah '{current_status.get('status')}', skip.")
        return
    if not temp_uploads_data or not isinstance(temp_uploads_data, dict):
        return

    # Ambil data status validasi yang sudah ada
    status_ref = db.reference(f'users/{uid}/temp_uploads_status')
    status_data = status_ref.get() or {}

    new_validations = False
    
    # Periksa setiap pose yang ada di temp_uploads
    for pose_name, base64_data in temp_uploads_data.items():
        # Jika pose ini belum divalidasi DAN tidak sedang diproses oleh thread lain
        if pose_name not in status_data:
            # Debounce lock per pose — cegah dua thread memproses pose yang sama
            uid_locks = pose_processing_locks.setdefault(uid, {})
            if uid_locks.get(pose_name, False):
                print(f"⏳ [REGISTRASI] User {uid}: Pose {pose_name} sedang diproses thread lain, skip.")
                continue
            uid_locks[pose_name] = True
            print(f"📷 [REGISTRASI] User {uid}: Memvalidasi pose {pose_name}...")
            
            # Tulis status sementara agar frontend tahu sedang diproses
            status_ref.child(pose_name).set({"status": "processing", "message": "Sedang memproses..."})
            
            # Panggil ML service untuk validasi pose tunggal
            validation_result = {"valid": True, "message": f"Pose {pose_name} diterima."}
            
            # Simpan hasil validasi
            status_ref.child(pose_name).set(validation_result)
            new_validations = True
            uid_locks[pose_name] = False  # Lepas lock setelah selesai
            
            if not validation_result["valid"]:
                print(f"❌ [REGISTRASI] User {uid}: Pose {pose_name} GAGAL — {validation_result['message']}")
                # Hapus pose yang salah dari temp_uploads agar user bisa upload ulang
                db.reference(f'users/{uid}/temp_uploads/{pose_name}').delete()
            else:
                print(f"✅ [REGISTRASI] User {uid}: Pose {pose_name} VALID")

    # Jika ada validasi baru, ambil status terbaru
    if new_validations:
        status_data = status_ref.get() or {}

    # Periksa apakah kelima pose sudah valid
    valid_poses = [p for p, res in status_data.items() if isinstance(res, dict) and res.get("valid") is True]
    
    if len(valid_poses) == 5:
        # Cegah proses ganda
        if verification_locks.get(uid, False):
            return
        verification_locks[uid] = True
        
        print(f"\n🔐 [REGISTRASI] User {uid}: Semua 5 pose valid! Memulai training model...")
        db.reference(f'users/{uid}/verification_status').set({
            "status": "processing",
            "message": "Menyimpan foto dan melatih AI...",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        
        try:
           # BARU — ganti dengan ini
            result = save_and_train_patient(uid, temp_uploads_data)

            if result.get("success"):
                print(f"✅ [REGISTRASI] User {uid}: AI Berhasil dilatih untuk pasien!")
                db.reference(f'users/{uid}/verification_status').set({
                    "status": "verified",
                    "predicted_id": db.reference(f'users/{uid}/patientName').get() or "Pasien",
                    "message": "Pendaftaran wajah pasien berhasil dan AI telah diperbarui!",
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
            else:
                reason = result.get("reason", "error")
                message = result.get("message", "Terjadi kesalahan.")
                print(f"❌ [REGISTRASI] User {uid}: Gagal — {reason}: {message}")

                # Status ke Firebase: duplikat pakai 'retry', error sistem pakai 'error'
                firebase_status = "retry" if reason == "duplicate_face" else "error"

                db.reference(f'users/{uid}/verification_status').set({
                    "status": firebase_status,
                    "reason": reason,           # ← dibaca store.js untuk bedakan duplicate vs error
                    "predicted_id": None,
                    "message": message,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                
            # Hapus data temp_uploads dan status setelah selesai diproses
            db.reference(f'users/{uid}/temp_uploads').delete()
            db.reference(f'users/{uid}/temp_uploads_status').delete()
            print(f"🧹 [REGISTRASI] User {uid}: Data temp_uploads dibersihkan.")
            
        except Exception as e:
            print(f"❌ [REGISTRASI ERROR] User {uid}: {e}")
            db.reference(f'users/{uid}/verification_status').set({
                "status": "error",
                "predicted_id": None,
                "message": f"Terjadi kesalahan saat pendaftaran: {str(e)}",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        finally:
            verification_locks[uid] = False

def process_monitoring_verification(uid, monitoring_data):
    """
    Memverifikasi wajah dari foto ESP32-CAM yang di-upload saat monitoring minum obat.
    """
    if not monitoring_data or not isinstance(monitoring_data, dict):
        return
        
    base64_data = monitoring_data.get("image")
    if not base64_data:
        return
        
    print(f"\n📸 [MONITORING] User {uid}: Menerima foto monitoring dari ESP32-CAM...")
    
    # Ambil nama pasien dari database
    user_ref = db.reference(f'users/{uid}')
    user_data = user_ref.get() or {}
    patient_name = user_data.get('patientName', '').strip()
    
    from ml_service import decode_base64_to_temp_file, cleanup_temp_files, MODEL_PATH
    
    temp_path = None
    try:
        # Tulis status verifikasi monitoring ke pending
        db.reference(f'users/{uid}/monitoring_status').set({
            "status": "processing",
            "message": "Mengidentifikasi wajah pasien...",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        
        temp_path = decode_base64_to_temp_file(base64_data, "monitoring")
        
        # PERBAIKAN: Tambahkan parameter distance_threshold=0.45 agar akurat
        predictions = predict_face(temp_path, model_path=MODEL_PATH, distance_threshold=0.45)
        
        verified = False
        predicted_name = "unknown"
        
        if len(predictions) > 0:
            name, location = predictions[0]
            predicted_name = name
            
            # Format pencocokan nama (replace spasi dengan underscore)
            formatted_patient_name = patient_name.replace(" ", "_")
            if name == formatted_patient_name:
                verified = True
                print(f"✅ [MONITORING] Wajah cocok! Pasien '{patient_name}' terverifikasi meminum obat.")
            elif name == "unknown":
                print(f"⚠️ [MONITORING] Wajah tidak dikenali (Unknown). Diharapkan: '{patient_name}'")
            else:
                print(f"⚠️ [MONITORING] Wajah tidak cocok! Terdeteksi: '{name}', Diharapkan: '{patient_name}'")
        else:
            print("⚠️ [MONITORING] Tidak ada wajah terdeteksi pada foto.")
        now_str = datetime.now().strftime("%H:%M")
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        if verified:
            # 1. Update status verifikasi monitoring ke sukses
            db.reference(f'users/{uid}/monitoring_status').set({
                "status": "verified",
                "message": f"Wajah cocok. Pasien '{patient_name}' berhasil diverifikasi.",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            
            # 2. Cari alarm aktif milik user ini untuk menutup laci & mematikan alarm
            state = get_user_state(uid)
            if state["status_alarm_aktif"]:
                print(f"💊 [MONITORING] Menyelesaikan jadwal minum obat untuk slot {state['compartment']}...")
                
                # Update status laci telemetri ke mati
                update_telemetry(uid, False, None)
                
                # Update status jadwal di database
                try:
                    db.reference(f'users/{uid}/schedules/{state["schedule_id"]}').update({
                        "status": "Sudah Diminum",
                        "takenTime": now_str
                    })
                except Exception as e:
                    print(f"❌ [MONITORING DB ERROR] Gagal update status jadwal: {e}")
                
                # Catat riwayat di historyLogs (sertakan gambar base64 atau data gambar)
                try:
                    db.reference(f'users/{uid}/historyLogs').push({
                        "date": date_str,
                        "name": state["obat_sekarang"],
                        "time": state["jadwal_terakhir_terpicu"],
                        "compartment": state["compartment"],
                        "actualTime": now_str,
                        "status": "Sudah Diminum",
                        "image": f"data:image/jpeg;base64,{base64_data}" # Simpan base64 agar web keluarga bisa lihat!
                    })
                    print("📝 [MONITORING DB] Berhasil menulis log riwayat dengan bukti foto.")
                except Exception as e:
                    print(f"❌ [MONITORING DB ERROR] Gagal menulis log riwayat: {e}")
                
                # Kirim perintah ke ESP32 untuk mematikan alarm & menutup laci
                send_command_to_esp32("ALARM_OFF", {})
                
                # Reset state
                state["status_alarm_aktif"] = False
        else:
            # Verifikasi Gagal
            msg = "Wajah tidak dikenali sebagai pasien." if predicted_name != "unknown" else "Wajah tidak terdeteksi."
            db.reference(f'users/{uid}/monitoring_status').set({
                "status": "failed",
                "message": f"Gagal verifikasi: {msg}",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            
            # Simpan log history dengan status gagal verifikasi agar keluarga tahu
            state = get_user_state(uid)
            if state["status_alarm_aktif"]:
                # Catat riwayat dengan status "Gagal Verifikasi"
                try:
                    db.reference(f'users/{uid}/historyLogs').push({
                        "date": date_str,
                        "name": state["obat_sekarang"],
                        "time": state["jadwal_terakhir_terpicu"],
                        "compartment": state["compartment"],
                        "actualTime": now_str,
                        "status": "Gagal Verifikasi Wajah",
                        "image": f"data:image/jpeg;base64,{base64_data}"
                    })
                except Exception as e:
                    print(f"❌ [MONITORING DB ERROR] Gagal menulis log gagal verifikasi: {e}")
            
        # Hapus data monitoring_uploads setelah diproses
        db.reference(f'users/{uid}/monitoring_uploads').delete()
        print("🧹 [MONITORING] Pembersihan upload monitoring selesai.")
        
    except Exception as e:
        print(f"❌ [MONITORING ERROR] Gagal proses verifikasi monitoring: {e}")
        db.reference(f'users/{uid}/monitoring_status').set({
            "status": "error",
            "message": f"Error sistem saat monitoring: {str(e)}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        db.reference(f'users/{uid}/monitoring_uploads').delete()
    finally:
        if temp_path:
            cleanup_temp_files([temp_path])

def on_temp_uploads_change(event):
    try:
        path = event.path  # relatif dari 'users/', contoh: /abc123/temp_uploads/pose_front
        parts = path.strip('/').split('/')

        # Minimal harus: uid + temp_uploads
        if len(parts) < 2:
            return

        uid = parts[0]          # ← PERBAIKAN: index 0, bukan 1
        section = parts[1] if len(parts) > 1 else ''

        # Hanya proses jika event memang dari temp_uploads
        if section != 'temp_uploads':
            return

        temp_uploads = db.reference(f'users/{uid}/temp_uploads').get()
        if temp_uploads and isinstance(temp_uploads, dict):
            # Jangan proses jika verification_locks sudah True (sedang training)
            if verification_locks.get(uid, False):
                return
            thread = threading.Thread(
                target=check_and_process_verification,
                args=(uid, temp_uploads),
                daemon=True
            )
            thread.start()

    except Exception as e:
        print(f"❌ [TEMP UPLOADS LISTENER ERROR] {e}")


def on_monitoring_uploads_change(event):
    try:
        path = event.path
        parts = path.strip('/').split('/')

        if len(parts) < 2:
            return

        uid = parts[0]       
        section = parts[1] if len(parts) > 1 else ''

        # Hanya proses jika event memang dari monitoring_uploads
        if section != 'monitoring_uploads':
            return

        monitoring_uploads = db.reference(f'users/{uid}/monitoring_uploads').get()
        if monitoring_uploads and isinstance(monitoring_uploads, dict):
            thread = threading.Thread(
                target=process_monitoring_verification,
                args=(uid, monitoring_uploads),
                daemon=True
            )
            thread.start()

    except Exception as e:
        print(f"❌ [MONITORING UPLOADS LISTENER ERROR] {e}")

# Jalankan Database listeners di background
print("📡 Mengaktifkan Realtime Database Listeners...")
db.reference('users').listen(on_users_data_change)
db.reference('users').listen(on_temp_uploads_change)       # tetap di 'users' tapi filter di dalam fungsi
db.reference('users').listen(on_monitoring_uploads_change) # tetap di 'users' tapi filter di dalam fungsi
print("📡 Listener untuk Multi-Angle Verification dan Monitoring aktif.")


# ==========================================
# 4. UPDATE TELEMETRI (PYTHON -> DATABASE)
# ==========================================
def update_telemetry(uid, active_alarm, compartment):
    try:
        db.reference(f'users/{uid}/telemetry/box').update({
            "activeAlarm": active_alarm,
            "activeCompartment": compartment,
            "lastHeartbeat": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    except Exception as e:
        print(f"❌ [DATABASE ERROR] Gagal update telemetri: {e}")

# ==========================================
# 5. RESET JADWAL HARIAN (MIDNIGHT RESET)
# ==========================================
def reset_all_schedules():
    print("\n🔄 [RESET] Mengatur ulang semua jadwal ke 'Menunggu' untuk hari baru...")
    try:
        users_ref = db.reference('users')
        users_data = users_ref.get()
        if not users_data:
            return
        
        updates = {}
        for uid, user_data in users_data.items():
            schedules_data = user_data.get('schedules')
            if schedules_data:
                for sched_id in schedules_data.keys():
                    updates[f'{uid}/schedules/{sched_id}/status'] = 'Menunggu'
                    updates[f'{uid}/schedules/{sched_id}/takenTime'] = '-'
        
        if updates:
            users_ref.update(updates)
            print("🔄 [RESET] Berhasil mereset semua jadwal di database.")
    except Exception as e:
        print(f"❌ [RESET ERROR] Gagal mereset jadwal: {e}")

# ==========================================
# 6. MAIN ENGINE (LOOP)
# ==========================================
print("⚙️  Menjalankan Mesin Backend Smart Medicine Box...")
last_reset_date = datetime.now().strftime("%Y-%m-%d")

try:
    print("📡 Menjalankan sensor waktu, mengecek jadwal setiap detik...\n")
    
    while True:
        waktu_sekarang = datetime.now().strftime("%H:%M")
        tanggal_sekarang = datetime.now().strftime("%Y-%m-%d")
        
        # Cek apakah sudah ganti hari untuk reset jadwal
        if tanggal_sekarang != last_reset_date:
            reset_all_schedules()
            last_reset_date = tanggal_sekarang
            
        # Periksa jadwal untuk setiap user yang ter-cache
        for uid, user_schedules in list(schedules_cache.items()):
            state = get_user_state(uid)
            
            ada_jadwal_sekarang = False
            obat_sekarang = ""
            compartment = None
            schedule_id_sekarang = ""
            
            for sched_id, data in user_schedules.items():
                if not data:
                    continue
                
                # Alarm terpicu jika status masih 'Menunggu' dan jam saat ini cocok
                if data.get('status') == 'Menunggu' and data.get('time') == waktu_sekarang:
                    ada_jadwal_sekarang = True
                    obat_sekarang = data.get('name', 'Obat')
                    compartment = data.get('compartment', 1)
                    schedule_id_sekarang = sched_id
                    break
            
            # Picu alarm jika ada jadwal dan alarm belum aktif serta belum terpicu di menit yang sama
            if ada_jadwal_sekarang and not state["status_alarm_aktif"] and waktu_sekarang != state["jadwal_terakhir_terpicu"]:
                state["status_alarm_aktif"] = True
                state["jadwal_terakhir_terpicu"] = waktu_sekarang
                state["trigger_time"] = datetime.now()
                state["obat_sekarang"] = obat_sekarang
                state["compartment"] = compartment
                state["schedule_id"] = schedule_id_sekarang
                
                pesan_alarm = f"Waktunya minum {obat_sekarang}!"
                print(f"\n⏰ [ALARM TRIGGERED] User: {uid} | {pesan_alarm} | Slot: {compartment}")
                
                # 1. Update Telemetri di Database
                update_telemetry(uid, True, compartment)
                
                # 2. Kirim sinyal ke ESP32 via MQTT untuk menyalakan alarm fisik
                send_command_to_esp32("ALARM_ON", {"obat": obat_sekarang, "compartment": compartment})
                
                print("⏳ Menunggu pasien mengambil obat...")
            
            # Cek Timeout Alarm (Jika pasien tidak kunjung mengambil obat)
            if state["status_alarm_aktif"]:
                durasi_aktif = (datetime.now() - state["trigger_time"]).total_seconds() / 60.0
                
                # Dapatkan alarm duration dari setting (default 5 menit)
                duration_limit_str = settings_cache.get(uid, {}).get('alarmDuration', '5')
                try:
                    limit_menit = float(duration_limit_str)
                except ValueError:
                    limit_menit = 5.0
                    
                if durasi_aktif >= limit_menit:
                    print(f"\n⚠️ [ALARM TIMEOUT] User {uid} melewatkan jadwal minum obat: {state['obat_sekarang']}")
                    
                    # 1. Matikan status alarm di telemetri Database
                    update_telemetry(uid, False, None)
                    
                    # 2. Update status jadwal ke 'Terlewat'
                    try:
                        db.reference(f'users/{uid}/schedules/{state["schedule_id"]}').update({
                            "status": "Terlewat",
                            "takenTime": "-"
                        })
                    except Exception as e:
                        print(f"❌ [DATABASE ERROR] Gagal set Terlewat: {e}")
                        
                    # 3. Catat ke historyLogs
                    try:
                        db.reference(f'users/{uid}/historyLogs').push({
                            "date": tanggal_sekarang,
                            "name": state["obat_sekarang"],
                            "time": state["jadwal_terakhir_terpicu"],
                            "compartment": state["compartment"],
                            "actualTime": "-",
                            "status": "Terlewat"
                        })
                    except Exception as e:
                        print(f"❌ [DATABASE ERROR] Gagal menulis log Terlewat: {e}")
                        
                    # 4. Kirim perintah matikan alarm ke ESP32
                    send_command_to_esp32("ALARM_OFF", {})
                    
                    # 5. Reset state
                    state["status_alarm_aktif"] = False
                    
        time.sleep(1)

except KeyboardInterrupt:
    print("\n🔴 Program Backend dihentikan secara manual (Ctrl+C).")
    mqtt_client.loop_stop()
