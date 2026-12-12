#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <ESP32Servo.h>
#include <Wire.h>
#include <RTClib.h>

// ================= KONFIGURASI WIFI & MQTT =================
const char* ssid = "NAMA_WIFI_KAMU";
const char* password = "PASSWORD_WIFI";
const char* mqtt_server = "broker.hivemq.com";

WiFiClient espClient;
PubSubClient client(espClient);

// ================= INISIALISASI HARDWARE =================
RTC_DS3231 rtc;

Servo servo1;
Servo servo2;
Servo servo3;

// Definisi Pin Servo
const int pinServo1 = 13;
const int pinServo2 = 15;
const int pinServo3 = 4;

// Definisi Pin Buzzer (Pengganti DFPlayer)
const int pinBuzzer = 25; // Gunakan pin 25 atau pin bebas lainnya


// ================= VARIABEL JADWAL (EDGE COMPUTING) =================
struct Jadwal {
  int jam;
  int menit;
  int slot;
  bool aktif;
};

Jadwal daftarJadwal[10];
int jumlahJadwal = 0;

int targetSlot = 1;   // Slot mana yang sedang aktif
bool alarmAktif = false;
unsigned long waktuAlarmMulai = 0; // Untuk timeout (Edge Computing)

// ================= FUNGSI WIFI & MQTT =================
void setup_wifi() {
  Serial.print("Connecting to WiFi...");
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println(" Connected!");
}

void reconnect() {
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    if (client.connect("ESP32_MedBox_Client_001")) {
      Serial.println("connected");
      // Subscribe ke topik perintah dari Python backend
      client.subscribe("medbox/backend/perintah"); 
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      delay(5000);
    }
  }
}

// Fungsi penerima pesan dari Python Backend
void callback(char* topic, byte* payload, unsigned int length) {
  String message;
  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  Serial.println("Pesan masuk dari Backend: " + message);

  // Parsing JSON dari Python
  // JSON format untuk Jadwal: {"perintah": "SYNC_JADWAL", "data": {"jadwal": [{"j": 8, "m": 30, "s": 1}, ...]}}
  StaticJsonDocument<1024> doc;
  DeserializationError error = deserializeJson(doc, message);
  
  if (error) {
    Serial.println("Gagal parsing JSON");
    return;
  }

  String perintah = doc["perintah"];

  if (perintah == "SYNC_JADWAL") {
    JsonArray jadwalArray = doc["data"]["jadwal"].as<JsonArray>();
    jumlahJadwal = 0;
    
    for (JsonObject j : jadwalArray) {
      if (jumlahJadwal < 10) {
        daftarJadwal[jumlahJadwal].jam = j["j"];
        daftarJadwal[jumlahJadwal].menit = j["m"];
        daftarJadwal[jumlahJadwal].slot = j["s"];
        daftarJadwal[jumlahJadwal].aktif = true; // Aktif karena status "Menunggu"
        jumlahJadwal++;
      }
    }
    Serial.printf("Berhasil sinkronisasi %d jadwal ke memori (Edge Computing)\n", jumlahJadwal);
  }
  else if (perintah == "ALARM_ON") {
    targetSlot = doc["data"]["compartment"];
    alarmAktif = true;
    sudahDiminum = false;
    Serial.printf("ALARM ON: Buka Slot %d\n", targetSlot);
    
    // Nyalakan Buzzer
    digitalWrite(pinBuzzer, HIGH);
  } 
  else if (perintah == "ALARM_OFF") {
    alarmAktif = false;
    digitalWrite(pinBuzzer, LOW);
    Serial.println("ALARM OFF: Dimatikan dari Backend");
  }
}

// ================= SETUP =================
void setup() {
  Serial.begin(115200);
  Serial2.begin(115200, SERIAL_8N1, 16, 17); // Serial ESP-CAM

  // Setup Pin Buzzer
  pinMode(pinBuzzer, OUTPUT);
  digitalWrite(pinBuzzer, LOW); // Pastikan buzzer mati saat awal

  // Setup Servo
  servo1.attach(pinServo1);
  servo2.attach(pinServo2);
  servo3.attach(pinServo3);
  servo1.write(0);
  servo2.write(0);
  servo3.write(0);

  // Setup RTC
  if (!rtc.begin()) {
    Serial.println("RTC tidak ditemukan!");
  }
  if (rtc.lostPower()) {
    rtc.adjust(DateTime(F(__DATE__), F(__TIME__))); 
  }

  // Setup Koneksi
  setup_wifi();
  client.setServer(mqtt_server, 1883);
  client.setCallback(callback);
}

// ================= MAIN LOOP =================
void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop(); // Jaga koneksi MQTT

  DateTime now = rtc.now();

  // 1. CEK WAKTU DARI RTC (Edge Computing)
  // Ngecek tiap detik apakah ada jadwal yang cocok
  if (!alarmAktif) {
    for (int i = 0; i < jumlahJadwal; i++) {
      if (daftarJadwal[i].aktif && now.hour() == daftarJadwal[i].jam && now.minute() == daftarJadwal[i].menit) {
        Serial.printf("WAKTUNYA MINUM OBAT! Edge Computing mendeteksi jadwal: %02d:%02d\n", daftarJadwal[i].jam, daftarJadwal[i].menit);
        
        targetSlot = daftarJadwal[i].slot;
        alarmAktif = true;
        waktuAlarmMulai = millis();
        daftarJadwal[i].aktif = false; // Tandai agar tidak terpicu berkali-kali di menit yang sama

        // Nyalakan Buzzer
        digitalWrite(pinBuzzer, HIGH);
        
        break; // Jika ada jadwal bersamaan, kerjakan satu dulu
      }
    }
  }

  // Jika alarm aktif, tunggu deteksi wajah dari ESP-CAM
  if (alarmAktif) {
    if (Serial.available() || Serial2.available()) {
      String pesan = "";
      if (Serial.available()) pesan = Serial.readStringUntil('\n');
      if (Serial2.available()) pesan = Serial2.readStringUntil('\n');
      pesan.trim(); 
      
      if (pesan == "FACE_OK") {
        Serial.println("Wajah Benar! Membuka laci...");
        digitalWrite(pinBuzzer, LOW); // Matikan buzzer
        
        // Buka Servo sesuai slot
        if (targetSlot == 1) servo1.write(90);
        else if (targetSlot == 2) servo2.write(90);
        else if (targetSlot == 3) servo3.write(90);
        
        delay(5000); // Tunggu 5 detik untuk ambil obat
        
        // Tutup Servo
        servo1.write(0); servo2.write(0); servo3.write(0);
        
        alarmAktif = false;

        // LAPOR KE PYTHON BACKEND KALAU OBAT SUDAH DIAMBIL
        String payload = "{\"status\": \"OBAT_DIAMBIL\", \"slot\": " + String(targetSlot) + "}";
        client.publish("medbox/esp32/status", payload.c_str());
        Serial.println("Laporan terkirim ke backend!");
      }
    }

    // Timeout (Jika pasien tidak ambil obat setelah 5 menit = 300000 ms)
    if (millis() - waktuAlarmMulai > 300000) {
      Serial.println("ALARM TIMEOUT: Pasien tidak mengambil obat dalam 5 menit.");
      alarmAktif = false;
      digitalWrite(pinBuzzer, LOW);
    }
  }

  // Reset status jadwal di tengah malam atau jam tertentu (opsional)
  if (now.hour() == 0 && now.minute() == 0 && now.second() == 0) {
    // Biarkan Backend yang melakukan reset dan ngirim SYNC_JADWAL yang baru ke ESP32
  }
}