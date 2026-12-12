<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import {
  ScanFace, Camera, RotateCcw, CheckCircle2, XCircle,
  AlertTriangle, Loader2, Shield, Unlock, Lock, User
} from 'lucide-vue-next'
import { db, auth } from '../firebase'
import { ref as dbRef, set, onValue, off } from 'firebase/database'

// ============================================================
// SINGLE-CAPTURE FACE REGISTRATION & VERIFICATION
// ============================================================
// Tidak ada multi-pose. Cukup 1 foto, langsung upload.
// Identity-based: wajah global, tidak terikat akun/Gmail.
// ============================================================

const videoRef = ref(null)
const canvasRef = ref(null)
const cameraReady = ref(false)
const cameraError = ref('')
const mode = ref('verify') // 'verify' | 'register'
const patientName = ref('')
const status = ref('idle') // 'idle' | 'capturing' | 'uploading' | 'done'
const result = ref(null)
const flashEffect = ref(false)
let mediaStream = null

// --- COMPUTED ---
const isIdle = computed(() => status.value === 'idle')
const isCapturing = computed(() => status.value === 'capturing')
const isUploading = computed(() => status.value === 'uploading')
const isDone = computed(() => status.value === 'done')
const isSuccess = computed(() => result.value?.status === 'verified')
const isError = computed(() => ['error', 'retry', 'failed'].includes(result.value?.status))

// --- CAMERA ---
async function startCamera() {
  cameraError.value = ''
  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } },
      audio: false
    })
    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream
      await videoRef.value.play()
      cameraReady.value = true
    }
  } catch (err) {
    cameraError.value = 'Gagal mengakses kamera. Pastikan izin kamera diberikan.'
  }
}

function stopCamera() {
  if (mediaStream) {
    mediaStream.getTracks().forEach(t => t.stop())
    mediaStream = null
  }
  cameraReady.value = false
}

function captureFrame() {
  if (!videoRef.value || !canvasRef.value) return null
  const canvas = canvasRef.value
  canvas.width = 320
  canvas.height = 240
  const ctx = canvas.getContext('2d')
  ctx.translate(canvas.width, 0)
  ctx.scale(-1, 1)
  ctx.drawImage(videoRef.value, 0, 0, canvas.width, canvas.height)
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  return canvas.toDataURL('image/jpeg', 0.6)
}

// --- SINGLE CAPTURE: VERIFY OR REGISTER ---
async function captureAndUpload() {
  if (!cameraReady.value) return
  if (mode.value === 'register' && !patientName.value.trim()) {
    alert('Masukkan nama pasien terlebih dahulu!')
    return
  }

  flashEffect.value = true
  setTimeout(() => flashEffect.value = false, 200)

  status.value = 'capturing'
  const base64 = captureFrame()
  if (!base64) {
    status.value = 'idle'
    return
  }

  const uid = auth.currentUser?.uid
  if (!uid) {
    alert('Anda belum login!')
    status.value = 'idle'
    return
  }

  // ----------------==========================================
  // PERBAIKAN UTAMA: KUNCI & RESET STATE LOKAL SECARA INSTAN
  // ----------------==========================================
  result.value = null         // Hapus hasil sukses/gagal pendaftaran sebelumnya
  status.value = 'uploading'  // Langsung paksa UI menampilkan animasi loading/processing

  try {
    if (mode.value === 'register') {
      // 1. Reset status di Firebase ke 'processing' terlebih dahulu agar data lama tertimpa
      await set(dbRef(db, `users/${uid}/verification_status`), {
        status: 'processing',
        message: 'Menyiapkan pendaftaran wajah...',
        timestamp: Date.now()
      })

      // 2. Baru upload file foto yang berat
      await set(dbRef(db, `users/${uid}/temp_uploads`), {
        image: base64,
        timestamp: Date.now()
      })

      // 3. Aktifkan listener untuk mendengarkan hasil dari backend Python
      listenVerificationStatus(uid)
    } else {
      // 1. Reset status di Firebase ke 'processing' terlebih dahulu agar data lama tertimpa
      await set(dbRef(db, `users/${uid}/monitoring_status`), {
        status: 'processing',
        message: 'Mengunggah foto untuk verifikasi...',
        timestamp: Date.now()
      })

      // 2. Baru upload file foto yang berat
      await set(dbRef(db, `users/${uid}/monitoring_uploads`), {
        image: base64,
        timestamp: Date.now()
      })

      // 3. Aktifkan listener untuk mendengarkan hasil dari backend Python
      listenMonitoringStatus(uid)
    }
  } catch (e) {
    console.error("Gagal menginisialisasi verifikasi:", e)
    status.value = 'idle'
    result.value = null
  }
}

let statusUnsubscribe = null

function listenVerificationStatus(uid) {
  const ref = dbRef(db, `users/${uid}/verification_status`)
  if (statusUnsubscribe) off(ref, 'value', statusUnsubscribe)

  const handler = onValue(ref, (snap) => {
    if (!snap.exists()) return
    const data = snap.val()
    if (data.status === 'processing') {
      status.value = 'uploading'
    } else if (['verified', 'error', 'retry'].includes(data.status)) {
      result.value = data
      status.value = 'done'
    }
  })
  statusUnsubscribe = () => off(ref, 'value', handler)
}

function listenMonitoringStatus(uid) {
  const ref = dbRef(db, `users/${uid}/monitoring_status`)
  if (statusUnsubscribe) off(ref, 'value', statusUnsubscribe)

  const handler = onValue(ref, (snap) => {
    if (!snap.exists()) return
    const data = snap.val()
    if (data.status === 'processing') {
      status.value = 'uploading'
    } else if (['verified', 'verified_other', 'failed', 'error'].includes(data.status)) {
      result.value = data
      status.value = 'done'
    }
  })
  statusUnsubscribe = () => off(ref, 'value', handler)
}

function reset() {
  status.value = 'idle'
  result.value = null
  if (statusUnsubscribe) { statusUnsubscribe(); statusUnsubscribe = null }
}

function toggleMode() {
  mode.value = mode.value === 'verify' ? 'register' : 'verify'
  reset()
}

onMounted(() => startCamera())
onUnmounted(() => {
  stopCamera()
  if (statusUnsubscribe) statusUnsubscribe()
})
</script>

<template>
  <main class="min-h-screen bg-[#0a0f1a] text-white flex flex-col items-center justify-center p-4">

    <div class="text-center mb-6">
      <div class="w-14 h-14 rounded-2xl bg-blue-500/20 border border-blue-500/30 flex items-center justify-center mx-auto mb-3">
        <ScanFace class="w-7 h-7 text-blue-400" />
      </div>
      <h1 class="text-xl font-black text-white mb-1">Smart Medicine Box</h1>
      <p class="text-xs text-slate-400">
        {{ mode === 'verify' ? 'Face Verification — 1 Foto Langsung' : 'Face Registration — 1 Foto Langsung' }}
      </p>
    </div>

    <div class="flex bg-slate-800/50 rounded-2xl p-1 mb-6 border border-slate-700/50">
      <button 
        @click="mode = 'verify'; reset()"
        :class="mode === 'verify' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'"
        class="px-5 py-2 rounded-xl text-xs font-bold transition-all"
      >
        Verifikasi
      </button>
      <button 
        @click="mode = 'register'; reset()"
        :class="mode === 'register' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'"
        class="px-5 py-2 rounded-xl text-xs font-bold transition-all"
      >
        Daftar Wajah
      </button>
    </div>

    <div v-if="mode === 'register' && isIdle" class="w-full max-w-sm mb-4">
      <div class="bg-slate-800/50 border border-slate-700/50 rounded-2xl p-4">
        <label class="text-xs text-slate-400 font-bold mb-2 block">Nama Pasien</label>
        <input 
          v-model="patientName" 
          type="text" 
          placeholder="Contoh: John Doe"
          class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-blue-500 transition-colors"
        />
        <p class="text-[10px] text-slate-500 mt-2">Nama ini akan jadi identitas global. Bisa dikenali meski login pakai akun berbeda.</p>
      </div>
    </div>

    <div class="relative w-full max-w-sm">
      <div class="rounded-3xl overflow-hidden bg-[#111827] border border-slate-700/50 shadow-2xl">

        <div v-if="cameraError" class="aspect-[4/3] flex flex-col items-center justify-center gap-4 p-8">
          <div class="w-14 h-14 rounded-full bg-red-500/20 border border-red-500/30 flex items-center justify-center">
            <AlertTriangle class="w-6 h-6 text-red-400" />
          </div>
          <p class="text-xs text-red-400 font-bold text-center">{{ cameraError }}</p>
          <button @click="startCamera" class="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-xl">
            Coba Lagi
          </button>
        </div>

        <div v-else class="relative">
          <div class="relative aspect-[4/3] bg-black overflow-hidden">
            <video ref="videoRef" autoplay playsinline muted class="w-full h-full object-cover scale-x-[-1]"></video>

            <div v-if="flashEffect" class="absolute inset-0 bg-white z-30 animate-pulse"></div>

            <div class="absolute inset-0 flex items-center justify-center z-10 pointer-events-none">
              <div class="w-44 h-56 rounded-[50%] border-[3px] transition-all duration-300"
                :class="[
                  isCapturing ? 'border-blue-400 shadow-[0_0_30px_rgba(96,165,250,0.4)]' : 
                  isSuccess ? 'border-emerald-400 shadow-[0_0_30px_rgba(52,211,153,0.4)]' :
                  isError ? 'border-red-400 shadow-[0_0_30px_rgba(248,113,113,0.4)]' :
                  'border-slate-600/50'
                ]"
              ></div>
            </div>

            <div class="absolute inset-0 z-10 pointer-events-none p-5">
              <div class="relative w-full h-full">
                <div class="absolute top-0 left-0 w-6 h-6 border-t-2 border-l-2 rounded-tl-lg" :class="isCapturing ? 'border-blue-400' : 'border-slate-600/50'"></div>
                <div class="absolute top-0 right-0 w-6 h-6 border-t-2 border-r-2 rounded-tr-lg" :class="isCapturing ? 'border-blue-400' : 'border-slate-600/50'"></div>
                <div class="absolute bottom-0 left-0 w-6 h-6 border-b-2 border-l-2 rounded-bl-lg" :class="isCapturing ? 'border-blue-400' : 'border-slate-600/50'"></div>
                <div class="absolute bottom-0 right-0 w-6 h-6 border-b-2 border-r-2 rounded-br-lg" :class="isCapturing ? 'border-blue-400' : 'border-slate-600/50'"></div>
              </div>
            </div>

            <div v-if="isUploading" class="absolute inset-0 bg-black/70 backdrop-blur-sm flex flex-col items-center justify-center z-20 gap-3">
              <Loader2 class="w-10 h-10 text-blue-400 animate-spin" />
              <p class="text-white font-bold text-sm">
                {{ mode === 'register' ? 'Mendaftarkan wajah...' : 'Mengidentifikasi wajah...' }}
              </p>
            </div>

            <div v-if="isSuccess && isDone" class="absolute inset-0 bg-emerald-900/80 backdrop-blur-sm flex flex-col items-center justify-center z-20 gap-3">
              <div class="w-16 h-16 rounded-full bg-emerald-500/20 border-2 border-emerald-400 flex items-center justify-center animate-bounce">
                <Unlock class="w-8 h-8 text-emerald-400" />
              </div>
              <p class="text-white font-black text-lg">
                {{ mode === 'register' ? 'Berhasil Mendaftar!' : 'Akses Dibuka!' }}
              </p>
              <p class="text-emerald-300 text-sm font-bold">{{ result?.predicted_id || result?.message }}</p>
            </div>

            <div v-if="isError && isDone" class="absolute inset-0 bg-red-900/80 backdrop-blur-sm flex flex-col items-center justify-center z-20 gap-3 p-6">
              <div class="w-16 h-16 rounded-full bg-red-500/20 border-2 border-red-400 flex items-center justify-center">
                <Lock class="w-8 h-8 text-red-400" />
              </div>
              <p class="text-white font-black text-lg text-center">
                {{ mode === 'register' ? 'Pendaftaran Gagal' : 'Verifikasi Gagal' }}
              </p>
              <p class="text-red-300/70 text-xs text-center">{{ result?.message }}</p>
            </div>
          </div>

          <div class="p-4 bg-[#111827] border-t border-slate-700/50 flex items-center justify-center gap-3">

            <button 
              v-if="isIdle"
              @click="captureAndUpload"
              :disabled="!cameraReady || (mode === 'register' && !patientName.trim())"
              class="w-full py-3.5 bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 disabled:cursor-not-allowed text-white font-black text-sm rounded-2xl transition-all active:scale-95 flex items-center justify-center gap-2 shadow-lg shadow-blue-600/20"
            >
              <Camera class="w-5 h-5" />
              {{ mode === 'register' ? 'Daftarkan Wajah' : 'Verifikasi Wajah' }}
            </button>

            <div v-if="isUploading || isCapturing" class="w-full py-3.5 bg-slate-700/50 text-slate-400 font-bold text-sm rounded-2xl flex items-center justify-center gap-2">
              <Loader2 class="w-5 h-5 animate-spin" />
              {{ isCapturing ? 'Mengambil foto...' : 'Memproses...' }}
            </div>

            <button 
              v-if="isDone"
              @click="reset"
              class="w-full py-3.5 bg-slate-700 hover:bg-slate-600 text-white font-bold text-sm rounded-2xl transition-all active:scale-95 flex items-center justify-center gap-2"
            >
              <RotateCcw class="w-4 h-4" />
              {{ mode === 'register' ? 'Daftar Lagi' : 'Verifikasi Lagi' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <div class="mt-5 text-center">
      <div class="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-slate-800/50 border border-slate-700/50">
        <div class="w-2 h-2 rounded-full" :class="cameraReady ? 'bg-emerald-400 animate-pulse' : 'bg-red-400'"></div>
        <span class="text-xs text-slate-400 font-medium">
          {{ cameraReady ? 'Kamera Aktif — Siap Capture' : 'Kamera Tidak Tersedia' }}
        </span>
      </div>
    </div>

    <div class="mt-6 max-w-sm w-full">
      <div class="bg-slate-800/30 border border-slate-700/30 rounded-2xl p-4">
        <h3 class="font-bold text-xs text-slate-300 mb-2 flex items-center gap-2">
          <Shield class="w-3.5 h-3.5 text-blue-400" />
          {{ mode === 'register' ? 'Panduan Pendaftaran' : 'Panduan Verifikasi' }}
        </h3>
        <div class="space-y-2 text-[11px] text-slate-400 leading-relaxed">
          <div class="flex items-start gap-2">
            <div class="w-4 h-4 rounded-md bg-blue-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
              <span class="text-[8px] font-black text-blue-400">1</span>
            </div>
            <p class="font-medium">Pastikan wajah berada di dalam oval hijau</p>
          </div>
          <div class="flex items-start gap-2">
            <div class="w-4 h-4 rounded-md bg-blue-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
              <span class="text-[8px] font-black text-blue-400">2</span>
            </div>
            <p class="font-medium">Tekan tombol — sistem otomatis capture & proses</p>
          </div>
          <div class="flex items-start gap-2">
            <div class="w-4 h-4 rounded-md bg-blue-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
              <span class="text-[8px] font-black text-blue-400">3</span>
            </div>
            <p class="font-medium">
              {{ mode === 'register' 
                ? 'Wajah tersimpan global. Bisa dikenali meski login pakai akun berbeda.' 
                : 'Sistem langsung cocokkan wajah dengan database global.' }}
            </p>
          </div>
        </div>
      </div>
    </div>

    <canvas ref="canvasRef" class="hidden"></canvas>
  </main>
</template>
