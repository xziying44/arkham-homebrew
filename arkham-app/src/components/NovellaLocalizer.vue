<template>
  <n-modal :show="true" preset="card" class="novella-modal" style="width:min(860px,96vw);max-height:94dvh;overflow:auto"
    content-style="min-height:0;overflow:auto" size="small"
    :title="tr('从卡图导入', 'Import a card')" :mask-closable="false"
    :closable="!busy" :close-on-esc="!busy" @update:show="!$event && emit('close')">
    <template #header-extra>
      <n-radio-group size="small" :value="mode" :disabled="busy" @update:value="switchMode">
        <n-radio-button value="import">{{ tr('上传卡图', 'Upload') }}</n-radio-button>
        <n-radio-button value="novellas">{{ tr('小说卡', 'Novellas') }}</n-radio-button>
      </n-radio-group>
    </template>
    <n-alert v-if="mode === 'import' && error" type="error" closable @close="error = ''">
      {{ error }}
      <n-button v-if="!loaded" text @click="load">{{ tr('重新读取', 'Reload') }}</n-button>
    </n-alert>
    <div class="loading" v-if="mode === 'import' && !loaded && loading"><n-spin size="small" /></div>
    <CardFaceImport v-if="mode === 'import' && loaded" :ai="ai" :busy="busy" :core="core"
      @working="loading = $event" @ready="setImported" />
    <section v-if="mode === 'novellas'" class="localizer">
      <div class="row">
        <n-select class="pick" :aria-label="tr('选择小说卡', 'Choose a novella card')" filterable
          :options="options" :value="code" :loading="loading" :disabled="busy"
          :placeholder="tr('搜索编号、中文名或英文名', 'Search code or name')" @update:value="select" />
        <n-tag size="small" :type="ai ? 'success' : 'default'">
          {{ ai ? tr('本地模型就绪', 'Local AI ready') : tr('本地模型未配置', 'Local AI unavailable') }}
        </n-tag>
        <n-button type="primary" secondary :loading="restoring" :disabled="!ai || !item || busy" @click="restore">
          {{ restoring ? tr('正在修复插画', 'Restoring art') : tr('AI 修复插画', 'Restore artwork') }}
        </n-button>
      </div>
      <n-alert v-if="error" type="error" closable @close="error = ''">
        {{ error }}
        <n-button text @click="code ? select(code) : load()">{{ tr('重新读取', 'Reload') }}</n-button>
      </n-alert>
      <n-spin :show="loading || restoring">
        <div class="compare">
          <figure v-for="(image, i) in [item?.source, showBack ? backPreview : preview]" :key="i">
            <figcaption>{{ i ? tr('中文合成预览', 'Chinese preview') : tr('英文原卡', 'English source') }}
              <small v-if="i">{{ model || tr('原图裁切', 'Original crop') }}</small>
              <n-button v-if="i && backPreview" text type="primary" size="tiny" @click="showBack = !showBack">
                {{ showBack ? tr('查看正面', 'Front') : tr('查看背面', 'Back') }}
              </n-button>
            </figcaption>
            <n-image v-if="image" :src="image" :alt="i ? '中文预览' : 'English'" object-fit="contain" />
          </figure>
        </div>
      </n-spin>
      <div class="row" v-if="item">
        <n-button text type="primary" @click="details = !details">
          {{ details ? '▾' : '▸' }} {{ tr('修复提示词与蒙版', 'Prompt and mask') }}
        </n-button>
        <span class="grow"></span>
        <n-button v-if="model" text :disabled="busy" @click="applyArt(item.card.picture_base64, '')">
          {{ tr('还原插画', 'Reset artwork') }}
        </n-button>
        <n-button tag="a" size="small" :href="endpoint + '/kit'" download>{{ tr('下载 Agent 素材包', 'Download agent kit') }}</n-button>
        <input ref="uploader" hidden type="file" accept="image/png,image/jpeg,image/webp" @change="upload" />
        <n-button size="small" :disabled="busy" @click="uploader?.click()">{{ tr('导入修复插画', 'Import restored artwork') }}</n-button>
      </div>
      <div v-if="details && item" class="details">
        <n-image :src="item.mask" width="140" alt="Mask" />
        <pre>{{ item.prompt }}</pre>
      </div>
    </section>
    <template #footer>
      <div class="destination">
        <span class="folder" :title="destination">
          <n-icon :component="FolderOpenOutline" />
          <span>{{ destination }}</span>
        </span>
        <span v-if="draft">{{ tr('不会覆盖同名文件', 'Existing files are kept') }}</span>
      </div>
      <div v-if="draft?.footer_icon_path === 'official-footer-hoth.svg'" class="note">
        {{ tr('将附上小说卡包标，并保留已有位置设置。', 'The novella icon will keep its existing placement.') }}
      </div>
      <div class="row create-actions">
        <n-input v-if="draft" :value="filename" class="pick" :disabled="busy"
          :input-props="{ 'aria-label': tr('新文件名', 'New filename') }" @update:value="rename"
          @keydown.enter.prevent="save">
          <template #suffix v-if="!filename.endsWith('.card')">.card</template>
        </n-input>
        <span v-else class="grow note">{{ tr('预览后可继续编辑文字和插画。', 'Edit text and art after the preview.') }}</span>
        <n-button :disabled="busy" @click="emit('close')">{{ tr('取消', 'Cancel') }}</n-button>
        <n-button type="primary" :loading="saving" :disabled="!canSave" @click="save">
          {{ tr('创建并编辑', 'Create and edit') }}
        </n-button>
      </div>
    </template>
  </n-modal>
</template>
<script setup lang="ts">
import CardFaceImport from './CardFaceImport.vue';
import { FolderOpenOutline } from '@vicons/ionicons5';
import { ref, shallowRef, computed, onMounted } from 'vue';
import { useI18n } from 'vue-i18n';
import { CardService, WorkspaceService } from '@/api';
import { httpClient } from '@/api/http-client';
import { listIcons, saveIcon } from '@/api/card-icons';
import type { CardData } from '@/api/types';

interface Entry { code: string; name: string; real_name: string; type_code: string }
type Draft = CardData & {
  picture_base64: string;
  footer_icon_path?: string;
  back?: CardData & { share_front_picture?: number | string; picture_layout?: { mode: string; scale: number } };
};
interface Prepared { card: Draft; source: string; mask: string; prompt: string }
const props = defineProps<{ parentPath?: string; initialName?: string }>();
const emit = defineEmits<{ close: []; 'open-card': [filename: string, cardType?: string] }>();
const { locale } = useI18n();
const tr = (zh: string, en: string) => locale.value === 'en' ? en : zh;
const cards = ref<Entry[]>([]);
const core = ref<Entry[]>([]);
const loaded = ref(false);
const mode = ref('import');
const destination = computed(() => [tr('工作区', 'Workspace'), props.parentPath].filter(Boolean).join(' / '));
const customName = ref(props.initialName?.trim().replace(/\.card$/i, '') || '');
function rename(value: string) {
  customName.value = filename.value = value;
  error.value = '';
}
function setImported(card?: Draft, name = '') {
  draft.value = card;
  filename.value = customName.value || name;
  error.value = '';
}
function switchMode(value: string) {
  if (mode.value === value) return;
  mode.value = value;
  setImported();
  if (value === 'novellas') {
    if (cards.value.length) void select(code.value || cards.value[0].code);
    else error.value = tr('未找到小说卡数据', 'No novella cards available');
  }
}
const options = computed(() => {
  const groups: {type: 'group'; label: string; key: string; children: {label: string; value: string}[]}[] = [];
  for (const c of cards.value) {
    if (c.type_code === 'investigator' || !groups.length)
      groups.push({ type: 'group', label: c.name, key: 'g' + c.code, children: [] });
    groups[groups.length - 1].children.push({ label: [c.code, c.name, c.real_name].join(' · '), value: c.code });
  }
  return groups;
});
const ai = ref(false);
const code = ref('');
const endpoint = computed(() => '/api/localizer/' + code.value);
const item = shallowRef<Prepared>();
const draft = shallowRef<Draft>();
const model = ref('');
const preview = ref('');
const backPreview = ref('');
const showBack = ref(false);
const details = ref(false);
const filename = ref('');
const error = ref('');
const loading = ref(false);
const saving = ref(false);
const restoring = ref(false);
const busy = computed(() => loading.value || saving.value || restoring.value);
const basename = computed(() => filename.value.trim().replace(/\.card$/i, '').trim());
const canSave = computed(() => !busy.value && !!draft.value && !!basename.value &&
  (mode.value === 'import' || !!preview.value));
const uploader = ref<HTMLInputElement>();
function report(e: unknown) { error.value = e instanceof Error ? e.message : String(e); }

async function load() {
  loading.value = true;
  error.value = '';
  try {
    const data = (await httpClient.get<{cards: Entry[]; core: Entry[]; ai: boolean}>('/api/localizer/catalog')).data.data!;
    cards.value = [...data.cards].sort((a,b) => a.code.localeCompare(b.code));
    ai.value = data.ai;
    core.value = data.core || [];
    loaded.value = true;
    if (mode.value === 'novellas' && cards.value.length) await select(cards.value[0].code);
  } catch (e) { report(e); } finally { loading.value = false; }
}
onMounted(load);

async function select(value: string) {
  code.value = value;
  loading.value = true;
  item.value = draft.value = undefined;
  showBack.value = false;
  error.value = model.value = backPreview.value = preview.value = '';
  filename.value = customName.value || value + '-' + cards.value.find(c => c.code === value)!.name;
  try {
    const prepared = (await httpClient.get<Prepared>(endpoint.value, { timeout: 60000 })).data.data!;
    item.value = prepared;
    await applyArt(prepared.card.picture_base64, '');
  } catch (e) { report(e); } finally { loading.value = false; }
}

async function applyArt(picture_base64: string, label: string) {
  loading.value = true;
  error.value = '';
  try {
    const original = item.value!.card;
    const card = { ...original, picture_base64 };
    // The reverse has a separate crop. Keep the same framing after a 2×
    // restoration or an agent import at a different resolution.
    const layout = original.back?.picture_layout;
    if (Number(original.back?.share_front_picture) === 1 && layout?.mode === 'custom' && original.picture_base64 !== picture_base64) {
      const [before, after] = await Promise.all([original.picture_base64, picture_base64].map(async src => {
        const image = new Image();
        image.src = src;
        await image.decode();
        return image.naturalWidth;
      }));
      card.back = { ...original.back, picture_layout: { ...layout, scale: layout.scale * before / after } };
    }
    const result = await CardService.generateCard(card);
    preview.value = result.image;
    backPreview.value = card.type === '调查员' ? result.back_image || '' : '';
    draft.value = card;
    model.value = label;
  } catch (e) { report(e); } finally { loading.value = false; }
}

async function restore() {
  restoring.value = true;
  error.value = '';
  try {
    const result = (await httpClient.post<{ picture_base64: string; model: string }>(
      endpoint.value + '/restore', {}, { timeout: 180000 })).data.data!;
    await applyArt(result.picture_base64, result.model);
  } catch (e) { report(e); } finally { restoring.value = false; }
}

async function upload() {
  const file = uploader.value?.files?.[0];
  if (!file || !item.value) return;
  uploader.value!.value = '';
  loading.value = true;
  try {
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 16 * 1024 * 1024)
      throw new Error(tr('请选择不超过 16 MB 的 PNG、JPG 或 WebP 图像', 'Use a PNG, JPG or WebP up to 16 MB'));
    const data = await new Promise<string>((resolve,reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.onerror = () => reject(reader.error);
      reader.readAsDataURL(file);
    });
    const [original, fixed] = await Promise.all([item.value.card.picture_base64, data].map(async src => {
      const image = new Image();
      image.src = src;
      await image.decode();
      return image;
    }));
    if (Math.abs(fixed.width * original.height / (original.width * fixed.height) - 1) > 0.025
        || fixed.width < original.width || fixed.width * fixed.height > 36000000)
      throw new Error(tr('请保持插画比例和原始分辨率，最多 3600 万像素', 'Keep the crop ratio and at least the original resolution, up to 36 MP'));
    await applyArt(data, tr('导入插画', 'Imported'));
  } catch (e) { report(e); } finally { loading.value = false; }
}

// Keep preview read-only. Both import modes save through this method.
async function ensureNovellaFooter(card: Draft) {
  const filename = card.footer_icon_path;
  if (filename !== 'official-footer-hoth.svg') return;
  // Preserve existing artwork and user-defined placement.
  if ((await listIcons('footer')).some(icon => icon.value === filename)) return;
  const response = await fetch('/official-icons/footer.json');
  const icons: {glyph: string; svg: string}[] = response.ok ? await response.json() : [];
  const svg = icons.find(icon => icon.glyph === 'novella')?.svg;
  if (!svg) throw new Error(tr('找不到小说卡扩展包图标', 'Novella collection icon unavailable'));
  // Use the calibrated mark for each template, as in the offline agent kit.
  await saveIcon('footer', {filename, svg}, {scale: 100, x: 0, y: 0});
}

async function save() {
  if (!canSave.value || !draft.value) return;
  if (/[\\/:*?"<>|]/.test(basename.value) || basename.value.endsWith('.')) {
    error.value = tr('文件名含有无效字符，请修改后再创建。', 'Remove invalid filename characters.');
    return;
  }
  saving.value = true;
  const name = basename.value + '.card';
  const path = props.parentPath ? props.parentPath + '/' + name : name;
  try {
    await ensureNovellaFooter(draft.value);
    await WorkspaceService.createFile(name, JSON.stringify(draft.value, null, 2), props.parentPath);
    emit('open-card', path, draft.value.type);
    emit('close');
  } catch (e) { report(e); } finally { saving.value = false; }
}
</script>
<style scoped>
.loading { display: grid; place-items: center; height: 180px; }
.destination, .folder { display: flex; align-items: center; gap: 6px; }
.destination { justify-content: space-between; flex-wrap: wrap; margin-bottom: 8px; }
.destination, .note { color: var(--fg-2); font-size: 12px; line-height: 1.5; }
.folder { min-width: 0; }
.folder span { overflow: hidden; white-space: nowrap; text-overflow: ellipsis; text-align: left; }
.folder :deep(.n-icon) { flex: none; }
.create-actions { justify-content: flex-end; }
.localizer { display: grid; gap: 14px; }
.row, figcaption { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; }
.grow { flex: 1; }
.pick { flex: 1 1 220px; min-width: 0; }
.compare { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 14px; }
figure { margin: 0; min-height: 180px; padding: 12px; border-radius: 8px; background: var(--bg-3); text-align: center; }
figcaption { justify-content: center; margin-bottom: 12px; font-weight: 600; }
small { font-weight: 400; color: var(--fg-2); }
figure :deep(img) { max-height: 48dvh; max-width: 100%; }
.details { display: flex; gap: 16px; align-items: start; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; font: inherit; margin: 0; color: var(--fg-2); }
@media(max-width: 660px) {
  .compare { grid-template-columns: 1fr; }
  .create-actions .pick { flex-basis: 100%; }
  .destination > :last-child:not(.folder) { display: none; }
  .details { flex-direction: column; }
}
</style>
