<template>
  <div class="args-page">
    <header class="args-header card">
      <div class="header-title-wrap">
        <div class="title-line">
          <h2 class="title">{{ t(taskName) }}</h2>
          <span class="task-code">{{ taskName }}</span>
        </div>
        <div class="subtitle">当前配置：{{ scriptName }} · 修改后自动保存</div>
      </div>

      <div class="header-actions">
        <div class="arg-search-wrap">
          <Icon name="search" :size="13" class="arg-search-icon" />
          <input
            v-model="argSearch"
            class="input arg-search"
            placeholder="筛选参数..."
          />
        </div>
        <button
          v-if="otherScripts.length > 0"
          class="btn btn-sm"
          @click="openCopyModal(null)"
          title="从其他配置复制本任务的全部参数"
        >
          <Icon name="copy" :size="13" />
          <span>复制任务</span>
        </button>
        <button class="btn btn-sm" @click="loadArgs" :disabled="loading">
          <Icon name="refresh" :size="13" />
          <span>刷新</span>
        </button>
      </div>
    </header>

    <div v-if="loading" class="status-box">正在加载参数配置...</div>
    <div v-else-if="errorMsg" class="status-box error">{{ errorMsg }}</div>
    <div v-else class="args-scroll">
      <div class="args-container">
        <div v-if="filteredGroups.length === 0" class="status-box">没有匹配的参数项</div>

        <section v-for="group in filteredGroups" :key="group.name" class="group-card card">
          <div class="group-head" @click="toggleGroup(group.name)">
            <div class="group-title-row">
              <Icon
                :name="collapsed[group.name] ? 'chevron-right' : 'chevron-down'"
                :size="14"
              />
              <span class="group-title">{{ t(group.name) }}</span>
              <span class="group-key">{{ group.name }}</span>
            </div>
            <button
              v-if="otherScripts.length > 0"
              class="btn btn-ghost btn-sm"
              @click.stop="openCopyModal(group.name)"
              title="从其他配置复制此分组"
            >
              <Icon name="copy" :size="12" />
              <span>复制分组</span>
            </button>
          </div>

          <div v-if="!collapsed[group.name]" class="group-body">
            <div v-for="arg in group.items" :key="`${group.name}.${arg.name}`" class="arg-row">
              <div class="arg-meta">
                <div class="arg-label">{{ t(arg.name) }}</div>
                <div v-if="arg.description" class="arg-desc">{{ t(arg.description) }}</div>
              </div>

              <div class="arg-control">
                <!-- boolean -->
                <label v-if="arg.type === 'boolean'" class="switch">
                  <input
                    type="checkbox"
                    :checked="Boolean(arg.value)"
                    @change="onBooleanChange(group.name, arg, ($event.target as HTMLInputElement).checked)"
                  />
                  <span class="slider" />
                </label>

                <!-- enum -->
                <select
                  v-else-if="arg.type === 'enum'"
                  class="select ctrl-full"
                  :value="String(arg.value ?? '')"
                  @change="saveArg(group.name, arg, 'enum', ($event.target as HTMLSelectElement).value)"
                >
                  <option v-for="opt in arg.enumEnum || []" :key="opt" :value="opt">
                    {{ t(opt) }}
                  </option>
                </select>

                <!-- integer -->
                <input
                  v-else-if="arg.type === 'integer'"
                  type="number"
                  step="1"
                  :min="arg.minimum ?? undefined"
                  :max="arg.maximum ?? undefined"
                  class="input ctrl-full"
                  :value="arg.value ?? ''"
                  @input="debouncedSave(group.name, arg, 'integer', ($event.target as HTMLInputElement).value)"
                />

                <!-- number -->
                <input
                  v-else-if="arg.type === 'number'"
                  type="number"
                  step="any"
                  :min="arg.minimum ?? undefined"
                  :max="arg.maximum ?? undefined"
                  class="input ctrl-full"
                  :value="arg.value ?? ''"
                  @input="debouncedSave(group.name, arg, 'number', ($event.target as HTMLInputElement).value)"
                />

                <!-- multi_line -->
                <textarea
                  v-else-if="arg.type === 'multi_line'"
                  rows="3"
                  class="textarea ctrl-full"
                  :value="String(arg.value ?? '')"
                  @input="debouncedSave(group.name, arg, 'string', ($event.target as HTMLTextAreaElement).value)"
                />

                <!-- date_time -->
                <div v-else-if="arg.type === 'date_time'" class="dt-box">
                  <input
                    type="text"
                    class="input dt-input"
                    placeholder="YYYY-MM-DD HH:MM:SS"
                    :value="String(arg.value ?? '')"
                    @change="saveArg(group.name, arg, 'date_time', ($event.target as HTMLInputElement).value.trim())"
                  />
                  <button
                    class="btn btn-sm"
                    title="设为当前时间"
                    @click="setNowDateTime(group.name, arg)"
                  >
                    现在
                  </button>
                </div>

                <!-- time_delta -->
                <div v-else-if="arg.type === 'time_delta'" class="td-box">
                  <input
                    type="number"
                    min="0"
                    max="9"
                    class="input td-cell"
                    :value="parseTimeDelta(arg.value).d"
                    @change="onTimeDeltaPart(group.name, arg, 'd', ($event.target as HTMLInputElement).value)"
                  />
                  <span class="td-unit">天</span>
                  <input
                    type="number"
                    min="0"
                    max="23"
                    class="input td-cell"
                    :value="parseTimeDelta(arg.value).h"
                    @change="onTimeDeltaPart(group.name, arg, 'h', ($event.target as HTMLInputElement).value)"
                  />
                  <span class="td-unit">时</span>
                  <input
                    type="number"
                    min="0"
                    max="59"
                    class="input td-cell"
                    :value="parseTimeDelta(arg.value).m"
                    @change="onTimeDeltaPart(group.name, arg, 'm', ($event.target as HTMLInputElement).value)"
                  />
                  <span class="td-unit">分</span>
                  <input
                    type="number"
                    min="0"
                    max="59"
                    class="input td-cell"
                    :value="parseTimeDelta(arg.value).s"
                    @change="onTimeDeltaPart(group.name, arg, 's', ($event.target as HTMLInputElement).value)"
                  />
                  <span class="td-unit">秒</span>
                </div>

                <!-- time -->
                <input
                  v-else-if="arg.type === 'time'"
                  type="time"
                  step="1"
                  class="input ctrl-full"
                  :value="normalizeTime(arg.value)"
                  @change="saveArg(group.name, arg, 'time', normalizeTime(($event.target as HTMLInputElement).value))"
                />

                <!-- string / fallback -->
                <input
                  v-else
                  type="text"
                  class="input ctrl-full"
                  :value="String(arg.value ?? '')"
                  @input="debouncedSave(group.name, arg, 'string', ($event.target as HTMLInputElement).value)"
                />
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>

    <!-- 从其他配置复制弹窗 -->
    <div v-if="copyModalOpen" class="modal-backdrop" @click.self="copyModalOpen = false">
      <div class="modal-box">
        <h3 class="modal-title">
          {{ copyGroupTarget ? `复制分组「${t(copyGroupTarget)}」` : `复制任务「${t(taskName)}」` }}
        </h3>
        <div class="form-field">
          <label>来源配置</label>
          <select v-model="copySourceScript" class="select">
            <option v-for="s in otherScripts" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="modal-actions">
          <button class="btn" @click="copyModalOpen = false">取消</button>
          <button class="btn btn-primary" :disabled="!copySourceScript" @click="confirmCopy">
            确认覆盖到 {{ scriptName }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import Icon from '@/components/Icon.vue'
import { api } from '@/api/client'
import { pushToast, refreshSchedule, state, t } from '@/stores/appState'
import type { ArgumentItem } from '@/types'

const props = defineProps<{ scriptName: string; taskName: string }>()

interface GroupEntry {
  name: string
  items: ArgumentItem[]
}

const loading = ref(false)
const errorMsg = ref('')
const argSearch = ref('')
const groups = ref<GroupEntry[]>([])
const collapsed = reactive<Record<string, boolean>>({})
const timers = new Map<string, number>()

const copyModalOpen = ref(false)
const copyGroupTarget = ref<string | null>(null)
const copySourceScript = ref('')

const otherScripts = computed(() => state.scripts.filter((s) => s !== props.scriptName))

const filteredGroups = computed(() => {
  const kw = argSearch.value.trim().toLowerCase()
  if (!kw) return groups.value
  const res: GroupEntry[] = []
  for (const g of groups.value) {
    const groupMatch = g.name.toLowerCase().includes(kw) || t(g.name).toLowerCase().includes(kw)
    const items = groupMatch
      ? g.items
      : g.items.filter(
          (a) =>
            a.name.toLowerCase().includes(kw) ||
            t(a.name).toLowerCase().includes(kw) ||
            (a.description && t(a.description).toLowerCase().includes(kw)),
        )
    if (items.length > 0) res.push({ name: g.name, items })
  }
  return res
})

function toggleGroup(name: string) {
  collapsed[name] = !collapsed[name]
}

async function loadArgs() {
  loading.value = true
  errorMsg.value = ''
  argSearch.value = ''
  try {
    const data = await api.getTaskArgs(props.scriptName, props.taskName)
    groups.value = Object.entries(data).map(([name, items]) => ({
      name,
      items: Array.isArray(items) ? items : [],
    }))
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err)
  } finally {
    loading.value = false
  }
}

watch(() => [props.scriptName, props.taskName], loadArgs, { immediate: true })

async function saveArg(groupName: string, arg: ArgumentItem, type: string, value: unknown) {
  try {
    arg.value = value
    await api.setTaskArg(props.scriptName, props.taskName, groupName, arg.name, type, value)
    if (groupName === 'scheduler') {
      refreshSchedule(props.scriptName)
    }
    pushToast('success', '已保存', `${t(arg.name)} = ${value}`)
  } catch (err) {
    pushToast('error', `保存 ${t(arg.name)} 失败`, err instanceof Error ? err.message : String(err))
  }
}

function debouncedSave(groupName: string, arg: ArgumentItem, type: string, rawValue: string) {
  const key = `${groupName}.${arg.name}`
  const existing = timers.get(key)
  if (existing !== undefined) window.clearTimeout(existing)
  arg.value = rawValue
  const timer = window.setTimeout(() => {
    timers.delete(key)
    if ((type === 'integer' || type === 'number') && rawValue.trim() === '') return
    saveArg(groupName, arg, type, rawValue)
  }, 600)
  timers.set(key, timer)
}

function onBooleanChange(groupName: string, arg: ArgumentItem, checked: boolean) {
  saveArg(groupName, arg, 'boolean', checked)
}

function pad2(n: number): string {
  return String(Math.max(0, Math.floor(n))).padStart(2, '0')
}

function setNowDateTime(groupName: string, arg: ArgumentItem) {
  const d = new Date()
  const formatted = `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`
  saveArg(groupName, arg, 'date_time', formatted)
}

function normalizeTime(val: unknown): string {
  const str = String(val ?? '00:00:00').trim()
  const parts = str.split(':')
  const h = pad2(Number(parts[0] || 0))
  const m = pad2(Number(parts[1] || 0))
  const s = pad2(Number(parts[2] || 0))
  return `${h}:${m}:${s}`
}

function parseTimeDelta(val: unknown): { d: number; h: number; m: number; s: number } {
  const str = String(val ?? '00 00:00:00').trim()
  const match = str.match(/(\d+)\s+(\d{1,2}):(\d{1,2}):(\d{1,2})/)
  if (match) {
    return {
      d: Math.min(9, Math.max(0, Number(match[1]))),
      h: Math.min(23, Math.max(0, Number(match[2]))),
      m: Math.min(59, Math.max(0, Number(match[3]))),
      s: Math.min(59, Math.max(0, Number(match[4]))),
    }
  }
  const hms = str.match(/(\d{1,2}):(\d{1,2}):(\d{1,2})/)
  if (hms) {
    return {
      d: 0,
      h: Math.min(23, Number(hms[1])),
      m: Math.min(59, Number(hms[2])),
      s: Math.min(59, Number(hms[3])),
    }
  }
  return { d: 0, h: 0, m: 0, s: 0 }
}

function onTimeDeltaPart(
  groupName: string,
  arg: ArgumentItem,
  part: 'd' | 'h' | 'm' | 's',
  raw: string,
) {
  const current = parseTimeDelta(arg.value)
  const num = Number(raw)
  if (Number.isNaN(num)) return
  if (part === 'd') current.d = Math.min(9, Math.max(0, Math.floor(num)))
  if (part === 'h') current.h = Math.min(23, Math.max(0, Math.floor(num)))
  if (part === 'm') current.m = Math.min(59, Math.max(0, Math.floor(num)))
  if (part === 's') current.s = Math.min(59, Math.max(0, Math.floor(num)))
  const serialized = `${pad2(current.d)} ${pad2(current.h)}:${pad2(current.m)}:${pad2(current.s)}`
  saveArg(groupName, arg, 'time_delta', serialized)
}

function openCopyModal(groupName: string | null) {
  copyGroupTarget.value = groupName
  copySourceScript.value = otherScripts.value[0] || ''
  copyModalOpen.value = true
}

async function confirmCopy() {
  if (!copySourceScript.value) return
  try {
    const ok = copyGroupTarget.value
      ? await api.copyTaskGroup(props.taskName, copyGroupTarget.value, props.scriptName, copySourceScript.value)
      : await api.copyTask(props.taskName, props.scriptName, copySourceScript.value)
    if (ok) {
      pushToast('success', '复制成功')
      copyModalOpen.value = false
      await loadArgs()
    } else {
      pushToast('error', '复制失败')
    }
  } catch (err) {
    pushToast('error', '复制失败', err instanceof Error ? err.message : String(err))
  }
}
</script>

<style scoped>
.args-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px;
  overflow: hidden;
}
.args-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 13px 18px;
  gap: 12px;
  flex-wrap: wrap;
}
.header-title-wrap {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.title-line {
  display: flex;
  align-items: baseline;
  gap: 8px;
}
.title {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
}
.task-code {
  font-size: 12px;
  color: var(--text-muted);
  font-family: Consolas, monospace;
}
.subtitle {
  font-size: 12px;
  color: var(--text-muted);
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.arg-search-wrap {
  position: relative;
  display: flex;
  align-items: center;
}
.arg-search-icon {
  position: absolute;
  left: 8px;
  color: var(--text-muted);
  pointer-events: none;
}
.arg-search {
  width: 165px;
  padding: 4px 9px 4px 26px;
  font-size: 12.5px;
}
.status-box {
  padding: 40px;
  text-align: center;
  color: var(--text-secondary);
}
.status-box.error {
  color: var(--danger);
}
.args-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}
.args-container {
  max-width: 920px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-bottom: 28px;
}
.group-card {
  overflow: hidden;
}
.group-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 11px 16px;
  background: var(--bg-card-subtle);
  border-bottom: 1px solid var(--border);
  cursor: pointer;
  user-select: none;
}
.group-head:hover {
  background: var(--bg-card-hover);
}
.group-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.group-title {
  font-weight: 600;
  font-size: 14px;
}
.group-key {
  font-size: 11.5px;
  color: var(--text-muted);
  font-family: Consolas, monospace;
}
.group-body {
  padding: 4px 18px 10px;
  display: flex;
  flex-direction: column;
}
.arg-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}
.arg-row:last-child {
  border-bottom: none;
}
.arg-meta {
  flex: 1;
  min-width: 0;
}
.arg-label {
  font-weight: 600;
  font-size: 13.5px;
  color: var(--text-primary);
}
.arg-desc {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.5;
}
.arg-control {
  width: 270px;
  flex-shrink: 0;
  display: flex;
  justify-content: flex-end;
  align-items: center;
}
.ctrl-full {
  width: 100%;
}
.dt-box {
  width: 100%;
  display: flex;
  gap: 6px;
}
.dt-input {
  flex: 1;
  min-width: 0;
  font-family: Consolas, monospace;
  font-size: 12.5px;
}
.td-box {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
}
.td-cell {
  width: 48px;
  padding: 5px 6px;
  text-align: center;
}
.td-unit {
  font-size: 12px;
  color: var(--text-secondary);
}

/* Toggle Switch */
.switch {
  position: relative;
  display: inline-block;
  width: 44px;
  height: 24px;
}
.switch input {
  opacity: 0;
  width: 0;
  height: 0;
}
.slider {
  position: absolute;
  cursor: pointer;
  inset: 0;
  background: var(--border-strong);
  border-radius: 999px;
  transition: 0.2s;
}
.slider::before {
  content: '';
  position: absolute;
  height: 18px;
  width: 18px;
  left: 3px;
  bottom: 3px;
  background: #fff;
  border-radius: 50%;
  transition: 0.2s;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}
.switch input:checked + .slider {
  background: var(--accent);
}
.switch input:checked + .slider::before {
  transform: translateX(20px);
}
.form-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
</style>
