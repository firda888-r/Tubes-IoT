<script setup>
import { ref, inject, onMounted, onUnmounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Menu, ChevronDown, User, Settings, LogOut, ChevronsLeft, ChevronsRight, Sun, Moon } from 'lucide-vue-next'
import { profileData, showToast, logout, isDarkMode, toggleTheme } from '../store'

const route = useRoute()
const router = useRouter()
const toggleSidebar = inject('toggleSidebar')
const isCollapsed = inject('isCollapsed')
const toggleCollapse = inject('toggleCollapse')

const currentTime = ref('--:--:-- WIB')
const dropdownOpen = ref(false)
let timerInterval = null

const navbarTitle = computed(() => {
  return route.meta?.title || 'Pemantauan'
})

function toggleDropdown(e) {
  e.stopPropagation()
  dropdownOpen.value = !dropdownOpen.value
}

function closeDropdown() {
  dropdownOpen.value = false
}

function handleLogout() {
  dropdownOpen.value = false
  logout()
  router.push('/login')
}

onMounted(() => {
  timerInterval = setInterval(() => {
    const now = new Date()
    currentTime.value = `Update jam: ${now.toLocaleTimeString('id-ID')} WIB`
  }, 1000)

  document.addEventListener('click', closeDropdown)
})

onUnmounted(() => {
  if (timerInterval) clearInterval(timerInterval)
  document.removeEventListener('click', closeDropdown)
})
</script>

<template>
  <header
    :class="[
      'fixed top-0 right-0 z-50 panel-theme border-b border-borderline px-4 lg:px-8 h-20 flex items-center transition-all duration-300 ease-in-out',
      isCollapsed ? 'left-0 md:left-20 w-full md:w-[calc(100%-5rem)]' : 'left-0 md:left-64 w-full md:w-[calc(100%-16rem)]'
    ]"
  >
    <div class="w-full flex items-center justify-between gap-4">
      <!-- Left navbar: Hamburger & Title -->
      <div class="flex items-center gap-3">
        <!-- Mobile hamburger menu -->
        <button
          @click="toggleSidebar"
          class="p-2.5 rounded-2xl bg-card text-textmuted hover:text-textmain hover:bg-borderline transition border border-borderline md:hidden shadow-sm"
        >
          <Menu class="w-4 h-4" />
        </button>

        <!-- Desktop collapsible toggle -->
        <button
          @click="toggleCollapse"
          class="hidden md:flex p-2.5 rounded-2xl bg-card text-textmuted hover:text-textmain hover:bg-borderline transition shadow-sm border border-borderline hover:border-primary/45 group active:scale-95 duration-150"
          :title="isCollapsed ? 'Expand Sidebar' : 'Collapse Sidebar'"
        >
          <component
            :is="isCollapsed ? ChevronsRight : ChevronsLeft"
            class="w-4 h-4 text-textmuted group-hover:text-primary transition-colors"
          />
        </button>

        <div>
          <h2 class="text-sm font-black text-textmain tracking-tight leading-none mb-1">{{ navbarTitle }}</h2>
          <p class="text-[9px] text-textmuted font-mono hidden sm:block font-bold">{{ currentTime }}</p>
        </div>
      </div>

      <!-- Right navbar: Telemetri Badges & Profile Dropdown -->
      <div class="flex items-center gap-4">
        <!-- Status badges desktop -->
        <div class="hidden lg:flex items-center gap-2 text-[10px] font-mono">
          <div class="flex items-center gap-1.5 bg-card border border-borderline px-3 py-2 rounded-2xl text-textmuted shadow-sm">
            <span class="w-1.5 h-1.5 rounded-full bg-success-text animate-pulse"></span>
            <span class="font-bold">ESP32 Box: <span class="text-success-text">Online</span></span>
          </div>
          <div class="flex items-center gap-1.5 bg-card border border-borderline px-3 py-2 rounded-2xl text-textmuted shadow-sm">
            <span class="w-1.5 h-1.5 rounded-full bg-primary animate-pulse"></span>
            <span class="font-bold">MQTT Broker: <span class="text-primary">Connected</span></span>
          </div>
        </div>

        <!-- Theme Toggle Button -->
        <button
          @click="toggleTheme()"
          class="p-2.5 rounded-2xl bg-card border border-borderline text-textmuted hover:text-primary hover:border-primary/45 transition-all duration-200 shadow-sm active:scale-95"
          :title="isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'"
        >
          <Sun v-if="isDarkMode" class="w-4 h-4" />
          <Moon v-else class="w-4 h-4" />
        </button>

        <!-- USER PROFILE MODULE -->
        <div class="relative">
          <button
            @click="toggleDropdown"
            class="flex items-center gap-2.5 p-1.5 rounded-2xl bg-card border border-borderline hover:bg-borderline transition shadow-sm"
          >
            <img
              src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=150&q=80"
              alt="User Avatar"
              class="w-7 h-7 rounded-xl object-cover border border-borderline shadow-sm"
            >
            <div class="text-left hidden sm:block pr-1">
              <span class="text-xs font-black text-textmain block leading-none mb-0.5">{{ profileData.fullName }}</span>
              <span class="text-[9px] text-textmuted font-bold uppercase tracking-wider font-mono">{{ profileData.role }}</span>
            </div>
            <ChevronDown class="w-3.5 h-3.5 text-textmuted hidden sm:block" />
          </button>

          <!-- Dropdown Menu -->
          <div
            v-show="dropdownOpen"
            class="absolute right-0 mt-2 w-48 bg-card/95 backdrop-blur-xl border border-borderline rounded-2xl shadow-xl p-2 z-50 text-xs animate-slide-in"
          >
            <div class="px-3 py-2 border-b border-borderline text-[9px] text-textmuted font-black uppercase tracking-wider">Menu Akun</div>
            <button
              @click="dropdownOpen = false; router.push('/profile')"
              class="w-full text-left px-3 py-2 rounded-xl hover:bg-borderline hover:text-textmain flex items-center gap-2 text-textmuted transition"
            >
              <User class="w-3.5 h-3.5 text-textmuted" /> Profil Saya
            </button>
            <button
              @click="handleLogout"
              class="w-full text-left px-3 py-2 rounded-xl hover:bg-error-bg flex items-center gap-2 text-error-text transition mt-1 font-bold"
            >
              <LogOut class="w-3.5 h-3.5" /> Keluar
            </button>
          </div>
        </div>
      </div>
    </div>
  </header>
</template>

