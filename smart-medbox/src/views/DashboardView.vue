<script setup>
import { ref, computed, reactive } from 'vue'
import { Plus, Play, Trash2, Sliders, BellRing, ChevronDown, Clock, Pill } from 'lucide-vue-next'
import {
  schedules, boxTelemetry,
  addSchedule, deleteSchedule,
  triggerAlarmManual, stopAlarmManual,
  showToast
} from '../store'
import {
  groupSchedulesByTime,
  getSessionStatusBadgeClass,
  getSessionStatusIcon
} from '../helpers/scheduleHelpers'

const inputObat = ref('')
const inputWaktu = ref('')
const inputKompartemen = ref(1)

// Set untuk melacak sesi mana yang sedang di-expand
const expandedSessions = reactive(new Set())

// Computed: grouping schedules per sesi waktu
const groupedSchedules = computed(() => groupSchedulesByTime(schedules.value))

// Metrik tetap dihitung dari flat schedules (backward compatible)
const metricTotal = computed(() => schedules.value.length)
const metricCompleted = computed(() => schedules.value.filter(s => s.status === 'Sudah Diminum').length)
const metricMissed = computed(() => schedules.value.filter(s => s.status === 'Terlewat').length)
const metricCompliance = computed(() => {
  const total = schedules.value.length
  if (total === 0) return '0%'
  return Math.round((metricCompleted.value / total) * 100) + '%'
})

function handleSubmit() {
  if (!inputObat.value || !inputWaktu.value) {
    showToast('Harap lengkapi formulir obat!', 'error')
    return
  }
  addSchedule(inputObat.value, inputWaktu.value, inputKompartemen.value)
  inputObat.value = ''
  inputWaktu.value = ''
}

function toggleSession(time) {
  if (expandedSessions.has(time)) {
    expandedSessions.delete(time)
  } else {
    expandedSessions.add(time)
  }
}

function isExpanded(time) {
  return expandedSessions.has(time)
}

function getSlotBadgeClass(compartment) {
  if (compartment === 1) return 'bg-error-bg text-error-text border border-error-text/30'
  if (compartment === 2) return 'bg-warning-bg text-warning-text border border-warning-text/30'
  return 'bg-primary/20 text-primary border border-primary/30'
}

function getStatusBadgeClass(status) {
  if (status === 'Sudah Diminum') return 'bg-success-bg text-success-text border border-success-text/30'
  if (status === 'Terlewat') return 'bg-error-bg text-error-text border border-error-text/30'
  return 'bg-card text-textmuted border border-borderline'
}
</script>

<template>
  <main class="max-w-7xl mx-auto p-4 lg:p-8 grid grid-cols-1 lg:grid-cols-12 gap-8 w-full">
    <!-- Kolom Kiri: Management & List Jadwal -->
    <div class="col-span-1 lg:col-span-8 flex flex-col gap-6">

      <!-- Metrik Ringkasan Hari Ini -->
      <div class="grid grid-cols-3 gap-4">
        <div class="glass-card rounded-3xl p-5 flex flex-col justify-between hover-lift">
          <span class="text-[9px] text-textmuted font-bold uppercase tracking-wider block mb-1">Total Jadwal Hari Ini</span>
          <div class="flex items-baseline gap-1.5 mt-2">
            <span class="text-2xl font-black text-textmain">{{ metricTotal }}</span>
            <span class="text-[10px] text-textmuted font-medium">obat</span>
          </div>
        </div>
        <div class="glass-card rounded-3xl p-5 flex flex-col justify-between hover-lift">
          <span class="text-[9px] text-textmuted font-bold uppercase tracking-wider block mb-1">Sudah Diminum</span>
          <div class="flex items-baseline gap-1.5 mt-2">
            <span class="text-2xl font-black text-success-text">{{ metricCompleted }}</span>
            <span class="text-[10px] text-textmuted font-medium">obat</span>
          </div>
        </div>
        <div class="glass-card rounded-3xl p-5 flex flex-col justify-between hover-lift">
          <span class="text-[9px] text-textmuted font-bold uppercase tracking-wider block mb-1">Tingkat Kepatuhan</span>
          <div class="flex items-baseline gap-1.5 mt-2">
            <span class="text-2xl font-black text-primary">{{ metricCompliance }}</span>
            <span class="text-[10px] text-textmuted font-medium">skor</span>
          </div>
        </div>
      </div>

      <!-- Pengaturan Jadwal Obat & Tabel -->
      <div class="glass-card rounded-3xl p-6 shadow-sm">
        <div class="flex justify-between items-center mb-6">
          <div>
            <h3 class="font-black text-textmain text-sm md:text-md leading-none mb-1">Kelola Jadwal & Kompartemen</h3>
            <p class="text-xs text-textmuted">Atur jam minum obat harian untuk lansia</p>
          </div>
        </div>

        <!-- Form Input Jadwal Baru -->
        <form @submit.prevent="handleSubmit" class="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-6 p-5 bg-sidebar/50 border border-borderline rounded-3xl">
          <div class="flex flex-col gap-1.5 sm:col-span-1">
            <label class="text-[9px] text-textmuted font-bold uppercase tracking-wider">Nama Obat</label>
            <input
              v-model="inputObat"
              type="text"
              placeholder="Contoh: Metformin"
              class="bg-card border border-borderline rounded-2xl px-4 py-3 text-xs text-textmain focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200"
            >
          </div>
          <div class="flex flex-col gap-1.5">
            <label class="text-[9px] text-textmuted font-bold uppercase tracking-wider">Jam Alarm</label>
            <input
              v-model="inputWaktu"
              type="time"
              class="bg-card border border-borderline rounded-2xl px-4 py-3 text-xs text-textmain focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200"
            >
          </div>
          <div class="flex flex-col gap-1.5">
            <label class="text-[9px] text-textmuted font-bold uppercase tracking-wider">Kompartemen Box</label>
            <select
              v-model.number="inputKompartemen"
              class="bg-card border border-borderline rounded-2xl px-4 py-3 text-xs text-textmain focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200 font-bold"
            >
              <option :value="1">Slot 1</option>
              <option :value="2">Slot 2</option>
              <option :value="3">Slot 3</option>
            </select>
          </div>
          <div class="flex items-end">
            <button type="submit" class="w-full bg-primary hover:bg-primary/85 text-textmain font-extrabold py-3 px-5 rounded-2xl flex items-center justify-center gap-2 text-xs transition border border-primary/40 shadow-sm active:scale-[0.98]">
              <Plus class="w-4 h-4" /> Tambahkan
            </button>
          </div>
        </form>

        <!-- Tabel Jadwal Per Sesi Waktu -->
        <div class="overflow-x-auto">
          <table class="w-full text-left">
            <thead>
              <tr class="border-b border-borderline text-[10px] text-textmuted font-bold uppercase tracking-wider">
                <th class="pb-3 px-2 w-8"></th>
                <th class="pb-3">Sesi Waktu</th>
                <th class="pb-3">Daftar Obat</th>
                <th class="pb-3 text-center">Jumlah</th>
                <th class="pb-3 text-right pr-2">Status Sesi</th>
              </tr>
            </thead>
            <tbody class="text-xs">
              <tr v-if="groupedSchedules.length === 0">
                <td colspan="5" class="py-8 text-center text-textmuted italic">Belum ada jadwal obat hari ini.</td>
              </tr>

              <template v-for="session in groupedSchedules" :key="session.time">
                <!-- Baris Utama Sesi -->
                <tr
                  @click="toggleSession(session.time)"
                  class="border-b border-borderline hover:bg-primary/10 transition-colors duration-150 cursor-pointer group"
                >
                  <!-- Chevron Expand -->
                  <td class="py-4 px-2">
                    <div
                      :class="[
                        'w-6 h-6 rounded-xl flex items-center justify-center transition-all duration-300 bg-card border border-borderline group-hover:border-primary/40 group-hover:bg-primary/10',
                        isExpanded(session.time) ? 'chevron-expanded' : ''
                      ]"
                    >
                      <ChevronDown class="w-3.5 h-3.5 text-textmuted group-hover:text-primary transition-colors" />
                    </div>
                  </td>

                  <!-- Sesi Waktu -->
                  <td class="py-4">
                    <div class="flex items-center gap-2">
                      <div class="w-8 h-8 rounded-xl bg-primary/15 border border-primary/25 flex items-center justify-center">
                        <Clock class="w-4 h-4 text-primary" />
                      </div>
                      <div>
                        <span class="font-black text-textmain block">{{ session.time }} WIB</span>
                        <span class="text-[10px] text-textmuted font-semibold">Sesi {{ session.time < '12:00' ? 'Pagi' : session.time < '18:00' ? 'Siang' : 'Malam' }}</span>
                      </div>
                    </div>
                  </td>

                  <!-- Daftar Obat (Chips) -->
                  <td class="py-4">
                    <div class="flex flex-wrap gap-1.5">
                      <span
                        v-for="med in session.medicines"
                        :key="med.id"
                        :class="['inline-flex items-center gap-1 px-2.5 py-1 rounded-xl text-[10px] font-bold', getSlotBadgeClass(med.compartment)]"
                      >
                        <Pill class="w-3 h-3" />
                        {{ med.name }}
                      </span>
                    </div>
                  </td>

                  <!-- Jumlah Obat -->
                  <td class="py-4 text-center">
                    <span class="inline-block bg-card border border-borderline text-textmain px-2.5 py-1 rounded-xl text-[10px] font-mono font-black">
                      {{ session.medicines.length }} obat
                    </span>
                  </td>

                  <!-- Status Sesi Konsolidasi -->
                  <td class="py-4 text-right pr-2">
                    <span :class="['inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[10px] font-extrabold uppercase', getSessionStatusBadgeClass(session.sessionStatus)]">
                      <span class="text-xs">{{ getSessionStatusIcon(session.sessionStatus) }}</span>
                      {{ session.sessionStatus }}
                    </span>
                  </td>
                </tr>

                <!-- Expanded Detail: Sub-tabel Per Obat -->
                <tr v-if="isExpanded(session.time)" class="expandable-row">
                  <td colspan="5" class="p-0">
                    <div class="expandable-content px-4 pb-4 pt-1">
                      <div class="bg-sidebar/60 border border-borderline rounded-2xl overflow-hidden">
                        <!-- Header sub-tabel -->
                        <div class="grid grid-cols-12 gap-2 px-4 py-2.5 border-b border-borderline text-[9px] text-textmuted font-bold uppercase tracking-wider">
                          <div class="col-span-5">Nama Obat</div>
                          <div class="col-span-3">Dosis</div>
                          <div class="col-span-2 text-center">Slot</div>
                          <div class="col-span-2 text-right">Aksi</div>
                        </div>

                        <!-- Baris per obat -->
                        <div
                          v-for="(med, idx) in session.medicines"
                          :key="med.id"
                          :class="[
                            'grid grid-cols-12 gap-2 px-4 py-3 items-center text-xs transition-colors duration-150 hover:bg-primary/5',
                            idx < session.medicines.length - 1 ? 'border-b border-borderline/50' : ''
                          ]"
                        >
                          <div class="col-span-5">
                            <span class="font-black text-textmain block">{{ med.name }}</span>
                            <span v-if="med.takenTime && med.takenTime !== '-'" class="text-[10px] text-textmuted font-mono">Diminum: {{ med.takenTime }}</span>
                          </div>
                          <div class="col-span-3 text-textmuted font-semibold">
                            {{ med.dosage }}
                          </div>
                          <div class="col-span-2 text-center">
                            <span :class="['inline-block px-2.5 py-1 rounded-full text-[10px] font-bold uppercase', getSlotBadgeClass(med.compartment)]">
                              Slot {{ med.compartment }}
                            </span>
                          </div>
                          <div class="col-span-2 text-right">
                            <div class="flex items-center justify-end gap-1.5">
                              <button @click.stop="triggerAlarmManual(med.compartment)" title="Picu alarm hardware" class="p-2 rounded-xl bg-primary/20 text-primary hover:bg-primary/30 border border-primary/30 transition-all duration-200 active:scale-95 shadow-sm">
                                <Play class="w-3.5 h-3.5" />
                              </button>
                              <button @click.stop="deleteSchedule(med.id)" title="Hapus jadwal" class="p-2 rounded-xl bg-error-bg text-error-text hover:bg-error-bg border border-error-text/30 transition-all duration-200 active:scale-95 shadow-sm">
                                <Trash2 class="w-3.5 h-3.5" />
                              </button>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Kolom Kanan: Telemetri -->
    <div class="col-span-1 lg:col-span-4 flex flex-col gap-6">
      <div class="glass-card rounded-3xl p-6 shadow-sm">
        <div class="flex items-center justify-between mb-4 pb-3 border-b border-borderline">
          <div class="flex items-center gap-2">
            <Sliders class="text-primary w-4 h-4" />
            <h4 class="font-extrabold text-textmain text-sm">Status Telemetri Box</h4>
          </div>
          <span
            :class="[
              'text-[9px] px-2.5 py-1 rounded-full font-bold uppercase tracking-wider',
              boxTelemetry.activeAlarm
                ? 'bg-error-bg text-error-text animate-pulse border border-error-text/30'
                : 'bg-card border border-borderline text-textmuted'
            ]"
          >
            {{ boxTelemetry.activeAlarm ? 'ALARM AKTIF' : 'STANDBY' }}
          </span>
        </div>
 
        <div class="space-y-4">
          <!-- Active Alarm Banner -->
          <div
            v-if="boxTelemetry.activeAlarm"
            class="p-4 bg-error-bg border border-error-text/30 rounded-3xl flex justify-between items-center shadow-sm"
          >
            <div class="flex items-center gap-2">
              <BellRing class="w-4 h-4 text-error-text animate-bounce" />
              <span class="text-xs font-bold text-error-text font-mono">
                Buzzer Aktif (Slot {{ boxTelemetry.activeCompartment }})
              </span>
            </div>
            <button
              @click="stopAlarmManual()"
              class="bg-error-bg hover:bg-error-bg/80 text-error-text border border-error-text/50 text-[10px] font-extrabold px-3.5 py-2 rounded-2xl transition-all duration-200 active:scale-95 shadow-sm"
            >
              Bungkam Alarm
            </button>
          </div>
 
          <!-- Telemetry Stats Grid -->
          <div class="grid grid-cols-2 gap-3 text-xs font-mono">
            <div class="bg-card p-3.5 rounded-2xl border border-borderline hover-lift shadow-sm">
              <span class="text-textmuted block text-[9px] uppercase font-bold tracking-wider">Signal Wi-Fi</span>
              <span class="text-success-text font-black text-[11px] block mt-1">{{ boxTelemetry.wifiSignal }}</span>
            </div>
            <div class="bg-card p-3.5 rounded-2xl border border-borderline hover-lift shadow-sm">
              <span class="text-textmuted block text-[9px] uppercase font-bold tracking-wider">Daya Baterai</span>
              <span class="text-textmain font-black block mt-1">{{ boxTelemetry.batteryLevel }}</span>
            </div>
            <div class="bg-card p-3.5 rounded-2xl border border-borderline hover-lift shadow-sm">
              <span class="text-textmuted block text-[9px] uppercase font-bold tracking-wider">Terakhir Aktif</span>
              <span class="text-textmain font-black block mt-1 text-[10px]">{{ boxTelemetry.lastHeartbeat }}</span>
            </div>
            <div class="bg-card p-3.5 rounded-2xl border border-borderline hover-lift shadow-sm">
              <span class="text-textmuted block text-[9px] uppercase font-bold tracking-wider">Suhu Alat</span>
              <span class="text-textmain font-black block mt-1">{{ boxTelemetry.hardwareTemp }}</span>
            </div>
          </div>
 
          <!-- Simulated LCD Screen -->
          <div class="bg-sidebar border border-borderline p-4 rounded-3xl shadow-sm">
            <span class="text-[9px] text-textmuted font-bold uppercase tracking-wider block mb-2.5 font-mono">Tampilan Layar LCD 16x2</span>
            <div :class="[
              'border rounded-2xl p-4 font-mono text-center transition-all duration-300',
              boxTelemetry.activeAlarm
                ? 'bg-error-bg border-error-text/50 shadow-[inset_0_2px_8px_rgba(251,113,133,0.1)]'
                : 'bg-[#1e293b] border-borderline shadow-[inset_0_2px_8px_rgba(0,0,0,0.5)]'
            ]">
              <div :class="[
                'font-black tracking-widest text-xs uppercase',
                boxTelemetry.activeAlarm ? 'text-error-text animate-pulse' : 'text-primary'
              ]">
                {{ boxTelemetry.activeAlarm ? 'WAKTU MINUM OBAT!' : 'Smart MedBox v1' }}
              </div>
              <div :class="[
                'tracking-wider text-[10px] mt-1.5 font-extrabold',
                boxTelemetry.activeAlarm ? 'text-error-text/80' : 'text-primary/70'
              ]">
                {{ boxTelemetry.activeAlarm ? `SLOT ${boxTelemetry.activeCompartment}: AMBIL OBAT` : 'Status: Standby' }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </main>
</template>
