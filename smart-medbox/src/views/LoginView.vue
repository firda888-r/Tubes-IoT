<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Heart, Mail, Lock, LogIn, Loader2 } from 'lucide-vue-next'
import { login } from '../store'

const router = useRouter()
const email = ref('')
const password = ref('')
const isLoading = ref(false)
const showPassword = ref(false)

async function handleLogin() {
  if (!email.value || !password.value) return
  isLoading.value = true

  // Simulate network delay
  await new Promise(r => setTimeout(r, 800))

  const success = await login(email.value, password.value)
  isLoading.value = false

  if (success) {
    router.push('/')
  }
}
</script>

<template>
  <div class="auth-page">
    <!-- Decorative background orbs -->
    <div class="auth-orb auth-orb-1"></div>
    <div class="auth-orb auth-orb-2"></div>
    <div class="auth-orb auth-orb-3"></div>

    <div class="auth-container">
      <!-- Logo & Branding -->
      <div class="text-center mb-8">
        <div class="inline-flex items-center justify-center w-16 h-16 bg-primary/30 rounded-3xl mb-4 shadow-lg shadow-primary/20 auth-logo-float">
          <Heart class="w-7 h-7 text-blue-500 animate-pulse" />
        </div>
        <h1 class="text-xl font-black text-slate-800 tracking-tight">Smart MedBox</h1>
        <p class="text-[10px] text-slate-400 font-bold font-mono uppercase tracking-widest mt-1">Family Care IoT Platform</p>
      </div>

      <!-- Login Card -->
      <div class="auth-card">
        <div class="text-center mb-6">
          <h2 class="text-base font-black text-slate-800">Selamat Datang Kembali</h2>
          <p class="text-[11px] text-slate-400 font-medium mt-1">Masuk ke akun Anda untuk melanjutkan</p>
        </div>

        <form @submit.prevent="handleLogin" class="space-y-5">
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

          <!-- Password -->
          <div class="auth-field-group">
            <label class="auth-label">Kata Sandi</label>
            <div class="auth-input-wrapper">
              <Lock class="auth-input-icon" />
              <input
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                required
                placeholder="Masukkan kata sandi"
                class="auth-input"
                autocomplete="current-password"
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

          <!-- Submit Button -->
          <button
            type="submit"
            :disabled="isLoading"
            class="auth-submit-btn"
          >
            <Loader2 v-if="isLoading" class="w-4 h-4 animate-spin" />
            <LogIn v-else class="w-4 h-4" />
            {{ isLoading ? 'Memproses...' : 'Masuk ke Akun' }}
          </button>
        </form>

        <!-- Register Link -->
        <div class="text-center mt-6 pt-5 border-t border-slate-100">
          <p class="text-[11px] text-slate-400 font-medium">
            Belum punya akun?
            <router-link to="/register" class="text-blue-500 font-extrabold hover:text-blue-600 transition-colors ml-1">
              Daftar Sekarang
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
