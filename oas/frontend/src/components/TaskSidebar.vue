<template>
  <aside class="sidebar" :class="{ collapsed }">
    <template v-if="state.selectedScript === 'Home'">
      <div class="sidebar-top-home">
        <div class="section-caption">工作台</div>
        <div class="home-nav-list">
          <button
            v-for="item in homeItems"
            :key="item.key"
            class="nav-item"
            :class="{ active: state.homeTab === item.key }"
            @click="selectHome(item.key)"
          >
            <Icon :name="item.icon" :size="15" />
            <span>{{ item.label }}</span>
          </button>
        </div>
      </div>

      <div class="sidebar-bottom-card">
        <div class="section-caption">快捷目录</div>
        <button class="folder-btn" @click="openDir('config')">
          <Icon name="folder" :size="14" />
          <span>打开配置目录</span>
        </button>
        <button class="folder-btn" @click="openDir('log')">
          <Icon name="folder" :size="14" />
          <span>打开日志目录</span>
        </button>
      </div>
    </template>

    <template v-else>
      <!-- 常驻实例控制卡：在任何参数页都能随时看到状态并一键启停 -->
      <div class="hero-control" :class="`st-${runtime.state}`">
        <div class="hero-top">
          <div class="hero-identity">
            <span class="status-dot" :class="`s${runtime.state}`" />
            <span class="hero-name">{{ state.selectedScript }}</span>
          </div>
          <span class="hero-badge" :class="stateMeta.badgeClass">{{ stateMeta.label }}</span>
        </div>

        <div class="hero-sub" :title="activeTaskText">
          <Icon name="activity" :size="13" />
          <span>{{ activeTaskText }}</span>
        </div>

        <div class="hero-actions">
          <button
            v-if="runtime.state !== ScriptState.RUNNING"
            class="btn btn-success hero-main-btn"
            @click="startScript(state.selectedScript)"
          >
            <Icon name="play" :size="13" />
            <span>启动脚本</span>
          </button>
          <button
            v-else
            class="btn btn-danger hero-main-btn"
            @click="stopScript(state.selectedScript)"
          >
            <Icon name="stop" :size="13" />
            <span>停止脚本</span>
          </button>
          <button
            class="btn btn-icon"
            title="刷新调度队列"
            @click="refreshSchedule(state.selectedScript)"
          >
            <Icon name="refresh" :size="14" />
          </button>
        </div>
      </div>

      <!-- 主视图入口 + 任务搜索 -->
      <div class="sidebar-nav-head">
        <button
          class="nav-item overview-item"
          :class="{ active: state.selectedTask === 'Overview' }"
          @click="selectScript(state.selectedScript, 'Overview')"
        >
          <Icon name="terminal" :size="15" />
          <span class="nav-label">运行总览与日志</span>
          <span v-if="runtime.logs.length" class="mini-pill">{{ runtime.logs.length }}</span>
        </button>

        <div class="search-wrap">
          <Icon name="search" :size="14" class="search-icon" />
          <input
            v-model="taskSearch"
            class="input search-input"
            placeholder="搜索任务..."
          />
          <button v-if="taskSearch" class="search-clear" @click="taskSearch = ''">×</button>
        </div>
      </div>

      <!-- 任务分组目录 -->
      <div class="sidebar-list">
        <div v-for="group in filteredMenu" :key="group.groupName" class="menu-group">
          <button class="group-header" @click="toggleGroup(group.groupName)">
            <span class="group-left">
              <Icon :name="isCollapsed(group.groupName) ? 'chevron-right' : 'chevron-down'" :size="13" />
              <span>{{ t(group.groupName) }}</span>
            </span>
            <span class="group-count">{{ group.tasks.length }}</span>
          </button>
          <div v-if="!isCollapsed(group.groupName)" class="group-items">
            <button
              v-for="task in group.tasks"
              :key="task"
              class="nav-item task-item"
              :class="{ active: state.selectedTask === task }"
              @click="selectScript(state.selectedScript, task)"
              :title="`${t(task)} (${task})`"
            >
              <span class="task-dot" :class="taskScheduleStatus(task)" />
              <span class="task-label">{{ t(task) }}</span>
            </button>
          </div>
        </div>
      </div>
    </template>
  </aside>
</template>

<script setup lang="ts">
import { computed, reactive } from 'vue'
import Icon from '@/components/Icon.vue'
import { api } from '@/api/client'
import {
  ensureRuntime,
  pushToast,
  refreshSchedule,
  selectHome,
  selectScript,
  startScript,
  state,
  stopScript,
  t,
  taskSearch,
} from '@/stores/appState'
import { ScriptState, type HomeTab } from '@/types'

defineProps<{ collapsed?: boolean }>()

const homeItems: { key: HomeTab; label: string; icon: string }[] = [
  { key: 'dashboard', label: '运行概览', icon: 'home' },
  { key: 'tools', label: '诊断与推送', icon: 'wrench' },
  { key: 'annotator', label: '规则标注器', icon: 'crosshair' },
  { key: 'updater', label: '版本与更新', icon: 'refresh' },
]

const collapsedGroups = reactive<Record<string, boolean>>({})

const runtime = computed(() =>
  state.selectedScript === 'Home' ? ensureRuntime('__none__') : ensureRuntime(state.selectedScript),
)

const stateMeta = computed(() => {
  switch (runtime.value.state) {
    case ScriptState.RUNNING:
      return { label: '运行中', badgeClass: 'badge-running' }
    case ScriptState.WARNING:
      return { label: '异常', badgeClass: 'badge-warning' }
    case ScriptState.UPDATING:
      return { label: '更新中', badgeClass: 'badge-updating' }
    default:
      return { label: '已停止', badgeClass: 'badge-inactive' }
  }
})

const runningTaskKey = computed(() => {
  const r = runtime.value.schedule.running
  return r && 'name' in r && typeof r.name === 'string' ? r.name : ''
})

const pendingSet = computed(() => new Set(runtime.value.schedule.pending.map((x) => x.name)))
const waitingSet = computed(() => new Set(runtime.value.schedule.waiting.map((x) => x.name)))

const activeTaskText = computed(() => {
  if (runningTaskKey.value) return `正在执行：${t(runningTaskKey.value)}`
  if (runtime.value.state === ScriptState.RUNNING) return '调度器运行中，等待触发...'
  const next = runtime.value.schedule.pending[0] || runtime.value.schedule.waiting[0]
  if (next) return `下一任务：${t(next.name)}`
  return '当前未启动，点击下方运行'
})

function taskScheduleStatus(task: string): string {
  if (task === runningTaskKey.value) return 'running'
  if (pendingSet.value.has(task)) return 'pending'
  if (waitingSet.value.has(task)) return 'waiting'
  return 'idle'
}

function toggleGroup(name: string) {
  collapsedGroups[name] = !collapsedGroups[name]
}

function isCollapsed(name: string): boolean {
  if (taskSearch.value.trim()) return false
  return Boolean(collapsedGroups[name])
}

const filteredMenu = computed(() => {
  const kw = taskSearch.value.trim().toLowerCase()
  const result: { groupName: string; tasks: string[] }[] = []
  for (const [groupName, tasks] of Object.entries(state.scriptMenu)) {
    const matched = kw
      ? tasks.filter(
          (task) =>
            task.toLowerCase().includes(kw) ||
            t(task).toLowerCase().includes(kw) ||
            t(groupName).toLowerCase().includes(kw),
        )
      : tasks
    if (matched.length > 0) {
      result.push({ groupName, tasks: matched })
    }
  }
  return result
})

async function openDir(target: string) {
  try {
    await api.openPath(target)
  } catch (err) {
    pushToast('error', '打开目录失败', err instanceof Error ? err.message : String(err))
  }
}
</script>

<style scoped>
.sidebar {
  width: 248px;
  flex-shrink: 0;
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: width 0.2s ease, opacity 0.2s ease;
}
.sidebar.collapsed {
  width: 0;
  border-right: none;
  opacity: 0;
  pointer-events: none;
}

/* Home sidebar */
.sidebar-top-home {
  flex: 1;
  padding: 14px 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.home-nav-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.section-caption {
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.5px;
  color: var(--text-muted);
  padding: 0 8px 4px;
  text-transform: uppercase;
}
.sidebar-bottom-card {
  padding: 12px 10px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.folder-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  text-align: left;
}
.folder-btn:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

/* Instance Hero Control Card */
.hero-control {
  margin: 12px 10px 8px;
  padding: 12px;
  border-radius: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm), var(--inner-highlight);
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.hero-control.st-1 {
  border-color: var(--success-border);
  background: linear-gradient(180deg, rgba(34, 197, 94, 0.08), var(--bg-card) 65%);
}
.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.hero-identity {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.hero-name {
  font-size: 15px;
  font-weight: 700;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hero-badge {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 999px;
  font-weight: 600;
  flex-shrink: 0;
}
.hero-sub {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hero-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}
.hero-main-btn {
  flex: 1;
  padding: 7px 12px;
  font-size: 13px;
}

.sidebar-nav-head {
  padding: 4px 10px 10px;
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.search-wrap {
  position: relative;
  display: flex;
  align-items: center;
}
.search-icon {
  position: absolute;
  left: 9px;
  color: var(--text-muted);
  pointer-events: none;
}
.search-input {
  width: 100%;
  padding: 6px 26px 6px 30px;
  font-size: 12.5px;
}
.search-clear {
  position: absolute;
  right: 6px;
  border: none;
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 15px;
  line-height: 1;
  padding: 2px 4px;
}
.search-clear:hover {
  color: var(--text-primary);
}

.sidebar-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px 8px 16px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.nav-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  text-align: left;
  transition: background 0.12s, color 0.12s;
}
.nav-item:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}
.nav-item.active {
  background: var(--accent-soft);
  border-color: var(--accent-border);
  color: var(--accent);
  font-weight: 600;
}
.nav-label {
  flex: 1;
}
.mini-pill {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--bg-input);
  color: var(--text-muted);
}

.menu-group {
  margin-top: 3px;
}
.group-header {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px;
  border: none;
  background: transparent;
  color: var(--text-muted);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.group-header:hover {
  color: var(--text-primary);
}
.group-left {
  display: flex;
  align-items: center;
  gap: 5px;
}
.group-count {
  font-size: 11px;
  opacity: 0.7;
}
.group-items {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-left: 4px;
}
.task-item {
  padding: 6px 10px;
  font-size: 13px;
}
.task-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
  background: transparent;
  border: 1px solid var(--border-strong);
}
.task-dot.running {
  background: var(--success);
  border-color: var(--success);
  box-shadow: 0 0 0 3px var(--success-soft);
}
.task-dot.pending {
  background: var(--accent);
  border-color: var(--accent);
}
.task-dot.waiting {
  background: var(--warning);
  border-color: var(--warning);
  opacity: 0.8;
}
.task-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
