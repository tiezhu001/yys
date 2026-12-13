<template>
  <div class="app-shell">
    <TopBar :sidebar-collapsed="sidebarCollapsed" @toggle-sidebar="sidebarCollapsed = !sidebarCollapsed" />

    <div class="app-body">
      <TaskSidebar :collapsed="sidebarCollapsed" />

      <main class="main-stage">
        <div v-if="!state.initialized" class="boot-screen">
          <div class="boot-card card">
            <div class="boot-spinner" />
            <div class="boot-title">正在连接 OAS 本地服务...</div>
            <div class="boot-sub">首次启动会自动加载 OCR 引擎与脚本配置</div>
          </div>
        </div>

        <div v-else-if="!state.backendOnline" class="boot-screen">
          <div class="boot-card card">
            <div class="boot-title">无法连接到 OAS 后端服务</div>
            <div class="boot-sub">请确认本地 OAS 服务已启动后点击重试。</div>
            <button class="btn btn-primary" @click="bootstrapApp">重新连接</button>
          </div>
        </div>

        <HomeView v-else-if="state.selectedScript === 'Home'" />
        <OverviewView
          v-else-if="state.selectedTask === 'Overview'"
          :script-name="state.selectedScript"
        />
        <ArgsView
          v-else
          :script-name="state.selectedScript"
          :task-name="state.selectedTask"
        />
      </main>
    </div>

    <ToastContainer />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import TopBar from '@/components/TopBar.vue'
import TaskSidebar from '@/components/TaskSidebar.vue'
import HomeView from '@/components/HomeView.vue'
import OverviewView from '@/components/OverviewView.vue'
import ArgsView from '@/components/ArgsView.vue'
import ToastContainer from '@/components/ToastContainer.vue'
import { bootstrapApp, state } from '@/stores/appState'

const sidebarCollapsed = ref(false)

onMounted(() => {
  bootstrapApp()
})
</script>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  overflow: hidden;
}
.app-body {
  flex: 1;
  min-height: 0;
  display: flex;
  overflow: hidden;
}
.main-stage {
  flex: 1;
  min-width: 0;
  height: 100%;
  overflow: hidden;
  background: var(--bg-app);
}
.boot-screen {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.boot-card {
  padding: 30px 40px;
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
.boot-spinner {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  border: 2.5px solid var(--border-strong);
  border-top-color: var(--accent);
  animation: spin 0.8s linear infinite;
  margin-bottom: 4px;
}
.boot-title {
  font-size: 16px;
  font-weight: 700;
}
.boot-sub {
  color: var(--text-secondary);
  font-size: 13px;
}
</style>
