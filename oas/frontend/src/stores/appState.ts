import { reactive, ref } from 'vue'
import { api, buildWsUrl } from '@/api/client'
import {
  ScriptState,
  type HomeTab,
  type LogEntry,
  type ScheduleData,
  type ScriptMenuMap,
  type ScriptRuntime,
  type ServerInfo,
  type ToastItem,
} from '@/types'

const MAX_LOG_LINES = 2000
let logSeq = 1
let toastSeq = 1

const BUILTIN_ZH_FALLBACK: Record<string, string> = {
  Home: '主页',
  Overview: '总览',
  Script: '脚本设置',
  Daily: '日常任务',
  Weekly: '周常任务',
  Activity: '限时活动',
  Soul: '御魂副本',
  Tools: '实用工具',
  Task: '任务',
}

function detectLogLevel(line: string): LogEntry['level'] {
  const trimmed = line.trim()
  if (/^[═─\-=]{6,}/.test(trimmed) || trimmed.includes('═══')) return 'hr'
  if (/\b(ERROR|CRITICAL|Traceback|Exception)\b/i.test(line)) return 'error'
  if (/\bWARNING\b/i.test(line)) return 'warning'
  if (/\bINFO\b/i.test(line)) return 'info'
  return 'plain'
}

function emptySchedule(): ScheduleData {
  return { running: {}, pending: [], waiting: [] }
}

class WsPool {
  private sockets = new Map<string, WebSocket>()
  private reconnectTimers = new Map<string, number>()
  private activeNames = new Set<string>()

  sync(names: string[]) {
    const nextSet = new Set(names)
    for (const existing of Array.from(this.activeNames)) {
      if (!nextSet.has(existing)) {
        this.disconnect(existing)
      }
    }
    for (const name of names) {
      if (!this.activeNames.has(name)) {
        this.connect(name)
      }
    }
  }

  connect(name: string) {
    this.activeNames.add(name)
    this.clearTimer(name)
    const old = this.sockets.get(name)
    if (old && (old.readyState === WebSocket.OPEN || old.readyState === WebSocket.CONNECTING)) {
      return
    }
    const runtime = ensureRuntime(name)
    const ws = new WebSocket(buildWsUrl(name))
    this.sockets.set(name, ws)

    ws.onopen = () => {
      runtime.wsConnected = true
    }

    ws.onmessage = (event) => {
      const raw = typeof event.data === 'string' ? event.data : String(event.data)
      if (raw.startsWith('{')) {
        try {
          const parsed = JSON.parse(raw)
          if (typeof parsed.state === 'number') {
            runtime.state = parsed.state as ScriptState
          }
          if (parsed.schedule) {
            runtime.schedule = {
              running: parsed.schedule.running || {},
              pending: Array.isArray(parsed.schedule.pending) ? parsed.schedule.pending : [],
              waiting: Array.isArray(parsed.schedule.waiting) ? parsed.schedule.waiting : [],
            }
          }
          return
        } catch {
          // 非 JSON 文本继续作为日志处理
        }
      }
      const lines = raw.replace(/\r\n/g, '\n').split('\n')
      for (const line of lines) {
        if (!line.length) continue
        runtime.logs.push({
          id: logSeq++,
          text: line,
          level: detectLogLevel(line),
        })
      }
      if (runtime.logs.length > MAX_LOG_LINES) {
        runtime.logs.splice(0, runtime.logs.length - MAX_LOG_LINES)
      }
    }

    ws.onclose = () => {
      runtime.wsConnected = false
      if (this.activeNames.has(name)) {
        const timer = window.setTimeout(() => {
          this.connect(name)
        }, 2500)
        this.reconnectTimers.set(name, timer)
      }
    }

    ws.onerror = () => {
      runtime.wsConnected = false
    }
  }

  send(name: string, cmd: 'start' | 'stop' | 'get_state' | 'get_schedule'): boolean {
    const ws = this.sockets.get(name)
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(cmd)
      return true
    }
    return false
  }

  disconnect(name: string) {
    this.activeNames.delete(name)
    this.clearTimer(name)
    const ws = this.sockets.get(name)
    if (ws) {
      ws.onclose = null
      try {
        ws.close()
      } catch {
        // ignore
      }
      this.sockets.delete(name)
    }
  }

  private clearTimer(name: string) {
    const timer = this.reconnectTimers.get(name)
    if (timer !== undefined) {
      window.clearTimeout(timer)
      this.reconnectTimers.delete(name)
    }
  }
}

export const wsPool = new WsPool()

export const state = reactive({
  initialized: false,
  loading: false,
  backendOnline: false,
  theme: (localStorage.getItem('oas-theme') as 'dark' | 'light') || 'dark',
  selectedScript: 'Home' as string,
  selectedTask: 'Overview' as string,
  homeTab: 'dashboard' as HomeTab,
  scripts: [] as string[],
  scriptMenu: {} as ScriptMenuMap,
  runtimes: {} as Record<string, ScriptRuntime>,
  serverInfo: null as ServerInfo | null,
  i18nZh: { ...BUILTIN_ZH_FALLBACK } as Record<string, string>,
  toasts: [] as ToastItem[],
})

export const taskSearch = ref('')

export function ensureRuntime(name: string): ScriptRuntime {
  if (!state.runtimes[name]) {
    state.runtimes[name] = {
      name,
      state: ScriptState.INACTIVE,
      wsConnected: false,
      schedule: emptySchedule(),
      logs: [],
    }
  }
  return state.runtimes[name]
}

export function t(key: string | null | undefined): string {
  if (!key) return ''
  return state.i18nZh[key] || key
}

export function pushToast(type: ToastItem['type'], title: string, detail?: string) {
  const id = toastSeq++
  state.toasts.push({ id, type, title, detail })
  window.setTimeout(() => {
    const idx = state.toasts.findIndex((x) => x.id === id)
    if (idx !== -1) state.toasts.splice(idx, 1)
  }, type === 'error' ? 4500 : 2200)
}

export function applyTheme(theme: 'dark' | 'light') {
  state.theme = theme
  localStorage.setItem('oas-theme', theme)
  document.documentElement.setAttribute('data-theme', theme)
}

export function toggleTheme() {
  applyTheme(state.theme === 'dark' ? 'light' : 'dark')
}

export async function refreshScripts(preferredSelect?: string) {
  const list = await api.getConfigList()
  state.scripts = list
  for (const name of list) {
    ensureRuntime(name)
  }
  for (const key of Object.keys(state.runtimes)) {
    if (!list.includes(key)) {
      delete state.runtimes[key]
    }
  }
  wsPool.sync(list)
  if (preferredSelect && list.includes(preferredSelect)) {
    state.selectedScript = preferredSelect
    state.selectedTask = 'Overview'
  } else if (state.selectedScript !== 'Home' && !list.includes(state.selectedScript)) {
    state.selectedScript = list[0] || 'Home'
    state.selectedTask = 'Overview'
  }
}

export async function refreshServerInfo() {
  try {
    state.serverInfo = await api.getServerInfo()
    state.backendOnline = true
  } catch {
    state.backendOnline = false
  }
}

export async function bootstrapApp() {
  applyTheme(state.theme)
  state.loading = true
  try {
    const [i18nData, menu, info] = await Promise.all([
      api.getI18n().catch(() => ({ 'zh-CN': {}, 'en-US': {} })),
      api.getScriptMenu(),
      api.getServerInfo().catch(() => null),
    ])
    state.i18nZh = { ...BUILTIN_ZH_FALLBACK, ...(i18nData['zh-CN'] || {}) }
    state.scriptMenu = menu
    state.serverInfo = info
    state.backendOnline = true
    await refreshScripts()
    if (state.scripts.length > 0 && state.selectedScript === 'Home') {
      state.selectedScript = state.scripts[0]
      state.selectedTask = 'Overview'
    }
  } catch (err) {
    state.backendOnline = false
    pushToast('error', '连接 OAS 后端失败', err instanceof Error ? err.message : String(err))
  } finally {
    state.loading = false
    state.initialized = true
  }
}

export async function startScript(name: string) {
  if (!wsPool.send(name, 'start')) {
    await api.startScriptHttp(name)
  }
  pushToast('info', `正在启动 ${name}`)
}

export async function stopScript(name: string) {
  if (!wsPool.send(name, 'stop')) {
    await api.stopScriptHttp(name)
  }
  pushToast('info', `已发送停止指令：${name}`)
}

export function refreshSchedule(name: string) {
  wsPool.send(name, 'get_schedule')
  wsPool.send(name, 'get_state')
}

export function clearScriptLogs(name: string) {
  ensureRuntime(name).logs = []
}

export function selectScript(name: string, task = 'Overview') {
  state.selectedScript = name
  state.selectedTask = task
}

export function selectHome(tab: HomeTab = 'dashboard') {
  state.selectedScript = 'Home'
  state.homeTab = tab
}
