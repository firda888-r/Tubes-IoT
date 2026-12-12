<script setup>
import { ref, computed, onMounted, onUnmounted, reactive } from 'vue'
import {
  Video, SlidersHorizontal, Lightbulb, Camera, RefreshCw,
  Search, Filter, CheckCircle2, XCircle, Clock, Download,
  ChevronDown, Pill
} from 'lucide-vue-next'
import {
  cameraState,
  captureSnapshot, toggleCameraFlash, changeCamResolution,
  historyLogs
} from '../store'
import {
  getSessionStatus,
  getSessionStatusBadgeClass,
  getSessionStatusIcon,
  groupHistoryBySession
} from '../helpers/scheduleHelpers'

const camTimeOverlay = ref('12:20:00')
const camDateOverlay = ref('2026-05-20')
let timerInterval = null

// State for filter
const filterStatus = ref('Semua') // Hari Ini, Minggu Ini, Semua

// Set untuk melacak sesi mana yang sedang di-expand
const expandedSessions = reactive(new Set())

// Computed: dynamic schedules from historyLogs
const enrichedSchedules = computed(() => {
  const grouped = groupHistoryBySession(historyLogs.value)
  const todayDate = new Date()
  const todayLocal = new Date(todayDate.getTime() - (todayDate.getTimezoneOffset() * 60000))
  const todayStr = todayLocal.toISOString().split('T')[0]
  
  const yesterdayDate = new Date(todayDate)
  yesterdayDate.setDate(yesterdayDate.getDate() - 1)
  const yesterdayLocal = new Date(yesterdayDate.getTime() - (yesterdayDate.getTimezoneOffset() * 60000))
  const yesterdayStr = yesterdayLocal.toISOString().split('T')[0]

  return grouped.map(session => {
    let dateLabel = session.date
    if (session.date === todayStr) dateLabel = 'Hari Ini'
    else if (session.date === yesterdayStr) dateLabel = 'Kemarin'

    // Coba cari gambar asli dari log riwayat
    const realLogWithImage = session.logs.find(log => log.image)
    
    // Mock images array untuk fallback jika belum ada tangkapan asli
    const mockImages = [
      'https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=600&q=80',
      'https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=600&q=80',
      'https://images.unsplash.com/photo-1550572017-edd951b55104?auto=format&fit=crop&w=600&q=80'
    ]
    const randomImg = mockImages[Math.floor(session.sessionKey.length % mockImages.length)]
    const displayImg = realLogWithImage ? realLogWithImage.image : randomImg

    return {
      id: session.sessionKey,
      date: session.date,
      dateLabel,
      time: session.time,
      sessionLabel: session.time < '12:00' ? 'Pagi' : session.time < '18:00' ? 'Siang' : 'Malam',
      image: displayImg,

      medicines: session.logs.map(log => ({
        id: log.id || Math.random().toString(36).substr(2, 9),
        name: log.name,
        dosage: log.dosage || '1 Tablet/Kapsul',
        compartment: log.compartment,
        status: log.status,
        takenTime: log.actualTime
      })),
      sessionStatus: session.sessionStatus
    }
  })
})

// Filter berdasarkan hari
const filteredSchedules = computed(() => {
  if (filterStatus.value === 'Semua') return enrichedSchedules.value
  if (filterStatus.value === 'Hari Ini') return enrichedSchedules.value.filter(s => s.dateLabel === 'Hari Ini')
  if (filterStatus.value === 'Kemarin') return enrichedSchedules.value.filter(s => s.dateLabel === 'Kemarin')
  return enrichedSchedules.value
})

const filterButtons = [
  { label: 'Semua', value: 'Semua' },
  { label: 'Hari Ini', value: 'Hari Ini' },
  { label: 'Kemarin', value: 'Kemarin' },
]

function toggleSession(sessionId) {
  if (expandedSessions.has(sessionId)) {
    expandedSessions.delete(sessionId)
  } else {
    expandedSessions.add(sessionId)
  }
}

function isExpanded(sessionId) {
  return expandedSessions.has(sessionId)
}

function getSlotBadgeClass(compartment) {
  if (compartment === 1) return 'bg-error-bg text-error-text border border-error-text/30'
  if (compartment === 2) return 'bg-warning-bg text-warning-text border border-warning-text/30'
  return 'bg-primary/20 text-primary border border-primary/30'
}

function getIndividualStatusClass(status) {
  if (status === 'Sudah Diminum') return 'bg-success-bg text-success-text border border-success-text/30'
  if (status === 'Terlewat') return 'bg-error-bg text-error-text border border-error-text/30'
  return 'bg-warning-bg text-warning-text border border-warning-text/30'
}

function getStatusIcon(status) {
  if (status === 'Sudah Diminum') return '✅'
  if (status === 'Terlewat') return '❌'
  return '⏳'
}

const cameraFilterStyle = computed(() => {
  return `brightness(${cameraState.camBrightness}%) contrast(${cameraState.camContrast}%)`
})

function downloadImage(url, scheduleName) {
  fetch(url)
    .then(response => response.blob())
    .then(blob => {
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `MedBox_${scheduleName.replace(/\s+/g, '_')}.jpg`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    })
    .catch(console.error)
}

onMounted(() => {
  timerInterval = setInterval(() => {
    const now = new Date()
    camTimeOverlay.value = now.toTimeString().split(' ')[0]
    camDateOverlay.value = now.toISOString().split('T')[0]
  }, 1000)
})

onUnmounted(() => {
  if (timerInterval) clearInterval(timerInterval)
})
</script>

<template>
  <main class="max-w-7xl mx-auto p-4 lg:p-8 flex flex-col gap-8 w-full">
    <!-- MONITORING OBAT — Per Jadwal -->
    <section class="glass-card rounded-3xl p-6 lg:p-8 shadow-sm flex flex-col gap-6">
      <!-- Header + Filter -->
      <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-borderline pb-5">
        <div>
          <h2 class="text-lg font-black text-textmain">Monitoring Obat</h2>
          <p class="text-xs text-textmuted mt-1">Bukti tangkapan ESP-CAM per jadwal minum obat — dikelompokkan per sesi waktu.</p>
        </div>

        <!-- Filter Buttons -->
        <div class="flex items-center gap-2">
          <Filter class="w-3.5 h-3.5 text-textmuted" />
          <div class="flex bg-card p-1 rounded-2xl border border-borderline">
            <button
              v-for="btn in filterButtons"
              :key="btn.value"
              @click="filterStatus = btn.value"
              :class="[
                'px-3 py-1.5 rounded-xl text-[9px] font-black uppercase transition-all duration-200',
                filterStatus === btn.value
                  ? 'bg-primary text-textmain shadow-sm'
                  : 'text-textmuted hover:text-textmain'
              ]"
            >
              {{ btn.label }}
            </button>
          </div>
        </div>
      </div>

      <!-- Schedule Cards -->
      <div class="flex flex-col gap-5">
        <div 
          v-for="schedule in filteredSchedules" 
          :key="schedule.id"
          class="bg-card rounded-3xl border border-borderline shadow-sm hover:border-primary/50 transition-all duration-300 overflow-hidden"
        >
          <!-- Main Card — Clickable to expand -->
          <div 
            @click="toggleSession(schedule.id)"
            class="flex gap-5 items-start p-4 cursor-pointer group transition-colors duration-200 hover:bg-primary/5"
          >
            <!-- Thumbnail (16:9) -->
            <div class="relative w-56 lg:w-72 aspect-video shrink-0 rounded-2xl overflow-hidden bg-sidebar">
              <img 
                :src="schedule.image" 
                :alt="'Jadwal ' + schedule.time"
                class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
              >
              <!-- Session Status Badge Overlay -->
              <div class="absolute top-2.5 left-2.5">
                <span :class="['px-2.5 py-1 rounded-full text-[10px] font-black uppercase flex items-center gap-1.5 shadow-sm backdrop-blur-md', getSessionStatusBadgeClass(schedule.sessionStatus)]">
                  <span class="text-xs">{{ getSessionStatusIcon(schedule.sessionStatus) }}</span>
                  {{ schedule.sessionStatus }}
                </span>
              </div>
              <!-- Time Badge Overlay -->
              <div class="absolute bottom-2.5 right-2.5 bg-card/90 backdrop-blur-md px-2.5 py-1 rounded-xl text-[9px] font-mono font-bold text-textmain shadow-md border border-borderline">
                {{ schedule.time }} WIB
              </div>
            </div>
            
            <!-- Details -->
            <div class="flex flex-col flex-1 justify-between py-1 min-h-[120px]">
              <div>
                <!-- Session Title -->
                <div class="flex items-center gap-2.5 mb-2">
                  <div class="w-9 h-9 rounded-xl bg-primary/15 border border-primary/25 flex items-center justify-center">
                    <Clock class="w-4.5 h-4.5 text-primary" />
                  </div>
                  <div>
                    <h4 class="font-black text-textmain text-[14px] leading-tight">Jadwal {{ schedule.time }} — Sesi {{ schedule.sessionLabel }}</h4>
                    <p class="text-[11px] text-textmuted font-semibold mt-0.5">{{ schedule.date }} · {{ schedule.dateLabel }}</p>
                  </div>
                </div>

                <!-- Medicine chips -->
                <div class="flex flex-wrap gap-1.5 mt-3">
                  <span
                    v-for="med in schedule.medicines"
                    :key="med.id"
                    :class="['inline-flex items-center gap-1 px-2.5 py-1 rounded-xl text-[10px] font-bold', getSlotBadgeClass(med.compartment)]"
                  >
                    <Pill class="w-3 h-3" />
                    {{ med.name }}
                  </span>
                </div>
              </div>

              <!-- Bottom Bar -->
              <div class="flex items-center justify-between mt-3 pt-3 border-t border-borderline">
                <div class="flex items-center gap-3">
                  <span class="inline-block bg-card border border-borderline text-textmain px-2.5 py-1 rounded-xl text-[10px] font-mono font-black">
                    {{ schedule.medicines.length }} obat
                  </span>
                  <span :class="['inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-extrabold uppercase', getSessionStatusBadgeClass(schedule.sessionStatus)]">
                    {{ schedule.sessionStatus }}
                  </span>
                </div>

                <div class="flex items-center gap-2">
                  <button 
                    @click.stop="downloadImage(schedule.image, `Jadwal_${schedule.time}_${schedule.date}`)"
                    class="p-1.5 rounded-xl bg-primary/10 text-primary hover:bg-primary/20 border border-primary/20 transition-all active:scale-95" 
                    title="Simpan Foto Sesi"
                  >
                    <Download class="w-4 h-4" />
                  </button>
                  <div
                    :class="[
                      'w-7 h-7 rounded-xl flex items-center justify-center transition-all duration-300 bg-card border border-borderline group-hover:border-primary/40 group-hover:bg-primary/10',
                      isExpanded(schedule.id) ? 'chevron-expanded' : ''
                    ]"
                  >
                    <ChevronDown class="w-3.5 h-3.5 text-textmuted group-hover:text-primary transition-colors" />
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Expanded Detail: Sub-list per obat dalam sesi ini -->
          <div v-if="isExpanded(schedule.id)" class="expandable-row">
            <div class="expandable-content px-4 pb-4 pt-0">
              <div class="bg-sidebar/60 border border-borderline rounded-2xl overflow-hidden">
                <!-- Header sub-tabel -->
                <div class="grid grid-cols-12 gap-2 px-4 py-2.5 border-b border-borderline text-[9px] text-textmuted font-bold uppercase tracking-wider">
                  <div class="col-span-5">Nama Obat</div>
                  <div class="col-span-2">Dosis</div>
                  <div class="col-span-2 text-center">Slot</div>
                  <div class="col-span-3 text-right">Jam Diminum</div>
                </div>

                <!-- Baris per obat -->
                <div
                  v-for="(med, idx) in schedule.medicines"
                  :key="med.id"
                  :class="[
                    'grid grid-cols-12 gap-2 px-4 py-3 items-center text-xs transition-colors duration-150 hover:bg-primary/5',
                    idx < schedule.medicines.length - 1 ? 'border-b border-borderline/50' : ''
                  ]"
                >
                  <div class="col-span-5">
                    <div class="flex items-center gap-2.5">
                      <div class="w-7 h-7 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center">
                        <Pill class="w-3.5 h-3.5 text-primary" />
                      </div>
                      <span class="font-black text-textmain">{{ med.name }}</span>
                    </div>
                  </div>
                  <div class="col-span-2 text-textmuted font-semibold">
                    {{ med.dosage }}
                  </div>
                  <div class="col-span-2 text-center">
                    <span :class="['inline-block px-2.5 py-1 rounded-full text-[10px] font-bold uppercase', getSlotBadgeClass(med.compartment)]">
                      Slot {{ med.compartment }}
                    </span>
                  </div>
                  <div class="col-span-3 text-right">
                    <span v-if="med.takenTime === '-'" class="text-error-text font-black text-[11px]">—</span>
                    <span v-else class="text-success-text font-black text-[11px] font-mono">{{ med.takenTime }} WIB</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Empty State -->
        <div v-if="filteredSchedules.length === 0" class="py-16 flex flex-col items-center justify-center bg-sidebar/50 rounded-3xl border border-dashed border-borderline">
          <div class="bg-card p-4 rounded-full shadow-sm mb-4">
            <Search class="w-6 h-6 text-borderline" />
          </div>
          <p class="text-sm font-bold text-textmain">Tidak ada jadwal monitoring ditemukan.</p>
          <p class="text-xs text-textmuted mt-1">Coba sesuaikan filter Anda.</p>
        </div>
      </div>
    </section>
  </main>
</template>
