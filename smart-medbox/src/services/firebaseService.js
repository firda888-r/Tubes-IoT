import { ref, onUnmounted } from 'vue';
import { database } from '../config/firebase';
import { 
  ref as dbRef, 
  onValue, 
  set, 
  push, 
  update, 
  remove, 
  get,
  query,
  orderByChild,
  equalTo
} from 'firebase/database';

/**
 * Service untuk Node 'reminders' (Jadwal Obat)
 */
export function useReminders() {
  const reminders = ref([]);
  const isLoading = ref(true);
  const error = ref(null);

  // Reference ke node 'reminders' di Firebase
  const remindersRef = dbRef(database, 'reminders');

  // Mengambil data secara realtime
  const unsubscribe = onValue(remindersRef, (snapshot) => {
    isLoading.value = true;
    try {
      if (snapshot.exists()) {
        const data = snapshot.val();
        // Mengonversi object Firebase menjadi array
        const parsedData = Object.keys(data).map(key => ({
          id: key,
          ...data[key]
        }));
        reminders.value = parsedData;
      } else {
        reminders.value = [];
      }
    } catch (err) {
      error.value = err;
    } finally {
      isLoading.value = false;
    }
  }, (err) => {
    error.value = err;
    isLoading.value = false;
  });

  // Membersihkan listener saat komponen di-unmount
  onUnmounted(() => {
    unsubscribe();
  });

  // Contoh mengirim/menambah data baru
  const addReminder = async (reminderData) => {
    try {
      const newReminderRef = push(remindersRef); // Membuat ID unik (push ID)
      await set(newReminderRef, reminderData);
      return { success: true, id: newReminderRef.key };
    } catch (err) {
      return { success: false, error: err };
    }
  };

  // Contoh memperbarui data tertentu
  const updateReminder = async (id, updates) => {
    try {
      const reminderRef = dbRef(database, `reminders/${id}`);
      await update(reminderRef, updates);
      return { success: true };
    } catch (err) {
      return { success: false, error: err };
    }
  };

  // Contoh menghapus data
  const deleteReminder = async (id) => {
    try {
      const reminderRef = dbRef(database, `reminders/${id}`);
      await remove(reminderRef);
      return { success: true };
    } catch (err) {
      return { success: false, error: err };
    }
  };

  return { reminders, isLoading, error, addReminder, updateReminder, deleteReminder };
}

/**
 * Service untuk Node 'medicine_logs' (Riwayat Konsumsi)
 */
export function useMedicineLogs() {
  const logs = ref([]);

  // Mengambil log untuk hari tertentu menggunakan query
  // Misalnya: getLogsByDate('2026-05-20')
  const fetchLogsByDate = async (dateStr) => {
    try {
      const logsRef = dbRef(database, 'medicine_logs');
      const q = query(logsRef, orderByChild('date'), equalTo(dateStr));
      
      const snapshot = await get(q);
      if (snapshot.exists()) {
        const data = snapshot.val();
        return Object.keys(data).map(key => ({
          id: key,
          ...data[key]
        }));
      }
      return [];
    } catch (err) {
      console.error("Error fetching logs:", err);
      return [];
    }
  };

  // Mencatat konsumsi baru
  const addLog = async (logData) => {
    try {
      const logsRef = dbRef(database, 'medicine_logs');
      const newLogRef = push(logsRef);
      await set(newLogRef, {
        ...logData,
        createdAt: Date.now()
      });
      return { success: true, id: newLogRef.key };
    } catch (err) {
      return { success: false, error: err };
    }
  };

  return { fetchLogsByDate, addLog };
}

/**
 * Service untuk Node 'devices' (Status Telemetri Box)
 */
export function useDeviceTelemetry(deviceId = 'box_001') {
  const telemetry = ref({
    activeAlarm: false,
    activeCompartment: null,
    batteryLevel: '0%',
    wifiSignal: '0 dBm',
    hardwareTemp: '0 °C',
    lastHeartbeat: 0
  });

  const deviceRef = dbRef(database, `devices/${deviceId}`);

  // Listener realtime untuk status IoT Box
  const unsubscribe = onValue(deviceRef, (snapshot) => {
    if (snapshot.exists()) {
      telemetry.value = { ...telemetry.value, ...snapshot.val() };
    }
  });

  onUnmounted(() => {
    unsubscribe();
  });

  // Contoh memicu alarm secara manual ke perangkat
  const triggerAlarm = async (compartmentNumber) => {
    try {
      await update(deviceRef, {
        activeAlarm: true,
        activeCompartment: compartmentNumber,
        commandTriggeredAt: Date.now()
      });
      return { success: true };
    } catch (err) {
      return { success: false, error: err };
    }
  };

  // Mematikan alarm dari aplikasi
  const stopAlarm = async () => {
    try {
      await update(deviceRef, {
        activeAlarm: false,
        activeCompartment: null
      });
      return { success: true };
    } catch (err) {
      return { success: false, error: err };
    }
  };

  return { telemetry, triggerAlarm, stopAlarm };
}

/**
 * Service untuk Node 'users'
 */
export function useUser(userId) {
  const profile = ref(null);

  const fetchProfile = async () => {
    const userRef = dbRef(database, `users/${userId}`);
    const snapshot = await get(userRef);
    if (snapshot.exists()) {
      profile.value = snapshot.val();
    }
  };

  const updateProfile = async (updates) => {
    const userRef = dbRef(database, `users/${userId}`);
    await update(userRef, updates);
  };

  return { profile, fetchProfile, updateProfile };
}
