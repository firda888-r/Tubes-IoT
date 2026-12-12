import { reactive, ref } from 'vue'
import { db, auth } from '../firebase'
import { 
  ref as dbRef, 
  onValue, 
  set, 
  push, 
  remove, 
  update,
  get, 
  query,
  limitToLast,
  off
} from 'firebase/database'
import {
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  onAuthStateChanged
} from 'firebase/auth'

// --- TEMA (DARK / LIGHT MODE) ---
export const isDarkMode = ref(localStorage.getItem('medbox-theme') === 'dark')

export function toggleTheme() {
  isDarkMode.value = !isDarkMode.value
  applyTheme()
}

export function applyTheme() {
  const html = document.documentElement
  if (isDarkMode.value) {
    html.classList.add('dark')
    localStorage.setItem('medbox-theme', 'dark')
  } else {
    html.classList.remove('dark')
    localStorage.setItem('medbox-theme', 'light')
  }
}

// Apply theme on load
applyTheme()

// --- DAFTAR KODE NEGARA ---
export const countryCodes = [
  { code: '+62', country: 'Indonesia', flag: '🇮🇩' },
  { code: '+60', country: 'Malaysia', flag: '🇲🇾' },
  { code: '+65', country: 'Singapore', flag: '🇸🇬' },
  { code: '+66', country: 'Thailand', flag: '🇹🇭' },
  { code: '+63', country: 'Philippines', flag: '🇵🇭' },
  { code: '+84', country: 'Vietnam', flag: '🇻🇳' },
  { code: '+95', country: 'Myanmar', flag: '🇲🇲' },
  { code: '+856', country: 'Laos', flag: '🇱🇦' },
  { code: '+855', country: 'Cambodia', flag: '🇰🇭' },
  { code: '+673', country: 'Brunei', flag: '🇧🇳' },
  { code: '+91', country: 'India', flag: '🇮🇳' },
  { code: '+86', country: 'China', flag: '🇨🇳' },
  { code: '+81', country: 'Japan', flag: '🇯🇵' },
  { code: '+82', country: 'South Korea', flag: '🇰🇷' },
  { code: '+1', country: 'United States', flag: '🇺🇸' },
  { code: '+44', country: 'United Kingdom', flag: '🇬🇧' },
  { code: '+61', country: 'Australia', flag: '🇦🇺' },
  { code: '+49', country: 'Germany', flag: '🇩🇪' },
  { code: '+33', country: 'France', flag: '🇫🇷' },
  { code: '+39', country: 'Italy', flag: '🇮🇹' },
  { code: '+34', country: 'Spain', flag: '🇪🇸' },
  { code: '+7', country: 'Russia', flag: '🇷🇺' },
  { code: '+55', country: 'Brazil', flag: '🇧🇷' },
  { code: '+971', country: 'UAE', flag: '🇦🇪' },
  { code: '+966', country: 'Saudi Arabia', flag: '🇸🇦' },
]

// --- AUTENTIKASI ---
export const authState = reactive({
  isLoggedIn: false,
  currentUser: null
})

// State refs and reactives
export const schedules = ref([])
export const historyLogs = ref([])
export const historyFilter = ref('Semua')

export const boxTelemetry = reactive({
  lastHeartbeat: '-',
  activeAlarm: false,
  activeCompartment: null,
  batteryLevel: '-',
  wifiSignal: '-',
  hardwareTemp: '-'
})

export const cameraState = reactive({
  camImage: '',
  isCapturing: false,
  camResolution: 'VGA (640x480)',
  camBrightness: 50,
  camContrast: 50,
  flashOn: false
})

export const capturedPhotos = ref([])

export const profileData = reactive({
  fullName: '',
  email: '',
  phoneCode: '+62',
  phoneNumber: '',
  role: 'Keluarga (Admin)',
  patientName: '',
  patientAge: '',
  emergencyCode: '+62',
  emergencyNumber: '',
  emergencyLabel: ''
})

// --- VERIFICATION STATE ---
export const verificationState = reactive({
  status: 'idle',       // 'idle' | 'capturing' | 'uploading' | 'processing' | 'verified' | 'retry' | 'error'
  currentPose: 0,       // Index pose saat ini (0-4)
  message: '',
  predictedId: null,
  timestamp: null
})

export const settingsData = reactive({
  wifiSSID: '',
  wifiPassword: '',
  mqttBroker: 'broker.hivemq.com',
  mqttPort: '1883',
  buzzerVolume: 80,
  alarmDuration: '5',
  ledIntensity: 100
})

// --- TOAST NOTIFICATION ENGINE ---
export const toasts = ref([])

export function showToast(message, type = 'info') {
  const id = Date.now()
  toasts.value.push({ id, message, type, leaving: false })

  setTimeout(() => {
    const t = toasts.value.find(t => t.id === id)
    if (t) t.leaving = true
    setTimeout(() => {
      toasts.value = toasts.value.filter(t => t.id !== id)
    }, 300)
  }, 4000)
}

// --- AUTHENTICATION ACTIONS ---
export async function login(email, password) {
  try {
    const userCredential = await signInWithEmailAndPassword(auth, email, password)
    const user = userCredential.user
    authState.isLoggedIn = true
    authState.currentUser = { fullName: user.displayName || user.email, email: user.email }
    showToast(`Selamat datang kembali!`, 'success')
    return true
  } catch (error) {
    console.error(error)
    showToast(`Gagal Masuk: Email atau sandi salah!`, 'warning')
    return false
  }
}

export async function register(userData) {
  try {
    const userCredential = await createUserWithEmailAndPassword(auth, userData.email, userData.password)
    const user = userCredential.user
    
    // Save full profile details to user document in Realtime Database
    await update(dbRef(db, `users/${user.uid}`), {
      fullName: userData.fullName,
      email: userData.email,
      role: userData.role,
      phoneCode: userData.phoneCode,
      phoneNumber: userData.phoneNumber,
      patientName: userData.patientName,
      patientAge: userData.patientAge,
      emergencyCode: userData.emergencyCode,
      emergencyNumber: userData.emergencyNumber,
      emergencyLabel: userData.emergencyLabel
    })

    // Setup default telemetry and settings for this new user
    await set(dbRef(db, `users/${user.uid}/telemetry/box`), {
      lastHeartbeat: '-',
      activeAlarm: false,
      activeCompartment: null,
      batteryLevel: '-',
      wifiSignal: '-',
      hardwareTemp: '-'
    })

    await set(dbRef(db, `users/${user.uid}/settings/box`), {
      wifiSSID: '',
      wifiPassword: '',
      mqttBroker: 'broker.hivemq.com',
      mqttPort: '1883',
      buzzerVolume: 80,
      alarmDuration: '5',
      ledIntensity: 100
    })

    showToast('Pendaftaran akun berhasil disinkronkan ke Firebase!', 'success')
    return true
  } catch (error) {
    console.error(error)
    showToast(`Pendaftaran gagal: ${error.message}`, 'warning')
    return false
  }
}

export async function logout() {
  try {
    await signOut(auth)
    authState.isLoggedIn = false
    authState.currentUser = null
    clearFirebaseSync()
    showToast('Berhasil keluar dari Firebase.', 'warning')
  } catch (e) {
    console.error(e)
  }
}

// --- SCHEDULE ACTIONS ---
export async function addSchedule(name, time, compartment) {
  const newSchedule = {
    name,
    time,
    dosage: '1 Tablet',
    compartment,
    status: 'Menunggu',
    takenTime: '-'
  }

  if (auth.currentUser) {
    try {
      const uid = auth.currentUser.uid
      const newRef = push(dbRef(db, `users/${uid}/schedules`))
      await set(newRef, newSchedule)
      showToast(`Jadwal ${name} berhasil disimpan ke Realtime Database!`, 'success')
    } catch (error) {
      console.error(error)
      showToast('Gagal menyimpan jadwal ke Realtime Database!', 'error')
    }
  } else {
    showToast('Harap login terlebih dahulu.', 'warning')
  }
}

export async function deleteSchedule(id) {
  if (auth.currentUser) {
    try {
      const uid = auth.currentUser.uid
      await remove(dbRef(db, `users/${uid}/schedules/${id}`))
      showToast(`Jadwal berhasil dihapus dari Realtime Database.`, 'warning')
    } catch (error) {
      console.error(error)
      showToast('Gagal menghapus jadwal dari Realtime Database!', 'error')
    }
  } else {
    showToast('Harap login terlebih dahulu.', 'warning')
  }
}

// --- ALARM CONTROLS ---
export async function triggerAlarmManual(compartment) {
  boxTelemetry.activeAlarm = true
  boxTelemetry.activeCompartment = compartment

  if (auth.currentUser) {
    try {
      const uid = auth.currentUser.uid
      await update(dbRef(db, `users/${uid}/telemetry/box`), {
        activeAlarm: true,
        activeCompartment: compartment,
        lastHeartbeat: 'Baru saja'
      })
    } catch (e) {
      console.error(e)
    }
  }
  showToast(`Sinyal alarm aktif dikirim ke Slot ${compartment}!`, 'info')
}

export async function stopAlarmManual() {
  boxTelemetry.activeAlarm = false
  boxTelemetry.activeCompartment = null

  if (auth.currentUser) {
    try {
      const uid = auth.currentUser.uid
      await update(dbRef(db, `users/${uid}/telemetry/box`), {
        activeAlarm: false,
        activeCompartment: null,
        lastHeartbeat: 'Baru saja'
      })
    } catch (e) {
      console.error(e)
    }
  }
  showToast('Sinyal mematikan alarm berhasil dikirim.', 'success')
}

// --- PROFILE & SETTINGS SYNC ACTIONS ---
export async function saveProfile() {
  if (auth.currentUser) {
    try {
      const uid = auth.currentUser.uid
      await update(dbRef(db, `users/${uid}`), { ...profileData })
      showToast('Profil pengguna disinkronkan ke Realtime Database!', 'success')
    } catch (error) {
      console.error(error)
      showToast('Gagal menyinkronkan profil ke Realtime Database!', 'error')
    }
  } else {
    showToast('Harap login terlebih dahulu.', 'warning')
  }
}

export async function saveSettings() {
  if (auth.currentUser) {
    try {
      const uid = auth.currentUser.uid
      await set(dbRef(db, `users/${uid}/settings/box`), { ...settingsData })
      showToast('Konfigurasi disinkronkan ke Realtime Database & ESP32!', 'success')
    } catch (error) {
      console.error(error)
      showToast('Gagal menyinkronkan konfigurasi ke Realtime Database!', 'error')
    }
  } else {
    showToast('Harap login terlebih dahulu.', 'warning')
  }
}

// --- CAMERA ACTIONS ---
export function captureSnapshot() {
  cameraState.isCapturing = true

  setTimeout(async () => {
    const mockImages = [
      'https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=600&q=80',
      'https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=600&q=80',
      'https://images.unsplash.com/photo-1550572017-edd951b55104?auto=format&fit=crop&w=600&q=80',
    ]
    const randomImg = mockImages[Math.floor(Math.random() * mockImages.length)]

    cameraState.camImage = randomImg

    const now = new Date()
    const nowStr = now.toTimeString().split(' ')[0]

    const newPhoto = {
      time: nowStr,
      url: randomImg,
      label: 'Tangkapan Manual',
      timestamp: Date.now()
    }

    if (auth.currentUser) {
      try {
        const uid = auth.currentUser.uid
        const newPhotoRef = push(dbRef(db, `users/${uid}/capturedPhotos`))
        await set(newPhotoRef, newPhoto)
      } catch (e) {
        console.error(e)
      }
    }

    cameraState.isCapturing = false
    showToast('Snapshot kondisi kotak obat berhasil diperbarui!', 'success')
  }, 1500)
}

export function toggleCameraFlash() {
  cameraState.flashOn = !cameraState.flashOn
  if (cameraState.flashOn) {
    showToast('Flash LED ESP32-CAM Dinyalakan', 'success')
  } else {
    showToast('Flash LED ESP32-CAM Dimatikan', 'info')
  }
}

// --- FACE VERIFICATION ACTIONS ---

/**
 * Upload satu gambar wajah (base64) ke Firebase RTDB untuk registrasi.
 * @param {string} base64Data - Data gambar dalam format base64
 */
export async function uploadFaceImage(base64Data) {
  if (!auth.currentUser) {
    showToast('Harap login terlebih dahulu.', 'warning')
    return false
  }
  
  try {
    const uid = auth.currentUser.uid
    const uploadPath = `users/${uid}/face_upload`
    await set(dbRef(db, uploadPath), base64Data)
    console.log(`📤 [UPLOAD] Foto wajah berhasil diunggah ke Firebase.`)
    return true
  } catch (error) {
    console.error(`❌ [UPLOAD ERROR] Foto wajah:`, error)
    showToast(`Gagal mengunggah foto wajah.`, 'error')
    return false
  }
}

/**
 * Reset status verifikasi di Firebase & state lokal untuk ulangi proses.
 */
export async function resetVerification() {
  verificationState.status = 'idle'
  verificationState.currentPose = 0
  verificationState.message = ''
  verificationState.predictedId = null
  verificationState.timestamp = null
  
  if (auth.currentUser) {
    try {
      const uid = auth.currentUser.uid
      await remove(dbRef(db, `users/${uid}/verification_status`))
      await remove(dbRef(db, `users/${uid}/face_upload`))
    } catch (e) {
      console.error('Reset verification error:', e)
    }
  }
}

export function changeCamResolution(val) {
  cameraState.camResolution = val
  showToast(`Resolusi diubah ke ${val}`, 'info')
}

// --- DYNAMIC REAL-TIME FIRESTORE SYNC (USER SCOPED) ---
let unsubSchedules = null
let unsubHistory = null
let unsubPhotos = null
let unsubTelemetry = null
let unsubProfile = null
let unsubSettings = null
let unsubVerification = null

export function clearFirebaseSync() {
  if (unsubSchedules) unsubSchedules()
  if (unsubHistory) unsubHistory()
  if (unsubPhotos) unsubPhotos()
  if (unsubTelemetry) unsubTelemetry()
  if (unsubProfile) unsubProfile()
  if (unsubSettings) unsubSettings()
  if (unsubVerification) unsubVerification()

  unsubSchedules = null
  unsubHistory = null
  unsubPhotos = null
  unsubTelemetry = null
  unsubProfile = null
  unsubSettings = null
  unsubVerification = null

  // Reset arrays to empty when logged out
  schedules.value = []
  historyLogs.value = []
  capturedPhotos.value = []
  
  // Reset verification state
  verificationState.status = 'idle'
  verificationState.currentPose = 0
  verificationState.message = ''
  verificationState.predictedId = null
  verificationState.timestamp = null
}

export function setupFirebaseSync(uid) {
  clearFirebaseSync()

  // 1. Sync Profile Data
  unsubProfile = onValue(dbRef(db, `users/${uid}`), (snapshot) => {
    if (snapshot.exists()) {
      const data = snapshot.val()
      // Filter out child paths
      const { schedules, settings, telemetry, capturedPhotos, historyLogs, ...profile } = data
      Object.assign(profileData, profile)
    }
  })

  // 2. Sync Schedules
  unsubSchedules = onValue(dbRef(db, `users/${uid}/schedules`), (snapshot) => {
    const list = []
    if (snapshot.exists()) {
      snapshot.forEach((childSnap) => {
        list.push({ id: childSnap.key, ...childSnap.val() })
      })
    }
    schedules.value = list
  })

  // 3. Sync History Logs
  unsubHistory = onValue(query(dbRef(db, `users/${uid}/historyLogs`), limitToLast(50)), (snapshot) => {
    const list = []
    if (snapshot.exists()) {
      snapshot.forEach((childSnap) => {
        list.push({ id: childSnap.key, ...childSnap.val() })
      })
    }
    historyLogs.value = list.reverse()
  })

  // 4. Sync Captured Photos
  unsubPhotos = onValue(query(dbRef(db, `users/${uid}/capturedPhotos`), limitToLast(20)), (snapshot) => {
    const list = []
    if (snapshot.exists()) {
      snapshot.forEach((childSnap) => {
        list.push({ id: childSnap.key, ...childSnap.val() })
      })
    }
    capturedPhotos.value = list.reverse()
  })

  // 5. Sync Telemetry
  unsubTelemetry = onValue(dbRef(db, `users/${uid}/telemetry/box`), (snapshot) => {
    if (snapshot.exists()) {
      Object.assign(boxTelemetry, snapshot.val())
    }
  })

  // 6. Sync Settings
  unsubSettings = onValue(dbRef(db, `users/${uid}/settings/box`), (snapshot) => {
    if (snapshot.exists()) {
      Object.assign(settingsData, snapshot.val())
    }
  })

  // 7. Sync Verification Status (real-time result from backend)
  unsubVerification = onValue(dbRef(db, `users/${uid}/verification_status`), (snapshot) => {
    if (snapshot.exists()) {
      const data = snapshot.val()
      verificationState.status = data.status || 'idle'
      verificationState.message = data.message || ''
      verificationState.predictedId = data.predicted_id || null
      verificationState.timestamp = data.timestamp || null
      
      // Tampilkan toast berdasarkan status
      if (data.status === 'verified') {
        showToast(`✅ Verifikasi berhasil! Identitas: ${data.predicted_id}`, 'success')
      } else if (data.status === 'retry') {
        showToast('❌ Verifikasi gagal. Silakan ulangi.', 'warning')
      } else if (data.status === 'error') {
        showToast('⚠️ Terjadi kesalahan saat verifikasi.', 'error')
      }
    } else {
      // Tidak ada data verification_status, reset ke idle
      verificationState.status = 'idle'
      verificationState.message = ''
      verificationState.predictedId = null
      verificationState.timestamp = null
    }
  })
}

// Initialize Auth listener
onAuthStateChanged(auth, async (user) => {
  if (user) {
    authState.isLoggedIn = true
    authState.currentUser = { fullName: user.displayName || user.email, email: user.email }
    setupFirebaseSync(user.uid)

    // Auto-seeding initial documents if they don't exist yet for this UID
    try {
      const uid = user.uid
      const profSnap = await get(dbRef(db, `users/${uid}`))
      if (!profSnap.exists() || !profSnap.child('fullName').exists()) {
        await update(dbRef(db, `users/${uid}`), {
          fullName: user.displayName || '',
          email: user.email,
          phoneCode: '+62',
          phoneNumber: '',
          role: 'Keluarga (Admin)',
          patientName: '',
          patientAge: '',
          emergencyCode: '+62',
          emergencyNumber: '',
          emergencyLabel: ''
        })
      }

      const settingsSnap = await get(dbRef(db, `users/${uid}/settings/box`))
      if (!settingsSnap.exists()) {
        await set(dbRef(db, `users/${uid}/settings/box`), {
          wifiSSID: '',
          wifiPassword: '',
          mqttBroker: 'broker.hivemq.com',
          mqttPort: '1883',
          buzzerVolume: 80,
          alarmDuration: '5',
          ledIntensity: 100
        })
      }

      const telSnap = await get(dbRef(db, `users/${uid}/telemetry/box`))
      if (!telSnap.exists()) {
        await set(dbRef(db, `users/${uid}/telemetry/box`), {
          lastHeartbeat: '-',
          activeAlarm: false,
          activeCompartment: null,
          batteryLevel: '-',
          wifiSignal: '-',
          hardwareTemp: '-'
        })
      }

      const schedulesRef = dbRef(db, `users/${uid}/schedules`)
      const schedulesSnap = await get(schedulesRef)
      if (!schedulesSnap.exists()) {
        const defaultSchedules = [
          { name: 'Amlodipine', time: '08:00', dosage: '1 Tablet', compartment: 1, status: 'Menunggu', takenTime: '-' },
          { name: 'Vitamin B', time: '13:00', dosage: '1 Kapsul', compartment: 2, status: 'Menunggu', takenTime: '-' },
          { name: 'Metformin', time: '19:00', dosage: '1 Tablet', compartment: 3, status: 'Menunggu', takenTime: '-' }
        ]
        for (const s of defaultSchedules) {
          const newSchedRef = push(schedulesRef)
          await set(newSchedRef, s)
        }
      }

      const historyRef = dbRef(db, `users/${uid}/historyLogs`)
      const historySnap = await get(historyRef)
      if (!historySnap.exists()) {
        const statuses = ['Sudah Diminum', 'Sudah Diminum', 'Sudah Diminum', 'Terlewat', 'Sudah Diminum']
        for (let i = 0; i < 7; i++) {
          const d = new Date()
          d.setDate(d.getDate() - i)
          const dateStr = d.toISOString().split('T')[0]
          
          const dailyLogs = [
            { name: 'Amlodipine', time: '08:00', compartment: 1, actualTime: statuses[i%5] === 'Sudah Diminum' ? '08:05' : '-', status: statuses[i%5] },
            { name: 'Vitamin B', time: '13:00', compartment: 2, actualTime: statuses[(i+1)%5] === 'Sudah Diminum' ? '13:10' : '-', status: statuses[(i+1)%5] },
            { name: 'Metformin', time: '19:00', compartment: 3, actualTime: statuses[(i+2)%5] === 'Sudah Diminum' ? '19:15' : '-', status: statuses[(i+2)%5] }
          ]
          
          for (const log of dailyLogs) {
            const newLogRef = push(historyRef)
            await set(newLogRef, {
              date: dateStr,
              ...log
            })
          }
        }
      }
    } catch (e) {
      console.warn("Seeding initial documents failed: ", e)
    }
  } else {
    authState.isLoggedIn = false
    authState.currentUser = null
    clearFirebaseSync()
  }
})


