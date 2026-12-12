<script setup>
import { ref, provide, computed } from 'vue'
import { useRoute } from 'vue-router'
import Sidebar from './components/Sidebar.vue'
import Navbar from './components/Navbar.vue'
import ToastContainer from './components/ToastContainer.vue'
import { authState } from './store'

const route = useRoute()
const sidebarOpen = ref(false)
const isCollapsed = ref(false)

const isAuthPage = computed(() => {
  return route.name === 'login' || route.name === 'register'
})

function toggleSidebar() {
  sidebarOpen.value = !sidebarOpen.value
}

function closeSidebar() {
  sidebarOpen.value = false
}

function toggleCollapse() {
  isCollapsed.value = !isCollapsed.value
}

provide('sidebarOpen', sidebarOpen)
provide('toggleSidebar', toggleSidebar)
provide('closeSidebar', closeSidebar)
provide('isCollapsed', isCollapsed)
provide('toggleCollapse', toggleCollapse)
</script>

<template>
  <!-- TOAST NOTIFICATION CONTAINER -->
  <ToastContainer />

  <!-- AUTH LAYOUT (full-screen, no sidebar/navbar) -->
  <div v-if="isAuthPage || !authState.isLoggedIn" class="min-h-screen">
    <router-view v-slot="{ Component }">
      <transition name="page" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>
  </div>

  <!-- MAIN APP LAYOUT (with sidebar/navbar) -->
  <div v-else class="flex min-h-screen bg-transparent text-textmain font-sans selection:bg-primary selection:text-slate-900 relative overflow-x-hidden">
    <!-- LEFT SIDEBAR -->
    <Sidebar />

    <!-- MAIN CONTAINER (Right Side) -->
    <div
      :class="[
        'flex-grow flex flex-col min-h-screen overflow-x-hidden transition-all duration-300 ease-in-out pt-20',
        isCollapsed ? 'md:ml-20' : 'md:ml-64'
      ]"
    >
      <!-- TOP NAVBAR -->
      <Navbar />

      <!-- CONTENT -->
      <main class="flex-grow">
        <router-view v-slot="{ Component }">
          <transition name="page" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>

      <!-- FOOTER -->
      <footer class="border-t border-borderline mt-auto py-6 text-center text-[11px] text-textmuted font-medium bg-sidebar/50 backdrop-blur-md w-full">
        <div class="max-w-7xl mx-auto px-4">
          <p>© 2026 Smart Medicine Box - Platform Interaktif untuk IoT Kesehatan Keluarga.</p>
        </div>
      </footer>
    </div>
  </div>
</template>
