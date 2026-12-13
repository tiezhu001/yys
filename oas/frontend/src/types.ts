export enum ScriptState {
  INACTIVE = 0,
  RUNNING = 1,
  WARNING = 2,
  UPDATING = 3,
}

export interface ScheduleTaskItem {
  name: string
  next_run: string
}

export interface ScheduleData {
  running: ScheduleTaskItem | Record<string, never>
  pending: ScheduleTaskItem[]
  waiting: ScheduleTaskItem[]
}

export interface ArgumentItem {
  name: string
  value: unknown
  type:
    | 'boolean'
    | 'string'
    | 'multi_line'
    | 'integer'
    | 'number'
    | 'enum'
    | 'date_time'
    | 'time_delta'
    | 'time'
    | string
  description?: string | null
  enumEnum?: string[] | null
  minimum?: number | null
  maximum?: number | null
  defaultValue?: unknown
}

export type TaskArgsResponse = Record<string, ArgumentItem[]>

export type ScriptMenuMap = Record<string, string[]>

export interface ServerInfo {
  work_dir: string
  config_dir: string
  log_dir: string
  python_version: string
  desktop_mode: boolean
  running_scripts: string[]
  total_scripts: number
}

export interface UpdateInfo {
  is_update: boolean
  branch: string
  current_commit: string
  latest_commit: string
  commit: unknown[]
}

export interface DiagnosticResult {
  success: boolean
  path: string
  error?: string
}

export interface LogEntry {
  id: number
  text: string
  level: 'info' | 'warning' | 'error' | 'hr' | 'plain'
}

export interface ScriptRuntime {
  name: string
  state: ScriptState
  wsConnected: boolean
  schedule: ScheduleData
  logs: LogEntry[]
}

export interface ToastItem {
  id: number
  type: 'success' | 'error' | 'info'
  title: string
  detail?: string
}

export type HomeTab = 'dashboard' | 'tools' | 'annotator' | 'updater'
