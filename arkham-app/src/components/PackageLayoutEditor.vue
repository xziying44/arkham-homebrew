<template>
  <n-spin :show="loading">
    <div class="layout-editor">
      <div class="top">
        <div>
          <strong>{{ tr('包内编排', 'Package layout') }}</strong>
          <n-text depth="3">{{ tr('只保存到当前内容包，单卡原稿保持不变。', 'Changes are saved only in this package.') }}</n-text>
        </div>
        <n-button type="primary" size="small" :loading="saving" :disabled="!ready" @click="save">
          {{ tr('保存编排', 'Save layout') }}
        </n-button>
      </div>
      <n-alert v-if="error" type="error">{{ error }}</n-alert>
      <div class="defaults">
        <label>{{ tr('默认版权', 'Default copyright') }}
          <n-input v-model:value="defaults.footer_copyright" size="small" :placeholder="inherit" clearable />
        </label>
        <div>
          {{ tr('默认底部图标', 'Default footer icon') }}
          <div class="line">
            <n-select v-model:value="defaults.footer_icon_path" :options="icons" :placeholder="inherit" size="small" filterable clearable />
            <CardIconEditor kind="footer" :value="defaults.footer_icon_path || ''" @saved="setIcon" />
          </div>
        </div>
      </div>
      <div class="toolbar">
        <n-input-number v-model:value="defaults.start_number" :min="1" :precision="0" size="small" style="width:130px">
          <template #prefix>{{ tr('起始', 'Start') }}</template>
        </n-input-number>
        <n-button size="small" @click="renumber">{{ tr('按顺序编号', 'Renumber') }}</n-button>
        <n-button type="primary" secondary size="small" :disabled="!ready || !rows.length || saving" @click="showSort=true">
          {{ tr('组合排序','Sort cards') }}
        </n-button>
        <PackageSortDialog v-if="showSort" :path="pack.path" :start="defaults.start_number || 1"
          :draft="rows.map(({filename,layout}) => ({filename,layout}))" :previous="defaults.sort"
          @close="showSort=false" @apply="applySort" />
        <n-button size="small" @click="refreshCodes">{{ tr('刷新 build_code', 'Refresh codes') }}</n-button>
      </div>
      <div class="toolbar">
        <n-checkbox :checked="!!rows.length && selected.length === rows.length"
          :indeterminate="!!selected.length && selected.length < rows.length"
          @update:checked="selected = $event ? rows.map(r => r.filename) : []">
          {{ tr('全选', 'All') }} {{ selected.length }}/{{ rows.length }}
        </n-checkbox>
        <n-select v-model:value="batch" :options="groups" size="small" style="width:180px"
          :placeholder="tr('不设遭遇组', 'No encounter set')" filterable clearable />
        <CardIconEditor kind="encounter" :value="batch || ''" @saved="setGroup" />
        <n-button size="small" :disabled="!selected.length" @click="applyGroup">
          {{ tr('应用到所选', 'Apply to selected') }}
        </n-button>
      </div>
      <n-text depth="3" class="hint">
        {{ tr('拖动手柄调整顺序并重新编号。遭遇组序号按份数计算，展开可单独指定。', 'Drag to reorder and renumber. Set ranges count copies. Expand a row to override defaults.') }}
      </n-text>
      <n-empty v-if="ready && !rows.length" :description="tr('请先在卡牌列表中添加卡牌', 'Add cards first')" />
      <div v-else class="table">
        <div class="grid headings">
          <span></span><span>{{ tr('卡牌', 'Card') }}</span><span>{{ tr('编号', 'No.') }}</span>
          <span>{{ tr('份数', 'Copies') }}</span><span>{{ tr('遭遇组', 'Encounter set') }}</span>
          <span>{{ tr('组内序号', 'Range') }}</span>
        </div>
        <div v-for="(row, i) in rows" :key="row.filename" class="entry" :class="{target:over===i}"
          @dragover.prevent="over=i" @drop.prevent="move(i)">
          <div class="grid">
            <div class="line">
              <n-checkbox v-model:checked="row.checked" :aria-label="row.filename" />
              <button type="button" class="handle" draggable="true" @dragstart="drag=i; $event.dataTransfer?.setData('text/plain', row.filename)"
                @dragend="over=drag=-1" @keydown.up.prevent="drag=i; move(i-1)" @keydown.down.prevent="drag=i; move(i+1)"
                :title="tr('拖动或用上下键排序','Drag or press ↑ / ↓')">⠿</button>
            </div>
            <button class="name" type="button" :aria-expanded="row.open" :title="row.filename" @click="row.open=!row.open">
              {{ row.open ? '▾' : '▸' }} {{ row.name || row.filename }}
              <n-text depth="3">{{ row.missing ? tr('文件缺失','Missing file') : row.filename }}</n-text>
            </button>
            <n-input size="small" :disabled="row.mini" :value="row.layout.card_number" placeholder="–"
              @update:value="setNumber(row, $event)" />
            <n-input-number size="small" v-model:value="row.layout.quantity" :min="1" :max="999" :precision="0" :show-button="false" />
            <n-select size="small" :value="row.layout.encounter_group || null" :options="groups" filterable clearable
              :placeholder="tr('无', 'None')" @update:value="setRowGroup(row, $event)" />
            <n-text depth="2">{{ row.layout.encounter_group_number || ranges.get(row.filename) || '–' }}</n-text>
          </div>
          <div v-if="row.open" class="defaults details">
            <label>build_code
              <n-input v-model:value="row.layout.build_code" size="small" :placeholder="code(row,i)" />
            </label>
            <label>{{ tr('组内序号', 'Set range') }}
              <n-input v-model:value="row.layout.encounter_group_number" size="small" :disabled="!row.layout.encounter_group"
                :placeholder="ranges.get(row.filename) || '–'" clearable />
            </label>
            <label>{{ tr('版权', 'Copyright') }}
              <n-input v-model:value="row.layout.footer_copyright" size="small" :placeholder="defaults.footer_copyright || row.footer_copyright || inherit" clearable />
            </label>
            <div>{{ tr('底部图标', 'Footer icon') }}
              <n-select v-model:value="row.layout.footer_icon_path" :options="icons" filterable clearable size="small"
                :placeholder="defaults.footer_icon_path || row.footer_icon_path || inherit" />
            </div>
          </div>
        </div>
      </div>
    </div>
  </n-spin>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useMessage } from 'naive-ui'
import { v4 as uuid } from 'uuid'
import { WorkspaceService } from '@/api'
import { httpClient } from '@/api/http-client'
import { listIcons, type IconOption } from '@/api/card-icons'
import PackageSortDialog from './PackageSortDialog.vue'
import type { CardNumberingPlanItem } from '@/api/content-package-service'
import type { CardLayout, ContentPackageFile, PackageDefaults, PackageSort } from '@/types/content-package'
import CardIconEditor from './CardIconEditor.vue'

type Source = CardLayout & { filename: string; name?: string; type?: string; missing: boolean }
type Row = Source & { layout: CardLayout; checked: boolean; open: boolean; mini: boolean }
const props = defineProps<{ pack: ContentPackageFile }>()
const emit = defineEmits<{ saved: [pack: ContentPackageFile] }>()
const { locale } = useI18n()
const tr = (zh:string, en:string) => locale.value === 'en' ? en : zh
const inherit = computed(() => tr('沿用单卡或工作区设置', 'Use card or workspace default'))
const message = useMessage()
const loading = ref(false), saving = ref(false), ready = ref(false), error = ref('')
const defaults = ref<PackageDefaults>({ start_number: 1, ...props.pack.meta.layout })
const rows = ref<Row[]>([])
const drag = ref(-1), over = ref(-1)
const batch = ref<string | null>(null)
const icons = ref<IconOption[]>([]), available = ref<IconOption[]>([])
const groups = computed(() => {
  const names = new Set([...available.value.map(g => g.value), ...(props.pack.encounter_sets || []).map(g => g.name)])
  for (const row of rows.value) if (row.layout.encounter_group) names.add(row.layout.encounter_group)
  return Array.from(names, value => ({ value, label: value }))
})
const selected = computed({
  get: () => rows.value.filter(r => r.checked).map(r => r.filename),
  set: (values: string[]) => { const names = new Set(values); rows.value.forEach(r => r.checked = names.has(r.filename)) }
})
async function setIcon(value: string) {
  defaults.value.footer_icon_path = value
  icons.value = await listIcons('footer')
}
async function setGroup(value: string) {
  batch.value = value
  available.value = await listIcons('encounter')
}
function setRowGroup(row: Row, name?: string | null) {
  row.layout.encounter_group = name || ''
  delete row.layout.encounter_group_number
}
function applyGroup() {
  rows.value.filter(r => r.checked).forEach(r => setRowGroup(r, batch.value))
}
const ranges = computed(() => {
  const totals = new Map<string, number>(), positions = new Map<string, number>(), result = new Map<string, string>()
  for (const { layout: l, mini } of rows.value) {
    if (mini) continue
    const group = l.encounter_group
    if (group) totals.set(group, (totals.get(group) || 0) + (l.quantity || 1))
  }
  for (const { filename, layout: l, mini } of rows.value) {
    if (mini) continue
    const group = l.encounter_group
    if (!group) continue
    const start = (positions.get(group) || 0) + 1
    const end = start + (l.quantity || 1) - 1
    positions.set(group, end)
    result.set(filename, (end === start ? start : start + '-' + end) + '/' + totals.get(group))
  }
  return result
})
function code(row: Row, i: number) {
  const n = Number(row.layout.card_number?.match(/\d+/)?.[0]) || i + 1
  return ':' + (props.pack.meta.slug || props.pack.meta.code) + ':' + String(n).padStart(3, '0') + (row.mini ? 'm' : '')
}
function setNumber(row: Row, value: string) {
  row.layout.card_number = value
  delete row.layout.build_code
}
function refreshCodes() {
  rows.value.forEach((r, i) => { r.layout.build_code = code(r,i) })
}
function renumber() {
  let n = defaults.value.start_number || 1
  rows.value.forEach(row => {
    if (!row.mini) setNumber(row, String(n++))
    delete row.layout.encounter_group_number
  })
}
function move(index: number) {
  if (drag.value >= 0 && index >= 0 && index < rows.value.length && index !== drag.value) {
    rows.value.splice(index, 0, rows.value.splice(drag.value, 1)[0])
    renumber()
  }
  over.value = drag.value = -1
}
const showSort = ref(false)
function applySort(settings: PackageSort, plan: CardNumberingPlanItem[]) {
  const order = new Map(plan.map((item,i) => [item.filename, i]))
  if (rows.value.some(row => !row.mini && !order.has(row.filename))) {
    message.error(tr('预览中缺少卡牌，请检查文件。', 'Missing cards in preview. Check the files.'))
    return
  }
  defaults.value.sort = {...settings, keys:[...settings.keys]}
  rows.value.sort((a,b) => (order.get(a.filename) ?? Infinity) - (order.get(b.filename) ?? Infinity))
  renumber()
  showSort.value = false
}
function snapshot() {
  return JSON.stringify([defaults.value, rows.value.map(r => [r.filename, r.layout])])
}
let baseline = ''
onMounted(async () => {
  loading.value = true
  try {
    const [res, footer, encounter] = await Promise.all([
      httpClient.post<{ cards: Source[] }>('/api/content-package/layout', {package_path:props.pack.path}),
      listIcons('footer'), listIcons('encounter').catch(() => [])
    ])
    icons.value = footer
    available.value = encounter
    const entries = new Map(props.pack.cards?.map(c => [c.filename,c]))
    rows.value = res.data.data!.cards.map(source => {
      const item = entries.get(source.filename)
      const layout = item?.layout || {}
      return {...source, checked:false, open:false, mini:source.type === '调查员小卡', layout: {
        ...layout, quantity: layout.quantity || source.quantity || 1,
        card_number: String(layout.card_number ?? source.card_number ?? ''),
        encounter_group: layout.encounter_group ?? source.encounter_group ?? '',
        encounter_group_number: layout.range_override ?? (item?.layout ? undefined : source.encounter_group_number),
        build_code: layout.build_code || item?.build_code || source.build_code
      }}
    })
    baseline = snapshot()
    ready.value = true
  } catch (e) { error.value = String(e) }
  finally { loading.value = false }
})

function printFields(source: Source, layout?: CardLayout, pack?: PackageDefaults) {
  return JSON.stringify([
    String(layout?.card_number ?? source.card_number ?? ''),
    layout?.encounter_group ?? source.encounter_group ?? '',
    layout?.encounter_group_number ?? source.encounter_group_number ?? '',
    layout?.footer_icon_path || pack?.footer_icon_path || source.footer_icon_path || '',
    layout?.footer_copyright || pack?.footer_copyright || source.footer_copyright || ''
  ])
}
async function save() {
  if (!ready.value || saving.value) return false
  saving.value = true
  try {
    const pack = props.pack
    const stored = JSON.parse(await WorkspaceService.getFileContent(pack.path))
    const entries = new Map(pack.cards?.map(c => [c.filename,c]))
    if (JSON.stringify(stored.cards || []) !== JSON.stringify(pack.cards || []) ||
        JSON.stringify(stored.meta) !== JSON.stringify(pack.meta) || entries.size !== rows.value.length)
      throw new Error(tr('卡牌列表已变更，请重新打开编排。', 'Card list changed. Reopen the layout.'))
    const sets = [...(pack.encounter_sets || [])]
    const meta = {...pack.meta, layout:defaults.value}
    const codes = new Set<string>()
    const cards = rows.value.map((row,i) => {
      const entry = entries.get(row.filename)!
      const layout = {...row.layout}
      if (!layout.quantity) throw new Error(row.filename + tr(' 需要填写份数',' needs a quantity'))
      const suffix = layout.build_code?.trim().split(':').pop() || code(row,i).split(':').pop()!
      layout.build_code = ':' + (meta.slug || meta.code) + ':' + suffix
      if (!/^[\w.-]+$/.test(suffix) || /^\.{1,2}$/.test(suffix) || codes.has(layout.build_code))
        throw new Error(tr('编号重复或无效，请调整编号 ', 'Duplicate or invalid code ') + layout.build_code)
      codes.add(layout.build_code)
      if (!layout.footer_copyright) delete layout.footer_copyright
      if (!layout.footer_icon_path) delete layout.footer_icon_path
      layout.range_override = layout.encounter_group_number || undefined
      layout.encounter_group_number = layout.range_override || ranges.value.get(row.filename) || ''
      const name = layout.encounter_group
      if (name && !sets.some(s => s.name === name)) sets.push({name, code:uuid(), order:sets.length})
      const updated = {...entry, layout}
      delete updated.build_code
      if (printFields(row, entry.layout, pack.meta.layout) !== printFields(row, layout, meta.layout)) {
        delete updated.uploaded_hash
        if (entry.front_url || entry.back_url) updated.layout_image_dirty = true
      }
      return updated
    })
    const data = JSON.stringify({...stored, meta, cards, encounter_sets: sets}, null, 2)
    await WorkspaceService.saveFileContent(pack.path, data)
    baseline = snapshot()
    const saved = JSON.parse(data)
    emit('saved', {...pack, meta:saved.meta, cards:saved.cards, encounter_sets:saved.encounter_sets})
    message.success(tr('编排已保存到内容包', 'Package layout saved'))
    return true
  } catch (e) { message.error(String(e)); return false }
  finally { saving.value = false }
}
defineExpose({save, dirty: () => ready.value && snapshot() !== baseline})
</script>

<style scoped>
.layout-editor { display:grid; gap:16px; min-width:0; grid-template-columns:minmax(0,1fr); padding: 18px 22px; font-size:13px; }
.top,.toolbar,.line { display:flex; align-items:center; gap:8px; }
.top,.toolbar { flex-wrap:wrap; }
.top { justify-content:space-between; }
.top strong,.name .n-text { display:block; }
.top strong { font-size:16px; margin-bottom:4px; }
.defaults { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,235px),1fr)); gap:12px 20px; }
.defaults > * { display:grid; gap:6px; min-width:0; }
.line > .n-select { flex:1; min-width:0; }
.table { overflow-x:auto; }
.grid { display:grid; grid-template-columns:45px minmax(128px,1fr) 67px 56px minmax(124px, .85fr) 80px; gap:10px; min-width:550px; align-items:center; padding:10px 0; }
.headings,.hint,.name .n-text { font-size:12px; }
.headings,.entry { border-bottom:1px solid var(--n-border-color,rgba(125,143,162,.24)); }
.target { box-shadow:inset 0 2px var(--primary-color,#2468db); }
.handle,.name { border:0; padding:0; background:none; color:inherit; cursor:pointer; text-align:left; }
.handle { cursor:grab; font-size:20px; opacity:.7; }
.name,.name .n-text { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.name .n-text { margin-top:4px; }
.details { padding:10px 16px 16px; background:rgba(128,150,170,.07); }
</style>
