# Tugas Kelompok Smart Medicine Box

Platform IoT untuk membantu pasien minum obat tepat waktu. Kotak obat pintar berbasis **ESP32** membunyikan alarm sesuai jadwal dan membuka kompartemen yang tepat. Keluarga atau pendamping dapat memantau dan mengatur semuanya lewat **aplikasi web** secara real-time. Backend **Python** memverifikasi wajah pasien sebelum obat dikonsumsi.

Dibuat sebagai Tugas Besar mata kuliah **Internet of Things**.

## Fitur

- **Dashboard pemantauan** status kotak obat dan alarm secara real-time
- **Jadwal dan kompartemen**: tambah dan hapus jadwal minum obat per kompartemen, serta picu atau hentikan alarm secara manual
- **Riwayat konsumsi obat** dengan filter, grafik tren kepatuhan mingguan, dan ekspor ke PDF
- **Verifikasi wajah** dari beberapa sudut (multi-angle) untuk memastikan obat diminum oleh pasien yang benar
- **Monitoring kamera** untuk memantau proses minum obat
- **Login dan registrasi**, halaman profil, dan pengaturan kotak
- Mode terang dan gelap

## Arsitektur

```
┌──────────────┐   Firebase Realtime DB   ┌─────────────────┐
│  Web (Vue)   │ ◄──────────────────────► │ Backend (Python)│
│ smart-medbox │                          │  face_recognition│
└──────────────┘                          │  KNN + MQTT      │
                                          └────────┬────────┘
                                                   │ MQTT
                                                   ▼
                                          ┌─────────────────┐
                                          │  ESP32 (MedBox) │
                                          │ servo, buzzer,  │
                                          │ RTC DS3231      │
                                          └─────────────────┘
```

1. Pengguna mengatur jadwal di web, lalu data disimpan di **Firebase Realtime Database**.
2. Backend mendengarkan perubahan di Firebase dan mengirim jadwal ke ESP32 lewat **MQTT**.
3. ESP32 menyimpan jadwal secara lokal (edge computing) dan menjalankan alarm sesuai waktu dari RTC, termasuk menggerakkan servo dan buzzer.
4. ESP32 melaporkan status ke backend, dan backend memperbarui telemetri serta riwayat di Firebase, yang langsung tampil di web.
5. Untuk verifikasi, web mengunggah foto wajah ke Firebase, lalu backend mencocokkannya dengan model KNN dan menyimpan hasilnya.

**Topik MQTT:**

| Topik | Arah | Fungsi |
|---|---|---|
| `medbox/backend/perintah` | Backend → ESP32 | Sinkronisasi jadwal dan perintah alarm |
| `medbox/esp32/status` | ESP32 → Backend | Laporan status kotak |

## Teknologi

| Bagian | Teknologi |
|---|---|
| Web | Vue 3, Vue Router, Vite, Tailwind CSS, Firebase SDK, jsPDF, Lucide |
| Backend | Python, Firebase Admin, paho-mqtt, face_recognition, scikit-learn |
| Firmware | C++ (Arduino framework), PlatformIO, PubSubClient, ArduinoJson, ESP32Servo, RTClib |
| Perangkat keras | ESP32 DOIT DevKit V1, 3 servo (3 kompartemen), buzzer, modul RTC DS3231 |
| Komunikasi | MQTT (HiveMQ), Firebase Realtime Database |

## Struktur Folder

```
.
├── smart-medbox/   # aplikasi web (Vue 3 + Vite)
├── backend/        # layanan Python: Firebase, MQTT, verifikasi wajah
└── rangkaian/      # firmware ESP32 (PlatformIO)
```

## Menjalankan Web

**Kebutuhan:** Node.js 18 atau lebih baru dan project Firebase dengan Realtime Database.

```bash
cd smart-medbox
cp .env.example .env     # lalu isi dengan konfigurasi Firebase milikmu
npm install
npm run dev
```

Isi `.env` dengan data dari Firebase Console (Project settings → Your apps):

```
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_DATABASE_URL=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_STORAGE_BUCKET=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
```

Untuk build produksi: `npm run build`, lalu cek hasilnya dengan `npm run preview`.

## Menjalankan Backend

**Kebutuhan:** Python 3 dan service account key dari Firebase.

1. Unduh service account key dari Firebase Console (Project settings → Service accounts), lalu simpan sebagai `backend/credentials.json`.
2. Pasang dependensi:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
   Library `face_recognition` membutuhkan `dlib`, jadi pastikan CMake dan compiler C++ sudah terpasang.
3. Jalankan:
   ```bash
   python main.py
   ```

Backend akan terhubung ke Firebase dan broker MQTT, lalu mulai memproses jadwal dan verifikasi wajah. Model wajah tersimpan di `trained_knn_model.clf` dan akan dilatih ulang saat ada pasien baru yang mendaftar.

## Mengunggah Firmware ESP32

1. Buka folder `rangkaian` dengan PlatformIO (VS Code).
2. Di `src/main.cpp`, isi `ssid` dan `password` dengan WiFi yang dipakai.
3. Hubungkan komponen sesuai pin berikut:

   | Komponen | Pin ESP32 |
   |---|---|
   | Servo kompartemen 1 | GPIO 13 |
   | Servo kompartemen 2 | GPIO 15 |
   | Servo kompartemen 3 | GPIO 4 |
   | Buzzer | GPIO 25 |
   | RTC DS3231 | I2C (SDA/SCL bawaan) |

4. Build dan upload dari PlatformIO, lalu buka Serial Monitor dengan baud rate 115200 untuk melihat status koneksi.

## Halaman Web

| Rute | Halaman |
|---|---|
| `/login`, `/register` | Masuk dan daftar |
| `/` | Dashboard pemantauan |
| `/history` | Riwayat konsumsi obat |
| `/camera` | Monitoring kamera |
| `/verification` | Verifikasi wajah |
| `/profile` | Profil pengguna |
| `/settings` | Pengaturan kotak |

## Penulis

[Nama anggota tim] · Universitas Pendidikan Indonesia
