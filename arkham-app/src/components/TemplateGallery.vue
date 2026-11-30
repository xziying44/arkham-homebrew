<template>
  <n-modal :show="show" @update:show="$emit('update:show', $event)">
    <n-card class="template-gallery-card" :bordered="false" size="huge" role="dialog" aria-modal="true">
      <template #header>
        <div class="template-gallery-header">
          <div>
            <div class="template-gallery-title">{{ $t('workspaceMain.fileTree.template.title') }}</div>
            <div class="template-gallery-subtitle">{{ $t('workspaceMain.fileTree.template.subtitle') }}</div>
          </div>
          <n-tag size="small" type="success" round>{{ versionLabel }}</n-tag>
        </div>
      </template>

      <div class="template-version-row">
        <span class="template-version-label">{{ $t('workspaceMain.fileTree.template.versionLabel') }}</span>
        <n-radio-group v-model:value="templateVersion" size="small">
          <n-radio-button value="2.0">{{ $t('workspaceMain.fileTree.template.version20') }}</n-radio-button>
          <n-radio-button value="1.0">{{ $t('workspaceMain.fileTree.template.version10') }}</n-radio-button>
        </n-radio-group>
      </div>

      <n-tabs v-model:value="activeCategory" type="segment" size="small" class="template-tabs">
        <n-tab-pane v-for="cat in templateCategories" :key="cat.key" :name="cat.key" :tab="categoryLabel(cat)" />
      </n-tabs>

      <div class="template-grid">
        <button
          v-for="tpl in filteredTemplates"
          :key="tpl.id"
          type="button"
          class="template-tile"
          :class="{ 'is-selected': selectedId === tpl.id }"
          @click="selectedId = tpl.id"
        >
          <img :src="templateVersion === '1.0' ? tpl.thumb10 : tpl.thumb20" :alt="templateLabel(tpl)" class="template-thumb" />
          <span class="template-label">{{ templateLabel(tpl) }}</span>
        </button>
      </div>

      <n-form class="template-name-form" @submit.prevent>
        <n-form-item :label="$t('workspaceMain.fileTree.template.nameLabel')" :show-feedback="false">
          <n-input
            v-model:value="cardName"
            :placeholder="$t('workspaceMain.fileTree.template.namePlaceholder')"
            clearable
            @keydown.enter="submit"
          />
        </n-form-item>
      </n-form>

      <template #footer>
        <n-space justify="space-between" align="center">
          <n-text depth="3" class="template-selected-hint">
            {{ selectedTemplate ? templateLabel(selectedTemplate) : $t('workspaceMain.fileTree.template.selectHint') }}
          </n-text>
          <n-space>
            <n-button @click="$emit('update:show', false)">
              {{ $t('workspaceMain.fileTree.template.cancel') }}
            </n-button>
            <n-button type="primary" :disabled="!selectedTemplate || !cardName.trim()" :loading="creating" @click="submit">
              {{ $t('workspaceMain.fileTree.template.create') }}
            </n-button>
          </n-space>
        </n-space>
      </template>
    </n-card>
  </n-modal>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { cardTemplates, templateCategories, type TemplateCategory, type TemplateVersion } from '@/config/cardTemplates';

interface Props {
  show: boolean;
  creating?: boolean;
  /** 默认选中的模板 id（可选） */
  initialTemplateId?: string;
}

const props = withDefaults(defineProps<Props>(), {
  creating: false,
  initialTemplateId: '',
});

const emit = defineEmits<{
  'update:show': [value: boolean];
  create: [payload: { templateId: string; name: string; version: TemplateVersion }];
}>();

const { t, locale } = useI18n();
const isEnglish = computed(() => String(locale.value).toLowerCase().startsWith('en'));
const templateLabel = (tpl: { label: string; labelEn: string }) =>
  isEnglish.value ? tpl.labelEn : tpl.label;
const categoryLabel = (cat: { label: string; labelEn: string }) =>
  isEnglish.value ? cat.labelEn : cat.label;
const activeCategory = ref<TemplateCategory>('event');
const templateVersion = ref<TemplateVersion>('2.0');
const selectedId = ref('');
const cardName = ref('');

const filteredTemplates = computed(() =>
  cardTemplates.filter((tpl) => tpl.category === activeCategory.value),
);

const selectedTemplate = computed(() => cardTemplates.find((tpl) => tpl.id === selectedId.value));
const versionLabel = computed(() =>
  templateVersion.value === '1.0'
    ? t('workspaceMain.fileTree.template.version10')
    : t('workspaceMain.fileTree.template.version20'),
);

/** 打开时重置，并默认选中该分类第一张 */
watch(
  () => props.show,
  (show) => {
    if (!show) return;
    const initial = cardTemplates.find((tpl) => tpl.id === props.initialTemplateId);
    templateVersion.value = '2.0'; // 每次打开默认 2.0 新版
    activeCategory.value = initial?.category ?? 'event';
    selectedId.value = initial?.id ?? filteredTemplates.value[0]?.id ?? '';
    cardName.value = t('workspaceMain.fileTree.template.defaultName');
  },
);

/** 切分类后保持选中项属于当前分类 */
watch(activeCategory, () => {
  if (!filteredTemplates.value.some((tpl) => tpl.id === selectedId.value)) {
    selectedId.value = filteredTemplates.value[0]?.id ?? '';
  }
});

function submit() {
  if (!selectedTemplate.value || !cardName.value.trim() || props.creating) return;
  emit('create', {
    templateId: selectedTemplate.value.id,
    name: cardName.value.trim(),
    version: templateVersion.value,
  });
}
</script>

<style scoped>
.template-gallery-card {
  width: min(92vw, 980px);
}
.template-gallery-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
.template-gallery-title {
  font-size: 18px;
  font-weight: 700;
  color: #1f2937;
}
.template-gallery-subtitle {
  margin-top: 4px;
  font-size: 12px;
  color: #6b7280;
}
.template-version-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}
.template-version-label {
  font-size: 13px;
  color: #4b5563;
}
.template-tabs {
  margin-bottom: 12px;
}
.template-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(132px, 1fr));
  gap: 12px;
  max-height: min(52vh, 520px);
  overflow: auto;
  padding: 2px;
}
.template-tile {
  appearance: none;
  border: 2px solid transparent;
  border-radius: 10px;
  background: #f8fafc;
  padding: 8px;
  cursor: pointer;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}
.template-tile:hover {
  border-color: #93c5fd;
  transform: translateY(-1px);
}
.template-tile.is-selected {
  border-color: #2080f0;
  box-shadow: 0 0 0 3px rgba(32, 128, 240, 0.18);
}
.template-thumb {
  width: 100%;
  aspect-ratio: 180 / 255;
  object-fit: contain;
  border-radius: 6px;
  background: #fff;
}
.template-label {
  font-size: 12px;
  color: #374151;
  text-align: center;
  line-height: 1.3;
}
.template-name-form {
  margin-top: 14px;
}
.template-selected-hint {
  font-size: 12px;
}
</style>
