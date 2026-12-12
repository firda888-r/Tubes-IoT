<script setup>
import { computed } from 'vue'
import { Camera, Activity, ShieldAlert, UserCheck, Save, Phone } from 'lucide-vue-next'
import { profileData, countryCodes, showToast, saveProfile } from '../store'

function handleSubmit() {
  saveProfile()
}

const emergencyTelLink = computed(() => {
  const cleanNumber = profileData.emergencyNumber.replace(/[^0-9]/g, '')
  return `tel:${profileData.emergencyCode}${cleanNumber}`
})
</script>

<template>
  <main class="max-w-4xl mx-auto p-4 lg:p-8 w-full">
    <div class="glass-card rounded-3xl p-6 lg:p-8 shadow-sm">

      <!-- Profile Header -->
      <div class="flex flex-col md:flex-row items-center gap-6 pb-6 border-b border-slate-150 mb-8">
        <div class="relative group">
          <img
            src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=200&q=80"
            alt="Profile Photo"
            class="w-24 h-24 rounded-3xl object-cover border border-slate-200 shadow-md"
          >
          <div class="absolute inset-0 bg-white/70 rounded-3xl opacity-0 group-hover:opacity-100 flex items-center justify-center transition duration-200 cursor-pointer border border-slate-200/50">
            <Camera class="w-5 h-5 text-slate-700" />
          </div>
        </div>
        <div class="text-center md:text-left flex-1">
          <h3 class="text-lg font-black text-slate-800 leading-none mb-1.5">{{ profileData.fullName }}</h3>
          <p class="text-xs text-blue-500 font-extrabold font-mono tracking-wider uppercase">{{ profileData.role }}</p>
          <p class="text-xs text-slate-400 mt-2 font-medium">Terdaftar sejak: 13 Mei 2026 • ID Akun: <span class="font-bold text-slate-500">#MED-9922</span></p>
        </div>
        <div class="flex items-center gap-2 bg-secondary/25 border border-secondary/50 px-4 py-2 rounded-2xl text-xs text-slate-700 font-extrabold shadow-sm">
          <UserCheck class="w-4 h-4 text-slate-700 animate-pulse" /> Akses Terverifikasi
        </div>
      </div>

      <!-- Form Edit Profil -->
      <form @submit.prevent="handleSubmit" class="space-y-6">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
          <!-- Nama Lengkap -->
          <div class="flex flex-col gap-2">
            <label class="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Nama Lengkap Admin</label>
            <input
              v-model="profileData.fullName"
              type="text"
              required
              class="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs text-slate-800 focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200"
            >
          </div>

          <!-- No Handphone dengan Kode Negara -->
          <div class="flex flex-col gap-2">
            <label class="text-[10px] text-slate-400 font-bold uppercase tracking-wider">No. Handphone WhatsApp</label>
            <div class="flex gap-2">
              <select
                v-model="profileData.phoneCode"
                class="country-code-select flex-shrink-0"
              >
                <option v-for="cc in countryCodes" :key="cc.code" :value="cc.code">
                  {{ cc.flag }} {{ cc.code }}
                </option>
              </select>
              <input
                v-model="profileData.phoneNumber"
                type="text"
                required
                placeholder="812-3456-7890"
                class="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs text-slate-800 focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200 flex-1 min-w-0"
              >
            </div>
          </div>

          <!-- E-mail -->
          <div class="flex flex-col gap-2">
            <label class="text-[10px] text-slate-400 font-bold uppercase tracking-wider">E-mail Notifikasi</label>
            <input
              v-model="profileData.email"
              type="email"
              required
              class="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs text-slate-800 focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200"
            >
          </div>

          <!-- Level Hak Akses -->
          <div class="flex flex-col gap-2">
            <label class="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Peran Pengguna</label>
            <input
              :value="profileData.role"
              type="text"
              disabled
              class="bg-white/40 border border-primary/20 text-slate-400 rounded-2xl px-4 py-3 text-xs focus:outline-none cursor-not-allowed font-bold"
            >
          </div>
        </div>

        <!-- Seksi Lansia Terpantau -->
        <div class="pt-6 border-t border-slate-150">
          <h4 class="text-xs font-bold text-slate-700 uppercase tracking-wider mb-4 flex items-center gap-2">
            <Activity class="w-4 h-4 text-emerald-500 animate-pulse" /> Pasien dalam Pengawasan (Lansia)
          </h4>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Nama Pasien</label>
              <input
                v-model="profileData.patientName"
                type="text"
                required
                class="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs text-slate-800 focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200"
              >
            </div>
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Umur Pasien</label>
              <input
                v-model="profileData.patientAge"
                type="text"
                required
                class="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs text-slate-800 focus:ring-2 focus:ring-primary/45 focus:border-primary/80 focus:outline-none transition-all duration-200"
              >
            </div>
          </div>
        </div>

        <!-- Kontak Darurat -->
        <div class="pt-6 border-t border-slate-150">
          <h4 class="text-xs font-bold text-rose-600 uppercase tracking-wider mb-4 flex items-center gap-2">
            <ShieldAlert class="w-4 h-4" /> Kontak Darurat Rumah Sakit/Puskesmas
          </h4>
          <div class="space-y-4">
            <!-- Nomor Darurat dengan Kode Negara -->
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-rose-500 font-bold uppercase tracking-wider">Nomor Telepon Darurat</label>
              <div class="flex gap-2 items-center">
                <select
                  v-model="profileData.emergencyCode"
                  class="country-code-select flex-shrink-0 !border-rose-200 focus:!border-rose-400 focus:!ring-rose-200"
                >
                  <option v-for="cc in countryCodes" :key="'em-'+cc.code" :value="cc.code">
                    {{ cc.flag }} {{ cc.code }}
                  </option>
                </select>
                <input
                  v-model="profileData.emergencyNumber"
                  type="text"
                  required
                  placeholder="811-9988-7766"
                  class="bg-rose-50/50 border border-rose-200 rounded-2xl px-4 py-3 text-xs text-rose-800 focus:ring-2 focus:ring-rose-400/45 focus:border-rose-400 focus:outline-none transition-all duration-200 flex-1 min-w-0"
                >
              </div>
            </div>

            <!-- Label Darurat -->
            <div class="flex flex-col gap-2">
              <label class="text-[10px] text-rose-500 font-bold uppercase tracking-wider">Keterangan (Nama Instansi)</label>
              <input
                v-model="profileData.emergencyLabel"
                type="text"
                required
                placeholder="Puskesmas Terdekat"
                class="bg-rose-50/50 border border-rose-200 rounded-2xl px-4 py-3 text-xs text-rose-800 focus:ring-2 focus:ring-rose-400/45 focus:border-rose-400 focus:outline-none transition-all duration-200"
              >
            </div>

            <!-- Tombol Hubungi Sekarang -->
            <div class="flex flex-col sm:flex-row items-start sm:items-center gap-3 pt-2">
              <a
                :href="emergencyTelLink"
                class="emergency-call-btn"
              >
                <Phone class="w-4 h-4" />
                Hubungi Sekarang
              </a>
              <span class="text-[10px] text-slate-400 font-medium">
                Akan memanggil <span class="font-bold text-rose-500">{{ profileData.emergencyCode }} {{ profileData.emergencyNumber }}</span>
                ({{ profileData.emergencyLabel }})
              </span>
            </div>

            <p class="text-[9px] text-slate-400 mt-1 font-bold">
              *Kontak ini akan secara otomatis ditampilkan di layar LCD atau dihubungi via gateway jika obat terlewat selama 3 jam berturut-turut.
            </p>
          </div>
        </div>

        <!-- Submit Profil -->
        <div class="pt-6 border-t border-slate-150 flex justify-end">
          <button
            type="submit"
            class="bg-primary hover:bg-primary/85 text-blue-900 font-extrabold text-xs py-3.5 px-6 rounded-2xl flex items-center gap-2 transition-all border border-primary/40 shadow-sm active:scale-[0.98]"
          >
            <Save class="w-4 h-4" /> Simpan Perubahan Profil
          </button>
        </div>
      </form>
    </div>
  </main>
</template>
