<template>
  <section class="importer">
    <div class="controls">
      <label>{{ tr('原图语言', 'Source') }}
        <n-select size="small" v-model:value="language" :options="langs" :disabled="busy" @update:value="invalidate" />
      </label>
      <label>{{ tr('制卡语言', 'Output') }}
        <n-select size="small" v-model:value="target" :options="outputLanguages" :disabled="busy" @update:value="invalidate" />
      </label>
      <label class="samples" v-if="samples.length">
        {{ tr('示例卡牌', 'Sample card') }}
        <n-select size="small" filterable :value="sample" :disabled="busy" :options="samples"
          :placeholder="tr('试用第二季基础游戏卡牌', 'Try the 2026 core set')" @update:value="useSample" />
      </label>
      <input type="file" hidden ref="picker" accept="image/jpeg,image/png,image/webp,image/avif" @change="choose" />
      <n-button v-if="source" size="small" :disabled="busy" @click="picker?.click()">{{ tr('更换卡图', 'Change image') }}</n-button>
    </div>

    <button v-if="!source" type="button" class="drop" :disabled="busy" @click="picker?.click()"
      @dragover.prevent @drop.prevent="!busy && pick($event.dataTransfer?.files[0])">
      <n-spin v-if="busy" size="small" />
      <n-icon v-else :component="CloudUploadOutline" size="34" />
      <strong>{{ tr('拖入或点击选择卡牌正面', 'Drop or choose a complete card front') }}</strong>
      <span>{{ tr('支持调查员、支援、事件、技能、敌人和诡计', 'Investigator, asset, event, skill, enemy or treachery') }}</span>
      <span>PNG · JPEG · WebP · AVIF　≤ 16 MB</span>
    </button>
    <small v-if="!source">{{ tr('选择完整卡面后自动提取插画，先查本地卡库，缺少译文时保留 OCR 原文。仅在你主动翻译时调用语言模型。', 'Choose a full card to extract the artwork and look up local text. Missing translations keep the OCR text. The language model runs only on request.') }}</small>
    <div v-else class="panes">
      <figure>
        <figcaption>{{ tr('原始卡面', 'Source') }}</figcaption>
        <n-image :src="source" :alt="tr('原始卡面', 'Source card')" object-fit="contain" />
      </figure>
      <figure>
        <figcaption>
          {{ artView ? tr('提取插画', 'Extracted art') : tr('合成预览', 'Preview') }}
          <n-button v-if="result" text type="primary" size="small" @click="artView = !artView">
            {{ artView ? tr('看卡牌', 'Card') : tr('看插画', 'Art') }}
          </n-button>
          <n-button v-if="back && !artView" text type="primary" size="small" @click="flip = !flip">
            {{ flip ? tr('正面', 'Front') : tr('背面', 'Back') }}
          </n-button>
        </figcaption>
        <n-image v-if="output" :src="output" :alt="tr('预览', 'Preview')" object-fit="contain" />
        <span v-else class="status"><n-spin v-if="busy" size="small" />{{ status || tr('点击“重新识别”生成预览', 'Process again for a preview') }}</span>
      </figure>
    </div>
    <n-alert v-if="error" type="error" closable @close="error = ''">{{ error }}</n-alert>
    <template v-if="result">
      <div class="summary">
        <strong>{{ result.code }} {{ result.card.name?.replace(/<[^>]+>/g, '') }}</strong>
        <span>{{ methodLabel }}</span>
        <span>{{ translated ? tr('已应用译文', 'Translation applied') : sourceLabel }}</span>
        <span>{{ result.model || tr('仅裁切', 'Crop only') }}</span>
      </div>
      <small v-if="result.textSource === 'catalog'">
        {{ tr('已使用卡库译文，未调用语言模型。创建后可在“多语言”中编辑其他语言。', 'Catalog text found. No language model used. Edit other languages after creating the card.') }}
      </small>
      <template v-else>
        <div class="actions">
          <label>{{ t('contentPackage.messages.reviewTitle') }}
            <n-input v-model:value="reviewedTitle" size="small" :disabled="busy" />
          </label>
          <n-button size="small" :disabled="busy || !reviewedTitle.trim() || reviewedTitle.trim() === result.card.name"
            @click="applyTranslation({ ...result.card, name: reviewedTitle.trim() }, false)">
            {{ t('contentPackage.messages.updatePreview') }}
          </n-button>
        </div>
        <small v-if="!translated">{{ tr('缺少译文的部分保留了原文。请核对图标和数值，也可以创建后手动编辑。', 'Missing translations retain the printed text. Check icons and values in the editor.') }}</small>
        <ImportTranslation :card="result.card" :source="language" :target="target"
          :fields="result.translationFields" :disabled="busy" @working="translating = $event" @apply="applyTranslation" />
      </template>
    </template>
    <div class="actions">
      <n-checkbox v-model:checked="onlyOCR" :disabled="busy" @update:checked="resetLayout">{{ tr('仅用 OCR 原文', 'OCR text only') }}</n-checkbox>
      <n-checkbox v-model:checked="restore" :disabled="busy || !ai" @update:checked="invalidate">
        {{ ai ? tr('本地修复插画', 'Restore art locally') : tr('本地修复模型未安装', 'Local restoration not installed') }}
      </n-checkbox>
      <n-button v-if="source" size="small" :disabled="busy" :type="result ? 'default' : 'primary'" @click="run">
        {{ tr('重新识别', 'Process again') }}
      </n-button>
    </div>
    <details v-if="source" class="advanced">
      <summary>{{ tr('调整卡号、卡型与职阶', 'Adjust code, card type and class') }}</summary>
      <div class="settings">
        <label>{{ tr('卡号', 'Code') }}<n-input v-model:value="code" size="small" clearable :disabled="busy || onlyOCR"
          :placeholder="tr('自动匹配', 'Auto')" @update:value="resetLayout" /></label>
        <label>{{ tr('卡型', 'Type') }}<n-select size="small" v-model:value="kind" :options="types" :disabled="busy" @update:value="invalidate" /></label>
        <label>{{ tr('职阶', 'Class') }}<n-select size="small" v-model:value="faction" :options="classes" :disabled="busy" @update:value="invalidate" /></label>
        <label>{{ tr('卡框', 'Frame') }}<n-select size="small" v-model:value="season" :options="versions" :disabled="busy" @update:value="invalidate" /></label>
      </div>
      <small>{{ tr('调整后点击“重新识别”。重新识别会还原已应用的译文。', 'Process again to apply changes. This resets the translated text.') }}</small>
    </details>
    <details v-if="result?.prompt" class="advanced">
      <summary>{{ tr('插画修复提示词与蒙版', 'Artwork restoration prompt and mask') }}</summary>
      <div class="prompt">
        <n-image v-if="result.mask" :src="result.mask" width="104" :alt="tr('蒙版', 'Mask')" />
        <pre>{{ result.prompt }}</pre>
      </div>
      <n-button size="tiny" @click="copyPrompt">{{ copied ? tr('已复制', 'Copied') : tr('复制提示词', 'Copy prompt') }}</n-button>
    </details>
  </section>
</template>
<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import { uiText } from '@/locales';
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue';
import ImportTranslation from './ImportTranslation.vue';
import { CloudUploadOutline } from '@vicons/ionicons5';
import { CardService } from '@/api';
import { httpClient } from '@/api/http-client';
import type { CardData } from '@/api/types';
import { entries, loadGlossary } from '@/utils/useGlossary';

type Draft = CardData & { picture_base64: string };
interface Imported {
  card: Draft; model: string; code: string; kind: string; season: string; faction: string;
  method: string; textSource: string; translationFields: string[]; prompt?: string; mask?: string;
}
const props = defineProps<{ ai: boolean; busy: boolean; core: {code: string; name: string; real_name: string}[] }>();
const emit = defineEmits<{ working: [value: boolean]; ready: [card?: Draft, filename?: string] }>();
const tr = uiText;
const { t } = useI18n();
const reviewedTitle = ref('');
const langs = ['简体中文','English','繁體中文','Deutsch','Français','Italiano','Polski','Español','日本語','Русский']
  .map((label, i) => ({ label, value: ['zh','en','zh-CHT','de','fr','it','pl','es','ja','ru'][i] }));
const outputLanguages = langs.filter(({ value }) => ['zh', 'en', 'zh-CHT', 'pl', 'ja', 'ru'].includes(value));
const language = ref('en'), target = ref('zh'), restore = ref(props.ai), onlyOCR = ref(false);
const picker = ref<HTMLInputElement>(), file = shallowRef<File>(), source = ref('');
const sample = ref<string | null>(null);
const samples = computed(() => props.core.map(c => ({value:c.code,label:c.code+' · '+tr(c.name,c.real_name)})));
const code = ref(''), kind = ref(''), faction = ref(''), season = ref('');
const result = shallowRef<Imported>(), front = ref(''), back = ref(''), flip = ref(false), artView = ref(false);
const output = computed(() => artView.value ? result.value?.card.picture_base64 : flip.value ? back.value : front.value);
const error = ref(''), status = ref('');
const processing = ref(false), translating = ref(false), translated = ref(false), copied = ref(false);
watch(() => processing.value || translating.value, value => emit('working', value), { flush: 'sync' });
async function copyPrompt() {
  if (!result.value?.prompt) return;
  try {
    await navigator.clipboard.writeText(result.value.prompt);
    copied.value = true;
  } catch {
    error.value = tr('请手动选中提示词并复制。', 'Select the prompt and copy it manually.');
  }
}
void loadGlossary();
function choices(category: string, keys: string[]) {
  return [{label:tr('自动','Auto'), value:''}, ...keys.map(value => ({
    label: entries.value.find(e => e.id === category + ':' + value)?.texts[tr('zh','en')] || value, value
  }))];
}
const types = computed(() => choices('type', ['investigator','asset','event','skill','enemy','treachery']));
const classes = computed(() => choices('class', ['guardian','seeker','rogue','mystic','survivor','neutral','mythos','weakness','multiclass']));
const versions = computed(() => [{label:tr('自动','Auto'),value:''},{label:tr('第二季','2nd'),value:'2.0'},{label:tr('第一季','1st'),value:'1.0'}]);
const methodLabel = computed(() => ({image:tr('图像匹配','Image match'),title:tr('卡名匹配','Name match'),
  manual:tr('指定卡号','Manual code'),ocr:tr('未关联卡库','No record')}[result.value?.method || '']));
const sourceLabel = computed(() => ({catalog:tr('卡库文本','Catalog text'),mixed:tr('卡库 + OCR','Catalog + OCR'),ocr:tr('OCR 原文','OCR')}[result.value?.textSource || '']));
function resetLayout() {
  kind.value = faction.value = season.value = '';
  invalidate();
}
function invalidate() {
  emit('ready');
  result.value = undefined;
  translated.value = copied.value = false;
  flip.value = artView.value = false;
  front.value = back.value = error.value = '';
}
function choose() {
  const input = picker.value!;
  void pick(input.files?.[0]);
  input.value = '';
}
async function useSample(value: string) {
  processing.value = true;
  try {
    const res = await fetch('/api/localizer/core/' + value);
    if (!res.ok) throw new Error(tr('样本读取失败', 'Sample unavailable'));
    language.value = 'en';
    await pick(new File([await res.blob()], value+'.webp', { type:'image/webp' }), value);
  } catch (e) { error.value = String(e); } finally { processing.value = false; }
}
async function pick(selected?: File, id?: string) {
  if (!selected) return;
  if (!['image/jpeg','image/png','image/webp','image/avif'].includes(selected.type) && !/\.(jpe?g|png|webp|avif)$/i.test(selected.name)) {
    error.value = tr('请选择 PNG、JPEG、WebP 或 AVIF 格式的卡图。', 'Choose a PNG, JPEG, WebP or AVIF card.');
    return;
  }
  if (selected.size > 16 * 1024 * 1024) {
    error.value = tr('图片不能超过 16 MB','Maximum image size is 16 MB');
    return;
  }
  URL.revokeObjectURL(source.value);
  source.value = URL.createObjectURL(selected);
  file.value = selected;
  sample.value = id || null;
  kind.value = faction.value = code.value = season.value = '';
  await run();
}
onBeforeUnmount(() => URL.revokeObjectURL(source.value));
async function run() {
  if (!file.value) return;
  invalidate();
  processing.value = true;
  status.value = restore.value ? tr('正在识别并修复插画…','Recognizing and restoring…') : tr('正在识别…','Recognizing…');
  try {
    const form = new FormData();
    form.append('image', file.value);
    for (const [key, value] of Object.entries({ language:language.value, target:target.value,
      code:onlyOCR.value ? 'ocr' : code.value.trim(), kind:kind.value, faction:faction.value,
      season:season.value, restore:restore.value ? '1' : '0' })) form.append(key, value);
    const data = (await httpClient.post<Imported>('/api/localizer/import', form,
      {headers:{'Content-Type':'multipart/form-data'}, timeout:180000})).data.data!;
    kind.value = data.kind;
    faction.value = data.faction;
    season.value = data.season;
    code.value = data.code;
    await render(data);
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
  finally { status.value = ''; processing.value = false; }
}
async function render(data: Imported) {
  status.value = tr('正在合成卡牌…','Rendering…');
  const preview = await CardService.generateCard(data.card);
  front.value = preview.image;
  back.value = data.kind === 'investigator' ? preview.back_image || '' : '';
  result.value = data;
  reviewedTitle.value = data.card.name || '';
  const name = (data.card.name || '').replace(/<[^>]*>|[<>"/\\|?*:]/g,'').trim();
  emit('ready', data.card, [data.code, name || tr('识别卡牌','Imported')].filter(Boolean).join('-'));
}

async function applyTranslation(card: Record<string, any>, translation = true) {
  if (!result.value || processing.value) return;
  processing.value = true;
  error.value = '';
  try {
    await render({ ...result.value, card: card as Draft });
    if (translation) translated.value = true;
    artView.value = flip.value = false;
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e);
  } finally {
    status.value = '';
    processing.value = false;
  }
}
</script>
<style scoped>
.importer { display:grid; gap:12px; padding:2px; }
.controls,.actions,.summary,figcaption { display:flex; align-items:center; flex-wrap:wrap; gap:10px; }
.controls { align-items:end; }
.controls label { flex:1 1 112px; }
.controls .samples { flex:2 1 200px; }
label { display:grid; gap:4px; font-size:13px; color:var(--fg-2); min-width:0; }
.drop,figure { background:var(--bg-3); border-radius:var(--r); margin:0; }
.drop { display:grid; place-items:center; gap:7px; cursor:pointer; color:var(--fg-2); border:1px dashed var(--line-2); padding:44px 12px; font:inherit; }
.drop:hover { border-color:var(--blue); color:var(--blue); }
.drop strong { color:var(--fg); font-size:16px; }
.drop .n-icon { color:var(--blue); margin-bottom:6px; }
.panes { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }
figure { display:grid; align-content:start; text-align:center; min-height:150px; padding:10px; }
figcaption { justify-content:center; min-height:24px; margin-bottom:8px; font-weight:600; }
figure :deep(.n-image) { justify-content:center; }
figure :deep(img) { max-width:100%; max-height:min(34dvh,340px); }
.status { display:grid; gap:8px; margin:auto; padding:26px 0; }
.summary,small,.status { color:var(--fg-2); font-size:13px; line-height:1.55; }
.summary strong { color:var(--fg); margin-right:auto; overflow-wrap:anywhere; }
.settings { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin:8px 0; }
.actions .n-button { margin-left:auto; }
summary { color:var(--fg-2); font-size:13px; font-weight:600; cursor:pointer; }
summary:hover { color:var(--blue); }
.advanced { padding-top:10px; border-top:1px solid var(--line); }
.prompt { display:flex; align-items:start; gap:10px; margin:10px 0; }
pre { white-space:pre-wrap; overflow-wrap:anywhere; margin:0; font:inherit; color:var(--fg-2); }
@media(max-width:650px) {
  .settings { grid-template-columns:1fr 1fr; }
  .panes { gap:6px; }
  figure { padding:6px; }
  figcaption { font-size:12px; gap:5px; }
  .prompt { flex-wrap:wrap; }
}
</style>
