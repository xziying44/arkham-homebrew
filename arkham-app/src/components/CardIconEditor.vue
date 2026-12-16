<template>
  <n-button size="small" secondary class="icon-edit" :disabled="disabled || busy" @click="open">{{ t('cardEditor.icons.manage') }}</n-button>
  <n-modal v-model:show="visible" preset="card" :title="t('cardEditor.icons.' + kind)"
           style="width:min(610px,94vw);max-height:94dvh;overflow:auto" :mask-closable="!saving"
           :close-on-esc="!saving" :closable="!saving">
    <div class="library">
      <n-select :options="options" :value="selected" filterable :loading="loading" :disabled="busy"
                :placeholder="t('cardEditor.icons.pick')" @update:value="choose" />
      <n-button :disabled="busy" :type="bank ? 'primary' : 'default'" @click="bank = !bank">
        {{ t(bank ? 'cardEditor.icons.back' : 'cardEditor.icons.bank') }}
      </n-button>
      <n-button secondary type="primary" :disabled="busy" @click="file?.click()">
        <template #icon><n-icon :component="CloudUploadOutline" /></template>
        {{ t('cardEditor.icons.import') }}
      </n-button>
      <input ref="file" type="file" accept=".svg,image/svg+xml" hidden @change="importFile" />
    </div>
    <n-alert v-if="error" type="error" style="margin-top:12px">{{ error }}</n-alert>
    <OfficialIconPicker v-if="bank" :kind="kind" @choose="load" />
    <div v-else class="workbench">
      <div class="stage" :class="{ dark, active: preview }" @pointerdown="start" @pointermove="move"
           @lostpointercapture="drag = null">
        <div class="guide" :class="{ round: kind === 'encounter' }">
          <img v-if="preview" :src="preview" alt="" draggable="false"
               :style="{ left: (50 + layout.x) + '%', top: (50 + layout.y) + '%',
                         width: layout.scale + '%', height: layout.scale + '%',
                         objectFit: kind === 'encounter' ? 'contain' : 'fill' }" />
          <n-icon v-else :component="ImageOutline" size="36" />
        </div>
        <button type="button" class="contrast" :aria-label="t('cardEditor.icons.contrast')"
                :title="t('cardEditor.icons.contrast')" @pointerdown.stop @click="dark = !dark">
          <n-icon :component="ContrastOutline" size="18" />
        </button>
      </div>
      <div class="controls">
        <div v-for="key in fields" :key="key">
          <label>{{ t('cardEditor.icons.' + key) }}
            <n-input-number size="small" :value="layout[key]" :disabled="!preview || busy" :show-button="false"
              :precision="0" :min="minimum(key)" :max="maximum(key)" @update:value="set(key, $event)">
              <template #suffix>%</template>
            </n-input-number>
          </label>
          <n-slider :value="layout[key]" :disabled="!preview || busy" :min="minimum(key)" :max="maximum(key)"
                    :step="1" @update:value="set(key, $event)" />
        </div>
      </div>
    </div>
    <p v-if="!bank">{{ t('cardEditor.icons.hint') }}</p>
    <template v-if="!bank" #footer>
      <div class="actions">
        <n-button quaternary :disabled="!preview || busy" @click="reset">{{ t('cardEditor.icons.reset') }}</n-button>
        <n-button :disabled="saving" @click="visible = false">{{ t('cardEditor.icons.cancel') }}</n-button>
        <n-button type="primary" :loading="saving" :disabled="!preview || busy" @click="save">
          {{ t('cardEditor.icons.save') }}
        </n-button>
      </div>
    </template>
  </n-modal>
</template>

<script setup lang="ts">
import OfficialIconPicker from './OfficialIconPicker.vue'
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { CloudUploadOutline, ContrastOutline, ImageOutline } from '@vicons/ionicons5'
import { listIcons, previewIcon, saveIcon, type IconKind, type IconOption, type IconSource } from '@/api/card-icons'

const props = defineProps<{ kind: IconKind, value?: string, disabled?: boolean }>()
const emit = defineEmits<{ saved: [value: string] }>()
const { t } = useI18n()
const fields = ['scale', 'x', 'y'] as const
type Key = typeof fields[number]
const visible = ref(false), loading = ref(false), saving = ref(false)
const busy = computed(() => loading.value || saving.value)
const bank = ref(false)
const file = ref<HTMLInputElement>()
const dark = ref(props.kind === 'footer')
const layout = reactive({ scale: 100, x: 0, y: 0 })
const options = ref<IconOption[]>([])
const selected = ref<string | null>(null)
const preview = ref(''), error = ref('')
const drafts = new Map<string, IconSource>()
let current: IconSource | undefined
let drag: { x: number, y: number, unit: number, id: number } | null = null
const minimum = (key: Key) => key === 'scale' ? 10 : -100
const maximum = (key: Key) => key === 'scale' ? 300 : 100
function set(key: Key, n: number | null) {
  if (n !== null) layout[key] = Math.min(maximum(key), Math.max(minimum(key), Math.round(n)))
}
function reset() {
  Object.assign(layout, { scale: 100, x: 0, y: 0 })
}
function start(e: PointerEvent) {
  if (!preview.value || busy.value || e.button !== 0) return
  const stage = e.currentTarget as HTMLElement
  const unit = stage.querySelector('.guide')!.getBoundingClientRect().width / 100
  drag = { x: e.clientX - layout.x * unit, y: e.clientY - layout.y * unit, unit, id: e.pointerId }
  stage.setPointerCapture(e.pointerId)
}
function move(e: PointerEvent) {
  if (!drag || drag.id !== e.pointerId) return
  set('x', (e.clientX - drag.x) / drag.unit)
  set('y', (e.clientY - drag.y) / drag.unit)
}
async function open() {
  bank.value = false
  visible.value = loading.value = true
  selected.value = null
  current = undefined
  drafts.clear()
  options.value = []
  preview.value = error.value = ''
  reset()
  try {
    options.value = await listIcons(props.kind)
    const match = options.value.find(o => o.value === props.value)
    if (match) await choose(match.value)
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    loading.value = false
  }
}
async function choose(value: string) {
  await load(drafts.get(value) ?? { value })
}
async function importFile() {
  const input = file.value!
  const svg = input.files?.[0]
  input.value = ''
  if (!svg) return
  if (svg.size > 2 * 1024 * 1024) {
    error.value = t('cardEditor.field.fileSizeExceeded', { size: '2 MB' })
    return
  }
  try {
    await load({ filename: svg.name, svg: await svg.text() })
  } catch {
    error.value = t('cardEditor.field.fileReadFailed')
  }
}
async function load(source: IconSource) {
  bank.value = false
  loading.value = true
  error.value = ''
  try {
    const data = await previewIcon(props.kind, source)
    current = source
    if ('svg' in source) drafts.set(data.value, source)
    if (!options.value.some(o => o.value === data.value)) {
      options.value.push({ value: data.value, label: data.filename })
    }
    selected.value = data.value
    preview.value = data.preview
    Object.assign(layout, data.layout)
  } catch (e) {
    error.value = (e as Error).message
    preview.value = ''
    selected.value = null
    current = undefined
  } finally {
    loading.value = false
  }
}
async function save() {
  if (!current) return
  saving.value = true
  try {
    emit('saved', await saveIcon(props.kind, current, layout))
    visible.value = false
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.library,.actions,label { display:flex; align-items:center; gap:10px }
.library .n-select { flex:1; min-width:0 }
.actions > :first-child { margin-right:auto }
.workbench { display:grid; grid-template-columns:1fr 1fr; gap:24px; margin:20px 0 12px; align-items:center }
.stage { position:relative; overflow:hidden; display:grid; place-items:center; aspect-ratio:1;
  border:1px solid var(--line-2); border-radius:var(--r); background-color:#f0f4f8; color:#47617a;
  background-image:radial-gradient(#8396ac55 1px,transparent 1px); background-size:14px 14px }
.stage.dark { background-color:#203040; color:#a3c2dd }
.stage.active { cursor:grab; touch-action:none; user-select:none }
.stage.active:active { cursor:grabbing }
.guide { display:grid; place-items:center; position:relative; width:50%; aspect-ratio:1; outline:1px dashed currentColor }
.round { border-radius:50% }
.guide img { position:absolute; max-width:none; transform:translate(-50%,-50%); pointer-events:none }
.contrast { display:grid; place-items:center; color:inherit; background:transparent; border:0; cursor:pointer;
  position:absolute; bottom:6px; right:6px; height:30px; width:30px; border-radius:6px }
.contrast:hover { background:#8095aa40 }
.controls { display:grid; gap:15px }
label { justify-content:space-between; color:var(--fg-2); font-size:14px; margin-bottom:6px }
.n-input-number { width:88px }
p { color:var(--fg-3); line-height:1.6; margin:0; font-size:13px }
@media(max-width:520px) {
  .workbench { grid-template-columns:1fr; gap:12px; margin-top:12px }
  .stage { width:min(100%, 25dvh); justify-self:center }
  .controls { gap:8px }
  .actions { gap:4px; flex-wrap:wrap }
}
@media(max-width:520px) {
  .library { flex-wrap:wrap }
  .library .n-select { flex-basis:100% }
}
</style>
