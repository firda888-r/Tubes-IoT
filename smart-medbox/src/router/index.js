import { createRouter, createWebHistory } from 'vue-router'
import { authState } from '../store'
import DashboardView from '../views/DashboardView.vue'
import HistoryView from '../views/HistoryView.vue'
import CameraView from '../views/CameraView.vue'
import ProfileView from '../views/ProfileView.vue'
import SettingsView from '../views/SettingsView.vue'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import MultiAngleCapture from '../views/MultiAngleCapture.vue'

const routes = [
  // Auth routes (guest only)
  { path: '/login', name: 'login', component: LoginView, meta: { title: 'Masuk', guest: true } },
  { path: '/register', name: 'register', component: RegisterView, meta: { title: 'Daftar', guest: true } },

  // Protected routes
  { path: '/', name: 'dashboard', component: DashboardView, meta: { title: 'Dashboard Pemantauan', requiresAuth: true } },
  { path: '/history', name: 'history', component: HistoryView, meta: { title: 'Riwayat Konsumsi Obat', requiresAuth: true } },
  { path: '/camera', name: 'camera', component: CameraView, meta: { title: 'ESP32-CAM Monitoring', requiresAuth: true } },
  { path: '/profile', name: 'profile', component: ProfileView, meta: { title: 'Profil Saya', requiresAuth: true } },
  { path: '/settings', name: 'settings', component: SettingsView, meta: { title: 'Pengaturan Box', requiresAuth: true } },
  { path: '/verification', name: 'verification', component: MultiAngleCapture, meta: { title: 'Verifikasi Wajah', requiresAuth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Navigation Guard
router.beforeEach((to, from, next) => {
  if (to.meta.requiresAuth && !authState.isLoggedIn) {
    next('/login')
  } else if (to.meta.guest && authState.isLoggedIn) {
    next('/')
  } else {
    next()
  }
})

export default router

