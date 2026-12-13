<template>
  <div class="home-page">
    <!-- 1. 运行概览 -->
    <div v-if="state.homeTab === 'dashboard'" class="home-scroll">
      <div class="home-container">
        <div class="hero card">
          <div>
            <h2 class="hero-title">OAS 阴阳师自动化控制中心</h2>
            <p class="hero-sub">
              统一桌面工作台 · 多实例独立调度 · 内置实时日志与规则标注器
            </p>
          </div>
          <div class="hero-actions">
            <button class="btn btn-sm" @click="openDir('config')">
              <Icon name="folder" :size="13" />
              <span>配置目录</span>
            </button>
            <button class="btn btn-sm" @click="openDir('log')">
              <Icon name="folder" :size="13" />
              <span>日志目录</span>
            </button>
            <button class="btn btn-sm" @click="openDir('work')">
              <Icon name="folder" :size="13" />
              <span>安装目录</span>
            </button>
          </div>
        </div>

        <div class="stats-grid">
          <div class="stat-card card">
            <div class="stat-label">脚本配置总数</div>
            <div class="stat-value">{{ state.scripts.length }}</div>
          </div>
          <div class="stat-card card">
            <div class="stat-label">正在运行实例</div>
            <div class="stat-value accent">{{ runningCount }}</div>
          </div>
          <div class="stat-card card">
            <div class="stat-label">Python 运行时</div>
            <div class="stat-value mono">{{ state.serverInfo?.python_version || '-' }}</div>
          </div>
          <div class="stat-card card">
            <div class="stat-label">运行形态</div>
            <div class="stat-value">{{ state.serverInfo?.desktop_mode ? '桌面客户端' : '浏览器模式' }}</div>
          </div>
        </div>

        <div class="card panel">
          <div class="panel-head">
            <span>实例状态与快捷控制</span>
            <button class="btn btn-sm" @click="refreshServerInfo">
              <Icon name="refresh" :size="13" />
              <span>刷新</span>
            </button>
          </div>
          <div class="instance-grid">
            <div
              v-for="name in state.scripts"
              :key="name"
              class="instance-card"
              :class="{ running: getState(name) === ScriptState.RUNNING }"
            >
              <div class="inst-top" @click="selectScript(name, 'Overview')">
                <span class="status-dot" :class="`s${getState(name)}`" />
                <div class="inst-title-col">
                  <span class="inst-name">{{ name }}</span>
                  <span class="inst-sub">{{ instanceTaskSummary(name) }}</span>
                </div>
                <span class="badge" :class="stateBadgeClass(getState(name))">
                  {{ stateLabel(getState(name)) }}
                </span>
              </div>
              <div class="inst-actions">
                <button
                  v-if="getState(name) !== ScriptState.RUNNING"
                  class="btn btn-success btn-sm"
                  @click="startScript(name)"
                >
                  <Icon name="play" :size="12" />
                  <span>启动</span>
                </button>
                <button v-else class="btn btn-danger btn-sm" @click="stopScript(name)">
                  <Icon name="stop" :size="12" />
                  <span>停止</span>
                </button>
                <button class="btn btn-sm" @click="selectScript(name, 'Overview')">
                  <Icon name="terminal" :size="12" />
                  <span>进入控制台</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        <div v-if="state.serverInfo" class="card panel">
          <div class="panel-head"><span>本地路径信息</span></div>
          <div class="kv-list">
            <div class="kv-row"><span>工作目录</span><code>{{ state.serverInfo.work_dir }}</code></div>
            <div class="kv-row"><span>配置目录</span><code>{{ state.serverInfo.config_dir }}</code></div>
            <div class="kv-row"><span>日志目录</span><code>{{ state.serverInfo.log_dir }}</code></div>
          </div>
        </div>
      </div>
    </div>

    <!-- 2. 诊断与通知测试 -->
    <div v-else-if="state.homeTab === 'tools'" class="home-scroll">
      <div class="home-container">
        <div class="card panel">
          <div class="panel-head"><span>一键导出脱敏诊断包</span></div>
          <p class="panel-desc">
            打包关键配置（已自动脱敏）与最近运行日志，便于排查任务异常或风控问题。
          </p>
          <div class="inline-row">
            <select v-model="diagConfig" class="select">
              <option value="">全部配置</option>
              <option v-for="s in state.scripts" :key="s" :value="s">{{ s }}</option>
            </select>
            <button class="btn btn-primary" :disabled="diagBusy" @click="runDiagnostic">
              <Icon name="download" :size="14" />
              <span>{{ diagBusy ? '打包中...' : '导出诊断日志' }}</span>
            </button>
            <button v-if="lastDiagPath" class="btn" @click="openDir(lastDiagPath)">
              <Icon name="folder" :size="14" />
              <span>打开所在文件夹</span>
            </button>
          </div>
          <div v-if="lastDiagPath" class="result-path">导出路径：<code>{{ lastDiagPath }}</code></div>
        </div>

        <div class="card panel">
          <div class="panel-head"><span>消息推送测试</span></div>
          <p class="panel-desc">验证 OnePush / 微信 / 钉钉 / Telegram 等推送配置是否可用。</p>
          <div class="form-stack">
            <label>
              <span>推送配置（YAML / JSON 字符串）</span>
              <textarea
                v-model="notifyForm.setting"
                rows="4"
                class="textarea"
                placeholder="provider: ..."
              />
            </label>
            <div class="two-col">
              <label>
                <span>推送标题</span>
                <input v-model="notifyForm.title" class="input" />
              </label>
              <label>
                <span>推送内容</span>
                <input v-model="notifyForm.content" class="input" />
              </label>
            </div>
            <div>
              <button class="btn btn-primary" :disabled="notifyBusy" @click="runNotifyTest">
                {{ notifyBusy ? '发送中...' : '发送测试通知' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 3. 内嵌规则标注器 -->
    <div v-else-if="state.homeTab === 'annotator'" class="annotator-wrap">
      <div class="annotator-bar card">
        <div class="bar-title">
          <Icon name="crosshair" :size="15" />
          <span>内置规则标注器</span>
        </div>
        <button class="btn btn-sm" @click="openAnnotatorExternal">
          <Icon name="external" :size="13" />
          <span>在系统浏览器中打开</span>
        </button>
      </div>
      <iframe class="annotator-frame card" src="/tool/annotator" title="OAS Annotator" />
    </div>

    <!-- 4. 版本与更新 -->
    <div v-else-if="state.homeTab === 'updater'" class="home-scroll">
      <div class="home-container">
        <div class="card panel">
          <div class="panel-head">
            <span>仓库更新状态</span>
            <div class="btn-group">
              <button class="btn btn-sm" :disabled="updateLoading" @click="loadUpdateInfo">
                <Icon name="refresh" :size="13" />
                <span>检查更新</span>
              </button>
              <button
                v-if="updateInfo?.is_update"
                class="btn btn-primary btn-sm"
                @click="runUpdate"
              >
                执行拉取更新
              </button>
            </div>
          </div>

          <div v-if="updateLoading" class="panel-desc">正在检查版本信息...</div>
          <div v-else-if="!updateInfo" class="panel-desc">
            当前环境为独立安装版或未配置 Git 仓库；如需更新，请直接运行新版 OAS 安装包覆盖安装（配置与日志会自动保留）。
          </div>
          <div v-else class="kv-list">
            <div class="kv-row"><span>当前分支</span><code>{{ updateInfo.branch }}</code></div>
            <div class="kv-row"><span>本地提交</span><code>{{ updateInfo.current_commit }}</code></div>
            <div class="kv-row"><span>远端最新</span><code>{{ updateInfo.latest_commit }}</code></div>
            <div class="kv-row">
              <span>是否有更新</span>
              <span class="badge" :class="updateInfo.is_update ? 'badge-updating' : 'badge-running'">
                {{ updateInfo.is_update ? '有可用更新' : '已是最新' }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import Icon from '@/components/Icon.vue'
import { api } from '@/api/client'
import {
  pushToast,
  refreshServerInfo,
  selectScript,
  startScript,
  state,
  stopScript,
  t,
} from '@/stores/appState'
import { ScriptState, type UpdateInfo } from '@/types'

const diagConfig = ref('')
const diagBusy = ref(false)
const lastDiagPath = ref('')

const notifyBusy = ref(false)
const notifyForm = reactive({
  setting: '',
  title: 'OAS 推送测试',
  content: '这是一条来自 OAS 桌面端的测试消息',
})

const updateLoading = ref(false)
const updateInfo = ref<UpdateInfo | null>(null)

const runningCount = computed(() =>
  state.scripts.filter((name) => state.runtimes[name]?.state === ScriptState.RUNNING).length,
)

function getState(name: string): ScriptState {
  return state.runtimes[name]?.state ?? ScriptState.INACTIVE
}

function instanceTaskSummary(name: string): string {
  const rt = state.runtimes[name]
  if (!rt) return '待命中'
  const r = rt.schedule.running
  if (r && 'name' in r && typeof r.name === 'string' && r.name) {
    return `正在执行：${t(r.name)}`
  }
  const next = rt.schedule.pending[0] || rt.schedule.waiting[0]
  return next ? `下一任务：${t(next.name)}` : '暂无排队任务'
}

function stateLabel(s: ScriptState): string {
  switch (s) {
    case ScriptState.RUNNING:
      return '运行中'
    case ScriptState.WARNING:
      return '异常'
    case ScriptState.UPDATING:
      return '更新中'
    default:
      return '已停止'
  }
}

function stateBadgeClass(s: ScriptState): string {
  switch (s) {
    case ScriptState.RUNNING:
      return 'badge-running'
    case ScriptState.WARNING:
      return 'badge-warning'
    case ScriptState.UPDATING:
      return 'badge-updating'
    default:
      return 'badge-inactive'
  }
}

async function openDir(target: string) {
  try {
    await api.openPath(target)
  } catch (err) {
    pushToast('error', '打开目录失败', err instanceof Error ? err.message : String(err))
  }
}

async function runDiagnostic() {
  diagBusy.value = true
  try {
    const res = await api.exportDiagnostic(diagConfig.value)
    if (res.success) {
      lastDiagPath.value = res.path
      pushToast('success', '诊断日志已导出', res.path)
    } else {
      pushToast('error', '导出失败', res.error)
    }
  } catch (err) {
    pushToast('error', '导出失败', err instanceof Error ? err.message : String(err))
  } finally {
    diagBusy.value = false
  }
}

async function runNotifyTest() {
  if (!notifyForm.setting.trim()) {
    pushToast('error', '请先填写推送配置')
    return
  }
  notifyBusy.value = true
  try {
    const res = await api.notifyTest(notifyForm.setting, notifyForm.title, notifyForm.content)
    if (res === true) {
      pushToast('success', '推送测试成功')
    } else {
      pushToast('error', '推送测试失败', String(res))
    }
  } catch (err) {
    pushToast('error', '推送测试失败', err instanceof Error ? err.message : String(err))
  } finally {
    notifyBusy.value = false
  }
}

async function loadUpdateInfo() {
  updateLoading.value = true
  try {
    updateInfo.value = await api.getUpdateInfo()
  } catch {
    updateInfo.value = null
  } finally {
    updateLoading.value = false
  }
}

async function runUpdate() {
  if (!window.confirm('手动更新将结束运行中的脚本进程，确认继续吗？')) return
  try {
    const msg = await api.executeUpdate()
    pushToast('info', '更新指令已执行', msg)
  } catch (err) {
    pushToast('error', '执行更新失败', err instanceof Error ? err.message : String(err))
  }
}

function openAnnotatorExternal() {
  const url = `${window.location.origin}/tool/annotator`
  if (window.pywebview?.api?.open_external) {
    window.pywebview.api.open_external(url)
  } else {
    window.open(url, '_blank')
  }
}

watch(
  () => state.homeTab,
  (tab) => {
    if (tab === 'updater' && !updateInfo.value && !updateLoading.value) {
      loadUpdateInfo()
    }
  },
  { immediate: true },
)
</script>

<style scoped>
.home-page {
  height: 100%;
  overflow: hidden;
  padding: 14px;
}
.home-scroll {
  height: 100%;
  overflow-y: auto;
}
.home-container {
  max-width: 980px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding-bottom: 24px;
}
.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 22px;
  gap: 14px;
  flex-wrap: wrap;
  background: linear-gradient(125deg, rgba(59, 130, 246, 0.14), rgba(99, 102, 241, 0.06) 45%, var(--bg-card));
}
.hero-title {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
}
.hero-sub {
  margin: 5px 0 0;
  color: var(--text-secondary);
  font-size: 13px;
}
.hero-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 10px;
}
.stat-card {
  padding: 15px 18px;
}
.stat-label {
  font-size: 12px;
  color: var(--text-muted);
}
.stat-value {
  margin-top: 6px;
  font-size: 21px;
  font-weight: 700;
}
.stat-value.accent {
  color: var(--success);
}
.stat-value.mono {
  font-family: Consolas, monospace;
}
.panel {
  padding: 16px 20px;
}
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 700;
  font-size: 14.5px;
  margin-bottom: 13px;
}
.panel-desc {
  margin: 0 0 12px;
  color: var(--text-secondary);
  font-size: 13px;
}
.instance-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 10px;
}
.instance-card {
  padding: 14px;
  border-radius: 10px;
  background: var(--bg-input);
  border: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 12px;
  transition: border-color 0.15s;
}
.instance-card.running {
  border-color: var(--success-border);
}
.inst-top {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
}
.inst-title-col {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.inst-name {
  font-weight: 700;
  font-size: 14px;
}
.inst-sub {
  font-size: 12px;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.inst-actions {
  display: flex;
  gap: 7px;
}
.kv-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.kv-row {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
}
.kv-row > span:first-child {
  width: 90px;
  color: var(--text-muted);
  flex-shrink: 0;
}
.kv-row code {
  background: var(--bg-input);
  padding: 3px 8px;
  border-radius: 6px;
  word-break: break-all;
}
.inline-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.result-path {
  margin-top: 10px;
  font-size: 12.5px;
  color: var(--text-secondary);
}
.form-stack {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.form-stack label {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.form-stack label > span {
  font-size: 12.5px;
  color: var(--text-secondary);
}
.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
.btn-group {
  display: flex;
  gap: 8px;
}
.annotator-wrap {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.annotator-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  font-weight: 600;
}
.bar-title {
  display: flex;
  align-items: center;
  gap: 8px;
}
.annotator-frame {
  flex: 1;
  width: 100%;
  border: 1px solid var(--border);
  background: #fff;
}
</style>
