<template>
  <div class="toast-stack">
    <div v-for="item in state.toasts" :key="item.id" class="toast-item" :class="item.type">
      <div class="toast-title">{{ item.title }}</div>
      <div v-if="item.detail" class="toast-detail">{{ item.detail }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { state } from '@/stores/appState'
</script>

<style scoped>
.toast-stack {
  position: fixed;
  right: 18px;
  bottom: 18px;
  z-index: 1000;
  display: flex;
  flex-direction: column;
  gap: 8px;
  pointer-events: none;
}
@keyframes toast-in {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
.toast-item {
  min-width: 220px;
  max-width: 360px;
  padding: 10px 14px;
  border-radius: 10px;
  background: var(--bg-card);
  border: 1px solid var(--border-strong);
  box-shadow: var(--shadow);
  pointer-events: auto;
  animation: toast-in 0.16s ease-out;
}
.toast-item.success {
  border-left: 3px solid var(--success);
}
.toast-item.error {
  border-left: 3px solid var(--danger);
}
.toast-item.info {
  border-left: 3px solid var(--accent);
}
.toast-title {
  font-weight: 600;
  font-size: 13px;
}
.toast-detail {
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-secondary);
  word-break: break-all;
}
</style>
