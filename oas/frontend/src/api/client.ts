import type {
  DiagnosticResult,
  ScriptMenuMap,
  ServerInfo,
  TaskArgsResponse,
  UpdateInfo,
} from '@/types'

function buildQuery(params: Record<string, unknown>): string {
  const sp = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null) {
      sp.set(k, String(v))
    }
  }
  const str = sp.toString()
  return str ? `?${str}` : ''
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(path, {
    ...init,
    headers: {
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...(init?.headers ?? {}),
    },
  })
  if (!resp.ok) {
    let message = `HTTP ${resp.status}`
    try {
      const data = await resp.json()
      message = data?.detail || data?.message || message
    } catch {
      const text = await resp.text().catch(() => '')
      if (text) message = text
    }
    throw new Error(message)
  }
  const contentType = resp.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    return (await resp.json()) as T
  }
  return (await resp.text()) as unknown as T
}

export const api = {
  test: () => request<string>('/test'),

  // Home & Desktop info
  getI18n: () => request<{ 'zh-CN': Record<string, string>; 'en-US': Record<string, string> }>('/home/i18n'),
  getServerInfo: () => request<ServerInfo>('/home/server_info'),
  openPath: (target: string) =>
    request<{ success: boolean; path: string }>(`/home/open_path${buildQuery({ target })}`, {
      method: 'POST',
    }),
  notifyTest: (setting: string, title: string, content: string) =>
    request<boolean | string>(
      `/home/notify_test${buildQuery({ setting, title, content })}`,
      { method: 'POST' },
    ),
  exportDiagnostic: (configName = '') =>
    request<DiagnosticResult>(`/home/export_diagnostic${buildQuery({ config_name: configName })}`),
  getUpdateInfo: () => request<UpdateInfo | null>('/home/update_info'),
  executeUpdate: () => request<string>('/home/execute_update'),
  quitDesktop: () => request<{ success: boolean }>('/home/quit_desktop', { method: 'POST' }),

  // Menus & Configs
  getScriptMenu: () => request<ScriptMenuMap>('/script_menu'),
  getConfigList: () => request<string[]>('/config_list'),
  getConfigAll: () => request<string[]>('/config_all'),
  getNewConfigName: () => request<string>('/config_new_name'),
  copyConfig: (file: string, template = 'template') =>
    request<string[]>(`/config_copy${buildQuery({ file, template })}`, { method: 'POST' }),
  renameConfig: (oldName: string, newName: string) =>
    request<boolean>(`/config${buildQuery({ old_name: oldName, new_name: newName })}`, {
      method: 'PUT',
    }),
  deleteConfig: (name: string) =>
    request<boolean>(`/config${buildQuery({ name })}`, { method: 'DELETE' }),

  // Task copy
  copyTask: (taskName: string, destConfig: string, sourceConfig: string) =>
    request<boolean>(
      `/config/task/copy${buildQuery({
        task_name: taskName,
        dest_config_name: destConfig,
        source_config_name: sourceConfig,
      })}`,
      { method: 'PUT' },
    ),
  copyTaskGroup: (taskName: string, groupName: string, destConfig: string, sourceConfig: string) =>
    request<boolean>(
      `/config/task/group/copy${buildQuery({
        task_name: taskName,
        group_name: groupName,
        dest_config_name: destConfig,
        source_config_name: sourceConfig,
      })}`,
      { method: 'PUT' },
    ),

  // Script args & schedule
  getTaskArgs: (scriptName: string, taskName: string) =>
    request<TaskArgsResponse>(`/${encodeURIComponent(scriptName)}/${encodeURIComponent(taskName)}/args`),
  setTaskArg: (
    scriptName: string,
    taskName: string,
    groupName: string,
    argName: string,
    type: string,
    value: unknown,
  ) =>
    request<boolean>(
      `/${encodeURIComponent(scriptName)}/${encodeURIComponent(taskName)}/${encodeURIComponent(groupName)}/${encodeURIComponent(argName)}/value${buildQuery({
        types: type,
        value,
      })}`,
      { method: 'PUT' },
    ),
  syncNextRun: (scriptName: string, taskName: string, targetDt: string) =>
    request<boolean>(
      `/${encodeURIComponent(scriptName)}/${encodeURIComponent(taskName)}/sync_next_run${buildQuery({
        target_dt: targetDt,
      })}`,
      { method: 'PUT' },
    ),
  startScriptHttp: (scriptName: string) =>
    request<void>(`/${encodeURIComponent(scriptName)}/start`),
  stopScriptHttp: (scriptName: string) =>
    request<void>(`/${encodeURIComponent(scriptName)}/stop`),
}

export function buildWsUrl(scriptName: string): string {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${protocol}//${window.location.host}/ws/${encodeURIComponent(scriptName)}`
}
