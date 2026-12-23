<template>
  <n-button size="small" secondary type="primary" :disabled="disabled || !fields.length || source === target" @click="open">
    <template #icon><n-icon :component="LanguageOutline" /></template>
    {{ tr('AI 翻译', 'AI translate') }}
  </n-button>
  <n-modal v-model:show="show" preset="card" :title="title" class="ai-translate-modal" :auto-focus="false"
    :style="{ width: 'min(660px, 95vw)', maxHeight: '90dvh' }"
    :content-style="{ overflow: 'auto', padding: '12px 18px' }"
    :closable="!busy" :close-on-esc="!busy" :mask-closable="!busy" @keydown.stop>
    <section class="translator">
      <div class="line">
        <strong>{{ source }} → {{ target }}</strong>
        <span v-if="settings && settings.provider !== 'off'" class="host">
          {{ settings.provider === 'cloud' ? tr('云端', 'Cloud') : tr('本地', 'Local') }}
          · {{ settings.model }} · {{ settings.baseUrl }}
        </span>
        <span v-else>{{ tr('仅用本地词库', 'Glossary only') }}</span>
        <n-button text type="primary" size="small" :disabled="busy || loading" @click="configure = !configure">
          {{ configure ? tr('返回译文', 'Back') : tr('AI 设置', 'AI settings') }}
        </n-button>
      </div>
      <AiSettings v-if="configure" @saved="saved" @busy="configBusy = $event" />
      <template v-else>
        <n-alert v-if="error" type="error">{{ error }}</n-alert>
        <n-spin v-if="loading" size="small" />
        <template v-else>
          <p v-if="review">{{ stats }}</p>
          <p v-else>
            {{ tr('只发送勾选的原文、相关术语和提示词。图片、数值属性与文件路径留在本机。', 'Only selected text, relevant terms and prompts are sent. Images, attributes and paths stay local.') }}
          </p>
          <div v-if="!review" class="line">
            <n-button text type="primary" size="small" :disabled="busy" @click="selectMissing">
              {{ tr('仅选未译', 'Untranslated') }}
            </n-button>
            <n-button text size="small" :disabled="busy" @click="selection = []">{{ tr('清空选择', 'Clear selection') }}</n-button>
            <small>{{ localCount }} {{ tr('项词库直填', 'glossary matches') }} · {{ charCount }} {{ tr('个待翻译字符', 'characters before cache') }}</small>
          </div>
          <div v-for="field in visible" :key="field.key" class="item">
            <n-checkbox :checked="selection.includes(field.key)" :disabled="busy" @update:checked="toggle(field.key, $event)">
              {{ field.label }}
              <span v-if="field.current?.trim()" class="note">{{ tr('已有译文', 'Already translated') }}</span>
              <span v-if="local[field.key]" class="note">{{ tr('词库', 'Glossary') }}</span>
            </n-checkbox>
            <div class="source">{{ field.source }}</div>
            <div v-if="field.current?.trim()" class="previous">{{ tr('现有', 'Current') }} · {{ field.current }}</div>
            <n-input v-if="review" v-model:value="draft[field.key]" type="textarea" :autosize="{ minRows: 1, maxRows: 7 }"
              :input-props="{ 'aria-label': field.label }" />
          </div>
        </template>
      </template>
    </section>
    <template #footer>
      <div v-if="!configure" class="line">
        <small>{{ tr('已选', 'Selected') }} {{ selection.length }} / {{ visible.length }}</small>
        <n-button :disabled="busy" size="small" @click="review ? reset() : show = false">
          {{ review ? tr('重新选择', 'Back') : tr('取消', 'Cancel') }}
        </n-button>
        <n-button v-if="review" type="primary" size="small" :disabled="!selection.length || selection.some(k => !draft[k]?.trim())" @click="apply">
          {{ tr('应用所选译文', 'Apply selection') }}
        </n-button>
        <n-button v-else type="primary" size="small" :disabled="!selection.length || loading" :loading="translating" @click="generate">
          {{ needsSetup ? tr('配置翻译服务', 'Set up translation') : charCount ? tr('生成译文', 'Translate') : tr('预览词库译文', 'Preview glossary') }}
        </n-button>
      </div>
      <div v-else class="line"><n-button size="small" :disabled="busy" @click="configure = false">{{ tr('返回翻译', 'Back to translation') }}</n-button></div>
    </template>
  </n-modal>
</template>
<script setup lang="ts">
import { uiText } from '@/locales';
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { LanguageOutline } from '@vicons/ionicons5'
import AiSettings from './AiSettings.vue'
import { getAISettings, translateFields, type AISettings, type TranslationInput } from '@/api/ai'
import { entries, loadGlossary } from '@/utils/useGlossary'
import { missingTraitTranslations } from '@/utils/glossary'

interface Field { key: string; source: string; label: string; current?: string }
const props = defineProps<{ source: string; target: string; fields: Field[]; disabled?: boolean }>()
const emit = defineEmits<{ apply: [changes: Record<string,string>]; working: [value: boolean] }>()
const tr = uiText;
const show = ref(false), configure = ref(false), review = ref(false), loading = ref(false)
const configBusy = ref(false), translating = ref(false)
const busy = computed(() => translating.value || configBusy.value)
const settings = ref<AISettings>()
const selection = ref<string[]>([]), draft = ref<Record<string,string>>({})
const error = ref(''), stats = ref('')
const title = computed(() => configure.value ? tr('工作区 AI 设置','Workspace AI') : review.value ? tr('核对译文','Review') : tr('选择翻译内容','Select text'))
const local = computed(() => missingTraitTranslations(entries.value,
  props.fields.filter(f => f.key.startsWith('trait:')).map(f => f.source),props.source,props.target,{}))
const selected = computed(() => props.fields.filter(f => selection.value.includes(f.key)))
const visible = computed(() => review.value ? props.fields.filter(f => Object.prototype.hasOwnProperty.call(draft.value,f.key)) : props.fields)
const pending = computed(() => selected.value.filter(f => !local.value[f.key]))
const localCount = computed(() => selected.value.length - pending.value.length)
const charCount = computed(() => pending.value.reduce((n,f) => n + f.source.length,0))
const needsSetup = computed(() => charCount.value && (!settings.value || settings.value.provider === 'off'))
const fingerprint = computed(() => JSON.stringify([props.source,props.target,props.fields]))
let generation = 0
watch(fingerprint, () => { generation++; show.value = false })
onBeforeUnmount(() => { generation++ })
function toggle(key:string, on:boolean) {
  selection.value = on ? [...selection.value,key] : selection.value.filter(k => k!==key)
}
function selectMissing() { selection.value = props.fields.filter(f => !f.current?.trim()).map(f => f.key) }
function reset() {
  review.value = false
  error.value = ''
  draft.value = {}
  selectMissing()
}
function saved(value:AISettings) { settings.value = value; reset() }
async function open() {
  reset()
  const id = ++generation
  configure.value = false
  show.value = loading.value = true
  settings.value = undefined
  try {
    const [cfg] = await Promise.all([getAISettings(),loadGlossary()])
    if (generation===id) settings.value = cfg
  } catch (e) { error.value = (e as Error).message }
  finally { loading.value = false }
}
function payload(field: Field): TranslationInput {
  const key = field.key
  const role = key.startsWith('trait:') ? 'trait' : ['name','subtitle'].includes(key) ? 'title'
    : ['flavor','card_back.story'].includes(key) ? 'flavor' : 'rules'
  const terms: Record<string,string> = {}
  const text = field.source.toLowerCase()
  for (const { texts } of entries.value) {
    const from = texts[props.source], to = texts[props.target]
    if (from?.length > 1 && from.length <= 64 && to && to.length <= 64 && text.includes(from.toLowerCase())) terms[from] = to
    if (Object.keys(terms).length >= 8) break
  }
  return { text: field.source, role, terms }
}
async function generate() {
  if (needsSetup.value) { configure.value = true; return }
  const id = generation
  const inputs = pending.value
  const proposed: Record<string,string> = {}
  for (const f of selected.value) if (local.value[f.key]) proposed[f.key] = local.value[f.key]
  translating.value = true
  emit('working',true)
  error.value = ''
  try {
    stats.value = tr('本地词库已匹配，未请求模型。','Matched locally without a model request.')
    if (inputs.length && settings.value) {
      const r = await translateFields(settings.value,props.source,props.target,inputs.map(payload))
      if (id!==generation) return
      inputs.forEach((f,i) => proposed[f.key] = r.translations[i])
      stats.value = tr('模型处理 {sent} 项，缓存或去重 {cached} 项，词库 {local} 项', 'Model {sent} · cached {cached} · glossary {local}')
        .replace('{sent}', String(r.sent)).replace('{cached}', String(r.cached)).replace('{local}', String(localCount.value)) +
        (r.tokens == null ? '' : ` · ${r.tokens} tokens`)
    }
    draft.value = proposed
    review.value = true
  } catch (e) { error.value = (e as Error).message }
  finally { translating.value = false; emit('working',false) }
}
function apply() {
  emit('apply',Object.fromEntries(selection.value.map(k=>[k,draft.value[k]])))
  show.value = false
}
</script>
<style scoped>
.translator { display:grid; gap:12px; color:var(--fg); min-width:0 }
.line { display:flex; flex-wrap:wrap; align-items:center; gap:10px; justify-content:flex-end }
.line > :first-child { margin-right:auto }
.host { overflow-wrap:anywhere; font-size:12px }
.note,.previous,.host,small,p { color:var(--fg-2) }
p { margin:0; line-height:1.6; font-size:13px }
.item { border-top:1px solid var(--line); padding:9px 0 0; display:grid; gap:6px; min-width:0 }
.source, .previous, .item :deep(.n-input textarea) { font-family: var(--card-text-font); }
.source,.previous { white-space:pre-wrap; overflow-wrap:anywhere; font-size:13px; line-height:1.55; padding-left:22px }
.note { margin-left:6px; font-size:12px; color:var(--blue) }
</style>
