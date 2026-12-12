<script setup>
import { toasts } from '../store'

function toastBgClass(type) {
  if (type === 'success') return 'bg-emerald-50 text-emerald-800 border-emerald-200'
  if (type === 'warning') return 'bg-amber-50 text-amber-800 border-amber-200'
  if (type === 'error') return 'bg-rose-50 text-rose-800 border-rose-200'
  return 'bg-blue-50 text-blue-800 border-blue-200'
}
</script>

<template>
  <div class="fixed top-5 right-5 z-50 flex flex-col gap-2 pointer-events-none">
    <transition-group name="toast">
      <div
        v-for="toast in toasts"
        :key="toast.id"
        :class="[
          'flex items-center gap-3 px-5 py-3.5 rounded-xl border shadow-xl text-sm font-medium backdrop-blur-md pointer-events-auto',
          toastBgClass(toast.type),
          toast.leaving ? 'opacity-0 -translate-y-2.5 transition-all duration-300' : 'animate-slide-in'
        ]"
      >
        <span class="w-2 h-2 rounded-full bg-current animate-ping"></span>
        <span>{{ toast.message }}</span>
      </div>
    </transition-group>
  </div>
</template>
