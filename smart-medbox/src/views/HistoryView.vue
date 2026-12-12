<script setup>
import { computed, reactive } from 'vue'
import { TrendingUp, Filter, FileText, ChevronDown, Clock, Pill } from 'lucide-vue-next'
import { schedules, historyLogs, historyFilter, showToast } from '../store'
import jsPDF from 'jspdf'
import 'jspdf-autotable'
import {
  groupHistoryBySession,
  getSessionStatusBadgeClass,
  getSessionStatusIcon
} from '../helpers/scheduleHelpers'

// Set untuk melacak sesi mana yang di-expand
const expandedSessions = reactive(new Set())

// Hitung data 6 hari terakhir untuk grafik mingguan
const weeklyData = computed(() => {
  const result = []
  const days = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab']
  
  // Ambil 6 hari ke belakang (tidak termasuk hari ini)
  for (let i = 6; i >= 1; i--) {
    const d = new Date()
    d.setDate(d.getDate() - i)
    // Adjust for timezone offset to get correct local date string
    const localDate = new Date(d.getTime() - (d.getTimezoneOffset() * 60000))
    const dateStr = localDate.toISOString().split('T')[0]
    const dayName = days[d.getDay()]
    
    const logsOfDay = historyLogs.value.filter(log => log.date === dateStr)
    const total = logsOfDay.length
    let percent = 0
    if (total > 0) {
      const completed = logsOfDay.filter(log => log.status === 'Sudah Diminum').length
      percent = Math.round((completed / total) * 100)
    }
    
    let color = 'bg-error-text'
    if (percent >= 80) color = 'bg-secondary'
    else if (percent >= 50) color = 'bg-primary'
    
    result.push({ day: dayName, percent, color })
  }
  return result
})

const todayRate = computed(() => {
  const total = schedules.value.length
  const completed = schedules.value.filter(s => s.status === 'Sudah Diminum').length
  return total > 0 ? Math.round((completed / total) * 100) : 0
})

const todayName = computed(() => {
  const days = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab']
  return days[new Date().getDay()]
})

// Metrik Bulanan
const currentMonthLogs = computed(() => {
  const d = new Date()
  const localDate = new Date(d.getTime() - (d.getTimezoneOffset() * 60000))
  const currentMonth = localDate.toISOString().slice(0, 7)
  return historyLogs.value.filter(log => log.date.startsWith(currentMonth))
})

const totalDiminumBulanIni = computed(() => {
  return currentMonthLogs.value.filter(log => log.status === 'Sudah Diminum').length
})

const totalTerlewatBulanIni = computed(() => {
  return currentMonthLogs.value.filter(log => log.status === 'Terlewat').length
})

const kepatuhanBulanan = computed(() => {
  const pastLogs = currentMonthLogs.value.filter(log => log.status === 'Sudah Diminum' || log.status === 'Terlewat')
  const total = pastLogs.length
  if (total === 0) return '0% (Belum ada data)'
  const percent = Math.round((totalDiminumBulanIni.value / total) * 100)
  let label = '(Kurang)'
  if (percent >= 80) label = '(Sangat Baik)'
  else if (percent >= 50) label = '(Cukup)'
  return `${percent}% ${label}`
})

// Grouped history: kelompokkan log per sesi (date + time)
const groupedHistory = computed(() => groupHistoryBySession(historyLogs.value))

// Filter berdasarkan session status
const filteredGroupedHistory = computed(() => {
  if (historyFilter.value === 'Semua') return groupedHistory.value
  return groupedHistory.value.filter(session => session.sessionStatus === historyFilter.value)
})

const filterButtons = [
  { label: 'Semua', value: 'Semua', id: 'filter-all' },
  { label: 'Diminum', value: 'Sudah Diminum', id: 'filter-diminum' },
  { label: 'Terlewat', value: 'Terlewat', id: 'filter-terlewat' },
]

function setFilter(value) {
  historyFilter.value = value
}

function toggleSession(sessionKey) {
  if (expandedSessions.has(sessionKey)) {
    expandedSessions.delete(sessionKey)
  } else {
    expandedSessions.add(sessionKey)
  }
}

function isExpanded(sessionKey) {
  return expandedSessions.has(sessionKey)
}

function getSlotBadgeClass(compartment) {
  if (compartment === 1) return 'bg-error-bg text-error-text border border-error-text/30'
  if (compartment === 2) return 'bg-warning-bg text-warning-text border border-warning-text/30'
  return 'bg-primary/20 text-primary border border-primary/30'
}

function getIndividualStatusClass(status) {
  if (status === 'Sudah Diminum') return 'text-success-text'
  if (status === 'Terlewat') return 'text-error-text'
  return 'text-textmuted'
}

function exportPdf() {
  const doc = new jsPDF()

  doc.setFontSize(16)
  doc.text('Laporan Riwayat Konsumsi Obat', 14, 20)
  
  doc.setFontSize(10)
  doc.text(`Dicetak pada: ${new Date().toLocaleString('id-ID')}`, 14, 28)
  
  doc.text(`Total Diminum (Bulan Ini): ${totalDiminumBulanIni.value} Kali`, 14, 38)
  doc.text(`Total Terlewat (Bulan Ini): ${totalTerlewatBulanIni.value} Kali`, 14, 44)
  doc.text(`Tingkat Kepatuhan: ${kepatuhanBulanan.value}`, 14, 50)

  const tableColumn = ["Tanggal", "Sesi Waktu", "Nama Obat", "Status", "Jam Aktual"]
  const tableRows = []

  const sortedLogs = [...historyLogs.value].sort((a, b) => {
    const dComp = b.date.localeCompare(a.date)
    if (dComp !== 0) return dComp
    return b.time.localeCompare(a.time)
  })

  sortedLogs.forEach(log => {
    const logData = [
      log.date,
      log.time,
      log.name,
      log.status,
      log.actualTime || '-'
    ]
    tableRows.push(logData)
  })

  doc.autoTable({
    head: [tableColumn],
    body: tableRows,
    startY: 60,
  })

  doc.save(`Laporan_MedBox_${new Date().toISOString().split('T')[0]}.pdf`)
  showToast('Laporan PDF berhasil diunduh!', 'success')
}
</script>

<template>
  <main class="max-w-7xl mx-auto p-4 lg:p-8 grid grid-cols-1 lg:grid-cols-12 gap-8 w-full">
    <!-- Kolom Kiri: Charts & Tabel Riwayat -->
    <div class="col-span-1 lg:col-span-8 flex flex-col gap-6">

      <!-- Grafik Kepatuhan Mingguan -->
      <div class="glass-card rounded-3xl p-6">
        <div class="flex justify-between items-center mb-6">
          <div class="flex items-center gap-2">
            <TrendingUp class="text-primary w-5 h-5" />
            <h3 class="font-black text-textmain text-sm">Tren Kepatuhan Mingguan</h3>
          </div>
          <span class="text-xs text-textmuted font-extrabold">Rata-rata: 85%</span>
        </div>

        <!-- Bar Chart -->
        <div class="grid grid-cols-7 gap-4 items-end h-40 pt-4 border-b border-borderline">
          <div
            v-for="(item, index) in weeklyData"
            :key="index"
            class="flex flex-col items-center gap-2 group h-full justify-end"
          >
            <span class="text-[10px] text-textmuted opacity-0 group-hover:opacity-100 transition-opacity font-extrabold font-mono">{{ item.percent }}%</span>
            <div
              :class="['w-full max-w-[28px] rounded-t-xl transition-all duration-300 hover:opacity-85 shadow-sm', item.color]"
              :style="{ height: item.percent + '%' }"
            ></div>
            <span class="text-[11px] text-textmuted font-extrabold mt-1">{{ item.day }}</span>
          </div>
          <!-- Today -->
          <div class="flex flex-col items-center gap-2 group h-full justify-end">
            <span class="text-[10px] text-textmuted opacity-0 group-hover:opacity-100 transition-opacity font-extrabold font-mono">{{ todayRate }}%</span>
            <div
              class="w-full max-w-[28px] rounded-t-xl bg-primary animate-pulse shadow-md"
              :style="{ height: todayRate + '%' }"
            ></div>
            <span class="text-[11px] text-primary font-extrabold mt-1">{{ todayName }}</span>
          </div>
        </div>
      </div>

      <!-- Tabel Log Riwayat Per Sesi -->
      <div class="glass-card rounded-3xl p-6">
        <div class="flex flex-col sm:flex-row justify-between sm:items-center gap-4 mb-6">
          <div>
            <h3 class="font-black text-textmain text-sm">Log Catatan Konsumsi</h3>
            <p class="text-xs text-textmuted font-semibold mt-1">Catatan otomatis dari database Firebase IoT — dikelompokkan per sesi</p>
          </div>

          <!-- Filter Log -->
          <div class="flex items-center gap-2">
            <Filter class="w-3.5 h-3.5 text-textmuted" />
            <span class="text-xs text-textmuted font-extrabold">Filter:</span>
            <div class="flex bg-card p-1 rounded-2xl border border-borderline">
              <button
                v-for="btn in filterButtons"
                :key="btn.value"
                @click="setFilter(btn.value)"
                :class="[
                  'px-3 py-1.5 rounded-xl text-[9px] font-black uppercase transition-all duration-200',
                  historyFilter === btn.value
                    ? 'bg-primary text-textmain shadow-sm'
                    : 'text-textmuted hover:text-textmain'
                ]"
              >
                {{ btn.label }}
              </button>
            </div>
          </div>
        </div>

        <!-- Tabel Riwayat Per Sesi -->
        <div class="overflow-x-auto">
          <table class="w-full text-left">
            <thead>
              <tr class="border-b border-borderline text-[10px] text-textmuted font-extrabold uppercase">
                <th class="pb-3 w-8"></th>
                <th class="pb-3">Tanggal</th>
                <th class="pb-3">Sesi Waktu</th>
                <th class="pb-3 text-center">Jumlah Obat</th>
                <th class="pb-3 text-right">Status Sesi</th>
              </tr>
            </thead>
            <tbody class="text-xs">
              <tr v-if="filteredGroupedHistory.length === 0">
                <td colspan="5" class="py-8 text-center text-textmuted italic font-medium">Tidak ada catatan riwayat konsumsi yang cocok.</td>
              </tr>

              <template v-for="session in filteredGroupedHistory" :key="session.sessionKey">
                <!-- Baris Utama Sesi -->
                <tr
                  @click="toggleSession(session.sessionKey)"
                  class="border-b border-borderline hover:bg-primary/15 transition-all duration-200 cursor-pointer group"
                >
                  <!-- Chevron Expand -->
                  <td class="py-4 pl-1">
                    <div
                      :class="[
                        'w-6 h-6 rounded-xl flex items-center justify-center transition-all duration-300 bg-card border border-borderline group-hover:border-primary/40 group-hover:bg-primary/10',
                        isExpanded(session.sessionKey) ? 'chevron-expanded' : ''
                      ]"
                    >
                      <ChevronDown class="w-3.5 h-3.5 text-textmuted group-hover:text-primary transition-colors" />
                    </div>
                  </td>

                  <!-- Tanggal -->
                  <td class="py-4">
                    <span class="font-extrabold text-textmain block">{{ session.date }}</span>
                    <span class="text-[10px] text-textmuted font-mono font-semibold">{{ session.logs.length }} log</span>
                  </td>

                  <!-- Sesi Waktu -->
                  <td class="py-4">
                    <div class="flex items-center gap-2">
                      <div class="w-7 h-7 rounded-lg bg-primary/15 border border-primary/25 flex items-center justify-center">
                        <Clock class="w-3.5 h-3.5 text-primary" />
                      </div>
                      <div>
                        <span class="font-black text-textmain">{{ session.time }} WIB</span>
                        <span class="text-[10px] text-textmuted font-semibold block">Sesi {{ session.time < '12:00' ? 'Pagi' : session.time < '18:00' ? 'Siang' : 'Malam' }}</span>
                      </div>
                    </div>
                  </td>

                  <!-- Jumlah Obat -->
                  <td class="py-4 text-center">
                    <span class="inline-block bg-card border border-borderline text-textmain px-2.5 py-1 rounded-xl text-[10px] font-mono font-black">
                      {{ session.logs.length }} obat
                    </span>
                  </td>

                  <!-- Status Sesi Konsolidasi -->
                  <td class="py-4 text-right">
                    <span :class="['inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[10px] font-extrabold uppercase', getSessionStatusBadgeClass(session.sessionStatus)]">
                      <span class="text-xs">{{ getSessionStatusIcon(session.sessionStatus) }}</span>
                      {{ session.sessionStatus }}
                    </span>
                  </td>
                </tr>

                <!-- Expanded Detail: Daftar Obat dalam Sesi -->
                <tr v-if="isExpanded(session.sessionKey)" class="expandable-row">
                  <td colspan="5" class="p-0">
                    <div class="expandable-content px-4 pb-4 pt-1">
                      <div class="bg-sidebar/60 border border-borderline rounded-2xl overflow-hidden">
                        <!-- Baris per obat -->
                        <div
                          v-for="(log, idx) in session.logs"
                          :key="log.id"
                          :class="[
                            'flex items-center justify-between px-4 py-3 text-xs transition-colors duration-150 hover:bg-primary/5',
                            idx < session.logs.length - 1 ? 'border-b border-borderline/50' : ''
                          ]"
                        >
                          <!-- Kiri: Nama Obat + Slot -->
                          <div class="flex items-center gap-3">
                            <div class="w-7 h-7 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center">
                              <Pill class="w-3.5 h-3.5 text-primary" />
                            </div>
                            <div>
                              <span class="font-black text-textmain block">{{ log.name }}</span>
                              <div class="flex items-center gap-2 mt-0.5">
                                <span :class="['inline-block px-2 py-0.5 rounded-lg text-[9px] font-bold uppercase', getSlotBadgeClass(log.compartment)]">
                                  Slot {{ log.compartment }}
                                </span>
                                <span class="text-[10px] text-textmuted font-mono">ID: #MED-{{ log.id }}</span>
                              </div>
                            </div>
                          </div>

                          <!-- Kanan: Status + Jam Aktual -->
                          <div class="flex items-center gap-4">
                            <div class="text-right">
                              <span class="text-[9px] text-textmuted font-bold uppercase block">Jam Aktual</span>
                              <span v-if="log.actualTime === '-'" class="text-error-text font-black text-[11px]">TERLEWAT</span>
                              <span v-else class="text-success-text font-black text-[11px] font-mono">{{ log.actualTime }} WIB</span>
                            </div>
                            <span :class="[
                              'w-2 h-2 rounded-full',
                              log.status === 'Sudah Diminum' ? 'bg-success-text' : 'bg-error-text animate-pulse'
                            ]"></span>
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

    <!-- Kolom Kanan: Summary & Export -->
    <div class="col-span-1 lg:col-span-4 flex flex-col gap-6">
      <div class="glass-card rounded-3xl p-6">
        <h4 class="font-black text-textmain text-sm mb-4">Ringkasan Medis Lansia</h4>
        <div class="space-y-4 text-xs">
          <div class="p-4 bg-card rounded-2xl border border-borderline flex items-center justify-between shadow-sm">
            <span class="text-textmuted font-extrabold">Total Diminum (Bulan Ini)</span>
            <span class="font-black text-success-text text-sm">{{ totalDiminumBulanIni }} Kali</span>
          </div>
          <div class="p-4 bg-card rounded-2xl border border-borderline flex items-center justify-between shadow-sm">
            <span class="text-textmuted font-extrabold">Total Terlewat (Bulan Ini)</span>
            <span class="font-black text-error-text text-sm">{{ totalTerlewatBulanIni }} Kali</span>
          </div>
          <div class="p-4 bg-card rounded-2xl border border-borderline flex items-center justify-between shadow-sm border-l-4 border-l-primary">
            <span class="text-textmuted font-extrabold">Kepatuhan Bulanan</span>
            <span class="font-black text-primary text-sm">{{ kepatuhanBulanan }}</span>
          </div>
        </div>

        <div class="mt-6 pt-6 border-t border-borderline">
          <button
            @click="exportPdf"
            class="w-full bg-primary hover:bg-primary/85 text-textmain font-extrabold text-xs py-3.5 px-6 rounded-2xl flex items-center justify-center gap-2 transition-all border border-primary/40 shadow-sm active:scale-[0.98]"
          >
            <FileText class="w-4 h-4" /> Ekspor Laporan PDF (A4)
          </button>
        </div>
      </div>
    </div>
  </main>
</template>
