<script setup>
import { inject } from 'vue'
import { useRoute } from 'vue-router'
import {
  Heart, X, Monitor, ClipboardList, Camera, User, Settings,
  Wifi, Database, ScanFace
} from 'lucide-vue-next'

const route = useRoute()
const sidebarOpen = inject('sidebarOpen')
const closeSidebar = inject('closeSidebar')
const isCollapsed = inject('isCollapsed')

const mainMenuItems = [
  { name: 'dashboard', label: 'Dashboard Monitor', icon: Monitor, route: '/' },
  { name: 'history', label: 'Riwayat Konsumsi', icon: ClipboardList, route: '/history' },
  { name: 'camera', label: 'Monitoring Obat', icon: Camera, route: '/camera' },
  { name: 'verification', label: 'Verifikasi Wajah', icon: ScanFace, route: '/verification' },
]

const settingsMenuItems = [
  { name: 'settings', label: 'Pengaturan', icon: Settings, route: '/settings' },
]

function isActive(routeName) {
  return route.name === routeName
}

function handleNavClick() {
  closeSidebar()
}
</script>

<template>
  <!-- Mobile overlay -->
  <div
    v-if="sidebarOpen"
    class="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 md:hidden"
    @click="closeSidebar"
  ></div>

  <aside
    :class="[
      'fixed inset-y-0 left-0 z-50 panel-theme border-r border-borderline flex flex-col justify-between transform transition-all duration-300 ease-in-out md:translate-x-0 h-screen md:z-40',
      sidebarOpen ? 'translate-x-0' : '-translate-x-full',
      isCollapsed ? 'md:w-20 w-64' : 'w-64'
    ]"
  >
    <div class="flex flex-col flex-grow overflow-y-auto overflow-x-hidden">
      <!-- Sidebar Header -->
      <div
        :class="[
          'flex items-center border-b border-borderline h-20 flex-shrink-0 transition-all duration-300',
          isCollapsed ? 'px-2 justify-center' : 'px-6 justify-between'
        ]"
      >
        <div class="flex items-center gap-3 overflow-hidden">
          <div class="bg-primary/20 text-primary p-2.5 rounded-2xl shadow-sm flex-shrink-0">
            <Heart class="w-4 h-4 animate-pulse text-primary" />
          </div>
          <div v-show="!isCollapsed" class="transition-opacity duration-300 whitespace-nowrap overflow-hidden">
            <h1 class="text-xs font-black text-textmain tracking-wider uppercase">Smart MedBox</h1>
            <p class="text-[9px] text-textmuted font-bold font-mono">FAMILY CARE IoT</p>
          </div>
        </div>
        <!-- Close button (Mobile) -->
        <button
          @click="closeSidebar"
          class="p-2 rounded-xl bg-card text-textmuted hover:text-textmain md:hidden flex-shrink-0"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Sidebar Navigation -->
      <nav class="p-4 space-y-1.5 flex-grow">
        <span v-show="!isCollapsed" class="text-[9px] font-bold text-textmuted tracking-wider uppercase block px-3 mb-2 whitespace-nowrap overflow-hidden">Menu Utama</span>

        <router-link
          v-for="item in mainMenuItems"
          :key="item.name"
          :to="item.route"
          @click="handleNavClick"
          :class="[
            'w-full flex items-center rounded-xl text-xs font-bold transition-all duration-150',
            isCollapsed ? 'justify-center p-2.5' : 'gap-3 px-3.5 py-2.5',
            isActive(item.name)
              ? 'bg-primary/10 text-primary border border-primary/30 active-menu-glow'
              : 'text-textmuted hover:text-textmain hover:bg-card'
          ]"
          :title="isCollapsed ? item.label : ''"
        >
          <component :is="item.icon" class="w-4 h-4 flex-shrink-0" />
          <span v-show="!isCollapsed" class="transition-opacity duration-300 whitespace-nowrap overflow-hidden">{{ item.label }}</span>
        </router-link>

        <router-link
          v-for="item in settingsMenuItems"
          :key="item.name"
          :to="item.route"
          @click="handleNavClick"
          :class="[
            'w-full flex items-center rounded-xl text-xs font-bold transition-all duration-150',
            isCollapsed ? 'justify-center p-2.5' : 'gap-3 px-3.5 py-2.5',
            isActive(item.name)
              ? 'bg-primary/10 text-primary border border-primary/30 active-menu-glow'
              : 'text-textmuted hover:text-textmain hover:bg-card'
          ]"
          :title="isCollapsed ? item.label : ''"
        >
          <component :is="item.icon" class="w-4 h-4 flex-shrink-0" />
          <span v-show="!isCollapsed" class="transition-opacity duration-300 whitespace-nowrap overflow-hidden">{{ item.label }}</span>
        </router-link>
      </nav>
    </div>

    <!-- Connectivity Info at Bottom -->
    <div class="p-4 border-t border-borderline flex-shrink-0">
      <div v-show="!isCollapsed" class="bg-card border border-borderline rounded-2xl p-3.5 text-[11px] space-y-2">
        <div class="flex items-center justify-between text-textmuted">
          <span class="flex items-center gap-1.5 font-medium">
            <Wifi class="w-3.5 h-3.5 text-primary" /> Wi-Fi AP
          </span>
          <span class="font-extrabold text-primary">Connected</span>
        </div>
      </div>

      <div v-show="isCollapsed" class="flex flex-col items-center gap-4 py-3 bg-card border border-borderline rounded-xl">
        <div class="relative group" title="Wi-Fi AP: Connected">
          <Wifi class="w-4 h-4 text-primary animate-pulse" />
          <span class="absolute left-full ml-2 px-2.5 py-1 bg-card border border-borderline rounded-lg text-[9px] text-textmain shadow-lg opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-50 pointer-events-none">
            Wi-Fi Connected
          </span>
        </div>
      </div>

      <div v-show="!isCollapsed" class="mt-3 text-center text-[9px] text-textmuted font-mono whitespace-nowrap overflow-hidden">
        Smart MedBox © 2026
      </div>
      <div v-show="isCollapsed" class="mt-2 text-center text-[9px] text-textmuted font-mono whitespace-nowrap overflow-hidden">
        v1.0
      </div>
    </div>
  </aside>
</template>


