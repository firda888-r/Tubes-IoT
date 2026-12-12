<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Heart, Mail, Lock, UserPlus, Loader2, User, Phone, Activity, ShieldAlert, HeartPulse } from 'lucide-vue-next'
import { register, countryCodes } from '../store'

const router = useRouter()

// Data Akun & Personal
const fullName = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const role = ref('Keluarga (Admin)')
const phoneCode = ref('+62')
const phoneNumber = ref('')

// Data Pasien & Darurat
const patientName = ref('')
const patientAge = ref('')
const emergencyCode = ref('+62')
const emergencyNumber = ref('')
const emergencyLabel = ref('')

const isLoading = ref(false)
const showPassword = ref(false)
const passwordError = ref('')

function validatePasswords() {
  if (password.value && confirmPassword.value && password.value !== confirmPassword.value) {
    passwordError.value = 'Kata sandi tidak cocok!'
  } else {
    passwordError.value = ''
  }
}

async function handleRegister() {
  if (!fullName.value || !email.value || !password.value || !confirmPassword.value) return
  if (password.value !== confirmPassword.value) {
    passwordError.value = 'Kata sandi tidak cocok!'
    return
  }
  if (password.value.length < 6) {
    passwordError.value = 'Kata sandi minimal 6 karakter!'
    return
  }

  isLoading.value = true
  await new Promise(r => setTimeout(r, 1000))

  const userData = {
    fullName: fullName.value,
    email: email.value,
    password: password.value,
    role: role.value,
    phoneCode: phoneCode.value,
    phoneNumber: phoneNumber.value,
    patientName: patientName.value,
    patientAge: patientAge.value,
    emergencyCode: emergencyCode.value,
    emergencyNumber: emergencyNumber.value,
    emergencyLabel: emergencyLabel.value
  }

  const success = await register(userData)
  isLoading.value = false

  if (success) {
    router.push('/login')
  }
}
</script>

<template>
  <div class="auth-page py-10">
    <!-- Decorative background orbs -->
    <div class="auth-orb auth-orb-1"></div>
    <div class="auth-orb auth-orb-2"></div>
    <div class="auth-orb auth-orb-3"></div>

    <div class="auth-container auth-container-wide">
      <!-- Logo & Branding -->
      <div class="text-center mb-8">
        <div class="inline-flex items-center justify-center w-16 h-16 bg-secondary/30 rounded-3xl mb-4 shadow-lg shadow-secondary/20 auth-logo-float">
          <Heart class="w-7 h-7 text-emerald-500 animate-pulse" />
        </div>
        <h1 class="text-xl font-black text-slate-800 tracking-tight">Smart MedBox</h1>
        <p class="text-[10px] text-slate-400 font-bold font-mono uppercase tracking-widest mt-1">Buat Akun Baru</p>
      </div>

      <!-- Register Card -->
      <div class="auth-card">
        <div class="text-center mb-6 border-b border-slate-100 pb-4">
          <h2 class="text-base font-black text-slate-800">Daftar Akun</h2>
          <p class="text-[11px] text-slate-400 font-medium mt-1">Lengkapi data Anda dan pasien yang dipantau</p>
        </div>

        <form @submit.prevent="handleRegister" class="space-y-6">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
            <!-- Kolom 1: Akun & Pribadi -->
            <div class="space-y-4">
              <h3 class="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-2 mb-4">
                <User class="w-4 h-4 text-blue-500" /> Informasi Pribadi & Akun
              </h3>
              
              <!-- Full Name -->
              <div class="auth-field-group">
                <label class="auth-label">Nama Lengkap</label>
                <div class="auth-input-wrapper">
                  <User class="auth-input-icon" />
                  <input
                    v-model="fullName"
                    type="text"
                    required
                    placeholder="Masukkan nama lengkap"
                    class="auth-input"
                    autocomplete="name"
                  >
                </div>
              </div>

              <!-- Email -->
              <div class="auth-field-group">
                <label class="auth-label">Alamat Email</label>
                <div class="auth-input-wrapper">
                  <Mail class="auth-input-icon" />
                  <input
                    v-model="email"
                    type="email"
                    required
                    placeholder="contoh@email.com"
                    class="auth-input"
                    autocomplete="email"
                  >
                </div>
              </div>

              <!-- Role -->
              <div class="auth-field-group">
                <label class="auth-label">Peran Pengguna</label>
                <select v-model="role" class="auth-input !pl-4 cursor-pointer">
                  <option value="Keluarga (Admin)">Keluarga (Admin)</option>
                  <option value="Perawat">Perawat</option>
                  <option value="Lainnya">Lainnya</option>
                </select>
              </div>

              <!-- No Handphone -->
              <div class="auth-field-group">
                <label class="auth-label">No. Handphone WhatsApp</label>
                <div class="flex gap-2">
                  <select v-model="phoneCode" class="country-code-select flex-shrink-0 !py-[0.65rem]">
                    <option v-for="cc in countryCodes" :key="'ph-'+cc.code" :value="cc.code">
                      {{ cc.flag }} {{ cc.code }}
                    </option>
                  </select>
                  <input
                    v-model="phoneNumber"
                    type="text"
                    required
                    placeholder="812-3456-7890"
                    class="auth-input !pl-4 flex-1 min-w-0"
                  >
                </div>
              </div>

              <!-- Password -->
              <div class="auth-field-group">
                <label class="auth-label">Kata Sandi</label>
                <div class="auth-input-wrapper">
                  <Lock class="auth-input-icon" />
                  <input
                    v-model="password"
                    :type="showPassword ? 'text' : 'password'"
                    required
                    placeholder="Minimal 6 karakter"
                    class="auth-input"
                    autocomplete="new-password"
                    @input="validatePasswords"
                  >
                  <button
                    type="button"
                    @click="showPassword = !showPassword"
                    class="absolute right-3 top-1/2 -translate-y-1/2 text-[10px] text-slate-400 hover:text-blue-500 font-bold transition-colors"
                  >
                    {{ showPassword ? 'Sembunyikan' : 'Tampilkan' }}
                  </button>
                </div>
              </div>

              <!-- Confirm Password -->
              <div class="auth-field-group">
                <label class="auth-label">Konfirmasi Kata Sandi</label>
                <div class="auth-input-wrapper">
                  <Lock class="auth-input-icon" />
                  <input
                    v-model="confirmPassword"
                    :type="showPassword ? 'text' : 'password'"
                    required
                    placeholder="Ulangi kata sandi"
                    class="auth-input"
                    autocomplete="new-password"
                    @input="validatePasswords"
                  >
                </div>
                <p v-if="passwordError" class="text-[10px] text-rose-500 font-bold mt-1.5 ml-1">
                  ⚠️ {{ passwordError }}
                </p>
              </div>
            </div>

            <!-- Kolom 2: Pasien & Darurat -->
            <div class="space-y-4">
              <h3 class="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-2 mb-4">
                <Activity class="w-4 h-4 text-emerald-500" /> Pasien & Kontak Darurat
              </h3>

              <!-- Patient Name -->
              <div class="auth-field-group">
                <label class="auth-label">Nama Pasien Terpantau</label>
                <div class="auth-input-wrapper">
                  <HeartPulse class="auth-input-icon" />
                  <input
                    v-model="patientName"
                    type="text"
                    required
                    placeholder="Nama lengkap pasien/lansia"
                    class="auth-input"
                  >
                </div>
              </div>

              <!-- Patient Age -->
              <div class="auth-field-group">
                <label class="auth-label">Umur Pasien</label>
                <input
                  v-model="patientAge"
                  type="text"
                  required
                  placeholder="Misal: 72 Tahun"
                  class="auth-input !pl-4"
                >
              </div>

              <div class="mt-8 mb-4 border-t border-slate-100 pt-4">
                <h4 class="text-[10px] font-bold text-rose-500 uppercase tracking-wider flex items-center gap-1.5">
                  <ShieldAlert class="w-3.5 h-3.5" /> Peringatan Darurat
                </h4>
                <p class="text-[9px] text-slate-400 mt-1 mb-3">Kontak ini akan dihubungi jika jadwal obat terlewat lama.</p>
              </div>

              <!-- Emergency Number -->
              <div class="auth-field-group">
                <label class="auth-label !text-rose-500">Nomor Telepon Darurat</label>
                <div class="flex gap-2">
                  <select v-model="emergencyCode" class="country-code-select flex-shrink-0 !py-[0.65rem] !border-rose-200 focus:!border-rose-400">
                    <option v-for="cc in countryCodes" :key="'em-'+cc.code" :value="cc.code">
                      {{ cc.flag }} {{ cc.code }}
                    </option>
                  </select>
                  <input
                    v-model="emergencyNumber"
                    type="text"
                    required
                    placeholder="811-9988-7766"
                    class="auth-input !pl-4 flex-1 min-w-0 !border-rose-200 focus:!border-rose-400 focus:!ring-rose-200"
                  >
                </div>
              </div>

              <!-- Emergency Label -->
              <div class="auth-field-group">
                <label class="auth-label !text-rose-500">Keterangan (Nama Instansi/Keluarga)</label>
                <input
                  v-model="emergencyLabel"
                  type="text"
                  required
                  placeholder="Misal: Puskesmas Terdekat / Dokter Budi"
                  class="auth-input !pl-4 !border-rose-200 focus:!border-rose-400"
                >
              </div>
            </div>
          </div>

          <!-- Submit Button -->
          <div class="pt-6 border-t border-slate-100 mt-6">
            <button
              type="submit"
              :disabled="isLoading || !!passwordError"
              class="auth-submit-btn !bg-secondary hover:!bg-secondary/85 !text-emerald-900 !py-4 !text-sm"
            >
              <Loader2 v-if="isLoading" class="w-5 h-5 animate-spin" />
              <UserPlus v-else class="w-5 h-5" />
              {{ isLoading ? 'Mendaftarkan...' : 'Selesaikan Pendaftaran Akun' }}
            </button>
          </div>
        </form>

        <!-- Login Link -->
        <div class="text-center mt-6">
          <p class="text-[11px] text-slate-400 font-medium">
            Sudah punya akun?
            <router-link to="/login" class="text-blue-500 font-extrabold hover:text-blue-600 transition-colors ml-1">
              Masuk di Sini
            </router-link>
          </p>
        </div>
      </div>

      <!-- Footer -->
      <p class="text-center text-[9px] text-slate-400 mt-6 font-mono">
        © 2026 Smart Medicine Box — IoT Kesehatan Keluarga
      </p>
    </div>
  </div>
</template>
