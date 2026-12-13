<template>
  <header class="topbar">
    <!-- 品牌 + 侧边栏折叠 -->
    <div class="topbar-left">
      <button
        class="btn btn-ghost btn-icon"
        :title="sidebarCollapsed ? '展开左侧导航' : '收起左侧导航'"
        @click="$emit('toggle-sidebar')"
      >
        <Icon name="sidebar" :size="16" />
      </button>
      <div class="brand" @click="selectHome('dashboard')" title="返回主页概览">
        <div class="brand-badge">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
            <path d="M12 2L20.5 7V17L12 22L3.5 17V7L12 2Z" stroke="white" stroke-width="2" />
            <circle cx="12" cy="12" r="3.2" fill="white" />
          </svg>
        </div>
        <div class="brand-text">
          <span class="brand-name">OAS</span>
          <span class="brand-sub">Desktop</span>
        </div>
      </div>
    </div>

    <!-- 中央横向实例切换 Tabs -->
    <div class="instance-strip">
      <div
        v-for="name in state.scripts"
        :key="name"
        class="instance-pill"
        :class="{ active: state.selectedScript === name, running: runtimeState(name) === ScriptState.RUNNING }"
      >
        <button class="pill-main" @click="selectScript(name, 'Overview')" :title="pillTitle(name)">
          <span class="status-dot" :class="`s${runtimeState(name)}`" />
          <span class="pill-name">{{ name }}</span>
          <span v-if="runningTaskName(name)" class="pill-task">{{ t(runningTaskName(name)) }}</span>
        </button>
        <button
          class="pill-more"
          title="重命名或删除配置"
          @click.stop="openManageModal(name)"
        >
          <Icon name="more" :size="13" />
        </button>
      </div>

      <button class="add-pill" @click="openCreateModal" title="新建脚本配置">
        <Icon name="plus" :size="14" />
        <span>新建</span>
      </button>
    </div>

    <!-- 右侧工具与系统操作 -->
    <div class="topbar-right">
      <div class="quick-nav">
        <button
          class="quick-btn"
          :class="{ active: state.selectedScript === 'Home' && state.homeTab === 'dashboard' }"
          @click="selectHome('dashboard')"
          title="工作台概览"
        >
          <Icon name="home" :size="14" />
          <span>概览</span>
        </button>
        <button
          class="quick-btn"
          :class="{ active: state.selectedScript === 'Home' && state.homeTab === 'tools' }"
          @click="selectHome('tools')"
          title="诊断导出与推送测试"
        >
          <Icon name="wrench" :size="14" />
          <span>工具</span>
        </button>
        <button
          class="quick-btn"
          :class="{ active: state.selectedScript === 'Home' && state.homeTab === 'annotator' }"
          @click="selectHome('annotator')"
          title="内置规则标注器"
        >
          <Icon name="crosshair" :size="14" />
          <span>标注器</span>
        </button>
      </div>

      <div class="divider-v" />

      <button
        class="btn btn-ghost btn-icon"
        @click="toggleTheme"
        :title="state.theme === 'dark' ? '切换浅色主题' : '切换深色主题'"
      >
        <Icon :name="state.theme === 'dark' ? 'sun' : 'moon'" :size="16" />
      </button>
      <button
        v-if="state.serverInfo?.desktop_mode"
        class="btn btn-ghost btn-icon danger-icon"
        @click="handleQuit"
        title="停止全部脚本并退出 OAS"
      >
        <Icon name="power" :size="16" />
      </button>
    </div>

    <!-- 新建配置弹窗 -->
    <div v-if="showCreate" class="modal-backdrop" @click.self="showCreate = false">
      <div class="modal-box">
        <h3 class="modal-title">新建脚本配置</h3>
        <div class="form-field">
          <label>配置名称</label>
          <input v-model.trim="createForm.name" class="input" placeholder="例如 oas2" />
        </div>
        <div class="form-field">
          <label>复制来源模板</label>
          <select v-model="createForm.template" class="select">
            <option v-for="tpl in templateOptions" :key="tpl" :value="tpl">{{ tpl }}</option>
          </select>
        </div>
        <div class="modal-actions">
          <button class="btn" @click="showCreate = false">取消</button>
          <button class="btn btn-primary" :disabled="!createForm.name || busy" @click="submitCreate">
            创建配置
          </button>
        </div>
      </div>
    </div>

    <!-- 管理配置弹窗 -->
    <div v-if="manageTarget" class="modal-backdrop" @click.self="manageTarget = null">
      <div class="modal-box">
        <h3 class="modal-title">管理配置：{{ manageTarget }}</h3>
        <div class="form-field">
          <label>重命名为</label>
          <input v-model.trim="renameValue" class="input" />
        </div>
        <div class="modal-actions between">
          <button
            class="btn btn-danger"
            :disabled="busy || state.scripts.length <= 1"
            @click="submitDelete"
          >
            删除配置
          </button>
          <div class="btn-group">
            <button class="btn" @click="manageTarget = null">取消</button>
            <button
              class="btn btn-primary"
              :disabled="!renameValue || renameValue === manageTarget || busy"
              @click="submitRename"
            >
              保存重命名
            </button>
          </div>
        </div>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import Icon from '@/components/Icon.vue'
import { api } from '@/api/client'
import {
  pushToast,
  refreshScripts,
  selectHome,
  selectScript,
  state,
  t,
  toggleTheme,
} from '@/stores/appState'
import { ScriptState } from '@/types'

defineProps<{ sidebarCollapsed: boolean }>()
defineEmits<{ (e: 'toggle-sidebar'): void }>()

const showCreate = ref(false)
const busy = ref(false)
const templateOptions = ref<string[]>(['template'])
const createForm = reactive({ name: '', template: 'template' })

const manageTarget = ref<string | null>(null)
const renameValue = ref('')

function runtimeState(name: string): ScriptState {
  return state.runtimes[name]?.state ?? ScriptState.INACTIVE
}

function runningTaskName(name: string): string {
  const rt = state.runtimes[name]
  if (!rt || rt.state !== ScriptState.RUNNING) return ''
  const r = rt.schedule.running
  return r && 'name' in r && typeof r.name === 'string' ? r.name : ''
}

function pillTitle(name: string): string {
  const task = runningTaskName(name)
  return task ? `${name} · 运行中：${t(task)}` : name
}

async function openCreateModal() {
  showCreate.value = true
  try {
    const [nextName, allTemplates] = await Promise.all([
      api.getNewConfigName(),
      api.getConfigAll(),
    ])
    createForm.name = nextName || `oas${state.scripts.length + 1}`
    templateOptions.value = allTemplates.length ? allTemplates : ['template']
    createForm.template = templateOptions.value[0]
  } catch (err) {
    pushToast('error', '加载模板失败', err instanceof Error ? err.message : String(err))
  }
}

async function submitCreate() {
  if (!createForm.name) return
  busy.value = true
  try {
    await api.copyConfig(createForm.name, createForm.template)
    await refreshScripts(createForm.name)
    pushToast('success', `已创建配置 ${createForm.name}`)
    showCreate.value = false
  } catch (err) {
    pushToast('error', '创建配置失败', err instanceof Error ? err.message : String(err))
  } finally {
    busy.value = false
  }
}

function openManageModal(name: string) {
  manageTarget.value = name
  renameValue.value = name
}

async function submitRename() {
  if (!manageTarget.value || !renameValue.value) return
  busy.value = true
  try {
    const ok = await api.renameConfig(manageTarget.value, renameValue.value)
    if (ok) {
      await refreshScripts(renameValue.value)
      pushToast('success', `已重命名为 ${renameValue.value}`)
      manageTarget.value = null
    } else {
      pushToast('error', '重命名失败')
    }
  } catch (err) {
    pushToast('error', '重命名失败', err instanceof Error ? err.message : String(err))
  } finally {
    busy.value = false
  }
}

async function submitDelete() {
  if (!manageTarget.value) return
  if (!window.confirm(`确定要永久删除配置 "${manageTarget.value}" 吗？`)) return
  busy.value = true
  const deleting = manageTarget.value
  try {
    await api.deleteConfig(deleting)
    await refreshScripts()
    pushToast('success', `已删除配置 ${deleting}`)
    manageTarget.value = null
  } catch (err) {
    pushToast('error', '删除失败', err instanceof Error ? err.message : String(err))
  } finally {
    busy.value = false
  }
}

async function handleQuit() {
  if (!window.confirm('确定要停止所有运行中的脚本并退出 OAS 吗？')) return
  try {
    if (window.pywebview?.api?.quit_app) {
      await window.pywebview.api.quit_app()
    } else {
      await api.quitDesktop()
    }
  } catch {
    // ignore
  }
}
</script>

<style scoped>
.topbar {
  height: 52px;
  flex-shrink: 0;
  background: var(--bg-topbar);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 12px;
  gap: 14px;
  z-index: 20;
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.brand {
  display: flex;
  align-items: center;
  gap: 9px;
  cursor: pointer;
  padding: 4px 8px 4px 4px;
  border-radius: 9px;
  transition: background 0.15s;
}
.brand:hover {
  background: var(--bg-card-hover);
}
.brand-badge {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: linear-gradient(135deg, #3b82f6, #6366f1);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 10px rgba(59, 130, 246, 0.35);
}
.brand-text {
  display: flex;
  align-items: baseline;
  gap: 5px;
}
.brand-name {
  font-weight: 800;
  font-size: 15px;
  letter-spacing: 0.8px;
}
.brand-sub {
  font-size: 11px;
  color: var(--text-muted);
  font-weight: 500;
}

.instance-strip {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  overflow-x: auto;
  padding: 4px 0;
}
.instance-strip::-webkit-scrollbar {
  height: 3px;
}
.instance-pill {
  display: inline-flex;
  align-items: center;
  border-radius: 9px;
  background: var(--bg-card-subtle);
  border: 1px solid var(--border);
  transition: all 0.15s;
  flex-shrink: 0;
}
.instance-pill:hover {
  background: var(--bg-card-hover);
  border-color: var(--border-strong);
}
.instance-pill.active {
  background: var(--accent-soft);
  border-color: var(--accent-border);
}
.instance-pill.active.running {
  background: var(--success-soft);
  border-color: var(--success-border);
}
.pill-main {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 8px 5px 10px;
  border: none;
  background: transparent;
  cursor: pointer;
}
.pill-name {
  font-weight: 600;
  font-size: 13px;
}
.pill-task {
  font-size: 11.5px;
  color: var(--success);
  background: rgba(34, 197, 94, 0.12);
  padding: 1px 6px;
  border-radius: 999px;
  max-width: 110px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pill-more {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  margin-right: 3px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  opacity: 0.65;
}
.pill-more:hover {
  opacity: 1;
  background: rgba(148, 163, 184, 0.18);
  color: var(--text-primary);
}
.add-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 10px;
  border-radius: 9px;
  border: 1px dashed var(--border-strong);
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 12.5px;
  flex-shrink: 0;
  transition: all 0.15s;
}
.add-pill:hover {
  border-color: var(--accent);
  color: var(--accent);
  background: var(--accent-soft);
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.quick-nav {
  display: flex;
  align-items: center;
  gap: 3px;
  background: var(--bg-input);
  padding: 3px;
  border-radius: 9px;
  border: 1px solid var(--border);
}
.quick-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 9px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 12.5px;
  font-weight: 500;
  transition: all 0.14s;
}
.quick-btn:hover {
  color: var(--text-primary);
  background: var(--bg-card-hover);
}
.quick-btn.active {
  background: var(--bg-card);
  color: var(--accent);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
}
.divider-v {
  width: 1px;
  height: 20px;
  background: var(--border);
  margin: 0 2px;
}
.danger-icon:hover {
  color: var(--danger) !important;
  background: var(--danger-soft) !important;
}
.form-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 12px;
}
.form-field label {
  font-size: 12.5px;
  color: var(--text-secondary);
}
.modal-actions.between {
  justify-content: space-between;
}
.btn-group {
  display: flex;
  gap: 8px;
}
</style>
