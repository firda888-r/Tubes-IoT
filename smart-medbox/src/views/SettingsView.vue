<script setup>
import { Settings, Wifi, Cpu, Volume2, Save } from 'lucide-vue-next'
import { settingsData, showToast, saveSettings } from '../store'

function handleSubmit() {
  saveSettings()
}
</script>

<template>
  <main class="max-w-4xl mx-auto p-4 lg:p-8 w-full">
    <div class="glass-card rounded-3xl p-6 lg:p-8">
      
      <!-- Header -->
      <div class="pb-6 border-b border-primary/20 mb-8">
        <h3 class="text-lg font-black text-[#2C3E50] flex items-center gap-2">
          <Settings class="w-5 h-5 text-blue-500" /> Pengaturan Perangkat IoT
        </h3>
        <p class="text-xs text-slate-500/80 mt-1 font-semibold">Sesuaikan kredensial koneksi Wi-Fi, topik MQTT, serta volume notifikasi alat</p>
      </div>

      <!-- Form Settings -->
      <form @submit.prevent="handleSubmit" class="space-y-6">
        
        <!-- Wi-Fi Box -->
        <div class="space-y-4">
          <h4 class="text-xs font-black text-[#2C3E50]/90 uppercase tracking-wider flex items-center gap-2 mb-4">
            <Wifi class="w-4 h-4 text-emerald-500 animate-pulse" /> [1] Konfigurasi Wi-Fi ESP32
          </h4>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-slate-500 font-extrabold uppercase tracking-wider">SSID / Nama Wi-Fi Rumah</label>
              <input
                v-model="settingsData.wifiSSID"
                type="text"
                required
                class="bg-white/40 border border-primary/20 rounded-2xl px-4 py-3 text-xs text-[#2C3E50] focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200 font-semibold"
              >
            </div>
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-slate-500 font-extrabold uppercase tracking-wider">Password Jaringan Wi-Fi</label>
              <input
                v-model="settingsData.wifiPassword"
                type="password"
                required
                class="bg-white/40 border border-primary/20 rounded-2xl px-4 py-3 text-xs text-[#2C3E50] focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200 font-semibold"
              >
            </div>
          </div>
        </div>

        <!-- MQTT Box -->
        <div class="pt-6 border-t border-primary/20 space-y-4">
          <h4 class="text-xs font-black text-[#2C3E50]/90 uppercase tracking-wider flex items-center gap-2 mb-4">
            <Cpu class="w-4 h-4 text-primary" /> [2] Parameter MQTT Server
          </h4>
          <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div class="flex flex-col gap-2 md:col-span-2">
              <label class="text-[10px] text-slate-500 font-extrabold uppercase tracking-wider">Broker Server Host</label>
              <input
                v-model="settingsData.mqttBroker"
                type="text"
                required
                class="bg-white/40 border border-primary/20 rounded-2xl px-4 py-3 text-xs text-[#2C3E50] focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200 font-mono font-semibold"
              >
            </div>
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-slate-500 font-extrabold uppercase tracking-wider">Broker Port</label>
              <input
                v-model="settingsData.mqttPort"
                type="text"
                required
                class="bg-white/40 border border-primary/20 rounded-2xl px-4 py-3 text-xs text-[#2C3E50] focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200 font-mono font-semibold"
              >
            </div>
          </div>
        </div>

        <!-- Buzzer & LED Box -->
        <div class="pt-6 border-t border-primary/20 space-y-4">
          <h4 class="text-xs font-black text-[#2C3E50]/90 uppercase tracking-wider flex items-center gap-1 mb-4">
            <Volume2 class="w-4 h-4 text-amber-500" /> [3] Pengaturan Alarm & Intensitas Box Fisik
          </h4>
          <div class="grid grid-cols-3 md:grid-cols-2 gap-6">
            
            <!-- Volume Buzzer -->
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-slate-500 font-extrabold uppercase tracking-wider">Volume Buzzer ({{ settingsData.buzzerVolume }}%)</label>
              <div class="flex items-center h-11 px-1">
                <input
                  v-model.number="settingsData.buzzerVolume"
                  type="range" min="0" max="100"
                  class="w-full accent-primary h-2 bg-primary/25 border border-primary/20 rounded-lg cursor-pointer focus:outline-none"
                >
              </div>
            </div>

            <!-- Durasi Bunyi -->
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-slate-500 font-extrabold uppercase tracking-wider">Durasi Maksimal Bunyi Alarm</label>
              <select
                v-model="settingsData.alarmDuration"
                class="bg-white/40 border border-primary/20 rounded-2xl px-4 py-3 text-xs text-[#2C3E50] focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200 font-extrabold"
              >
                <option value="2" class="bg-white/90">2 Menit</option>
                <option value="5" class="bg-white/90">5 Menit (Default)</option>
                <option value="10" class="bg-white/90">10 Menit</option>
                <option value="15" class="bg-white/90">15 Menit</option>
              </select>
            </div>
          </div>
        </div>

        <!-- Submit Settings -->
        <div class="pt-6 border-t border-primary/20 flex flex-col sm:flex-row justify-between items-center gap-4">
          <p class="text-[9px] text-slate-500/80 leading-relaxed max-w-md font-bold">
            *Menyimpan perubahan akan memaksa ESP32 melakukan reboot ringan untuk menerapkan koneksi Wi-Fi baru.
          </p>
          <button
            type="submit"
            class="bg-primary hover:bg-primary/85 text-blue-900 font-extrabold text-xs py-3.5 px-6 rounded-2xl flex items-center gap-2 transition-all border border-primary/40 shadow-sm active:scale-[0.98] w-full sm:w-auto justify-center"
          >
            <Save class="w-4 h-4" /> Sinkronkan Perangkat
          </button>
        </div>
      </form>
    </div>
  </main>
</template>
