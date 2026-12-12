/**
 * Schedule Helpers — Grouping & Status Logic
 * 
 * Fungsi-fungsi helper murni (pure) untuk mengelompokkan data obat
 * berdasarkan sesi waktu (jadwal), serta menentukan status konsolidasi sesi.
 */

// ─── LOGIKA STATUS SESI ────────────────────────────────────────────

/**
 * Menentukan status konsolidasi untuk satu sesi berdasarkan status obat-obatnya.
 * 
 * Prioritas:
 *   1. Semua 'Sudah Diminum'           → 'Sudah Diminum'
 *   2. Semua 'Menunggu'                → 'Menunggu'
 *   3. Ada ≥1 'Terlewat' (tanpa Menunggu) → 'Terlewat'
 *   4. Campuran lainnya                → 'Sebagian Diminum'
 * 
 * @param {Array<{status: string}>} medicines - Array obat dengan property `status`
 * @returns {string} Status sesi
 */
export function getSessionStatus(medicines) {
  if (!medicines || medicines.length === 0) return 'Menunggu'

  const allDiminum = medicines.every(m => m.status === 'Sudah Diminum')
  if (allDiminum) return 'Sudah Diminum'

  const allMenunggu = medicines.every(m => m.status === 'Menunggu')
  if (allMenunggu) return 'Menunggu'

  const hasTerlewat = medicines.some(m => m.status === 'Terlewat')
  const hasMenunggu = medicines.some(m => m.status === 'Menunggu')

  // Jika ada yang terlewat dan tidak ada yang masih menunggu → seluruh sesi terlewat
  if (hasTerlewat && !hasMenunggu) return 'Terlewat'

  // Campuran: sebagian diminum, sebagian menunggu/terlewat
  return 'Sebagian Diminum'
}

// ─── BADGE CLASS HELPER ────────────────────────────────────────────

/**
 * Mengembalikan Tailwind CSS classes untuk badge status sesi.
 * Mengikuti design system yang sudah ada di dashboard.
 * 
 * @param {string} status - Status sesi
 * @returns {string} Tailwind CSS class string
 */
export function getSessionStatusBadgeClass(status) {
  switch (status) {
    case 'Sudah Diminum':
      return 'bg-success-bg text-success-text border border-success-text/30'
    case 'Terlewat':
      return 'bg-error-bg text-error-text border border-error-text/30'
    case 'Sebagian Diminum':
      return 'bg-warning-bg text-warning-text border border-warning-text/30'
    case 'Menunggu':
    default:
      return 'bg-card text-textmuted border border-borderline'
  }
}

/**
 * Mengembalikan ikon/emoji untuk status sesi.
 * 
 * @param {string} status - Status sesi
 * @returns {string} Emoji icon
 */
export function getSessionStatusIcon(status) {
  switch (status) {
    case 'Sudah Diminum':    return '✅'
    case 'Terlewat':         return '❌'
    case 'Sebagian Diminum': return '⚠️'
    case 'Menunggu':
    default:                 return '⏳'
  }
}

// ─── GROUPING: SCHEDULES (DASHBOARD) ───────────────────────────────

/**
 * Mengelompokkan array jadwal obat (flat) menjadi array sesi berdasarkan waktu.
 * Digunakan di DashboardView untuk render tabel per-jadwal.
 * 
 * @param {Array} scheduleList - Array flat dari `schedules` state
 * @returns {Array<{time: string, medicines: Array, sessionStatus: string}>}
 *          Array sesi, sorted by time ascending
 * 
 * @example
 * groupSchedulesByTime([
 *   { id: 1, name: 'Amlodipine', time: '08:00', status: , ... },
 *   { id: 2, name: 'Metformin',  time: '08:00', status: , ... },
 *   { id: 3, name: 'Vitamin B',  time: '19:00', status: , ... },
 * ])
 * // Returns:
 * // [
 * //   { time: '08:00', medicines: [{...Amlodipine}, {...Metformin}], sessionStatus },
 * //   { time: '19:00', medicines: [{...Vitamin B}], sessionStatus:  },
 * // ]
 */
export function groupSchedulesByTime(scheduleList) {
  if (!scheduleList || scheduleList.length === 0) return []

  // Kelompokkan berdasarkan waktu menggunakan Map untuk menjaga insertion order
  const timeMap = new Map()

  for (const schedule of scheduleList) {
    const key = schedule.time
    if (!timeMap.has(key)) {
      timeMap.set(key, [])
    }
    timeMap.get(key).push({ ...schedule })
  }

  // Konversi Map ke Array of session objects, sorted by time ascending
  const sessions = Array.from(timeMap.entries()).map(([time, medicines]) => ({
    time,
    medicines,
    sessionStatus: getSessionStatus(medicines)
  }))

  // Sort ascending by time string (format HH:MM, sehingga sort string sudah benar)
  sessions.sort((a, b) => a.time.localeCompare(b.time))

  return sessions
}

// ─── GROUPING: HISTORY LOGS (RIWAYAT) ─────────────────────────────

/**
 * Mengelompokkan array log riwayat konsumsi menjadi sesi berdasarkan tanggal + waktu.
 * Digunakan di HistoryView untuk render tabel per-sesi yang expandable.
 * 
 * @param {Array} logList - Array flat dari `historyLogs` state
 * @returns {Array<{date: string, time: string, sessionKey: string, sessionStatus: string, logs: Array}>}
 *          Array sesi riwayat, sorted by date desc lalu time desc
 * 
 * @example
 * groupHistoryBySession([
 *   { id: 101, date: '2026-05-19', name: 'Vitamin B', time: '19:00', actualTime: '19:02', status: 'Sudah Diminum' },
 *   { id: 102, date: '2026-05-19', name: 'Metformin', time: '13:00', actualTime: '-',     status: 'Terlewat' },
 * ])
 * // Returns:
 * // [
 * //   { date: '2026-05-19', time: '19:00', sessionKey: '2026-05-19_19:00', sessionStatus: 'Sudah Diminum', logs: [...] },
 * //   { date: '2026-05-19', time: '13:00', sessionKey: '2026-05-19_13:00', sessionStatus: 'Terlewat', logs: [...] },
 * // ]
 */
export function groupHistoryBySession(logList) {
  if (!logList || logList.length === 0) return []

  const sessionMap = new Map()

  for (const log of logList) {
    const key = `${log.date}_${log.time}`
    if (!sessionMap.has(key)) {
      sessionMap.set(key, {
        date: log.date,
        time: log.time,
        sessionKey: key,
        logs: []
      })
    }
    sessionMap.get(key).logs.push({ ...log })
  }

  // Hitung status konsolidasi per sesi
  const sessions = Array.from(sessionMap.values()).map(session => ({
    ...session,
    sessionStatus: getSessionStatus(session.logs)
  }))

  // Sort: tanggal terbaru dulu, lalu waktu terbaru dulu (untuk history view)
  sessions.sort((a, b) => {
    const dateCompare = b.date.localeCompare(a.date)
    if (dateCompare !== 0) return dateCompare
    return b.time.localeCompare(a.time)
  })

  return sessions
}
