<template>
  <n-modal :show="true" preset="card" class="sort-dialog" :style="{width:'min(900px, 96vw)'}"
    :title="tr('组合排序与编号', 'Sort and number cards')" @close="emit('close')"
    @update:show="value => { if (!value) emit('close') }">
    <div class="sort-body">
      <section class="rules">
        <div class="presets">
          <n-button v-for="preset in presets" :key="preset.label" size="small" secondary
            :type="matches(preset.keys) ? 'primary' : 'default'" @click="usePreset(preset.keys)">
            {{ preset.label }}
          </n-button>
        </div>
        <div>
          <strong>{{ tr('排序优先级', 'Sort priority') }}</strong>
          <n-text depth="3" class="note">{{ tr('调查员及其签名卡固定排在最前，其他卡按以下条件排序。', 'Investigators and signatures always come first. These rules sort the remaining cards.') }}</n-text>
        </div>
        <div v-for="(key,i) in options.keys" :key="key" class="rule">
          <span class="rank">{{ i+1 }}</span>
          <n-select size="small" :value="key" :options="choices.filter(c => c.value === key || !options.keys.includes(c.value))"
            @update:value="options.keys[i] = $event" />
          <n-button size="tiny" quaternary :title="tr('提高优先级','Move up')" :disabled="i === 0" @click="move(i,-1)">↑</n-button>
          <n-button size="tiny" quaternary :title="tr('降低优先级','Move down')" :disabled="i+1 === options.keys.length" @click="move(i,1)">↓</n-button>
          <n-button size="tiny" quaternary :title="tr('移除条件','Remove rule')" :disabled="options.keys.length === 1"
            @click="options.keys.splice(i,1)">×</n-button>
        </div>
        <n-dropdown v-if="available.length" trigger="click" :options="available" @select="key => options.keys.push(key)">
          <n-button dashed size="small" block>＋ {{ tr('添加条件','Add rule') }}</n-button>
        </n-dropdown>
        <div v-if="options.keys.includes('created')" class="setting">
          <span>{{ tr('创建时间','Created') }}</span>
          <n-radio-group v-model:value="options.newest_first" size="small">
            <n-radio-button :value="false">{{ tr('从早到晚','Oldest first') }}</n-radio-button>
            <n-radio-button :value="true">{{ tr('从晚到早','Newest first') }}</n-radio-button>
          </n-radio-group>
        </div>
        <div class="setting">
          <span>{{ tr('无遭遇组','Ungrouped') }}</span>
          <n-radio-group v-model:value="options.position" size="small">
            <n-radio-button value="before">{{ tr('排在前面','First') }}</n-radio-button>
            <n-radio-button value="after">{{ tr('排在后面','Last') }}</n-radio-button>
          </n-radio-group>
        </div>
        <n-checkbox v-model:checked="options.keep_related">
          {{ tr('其他绑定卡跟随主卡','Keep other bonded cards with their owner') }}
        </n-checkbox>
        <n-text class="note" depth="3">
          <span v-if="options.keys.includes('type')">{{ tr('支援 → 事件 → 技能 → 其他。','Asset → Event → Skill → Other.') }}</span>
          {{ tr('各遭遇组内单独排序，调查员小卡不占编号。','Each encounter set is sorted separately. Minis are unnumbered.') }}
        </n-text>
      </section>
      <section class="preview">
        <div class="setting">
          <strong>{{ tr('编号预览', 'Preview') }}</strong>
          <n-text depth="3">{{ tr('起始','Start') }} {{ start }} · {{ plan.length }} {{ tr('张','cards') }}</n-text>
        </div>
        <n-alert v-if="error" type="error">{{ error }}</n-alert>
        <div class="preview-list" :aria-busy="loading">
          <n-spin v-if="loading" size="small" />
          <div v-for="card in plan" :key="card.filename" class="preview-item" :title="card.filename">
            <span class="seq">{{ card.card_number }}</span>
            <div class="preview-main">
              <strong>{{ card.name || card.filename }}</strong>
              <n-text depth="3">{{ details(card) }}</n-text>
            </div>
            <n-text v-if="options.keys.includes('created')" depth="2" class="time">
              {{ card.file_created != null ? formatDate(card.file_created) : tr('时间未知','Unknown') }}
              <small v-if="card.creation_source === 'card'">{{ tr('卡内记录','Card date') }}</small>
            </n-text>
          </div>
        </div>
        <n-text v-if="plan.some(c => c.creation_source === 'unknown')" depth="3" class="note">
          {{ tr('无法获取创建时间的卡牌在同一优先级内排到最后。','Missing dates sort last within ties.') }}
        </n-text>
      </section>
    </div>
    <template #footer>
      <div class="dialog-footer">
        <n-text depth="3">{{ tr('应用会重排编号和组内序号，保存编排时写入当前包。','Apply recalculates numbers and set ranges. Save the layout to write the package.') }}</n-text>
        <n-button size="small" @click="emit('close')">{{ tr('取消','Cancel') }}</n-button>
        <n-button size="small" type="primary" :disabled="loading || !plan.length || !!error"
          @click="emit('apply', options, plan)">{{ tr('应用排序与编号','Apply order and numbers') }}</n-button>
      </div>
    </template>
  </n-modal>
</template>

<script setup lang="ts">
import {computed, ref, watch} from 'vue'
import {useI18n} from 'vue-i18n'
import {ContentPackageService, type CardNumberingPlanItem} from '@/api/content-package-service'
import type {CardLayout, PackageSort, SortKey} from '@/types/content-package'

const props = defineProps<{
  path: string
  start: number
  draft: {filename: string; layout: CardLayout}[]
  previous?: PackageSort
}>()
const emit = defineEmits<{close: []; apply: [options: PackageSort, plan: CardNumberingPlanItem[]]}>()
const {locale} = useI18n()
const tr = (zh:string,en:string) => locale.value === 'en' ? en : zh
const presets = computed<{label: string; keys: SortKey[]}[]>(() => [
  {label: tr('职阶优先','Class first'), keys:['class','type','level']},
  {label: tr('卡类优先','Type first'), keys:['type','class','level']},
  {label: tr('按创建时间','By date'), keys:['created']}
])
// 旧版默认预设的末级为创建时间。已保存的自定义组合继续生效。
const previousKeys = props.previous?.keys
const isLegacyPreset = !props.previous?.investigators_first && !props.previous?.newest_first &&
  ['class,type,created','type,class,created'].includes(previousKeys?.join() || '')
const options = ref<PackageSort>({
  investigators_first: true,
  position: props.previous?.position || 'before',
  keys: isLegacyPreset ? [...previousKeys!.slice(0,2), 'level'] : [...(previousKeys || presets.value[0].keys)],
  newest_first: props.previous?.newest_first ?? false,
  keep_related: props.previous?.keep_related ?? true
})
const choices = computed<{value: SortKey; label: string}[]>(() => [
  {value:'class', label:tr('职阶（多职阶最后）','Class (multi last)')},
  {value:'type', label:tr('卡牌类型','Card type')},
  {value:'created', label:tr('文件创建时间','File created')},
  {value:'level', label:tr('等级（从低到高）','Level (low first)')},
  {value:'name', label:tr('卡名','Name')}
])
const available = computed(() => choices.value.filter(c => !options.value.keys.includes(c.value))
  .map(c => ({key:c.value, label:c.label})))
function usePreset(keys: SortKey[]) {
  options.value.keys = [...keys]
  options.value.keep_related = keys[0] !== 'created'
}
function matches(keys: SortKey[]) {
  return keys.join() === options.value.keys.join() && options.value.keep_related === (keys[0] !== 'created')
}
function move(i: number, delta: number) {
  const keys = options.value.keys
  keys.splice(i+delta, 0, keys.splice(i,1)[0])
}
function details(card: CardNumberingPlanItem) {
  const faction = card.class === '守护者' ? '守卫者' : card.class === '生存者' ? '求生者' : card.class
  const level = options.value.keys.includes('level') && card.level != null && Number(card.level) >= 0
    ? tr('等级 ','Lv. ') + card.level : ''
  return [faction, card.type, level, card.encounter_group, card.encounter_group_number].filter(Boolean).join(' · ')
}
function formatDate(value: number) {
  return new Date(value * 1000).toLocaleString('sv-SE')
}

const plan = ref<CardNumberingPlanItem[]>([])
const loading = ref(false)
const error = ref('')
watch(options, (settings, _, onCleanup) => {
  let stale = false
  loading.value = true
  error.value = ''
  plan.value = []
  const timer = setTimeout(async () => {
    try {
      const result = await ContentPackageService.generateCardNumberingPlan(props.path, settings.position,
        props.start, undefined, undefined, props.draft, settings)
      if (!stale) plan.value = result.numbering_plan
    } catch (e) {
      if (!stale) error.value = String(e)
    } finally {
      if (!stale) loading.value = false
    }
  }, 180)
  onCleanup(() => { stale = true; clearTimeout(timer) })
}, {deep:true, immediate:true})
</script>

<style scoped>
.sort-body { display:grid; grid-template-columns: minmax(315px, .87fr) minmax(0,1.25fr); gap:28px; font-size:13px; max-height:68vh; overflow:auto; }
.rules,.preview,.preview-main { display:flex; flex-direction:column; gap:12px; min-width:0; }
.presets,.setting,.dialog-footer { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.setting { justify-content:space-between; }
.note { display:block; font-size:12px; line-height:1.6; margin-top:3px; }
.rule,.preview-item { display:grid; gap:6px; align-items:center; }
.rule { grid-template-columns: 21px minmax(0,1fr) repeat(3,26px); }
.rule .n-button { padding:0; font-size:16px; }
.rank,.seq { color:var(--blue); font-weight:600; font-variant-numeric:tabular-nums; }
.preview-list { min-height:160px; max-height:48vh; overflow:auto; border-block:1px solid var(--line); }
.preview-item { grid-template-columns: 36px minmax(0,1fr) auto; padding:10px 4px; border-bottom:1px solid var(--line); }
.preview-item:last-child { border-bottom:0; }
.preview-main { gap:2px; }
.preview-main > * { overflow:hidden; white-space:nowrap; text-overflow:ellipsis; }
.preview-main .n-text,.time,.dialog-footer { font-size:12px; }
.time { text-align:right; font-variant-numeric:tabular-nums; }
.time small { display:block; }
.dialog-footer { justify-content:flex-end; }
.dialog-footer .n-text { margin-right:auto; }
@media(max-width:770px) {
  .sort-body { grid-template-columns:minmax(0,1fr); gap:20px; }
  .time { max-width:80px; }
}
</style>
