<template>
  <div class="overview">
    <!-- 顶部 Bento 状态栏：紧凑直观，不再浪费左侧大片空白 -->
    <section class="bento-row">
      <!-- 当前运行任务主卡片 -->
      <div class="card hero-card" :class="{ active: Boolean(runningTask) }">
        <div class="hero-card-left">
          <div class="hero-eyebrow">
            <span class="status-dot" :class="`s${runtime.state}`" />
            <span>{{ runningTask ? '当前正在执行' : '当前运行状态' }}</span>
            <span class="ws-pill" :class="{ online: runtime.wsConnected }">
              {{ runtime.wsConnected ? '实时已连接' : '连接中断，重连中...' }}
            </span>
          </div>
          <div class="hero-main-line">
            <h2 class="hero-task-title">
              {{ runningTask ? t(runningTask.name) : stateMeta.label }}
            </h2>
            <span v-if="runningTask" class="hero-task-code">{{ runningTask.name }}</span>
          </div>
          <div class="hero-meta-line">
            <span v-if="runningTask" class="meta-chip">
              <Icon name="clock" :size="12" />
              计划时间 {{ runningTask.next_run }}
            </span>
            <span v-else class="meta-chip">
              {{ nextScheduledHint }}
            </span>
          </div>
        </div>

        <div class="hero-card-right">
          <button
            v-if="runningTask"
            class="btn btn-sm"
            @click="openTaskArgs(runningTask.name)"
          >
            <Icon name="sliders" :size="13" />
            <span>任务设置</span>
          </button>
          <button class="btn btn-sm" @click="refreshSchedule(scriptName)">
            <Icon name="refresh" :size="13" />
            <span>刷新调度</span>
          </button>
          <button class="btn btn-sm" @click="exportDiag">
            <Icon name="download" :size="13" />
            <span>导出诊断</span>
          </button>
        </div>
      </div>

      <!-- 调度队列汇总卡（点击可展开/收起详细队列） -->
      <div class="card queue-summary">
        <button
          class="metric-box"
          :class="{ selected: queueDrawerOpen && queueTab === 'pending' }"
          @click="toggleQueueTab('pending')"
        >
          <span class="metric-label">待执行队列</span>
          <span class="metric-num" :class="{ accent: runtime.schedule.pending.length > 0 }">
            {{ runtime.schedule.pending.length }}
          </span>
        </button>
        <div class="metric-sep" />
        <button
          class="metric-box"
          :class="{ selected: queueDrawerOpen && queueTab === 'waiting' }"
          @click="toggleQueueTab('waiting')"
        >
          <span class="metric-label">等待调度</span>
          <span class="metric-num" :class="{ warn: runtime.schedule.waiting.length > 0 }">
            {{ runtime.schedule.waiting.length }}
          </span>
        </button>
        <div class="metric-sep" />
        <button
          class="metric-box toggle-box"
          @click="queueDrawerOpen = !queueDrawerOpen"
          :title="queueDrawerOpen ? '收起调度列表' : '展开调度列表'"
        >
          <span class="metric-label">调度面板</span>
          <span class="metric-toggle">
            {{ queueDrawerOpen ? '收起' : '展开' }}
            <Icon :name="queueDrawerOpen ? 'chevron-down' : 'chevron-right'" :size="14" />
          </span>
        </button>
      </div>
    </section>

    <!-- 可展开的紧凑调度队列抽屉 -->
    <section v-if="queueDrawerOpen" class="card queue-drawer">
      <div class="drawer-head">
        <div class="drawer-tabs">
          <button
            class="seg-btn"
            :class="{ active: queueTab === 'all' }"
            @click="queueTab = 'all'"
          >
            全部 ({{ totalScheduled }})
          </button>
          <button
            class="seg-btn"
            :class="{ active: queueTab === 'pending' }"
            @click="queueTab = 'pending'"
          >
            待执行 ({{ runtime.schedule.pending.length }})
          </button>
          <button
            class="seg-btn"
            :class="{ active: queueTab === 'waiting' }"
            @click="queueTab = 'waiting'"
          >
            等待中 ({{ runtime.schedule.waiting.length }})
          </button>
        </div>
        <button class="btn btn-ghost btn-sm" @click="queueDrawerOpen = false">收起</button>
      </div>

      <div v-if="drawerItems.length === 0" class="drawer-empty">
        当前分类下暂无调度任务，可在左侧任务列表中开启相应任务的调度器。
      </div>
      <div v-else class="drawer-grid">
        <div
          v-for="item in drawerItems"
          :key="`${item.kind}-${item.name}`"
          class="sched-chip"
          :class="item.kind"
        >
          <div class="sched-chip-main" @click="openTaskArgs(item.name)">
            <span class="chip-tag" :class="item.kind">
              {{ item.kind === 'pending' ? '排队' : '等待' }}
            </span>
            <div class="chip-info">
              <div class="chip-name">{{ t(item.name) }}</div>
              <div class="chip-time">{{ item.next_run }}</div>
            </div>
          </div>
          <div class="sched-chip-ops">
            <button class="btn btn-ghost btn-sm" title="设为当前时间立即执行" @click="runNow(item.name)">
              <Icon name="zap" :size="12" />
            </button>
            <button class="btn btn-ghost btn-sm" title="打开参数配置" @click="openTaskArgs(item.name)">
              <Icon name="sliders" :size="12" />
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- 主舞台：结构化高亮实时日志终端 -->
    <section class="log-panel card">
      <div class="log-toolbar">
        <div class="log-left">
          <div class="log-heading">
            <Icon name="terminal" :size="15" />
            <span>实时运行日志</span>
            <span class="log-count">{{ filteredLogs.length }}</span>
          </div>

          <div class="level-tabs">
            <button
              v-for="lv in levelOptions"
              :key="lv.key"
              class="seg-btn"
              :class="{ active: levelFilter === lv.key }"
              @click="levelFilter = lv.key"
            >
              {{ lv.label }}
            </button>
          </div>
        </div>

        <div class="log-right">
          <div class="log-search-wrap">
            <Icon name="search" :size="13" class="log-search-icon" />
            <input
              v-model="logFilter"
              class="input log-search"
              placeholder="过滤日志..."
            />
          </div>
          <button
            class="btn btn-sm"
            :class="{ 'btn-primary': autoScroll }"
            @click="autoScroll = !autoScroll"
            title="有新日志时自动滚到底部"
          >
            自动滚动
          </button>
          <button class="btn btn-sm" @click="copyLogs" title="复制日志">
            <Icon name="copy" :size="13" />
          </button>
          <button class="btn btn-sm" @click="clearScriptLogs(scriptName)" title="清空日志">
            <Icon name="trash" :size="13" />
          </button>
        </div>
      </div>

      <div ref="logBoxRef" class="log-console">
        <div v-if="filteredLogs.length === 0" class="log-empty">
          <Icon name="terminal" :size="26" />
          <div>暂无匹配的日志输出</div>
          <span>点击左侧「启动脚本」后，运行轨迹与战斗状态将在此实时呈现</span>
        </div>

        <template v-for="row in parsedLogs" :key="row.id">
          <!-- 分隔标题横幅 -->
          <div v-if="row.isBanner" class="log-banner">
            <span class="banner-line" />
            <span v-if="row.bannerTitle" class="banner-text">{{ row.bannerTitle }}</span>
            <span class="banner-line" />
          </div>

          <!-- 结构化日志行 -->
          <div v-else class="log-row" :class="`tone-${row.tone}`">
            <span v-if="row.levelTag" class="log-lvl" :class="`tag-${row.levelTag.toLowerCase()}`">
              {{ row.levelTag }}
            </span>
            <span v-if="row.time" class="log-time">{{ row.time }}</span>
            <span class="log-msg">{{ row.message }}</span>
          </div>
        </template>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import Icon from '@/components/Icon.vue'
import { api } from '@/api/client'
import {
  clearScriptLogs,
  ensureRuntime,
  pushToast,
  refreshSchedule,
  selectScript,
  t,
} from '@/stores/appState'
import { ScriptState, type LogEntry, type ScheduleTaskItem } from '@/types'

const props = defineProps<{ scriptName: string }>()

type LevelFilter = 'all' | 'key' | 'warning' | 'error'
type QueueTab = 'all' | 'pending' | 'waiting'

const levelOptions: { key: LevelFilter; label: string }[] = [
  { key: 'all', label: '全部' },
  { key: 'key', label: '仅关键' },
  { key: 'warning', label: '警告' },
  { key: 'error', label: '错误' },
]

const logFilter = ref('')
const levelFilter = ref<LevelFilter>('all')
const autoScroll = ref(true)
const logBoxRef = ref<HTMLDivElement | null>(null)
const queueDrawerOpen = ref(false)
const queueTab = ref<QueueTab>('all')

const runtime = computed(() => ensureRuntime(props.scriptName))

const runningTask = computed<ScheduleTaskItem | null>(() => {
  const r = runtime.value.schedule.running
  return r && 'name' in r && typeof r.name === 'string' && r.name
    ? (r as ScheduleTaskItem)
    : null
})

const totalScheduled = computed(
  () => runtime.value.schedule.pending.length + runtime.value.schedule.waiting.length,
)

const nextScheduledHint = computed(() => {
  const first = runtime.value.schedule.pending[0] || runtime.value.schedule.waiting[0]
  if (first) return `下一计划任务：${t(first.name)}（${first.next_run}）`
  return '暂无排队任务 · 可点击左侧任务开启调度'
})

const stateMeta = computed(() => {
  switch (runtime.value.state) {
    case ScriptState.RUNNING:
      return { label: '调度器运行中' }
    case ScriptState.WARNING:
      return { label: '异常停止' }
    case ScriptState.UPDATING:
      return { label: '正在更新' }
    default:
      return { label: '脚本未启动' }
  }
})

const drawerItems = computed(() => {
  const pending = runtime.value.schedule.pending.map((x) => ({ ...x, kind: 'pending' as const }))
  const waiting = runtime.value.schedule.waiting.map((x) => ({ ...x, kind: 'waiting' as const }))
  if (queueTab.value === 'pending') return pending
  if (queueTab.value === 'waiting') return waiting
  return [...pending, ...waiting]
})

function toggleQueueTab(tab: QueueTab) {
  if (queueDrawerOpen.value && queueTab.value === tab) {
    queueDrawerOpen.value = false
  } else {
    queueTab.value = tab
    queueDrawerOpen.value = true
  }
}

function isKeyEvent(entry: LogEntry): boolean {
  if (entry.level === 'error' || entry.level === 'warning' || entry.level === 'hr') return true
  return /(<<<|>>>|Page arrived|Page switch|Win battle|Defeat|START|END|FINISH|Task|REMAIN|Click\s*\()/i.test(
    entry.text,
  )
}

const filteredLogs = computed(() => {
  const kw = logFilter.value.trim().toLowerCase()
  return runtime.value.logs.filter((item) => {
    if (levelFilter.value === 'error' && item.level !== 'error') return false
    if (levelFilter.value === 'warning' && item.level !== 'warning' && item.level !== 'error') {
      return false
    }
    if (levelFilter.value === 'key' && !isKeyEvent(item)) return false
    if (kw && !item.text.toLowerCase().includes(kw)) return false
    return true
  })
})

interface ParsedLogRow {
  id: number
  isBanner: boolean
  bannerTitle?: string
  levelTag: string
  time: string
  message: string
  tone: 'default' | 'muted' | 'phase' | 'page' | 'success' | 'warning' | 'error'
}

const LOG_LINE_RE = /^\s*(INFO|WARNING|WARN|ERROR|CRITICAL|DEBUG)\s*[|│]\s*(\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s*[|│]\s*(.*)$/

const parsedLogs = computed<ParsedLogRow[]>(() =>
  filteredLogs.value.map((entry) => {
    const raw = entry.text
    const trimmed = raw.trim()

    // 识别 ════ / ──── 分隔条或带标题的分隔横幅
    if (/^[═─\-=]{6,}/.test(trimmed)) {
      const cleaned = trimmed.replace(/[═─\-=]+/g, '').trim()
      return {
        id: entry.id,
        isBanner: true,
        bannerTitle: cleaned,
        levelTag: '',
        time: '',
        message: '',
        tone: 'phase',
      }
    }

    const m = raw.match(LOG_LINE_RE)
    let levelTag = ''
    let time = ''
    let message = raw
    if (m) {
      levelTag = m[1] === 'WARNING' ? 'WARN' : m[1] === 'CRITICAL' ? 'CRIT' : m[1]
      time = m[2]
      message = m[3]
    }

    let tone: ParsedLogRow['tone'] = 'default'
    if (entry.level === 'error' || levelTag === 'ERROR' || levelTag === 'CRIT') {
      tone = 'error'
    } else if (entry.level === 'warning' || levelTag === 'WARN') {
      tone = 'warning'
    } else if (/<<<.*>>>|GENERAL BATTLE START|START RUN/i.test(message)) {
      tone = 'phase'
    } else if (/Win battle|victory|success|complete|finish/i.test(message)) {
      tone = 'success'
    } else if (/Page arrived|Page switch|Current page:/i.test(message)) {
      tone = 'page'
    } else if (/Input display id|Add stuck record|Click \(/i.test(message)) {
      tone = 'muted'
    }

    return {
      id: entry.id,
      isBanner: false,
      levelTag,
      time,
      message,
      tone,
    }
  }),
)

watch(
  () => runtime.value.logs.length,
  async () => {
    if (!autoScroll.value) return
    await nextTick()
    if (logBoxRef.value) {
      logBoxRef.value.scrollTop = logBoxRef.value.scrollHeight
    }
  },
)

function openTaskArgs(taskName: string) {
  selectScript(props.scriptName, taskName)
}

function formatNow(): string {
  const d = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

async function runNow(taskName: string) {
  try {
    await api.syncNextRun(props.scriptName, taskName, formatNow())
    pushToast('success', `已将「${t(taskName)}」调度至当前时间`)
  } catch (err) {
    pushToast('error', '调整调度失败', err instanceof Error ? err.message : String(err))
  }
}

async function exportDiag() {
  try {
    const res = await api.exportDiagnostic(props.scriptName)
    if (res.success) {
      pushToast('success', '诊断包已导出', res.path)
    } else {
      pushToast('error', '导出失败', res.error)
    }
  } catch (err) {
    pushToast('error', '导出失败', err instanceof Error ? err.message : String(err))
  }
}

async function copyLogs() {
  const text = filteredLogs.value.map((l) => l.text).join('\n')
  try {
    await navigator.clipboard.writeText(text)
    pushToast('success', '已复制当前日志到剪贴板')
  } catch {
    pushToast('error', '复制失败')
  }
}
</script>

<style scoped>
.overview {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px;
  overflow: hidden;
}

/* Bento Top Row */
.bento-row {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(290px, 0.85fr);
  gap: 12px;
  flex-shrink: 0;
}

.hero-card {
  padding: 14px 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.hero-card.active {
  border-color: var(--success-border);
  background: linear-gradient(120deg, rgba(34, 197, 94, 0.08), var(--bg-card) 55%);
}
.hero-card-left {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.hero-eyebrow {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-secondary);
}
.ws-pill {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--warning-soft);
  color: var(--warning);
}
.ws-pill.online {
  background: rgba(148, 163, 184, 0.12);
  color: var(--text-muted);
}
.hero-main-line {
  display: flex;
  align-items: baseline;
  gap: 8px;
  min-width: 0;
}
.hero-task-title {
  margin: 0;
  font-size: 19px;
  font-weight: 700;
  letter-spacing: 0.2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hero-task-code {
  font-size: 12px;
  color: var(--text-muted);
  font-family: Consolas, monospace;
}
.hero-meta-line {
  display: flex;
  align-items: center;
  gap: 10px;
}
.meta-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: var(--text-muted);
}
.hero-card-right {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

/* Queue summary card */
.queue-summary {
  display: flex;
  align-items: stretch;
  padding: 6px;
}
.metric-box {
  flex: 1;
  border: none;
  background: transparent;
  border-radius: 9px;
  padding: 8px 10px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 4px;
  transition: background 0.14s;
}
.metric-box:hover {
  background: var(--bg-card-hover);
}
.metric-box.selected {
  background: var(--accent-soft);
}
.metric-label {
  font-size: 11.5px;
  color: var(--text-muted);
}
.metric-num {
  font-size: 20px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.metric-num.accent {
  color: var(--accent);
}
.metric-num.warn {
  color: var(--warning);
}
.metric-toggle {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
}
.metric-sep {
  width: 1px;
  background: var(--border);
  margin: 10px 2px;
}

/* Collapsible Queue Drawer */
.queue-drawer {
  padding: 10px 14px 12px;
  flex-shrink: 0;
  max-height: 210px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.drawer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.drawer-tabs {
  display: flex;
  gap: 4px;
  background: var(--bg-input);
  padding: 3px;
  border-radius: 8px;
}
.drawer-empty {
  color: var(--text-muted);
  font-size: 12.5px;
  padding: 6px 2px;
}
.drawer-grid {
  overflow-y: auto;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(235px, 1fr));
  gap: 8px;
}
.sched-chip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 9px;
  background: var(--bg-input);
  border: 1px solid var(--border);
}
.sched-chip-main {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  flex: 1;
  cursor: pointer;
}
.chip-tag {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 6px;
  border-radius: 5px;
  flex-shrink: 0;
}
.chip-tag.pending {
  background: var(--accent-soft);
  color: var(--accent);
}
.chip-tag.waiting {
  background: var(--warning-soft);
  color: var(--warning);
}
.chip-info {
  min-width: 0;
}
.chip-name {
  font-weight: 600;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.chip-time {
  font-size: 11px;
  color: var(--text-muted);
  font-family: Consolas, monospace;
}
.sched-chip-ops {
  display: flex;
  gap: 2px;
}

/* Segmented pills */
.seg-btn {
  border: none;
  background: transparent;
  color: var(--text-secondary);
  padding: 3px 9px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.14s;
}
.seg-btn:hover {
  color: var(--text-primary);
}
.seg-btn.active {
  background: var(--bg-card);
  color: var(--accent);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
}

/* Log Console Panel */
.log-panel {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.log-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 9px 14px;
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}
.log-left,
.log-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.log-heading {
  display: flex;
  align-items: center;
  gap: 7px;
  font-weight: 600;
  font-size: 13.5px;
}
.log-count {
  font-size: 11.5px;
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--bg-input);
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.level-tabs {
  display: flex;
  gap: 2px;
  background: var(--bg-input);
  padding: 3px;
  border-radius: 8px;
  border: 1px solid var(--border);
}
.log-search-wrap {
  position: relative;
  display: flex;
  align-items: center;
}
.log-search-icon {
  position: absolute;
  left: 8px;
  color: var(--text-muted);
  pointer-events: none;
}
.log-search {
  width: 170px;
  padding: 4px 9px 4px 26px;
  font-size: 12px;
}

.log-console {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  background: var(--bg-console);
  padding: 10px 14px 16px;
  font-family: 'Cascadia Mono', Consolas, 'Courier New', monospace;
  font-size: 12.5px;
  line-height: 1.6;
  user-select: text;
}
.log-empty {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #64748b;
  text-align: center;
}
.log-empty span {
  font-size: 12px;
  opacity: 0.8;
}

.log-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 8px 0 6px;
}
.banner-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(96, 165, 250, 0.35), transparent);
}
.banner-text {
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.8px;
  color: #60a5fa;
  padding: 1px 10px;
  border-radius: 999px;
  background: rgba(59, 130, 246, 0.14);
}

.log-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  padding: 1.5px 6px;
  border-radius: 5px;
}
.log-row:hover {
  background: rgba(148, 163, 184, 0.07);
}
.log-lvl {
  font-size: 10.5px;
  font-weight: 700;
  padding: 0 5px;
  border-radius: 4px;
  min-width: 40px;
  text-align: center;
  flex-shrink: 0;
}
.tag-info {
  color: #93c5fd;
  background: rgba(59, 130, 246, 0.14);
}
.tag-warn {
  color: #fcd34d;
  background: rgba(245, 158, 11, 0.18);
}
.tag-error,
.tag-crit {
  color: #fca5a5;
  background: rgba(239, 68, 68, 0.22);
}
.tag-debug {
  color: #94a3b8;
  background: rgba(148, 163, 184, 0.12);
}
.log-time {
  color: #64748b;
  font-size: 12px;
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}
.log-msg {
  color: #e2e8f0;
  white-space: pre-wrap;
  word-break: break-word;
}
.tone-muted .log-msg {
  color: #94a3b8;
}
.tone-page .log-msg {
  color: #a5b4fc;
}
.tone-phase .log-msg {
  color: #38bdf8;
  font-weight: 600;
}
.tone-success .log-msg {
  color: #4ade80;
  font-weight: 600;
}
.tone-warning .log-msg {
  color: #fbbf24;
}
.tone-error .log-msg {
  color: #f87171;
  font-weight: 600;
}

@media (max-width: 1020px) {
  .bento-row {
    grid-template-columns: 1fr;
  }
}
</style>
