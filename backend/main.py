import firebase_admin
from firebase_admin import credentials
from firebase_admin import db
import time
from datetime import datetime
import json
import threading
import paho.mqtt.client as mqtt
import os
import tempfile
import base64
import numpy as np
import face_recognition

# ============================================================
# 1. FIREBASE INITIALIZATION
# ============================================================
print("Menghubungkan ke Firebase Realtime Database...")
cred = credentials.Certificate("credentials.json")
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://smart-medicine-box-1e4e2-default-rtdb.firebaseio.com'
})
print("Berhasil terhubung ke Realtime Database!")

# ============================================================
# 2. CONFIGURATION & PATHS
# ============================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(SCRIPT_DIR, "dataset")
MODEL_PATH = os.path.join(SCRIPT_DIR, "trained_knn_model.clf")
DUPLICATE_THRESHOLD = 0.45

os.makedirs(DATASET_DIR, exist_ok=True)

# Caches
schedules_cache = {}
settings_cache = {}
user_states = {}
registration_locks = {}

# ============================================================
# 3. HELPER FUNCTIONS
# ============================================================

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


def decode_base64_to_temp_file(base64_data, prefix="img"):
    if "," in base64_data:
        base64_data = base64_data.split(",", 1)[1]
    image_bytes = base64.b64decode(base64_data)
    temp_dir = os.path.join(tempfile.gettempdir(), "medbox_verification")
    os.makedirs(temp_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    temp_path = os.path.join(temp_dir, "{}_{}.jpg".format(prefix, timestamp))
    with open(temp_path, "wb") as f:
        f.write(image_bytes)
    return temp_path


def cleanup_temp_files(file_paths):
    for path in file_paths:
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception as e:
            print("Gagal hapus temp file {}: {}".format(path, e))


# ============================================================
# 4. KNN MODEL FUNCTIONS (Inline - no external import needed)
# ============================================================

# Ubah default distance_threshold menjadi 0.45
def predict_face_knn(image_path, model_path=MODEL_PATH, distance_threshold=0.45):
    """
    Simple KNN prediction using face_recognition.
    Returns list of (name, location) tuples.
    """
    if not os.path.exists(model_path):
        print("Model KNN belum ada. Lakukan registrasi dulu.")
        return []

    try:
        import pickle
        with open(model_path, 'rb') as f:
            knn_clf = pickle.load(f)
    except Exception as e:
        print("Gagal load model KNN: {}".format(e))
        return []

    image = face_recognition.load_image_file(image_path)
    face_locations = face_recognition.face_locations(image, model="cnn")

    if not face_locations:
        return []

    face_encodings = face_recognition.face_encodings(image, known_face_locations=face_locations, num_jitters=2)
    predictions = []

    for face_encoding, location in zip(face_encodings, face_locations):
        closest_distances = knn_clf.kneighbors([face_encoding], n_neighbors=1)
        # Akan memblokir wajah jika jaraknya lebih dari 0.45
        if closest_distances[0][0][0] <= distance_threshold:
            name = knn_clf.predict([face_encoding])[0]
            predictions.append((name, location))
        else:
            predictions.append(("unknown", location))

    return predictions


# Teruskan nilai distance_threshold yang ketat (0.45) ke fungsi pemanggil
def verify_single_image(base64_data, model_path=MODEL_PATH, distance_threshold=0.45):
    temp_path = None
    try:
        temp_path = decode_base64_to_temp_file(base64_data, "verify")
        # Tambahkan argumen distance_threshold di sini
        predictions = predict_face_knn(temp_path, model_path=model_path, distance_threshold=distance_threshold)

        if not predictions:
            return {
                "verified": False,
                "predicted_id": None,
                "confidence": 0.0,
                "message": "Tidak ada wajah terdeteksi pada foto."
            }

        predicted_name, location = predictions[0]
        if predicted_name == "unknown" or predicted_name is None:
            return {
                "verified": False,
                "predicted_id": None,
                "confidence": 0.0,
                "message": "Wajah tidak dikenali. Silakan daftarkan wajah terlebih dahulu."
            }

        return {
            "verified": True,
            "predicted_id": predicted_name,
            "confidence": 0.85,
            "message": "Wajah dikenali sebagai '{}'".format(predicted_name)
        }
    except Exception as e:
        print("Verify error: {}".format(e))
        return {
            "verified": False,
            "predicted_id": None,
            "confidence": 0.0,
            "message": "Error saat verifikasi: {}".format(str(e))
        }
    finally:
        if temp_path:
            cleanup_temp_files([temp_path])

def train_knn_model(dataset_dir, model_save_path, n_neighbors=None, verbose=False):
    """
    Train KNN model from dataset directory.
    Each subfolder = one identity.
    """
    from sklearn.neighbors import KNeighborsClassifier
    import pickle

    X = []
    y = []

    for person_name in os.listdir(dataset_dir):
        person_dir = os.path.join(dataset_dir, person_name)
        if not os.path.isdir(person_dir):
            continue

        for img_name in os.listdir(person_dir):
            if not img_name.lower().endswith(('.jpg', '.jpeg', '.png')):
                continue
            img_path = os.path.join(person_dir, img_name)
            try:
                image = face_recognition.load_image_file(img_path)
                encodings = face_recognition.face_encodings(image, num_jitters=10)
                if encodings:
                    X.append(encodings[0])
                    y.append(person_name)
            except Exception as e:
                if verbose:
                    print("Skip {}: {}".format(img_path, e))

    if not X:
        print("Tidak ada data training!")
        return False

    if n_neighbors is None:
        n_neighbors = int(round(len(X) ** 0.5))
        if n_neighbors < 1:
            n_neighbors = 1

    knn_clf = KNeighborsClassifier(n_neighbors=n_neighbors, algorithm='ball_tree', weights='distance')
    knn_clf.fit(X, y)

    with open(model_save_path, 'wb') as f:
        pickle.dump(knn_clf, f)

    if verbose:
        print("Training selesai. {} samples, {} classes.".format(len(X), len(set(y))))
    return True


# ============================================================
# 5. FACE VERIFICATION & REGISTRATION (Single Capture)
# ============================================================

def check_duplicate_face(base64_data, threshold=DUPLICATE_THRESHOLD):
    temp_path = None
    try:
        temp_path = decode_base64_to_temp_file(base64_data, "dupcheck")
        image = face_recognition.load_image_file(temp_path)
        encodings = face_recognition.face_encodings(image)
        if not encodings:
            return False, None
        new_encoding = encodings[0]

        for person_name in os.listdir(DATASET_DIR):
            person_dir = os.path.join(DATASET_DIR, person_name)
            if not os.path.isdir(person_dir):
                continue
            for img_file in os.listdir(person_dir):
                if not img_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue
                img_path = os.path.join(person_dir, img_file)
                try:
                    known_img = face_recognition.load_image_file(img_path)
                    known_encs = face_recognition.face_encodings(known_img)
                    if not known_encs:
                        continue
                    dist = face_recognition.face_distance([known_encs[0]], new_encoding)[0]
                    if dist < threshold:
                        return True, person_name
                except Exception:
                    continue
        return False, None
    except Exception as e:
        print("Duplicate check error: {}".format(e))
        return False, None
    finally:
        if temp_path:
            cleanup_temp_files([temp_path])


def verify_single_image(base64_data, model_path=MODEL_PATH):
    temp_path = None
    try:
        temp_path = decode_base64_to_temp_file(base64_data, "verify")
        predictions = predict_face_knn(temp_path, model_path=model_path)

        if not predictions:
            return {
                "verified": False,
                "predicted_id": None,
                "confidence": 0.0,
                "message": "Tidak ada wajah terdeteksi pada foto."
            }

        predicted_name, location = predictions[0]
        if predicted_name == "unknown" or predicted_name is None:
            return {
                "verified": False,
                "predicted_id": None,
                "confidence": 0.0,
                "message": "Wajah tidak dikenali. Silakan daftarkan wajah terlebih dahulu."
            }

        return {
            "verified": True,
            "predicted_id": predicted_name,
            "confidence": 0.85,
            "message": "Wajah dikenali sebagai '{}'".format(predicted_name)
        }
    except Exception as e:
        print("Verify error: {}".format(e))
        return {
            "verified": False,
            "predicted_id": None,
            "confidence": 0.0,
            "message": "Error saat verifikasi: {}".format(str(e))
        }
    finally:
        if temp_path:
            cleanup_temp_files([temp_path])


def register_and_train(patient_name, base64_data):
    try:
        if not patient_name or not base64_data:
            return {"success": False, "message": "Nama pasien dan foto diperlukan."}

        patient_name = patient_name.strip().replace(" ", "_")
        if not patient_name:
            return {"success": False, "message": "Nama pasien tidak valid."}

        is_dup, existing = check_duplicate_face(base64_data)
        if is_dup:
            return {
                "success": False,
                "message": "Wajah ini sudah terdaftar sebagai '{}'. Tidak bisa daftar dengan nama berbeda.".format(existing)
            }

        patient_dir = os.path.join(DATASET_DIR, patient_name)
        os.makedirs(patient_dir, exist_ok=True)

        if "," in base64_data:
            base64_data = base64_data.split(",", 1)[1]
        image_bytes = base64.b64decode(base64_data)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        file_path = os.path.join(patient_dir, "{}.jpg".format(timestamp))
        with open(file_path, "wb") as f:
            f.write(image_bytes)

        print("Foto disimpan: {}".format(file_path))

        train_knn_model(DATASET_DIR, MODEL_PATH, verbose=True)

        return {
            "success": True,
            "message": "Pasien '{}' berhasil didaftarkan. Model AI diperbarui.".format(patient_name)
        }
    except Exception as e:
        print("Registration error: {}".format(e))
        return {"success": False, "message": "Error saat pendaftaran: {}".format(str(e))}


# ============================================================
# 6. MQTT SETUP
# ============================================================
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
TOPIC_KIRIM = "medbox/backend/perintah"
TOPIC_TERIMA = "medbox/esp32/status"


def on_connect(client, userdata, flags, rc):
    print("MQTT terhubung ke broker dengan status: {}".format(rc))
    client.subscribe(TOPIC_TERIMA)
    print("MQTT subscribe ke: {}".format(TOPIC_TERIMA))


def on_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8")
    print("MQTT masuk dari ESP32: {}".format(payload))

    try:
        data = json.loads(payload)
        if data.get("status") == "OBAT_DIAMBIL":
            print("Sensor IOT: Laci obat terbuka!")

            target_uid = None
            for uid, state in user_states.items():
                if state["status_alarm_aktif"]:
                    target_uid = uid
                    break

            if target_uid:
                state = user_states[target_uid]
                now_str = datetime.now().strftime("%H:%M")
                date_str = datetime.now().strftime("%Y-%m-%d")

                print("Proses obat diminum untuk User: {}".format(target_uid))

                update_telemetry(target_uid, False, None)

                try:
                    db.reference('users/{}/schedules/{}'.format(target_uid, state["schedule_id"])).update({
                        "status": "Sudah Diminum",
                        "takenTime": now_str
                    })
                    print("Status jadwal diubah ke 'Sudah Diminum'")
                except Exception as e:
                    print("DB error update jadwal: {}".format(e))

                try:
                    db.reference('users/{}/historyLogs'.format(target_uid)).push({
                        "date": date_str,
                        "name": state["obat_sekarang"],
                        "time": state["jadwal_terakhir_terpicu"],
                        "compartment": state["compartment"],
                        "actualTime": now_str,
                        "status": "Sudah Diminum"
                    })
                    print("Log riwayat ditulis.")
                except Exception as e:
                    print("DB error log riwayat: {}".format(e))

                send_command_to_esp32("ALARM_OFF", {})
                state["status_alarm_aktif"] = False
                print("Sistem standby. Menunggu jadwal selanjutnya...")
            else:
                print("Sinyal OBAT_DIAMBIL tapi tidak ada alarm aktif.")
    except json.JSONDecodeError:
        print("MQTT error: format tidak valid")


mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message
mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
mqtt_client.loop_start()


def send_command_to_esp32(command_type, data):
    payload = json.dumps({"perintah": command_type, "data": data})
    mqtt_client.publish(TOPIC_KIRIM, payload)
    print("MQTT keluar: {}".format(payload))


# ============================================================
# 7. DATABASE LISTENERS
# ============================================================

def update_telemetry(uid, active_alarm, compartment):
    try:
        db.reference('users/{}/telemetry/box'.format(uid)).update({
            "activeAlarm": active_alarm,
            "activeCompartment": compartment,
            "lastHeartbeat": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    except Exception as e:
        print("DB error update telemetri: {}".format(e))


def map_schedules_for_esp32(rtdb_schedules):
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
        mapped = map_schedules_for_esp32(schedules_cache[uid])
        send_command_to_esp32("SYNC_JADWAL", mapped)


def on_users_data_change(event):
    global schedules_cache, settings_cache
    try:
        users_ref = db.reference('users')
        users_data = users_ref.get()
        if not users_data:
            schedules_cache.clear()
            settings_cache.clear()
            return

        new_schedules = {}
        new_settings = {}

        for uid, user_data in users_data.items():
            new_schedules[uid] = user_data.get('schedules', {})
            new_settings[uid] = user_data.get('settings', {}).get('box', {})

        uids_to_sync = set()
        for uid, scheds in new_schedules.items():
            if schedules_cache.get(uid) != scheds:
                uids_to_sync.add(uid)

        schedules_cache = new_schedules
        settings_cache = new_settings

        for uid in uids_to_sync:
            print("Jadwal diubah untuk user {}. Sinkronisasi ke ESP32...".format(uid))
            send_sync_schedules(uid)
    except Exception as e:
        print("DB listener error: {}".format(e))


# --- Registration Listener (Single Capture) ---

def process_registration(uid, image_base64):
    if registration_locks.get(uid, False):
        print("Registrasi user {} sedang diproses, skip.".format(uid))
        return
    registration_locks[uid] = True

    try:
        user_ref = db.reference('users/{}'.format(uid))
        user_data = user_ref.get()
        if not user_data or 'patientName' not in user_data:
            print("Nama pasien tidak ditemukan untuk UID: {}".format(uid))
            db.reference('users/{}/verification_status'.format(uid)).set({
                "status": "error",
                "message": "Data pasien tidak ditemukan. Isi nama pasien dulu.",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return

        patient_name = user_data['patientName'].strip()
        if not patient_name:
            print("Nama pasien kosong untuk UID: {}".format(uid))
            db.reference('users/{}/verification_status'.format(uid)).set({
                "status": "error",
                "message": "Nama pasien tidak boleh kosong.",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return

        print("User {}: Proses registrasi wajah untuk '{}'...".format(uid, patient_name))

        db.reference('users/{}/verification_status'.format(uid)).set({
            "status": "processing",
            "message": "Mendeteksi dan menyimpan wajah...",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

        is_dup, existing = check_duplicate_face(image_base64)
        if is_dup:
            print("User {}: Wajah duplikat terdeteksi sebagai '{}'".format(uid, existing))
            db.reference('users/{}/verification_status'.format(uid)).set({
                "status": "retry",
                "reason": "duplicate_face",
                "predicted_id": existing,
                "message": "Wajah ini sudah terdaftar sebagai '{}'. Gunakan akun yang sama.".format(existing),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return

        result = register_and_train(patient_name, image_base64)

        if result.get("success"):
            print("User {}: AI dilatih untuk '{}'!".format(uid, patient_name))
            db.reference('users/{}/verification_status'.format(uid)).set({
                "status": "verified",
                "predicted_id": patient_name,
                "message": "Pendaftaran wajah berhasil! AI diperbarui.",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        else:
            msg = result.get("message", "Terjadi kesalahan.")
            print("User {}: Gagal - {}".format(uid, msg))
            db.reference('users/{}/verification_status'.format(uid)).set({
                "status": "error",
                "message": msg,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
    except Exception as e:
        print("Registrasi error user {}: {}".format(uid, e))
        db.reference('users/{}/verification_status'.format(uid)).set({
            "status": "error",
            "message": "Error saat pendaftaran: {}".format(str(e)),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    finally:
        db.reference('users/{}/temp_uploads'.format(uid)).delete()
        print("User {}: Temp uploads dibersihkan.".format(uid))
        registration_locks[uid] = False


def on_temp_uploads_change(event):
    try:
        path = event.path
        parts = path.strip('/').split('/')

        if len(parts) < 2:
            return

        uid = parts[0]
        section = parts[1] if len(parts) > 1 else ''

        if section != 'temp_uploads':
            return

        temp_uploads = db.reference('users/{}/temp_uploads'.format(uid)).get()
        if not temp_uploads:
            return

        image_base64 = None
        if isinstance(temp_uploads, str):
            image_base64 = temp_uploads
        elif isinstance(temp_uploads, dict) and 'image' in temp_uploads:
            image_base64 = temp_uploads['image']
        else:
            print("User {}: Format temp_uploads tidak dikenali.".format(uid))
            return

        if not image_base64:
            return

        thread = threading.Thread(
            target=process_registration,
            args=(uid, image_base64),
            daemon=True
        )
        thread.start()
    except Exception as e:
        print("Temp uploads listener error: {}".format(e))


# --- Monitoring Listener (Single Capture) ---

def process_monitoring(uid, monitoring_data):
    if not monitoring_data or not isinstance(monitoring_data, dict):
        return

    base64_data = monitoring_data.get("image")
    if not base64_data:
        return

    print("User {}: Menerima foto monitoring dari ESP32-CAM...".format(uid))

    user_data = db.reference('users/{}'.format(uid)).get() or {}
    patient_name = user_data.get('patientName', '').strip()

    try:
        db.reference('users/{}/monitoring_status'.format(uid)).set({
            "status": "processing",
            "message": "Mengidentifikasi wajah pasien...",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

        result = verify_single_image(base64_data)

        now_str = datetime.now().strftime("%H:%M")
        date_str = datetime.now().strftime("%Y-%m-%d")

        if result["verified"]:
            predicted_name = result["predicted_id"]
            expected_name = patient_name.replace(" ", "_") if patient_name else ""
            is_expected = (predicted_name == expected_name) if expected_name else True

            if is_expected:
                # ==========================================================
                # KONDISI 1: WAJAH BENAR & COCOK (PASIEN SEHARUSNYA)
                # ==========================================================
                print("Monitoring: Wajah cocok! '{}' terverifikasi.".format(predicted_name))
                db.reference('users/{}/monitoring_status'.format(uid)).set({
                    "status": "verified",
                    "predicted_id": predicted_name,
                    "message": "Wajah cocok. Pasien '{}' berhasil diverifikasi.".format(predicted_name),
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

                # Logika penyelesaian obat dipindahkan ke SINI (hanya jalan jika wajah cocok)
                state = get_user_state(uid)
                if state["status_alarm_aktif"]:
                    print("Menyelesaikan jadwal minum obat slot {}...".format(state["compartment"]))

                    update_telemetry(uid, False, None)

                    try:
                        db.reference('users/{}/schedules/{}'.format(uid, state["schedule_id"])).update({
                            "status": "Sudah Diminum",
                            "takenTime": now_str
                        })
                        print("Status jadwal diubah ke 'Sudah Diminum'")
                    except Exception as e:
                        print("DB error update jadwal: {}".format(e))

                    try:
                        db.reference('users/{}/historyLogs'.format(uid)).push({
                            "date": date_str,
                            "name": state["obat_sekarang"],
                            "time": state["jadwal_terakhir_terpicu"],
                            "compartment": state["compartment"],
                            "actualTime": now_str,
                            "status": "Sudah Diminum"
                        })
                        print("Log riwayat ditulis.")
                    except Exception as e:
                        print("DB error log riwayat: {}".format(e))

                    send_command_to_esp32("ALARM_OFF", {})
                    state["status_alarm_aktif"] = False
                    print("Sistem standby. Menunggu jadwal selanjutnya...")
                    
            else:
                # ==========================================================
                # KONDISI 2: WAJAH DIKENALI TAPI BUKAN PASIEN (MISAL: DURIAN)
                # ==========================================================
                print("Monitoring: Wajah '{}' tapi jadwal untuk '{}'".format(predicted_name, patient_name))
                
                # Set status ke 'failed' agar aplikasi tahu ini gagal verifikasi
                db.reference('users/{}/monitoring_status'.format(uid)).set({
                    "status": "failed",
                    "predicted_id": predicted_name,
                    "message": "Gagal verifikasi: Wajah terdeteksi '{}' bukan pasien '{}'.".format(predicted_name, patient_name),
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

                # Catat ke log history sebagai percobaan gagal (Alarm tetap menyala di ESP32)
                state = get_user_state(uid)
                if state["status_alarm_aktif"]:
                    try:
                        db.reference('users/{}/historyLogs'.format(uid)).push({
                            "date": date_str,
                            "name": state["obat_sekarang"],
                            "time": state["jadwal_terakhir_terpicu"],
                            "compartment": state["compartment"],
                            "actualTime": now_str,
                            "status": "Gagal Verifikasi (Wajah Orang Lain: {})".format(predicted_name),
                            "image": "data:image/jpeg;base64,{}".format(base64_data)
                        })
                        print("Log riwayat gagal (wajah orang lain) ditulis.")
                    except Exception as e:
                        print("DB error log gagal: {}".format(e))
                        
        else:
            # ==========================================================
            # KONDISI 3: WAJAH SAMA SEKALI TIDAK DIKENALI (UNKNOWN)
            # ==========================================================
            msg = result.get("message", "Wajah tidak dikenali.")
            print("Monitoring gagal: {}".format(msg))
            db.reference('users/{}/monitoring_status'.format(uid)).set({
                "status": "failed",
                "message": "Gagal verifikasi: {}".format(msg),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

            state = get_user_state(uid)
            if state["status_alarm_aktif"]:
                try:
                    db.reference('users/{}/historyLogs'.format(uid)).push({
                        "date": date_str,
                        "name": state["obat_sekarang"],
                        "time": state["jadwal_terakhir_terpicu"],
                        "compartment": state["compartment"],
                        "actualTime": now_str,
                        "status": "Gagal Verifikasi Wajah",
                        "image": "data:image/jpeg;base64,{}".format(base64_data)
                    })
                except Exception as e:
                    print("DB error log gagal: {}".format(e))

        db.reference('users/{}/monitoring_uploads'.format(uid)).delete()
        print("Monitoring uploads dibersihkan.")
    except Exception as e:
        print("Monitoring error: {}".format(e))
        db.reference('users/{}/monitoring_status'.format(uid)).set({
            "status": "error",
            "message": "Error sistem: {}".format(str(e)),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        db.reference('users/{}/monitoring_uploads'.format(uid)).delete()

def on_monitoring_uploads_change(event):
    try:
        path = event.path
        parts = path.strip('/').split('/')

        if len(parts) < 2:
            return

        uid = parts[0]
        section = parts[1] if len(parts) > 1 else ''

        if section != 'monitoring_uploads':
            return

        monitoring_uploads = db.reference('users/{}/monitoring_uploads'.format(uid)).get()
        if monitoring_uploads and isinstance(monitoring_uploads, dict):
            thread = threading.Thread(
                target=process_monitoring,
                args=(uid, monitoring_uploads),
                daemon=True
            )
            thread.start()
    except Exception as e:
        print("Monitoring uploads listener error: {}".format(e))


# Start listeners
print("Mengaktifkan Realtime Database Listeners...")
db.reference('users').listen(on_users_data_change)
db.reference('users').listen(on_temp_uploads_change)
db.reference('users').listen(on_monitoring_uploads_change)
print("Listener aktif.")


# ============================================================
# 8. MAIN LOOP
# ============================================================

def reset_all_schedules():
    print("Reset semua jadwal ke 'Menunggu'...")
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
                    updates['{}/schedules/{}/status'.format(uid, sched_id)] = 'Menunggu'
                    updates['{}/schedules/{}/takenTime'.format(uid, sched_id)] = '-'

        if updates:
            users_ref.update(updates)
            print("Reset jadwal berhasil.")
    except Exception as e:
        print("Reset error: {}".format(e))


print("Menjalankan Mesin Backend Smart Medicine Box...")
last_reset_date = datetime.now().strftime("%Y-%m-%d")

try:
    print("Sensor waktu aktif, cek jadwal tiap detik...")

    while True:
        waktu_sekarang = datetime.now().strftime("%H:%M")
        tanggal_sekarang = datetime.now().strftime("%Y-%m-%d")

        if tanggal_sekarang != last_reset_date:
            reset_all_schedules()
            last_reset_date = tanggal_sekarang

        for uid, user_schedules in list(schedules_cache.items()):
            state = get_user_state(uid)

            ada_jadwal = False
            obat_sekarang = ""
            compartment = None
            schedule_id = ""

            for sched_id, data in user_schedules.items():
                if not data:
                    continue
                if data.get('status') == 'Menunggu' and data.get('time') == waktu_sekarang:
                    ada_jadwal = True
                    obat_sekarang = data.get('name', 'Obat')
                    compartment = data.get('compartment', 1)
                    schedule_id = sched_id
                    break

            if ada_jadwal and not state["status_alarm_aktif"] and waktu_sekarang != state["jadwal_terakhir_terpicu"]:
                state["status_alarm_aktif"] = True
                state["jadwal_terakhir_terpicu"] = waktu_sekarang
                state["trigger_time"] = datetime.now()
                state["obat_sekarang"] = obat_sekarang
                state["compartment"] = compartment
                state["schedule_id"] = schedule_id

                print("ALARM TRIGGERED User: {} | Waktunya minum {} | Slot: {}".format(uid, obat_sekarang, compartment))

                update_telemetry(uid, True, compartment)
                send_command_to_esp32("ALARM_ON", {"obat": obat_sekarang, "compartment": compartment})
                print("Menunggu pasien mengambil obat...")

            if state["status_alarm_aktif"]:
                durasi_menit = (datetime.now() - state["trigger_time"]).total_seconds() / 60.0

                duration_limit_str = settings_cache.get(uid, {}).get('alarmDuration', '5')
                try:
                    limit_menit = float(duration_limit_str)
                except ValueError:
                    limit_menit = 5.0

                if durasi_menit >= limit_menit:
                    print("ALARM TIMEOUT User {} melewatkan: {}".format(uid, state["obat_sekarang"]))

                    update_telemetry(uid, False, None)

                    try:
                        db.reference('users/{}/schedules/{}'.format(uid, state["schedule_id"])).update({
                            "status": "Terlewat",
                            "takenTime": "-"
                        })
                    except Exception as e:
                        print("DB error set Terlewat: {}".format(e))

                    try:
                        db.reference('users/{}/historyLogs'.format(uid)).push({
                            "date": tanggal_sekarang,
                            "name": state["obat_sekarang"],
                            "time": state["jadwal_terakhir_terpicu"],
                            "compartment": state["compartment"],
                            "actualTime": "-",
                            "status": "Terlewat"
                        })
                    except Exception as e:
                        print("DB error log Terlewat: {}".format(e))

                    send_command_to_esp32("ALARM_OFF", {})
                    state["status_alarm_aktif"] = False

        time.sleep(1)

except KeyboardInterrupt:
    print("Program dihentikan (Ctrl+C).")
    mqtt_client.loop_stop()
