<template>
  <n-modal :show="show" :mask-closable="!draft && !creating" :close-on-esc="!draft && !creating"
    @update:show="emit('update:show', $event)">
    <n-card class="template-gallery-card" :bordered="false" role="dialog" aria-modal="true" :aria-label="tr('title')">
      <template #header>
        <div class="gallery-header">
          <template v-if="draft">
            <n-button @click="leaveEditor">← {{ tr('library') }}</n-button>
            <small v-if="!draft.original && draft.card.type">{{ tr('builtin') }}</small>
          </template>
          <template v-else>
            <span>{{ tr('title') }}</span>
            <n-button @click="startEditor()" :disabled="creating">＋ {{ tr('blank') }}</n-button>
          </template>
        </div>
      </template>
      <div v-if="draft" class="template-editor">
        <FormEditPanel ref="editor" active :selected-file="draftFile" :template-draft="draft"
          :read-draft="() => null" :batch-saving="false" :show-file-tree="false"
          @show-preview="expanded = true" @template-saved="onSaved" @update-preview-image="preview = $event" @update-preview-side="side = $event" />
        <n-modal v-model:show="expanded">
          <img v-if="previewUrl" :src="previewUrl" :alt="draft.name" class="expanded-preview" @click="expanded = false" />
        </n-modal>
        <aside class="preview">
          <img v-if="previewUrl" :src="previewUrl" :alt="draft.name" />
          <small v-else>{{ tr('preview') }}</small>
        </aside>
      </div>
      <template v-else>
        <nav class="groups">
          <button v-for="key in [...templateGroups.map(g => g.key), 'mine']" :key="key"
            :aria-pressed="group === key" @click="selectGroup(key)">
            {{ tr(key) }} <span v-if="key === 'mine'">{{ items.length }}</span>
          </button>
        </nav>
        <div class="filter-row" v-if="group !== 'mine'">
          <div class="types">
            <button v-for="type in types" :key="type" :aria-pressed="category === type" @click="category = type">
              {{ type === 'weakness' ? tr(type) : displayType(type) }}
            </button>
          </div>
          <n-radio-group v-model:value="version" size="small" :aria-label="tr('versionLabel')">
            <n-radio-button value="2.0">{{ tr('version20') }}</n-radio-button>
            <n-radio-button value="1.0">{{ tr('version10') }}</n-radio-button>
          </n-radio-group>
        </div>
        <div v-else class="filter-row">
          <n-input v-model:value="search" clearable :placeholder="tr('search')" />
          <n-button @click="refresh()" :loading="loading">{{ tr('refresh') }}</n-button>
        </div>
        <div v-if="group === 'mine'" class="personal">
          <div class="personal-list" v-if="filtered.length">
            <button v-for="item in filtered" :key="item.id" :aria-pressed="selectedId === item.id"
              @click="selectedId = item.id">
              {{ item.name }}
              <small>{{ displayType(item.type) }} · {{ tr(item.version === '2.0' ? 'version20' : 'version10') }}</small>
            </button>
          </div>
          <div v-if="filtered.length" class="preview">
            <img v-if="personalImage" :src="personalImage" :alt="personal?.name" />
            <n-spin v-else-if="reading" />
            <small v-else>{{ tr('preview') }}</small>
          </div>
          <n-empty v-else-if="!loading" :description="items.length ? tr('noResults') : tr('empty')" />
        </div>
        <div v-else class="presets">
          <button v-for="item in presets" :key="item.id" :aria-pressed="selectedId === item.id"
            @click="selectedId = item.id">
            <img v-if="imageFor(item)" :src="imageFor(item)" alt="" />
            <div v-else class="placeholder">
              <n-spin v-if="!failed.has(cacheKey(item))" size="small" />
              <small v-else>{{ tr('preview') }}</small>
            </div>
            {{ displayTemplate(item) }}
          </button>
        </div>
        <div class="name-row">
          <label for="new-card-name">{{ tr('nameLabel') }}</label>
          <n-input id="new-card-name" v-model:value="name" :placeholder="tr('namePlaceholder')"
            :disabled="!selectedCard || creating" @keydown.enter.prevent="create" />
        </div>
        <n-text type="error" v-if="invalidName">{{ tr('invalidName') }}</n-text>
      </template>
      <template v-if="!draft" #footer>
        <div class="actions">
          <n-button @click="startEditor(selectedCard)" :disabled="!selectedCard || creating">{{ tr('edit') }}</n-button>
          <n-popconfirm v-if="personal" @positive-click="remove">
            <template #trigger>
              <n-button type="error" text :disabled="creating">{{ tr('remove') }}</n-button>
            </template>
            {{ tr('confirmDelete') }}
          </n-popconfirm>
          <n-button style="margin-left:auto" :disabled="creating" @click="emit('update:show', false)">{{ tr('cancel') }}</n-button>
          <n-button type="primary" :disabled="!canCreate" :loading="creating" @click="create">{{ tr('create') }}</n-button>
        </div>
      </template>
    </n-card>
  </n-modal>
</template>

<script setup lang="ts">
import { uiText } from '@/locales';
import { ref, computed, watch, reactive } from 'vue';
import { useI18n } from 'vue-i18n';
import { useMessage } from 'naive-ui';
import { CardService } from '@/api';
import type { CardData } from '@/api/types';
import { TemplateService, type TemplateSummary, type SavedTemplate } from '@/api/template-service';
import {
  cardTemplates, templateGroups, instantiate, templateThumbnail, typeName,
  type TemplateVersion, type TemplateCard, type TemplateDraft, type CardTemplate
} from '@/config/cardTemplates';
import FormEditPanel from './FormEditPanel.vue';

const props = defineProps<{ show: boolean; creating: boolean; blankName?: string }>();
const emit = defineEmits<{
  'update:show': [show: boolean];
  create: [payload: { card: TemplateCard; name: string }];
}>();
const { t } = useI18n();
const tr = (key: string) => t('workspaceMain.fileTree.template.' + key);
const displayType = (type: string) => uiText(typeName(type, false), typeName(type, true));
const displayTemplate = (item: typeof cardTemplates[number]) => {
  if (item.season || item.type === '遭遇小卡') return uiText(item.label, item.labelEn);
  const type = displayType(item.type);
  if (item.category === 'weakness') return uiText('弱点', 'Weakness') + ' · ' + type;
  const faction = item.label.split(' · ')[1];
  return faction ? type + ' · ' + uiText(faction, item.labelEn.split(' · ')[1] || faction) : type;
};
const message = useMessage();
const report = (error: unknown) => message.error(error instanceof Error ? error.message : tr('failed'));
const group = ref('player');
const types = computed(() => templateGroups.find(g => g.key === group.value)?.types || []);
const category = ref('事件卡');
const version = ref<TemplateVersion>('2.0');
const presets = computed(() => cardTemplates.filter(item => item.category === category.value &&
  (!item.season || item.season === version.value)));
const preset = computed(() => presets.value.find(item => item.id === selectedId.value));
const selectedId = ref('');
const name = ref('');
const items = ref<TemplateSummary[]>([]);
const search = ref('');
const filtered = computed(() => items.value.filter(item =>
  (item.name + ' ' + displayType(item.type)).toLowerCase().includes(search.value.trim().toLowerCase())));
const personal = ref<SavedTemplate>();
const personalImage = ref('');
const loading = ref(false);
const reading = ref(false);
const draft = ref<TemplateDraft>();
const editor = ref<InstanceType<typeof FormEditPanel>>();
const draftFile = computed(() => ({ path: '@template', type: 'card', label: draft.value?.name || tr('blank') }));
const expanded = ref(false);
const preview = ref<string | { front: string; back?: string }>('');
const side = ref<'front' | 'back'>('front');
const previewUrl = computed(() => typeof preview.value === 'string' ? preview.value : preview.value[side.value]);

function selectGroup(key: string) {
  if (key === group.value) return;
  if (group.value === 'mine') name.value = tr('defaultName');
  group.value = key;
  category.value = types.value[0] || '';
}

let request = 0;
async function refresh(prefer = selectedId.value) {
  const id = ++request;
  loading.value = true;
  try {
    const result = await TemplateService.list();
    if (id !== request) return;
    items.value = result.items;
    if (group.value === 'mine') selectedId.value = prefer;
    if (result.errors.length) message.warning(result.errors.join('\n'));
  } catch (err) {
    if (id === request) report(err);
  } finally {
    if (id === request) loading.value = false;
  }
}
watch(() => props.show, show => {
  items.value = [];
  search.value = '';
  name.value = tr('defaultName');
  if (show) {
    if (props.blankName !== undefined) startEditor(undefined, props.blankName.replace(/\.card$/i, ''));
    void refresh();
  } else {
    ++request;
    loading.value = false;
    expanded.value = false;
  }
});
watch([presets, filtered, () => props.show], () => {
  const choices = group.value === 'mine' ? filtered.value : presets.value;
  if (!choices.some(item => item.id === selectedId.value)) selectedId.value = choices[0]?.id || '';
});

async function thumbnail(data: TemplateCard) {
  const result = await CardService.generateCard(data as CardData, true);
  return result?.image || '';
}
const images = reactive<Record<string,string>>({});
const failed = reactive(new Set<string>());
const cacheKey = (item: CardTemplate) => version.value + item.id;
const imageFor = (item: CardTemplate) => templateThumbnail(item, version.value) || images[cacheKey(item)];
// 仅补绘当前分类缺失的缩略图，切换分类后停止排队。
watch([presets, version, () => props.show, draft], async (_, __, onCleanup) => {
  if (!props.show || draft.value) return;
  let stale = false;
  onCleanup(() => { stale = true; });
  for (const item of presets.value) {
    if (imageFor(item)) continue;
    const key = cacheKey(item);
    try {
      const instance = instantiate(item.defaults, '', version.value);
      images[key] = await thumbnail(instance.back?.s1_variant === 'blob' ? instance.back : instance);
      if (!images[key]) failed.add(key);
    } catch { failed.add(key); }
    if (stale) return;
  }
});

watch([selectedId, items, () => props.show, draft], async (_, __, onCleanup) => {
  personal.value = undefined;
  personalImage.value = '';
  reading.value = false;
  if (!props.show || draft.value || group.value !== 'mine' || !selectedId.value) return;
  let stale = false;
  onCleanup(() => { stale = true; });
  reading.value = true;
  try {
    const data = await TemplateService.read(selectedId.value);
    if (stale) return;
    personal.value = data;
    name.value = data.card.name || tr('defaultName');
    const image = await thumbnail(data.card).catch(() => '');
    if (!stale) personalImage.value = image;
  } catch (err) {
    if (!stale) report(err);
  } finally {
    if (!stale) reading.value = false;
  }
});

const selectedCard = computed(() => group.value === 'mine' ? personal.value?.card : preset.value?.defaults);
const cardName = computed(() => name.value.trim().replace(/\.card$/i, '').trim());
const invalidName = computed(() => /[\\/]/.test(cardName.value));
const canCreate = computed(() => selectedCard.value && cardName.value && !invalidName.value && !props.creating);
function create() {
  if (!canCreate.value || !selectedCard.value) return;
  const card = instantiate(selectedCard.value, cardName.value, personal.value ? undefined : version.value);
  emit('create', { name: cardName.value, card });
}

function startEditor(card?: TemplateCard, initialName = '') {
  preview.value = '';
  side.value = 'front';
  if (!card) {
    draft.value = { name: initialName, card: { name: initialName, version: '2.0', art_version: version.value, language: 'zh' } };
  } else if (personal.value) {
    draft.value = { name: personal.value.name, original: personal.value, card };
  } else if (preset.value) {
    draft.value = { name: displayTemplate(preset.value),
      card: instantiate(card, cardName.value, version.value) };
  }
}
function leaveEditor() {
  if (!editor.value?.hasUnsavedChanges || window.confirm(tr('discard'))) draft.value = undefined;
}
async function onSaved(item: TemplateSummary) {
  search.value = '';
  selectGroup('mine');
  await refresh(item.id);
  draft.value = undefined;
}
async function remove() {
  if (!personal.value) return;
  try {
    await TemplateService.remove(personal.value);
    await refresh();
  } catch (err) { report(err); }
}
</script>

<style scoped>
.template-gallery-card {
  width: min(1060px, 95vw);
  max-height: 94dvh;
  overflow: auto;
  color: var(--fg);
}
.gallery-header, .groups, .filter-row, .types, .actions, .name-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.gallery-header, .filter-row { justify-content: space-between; }
small { color: var(--fg-3); font-size: 13px; font-weight: 400; }
button:not(.n-button) {
  font: inherit;
  color: var(--fg-2);
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  padding: 5px 10px;
  cursor: pointer;
}
button:not(.n-button):hover { background: var(--bg-3); }
button:not(.n-button)[aria-pressed=true] { color: var(--blue); background: var(--blue-bg); }
.groups { border-bottom: 1px solid var(--line); gap: 18px; overflow-x: auto; white-space: nowrap; }
.groups button:not(.n-button) {
  padding: 0 4px 12px;
  font-weight: 600;
  border: none;
  border-radius: 0;
  border-bottom: 2px solid transparent;
}
.groups button[aria-pressed=true]:not(.n-button) { background: transparent; border-color: currentColor; }
.groups span { font-variant-numeric: tabular-nums; font-size: 12px; }
.filter-row { margin: 16px 0; }
.filter-row .n-radio-group { flex: none; }
.types, .actions { flex-wrap: wrap; }
.types { gap: 3px; }
.presets, .personal {
  display: grid;
  gap: 12px;
  max-height: 45dvh;
  overflow: auto;
}
.presets { grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); }
.presets button:not(.n-button) {
  background: var(--bg-3);
  padding: 10px;
  line-height: 1.5;
}
.presets button:not(.n-button):hover { border-color: var(--blue-line); }
.presets button:not(.n-button)[aria-pressed=true], .personal button:not(.n-button)[aria-pressed=true] {
  border-color: var(--blue);
  box-shadow: inset 0 0 0 1px var(--blue);
  background: var(--blue-bg);
}
.presets img, .placeholder {
  display: grid;
  place-items: center;
  width: 100%;
  height: clamp(120px, 22dvh, 206px);
  object-fit: contain;
  margin-bottom: 9px;
}
.presets button:only-child img { height: min(32dvh, 320px); }
.name-row { margin-top: 19px; white-space: nowrap; }
.personal { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); height: min(36dvh, 340px); }
.personal-list { overflow: auto; }
.personal-list button:not(.n-button) { text-align: left; width: 100%; padding: 10px 14px; overflow-wrap: anywhere; }
.personal-list small { display: block; margin-top: 5px; }
.personal .n-empty { grid-column: 1 / -1; align-self: center; }
.template-editor { display: flex; height: 72dvh; min-height: 0; border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
.preview { min-height: 0; display: flex; align-items: center; justify-content: center; background: var(--bg-3); padding: 14px; border-radius: 8px; }
.preview img { width: 100%; height: 100%; object-fit: contain; }
.expanded-preview { display: block; max-width: 94vw; max-height: 92dvh; object-fit: contain; cursor: zoom-out; }
.template-editor .preview { width: 28%; border-radius: 0; border-left: 1px solid var(--line); }
@media (max-width: 760px) {
  .template-gallery-card { --n-padding-left: 14px !important; }
  .filter-row:has(.types), .gallery-header { flex-wrap: wrap; }
  .filter-row .n-input { min-width: 0; }
  .presets { grid-template-columns: repeat(auto-fit, minmax(115px, 1fr)); }
  .groups, .actions { gap: 6px; }
  .template-editor .preview { display: none; }
  .template-editor :deep(.form-pane) { min-width: 0; }
}
</style>
