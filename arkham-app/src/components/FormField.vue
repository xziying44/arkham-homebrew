<template>
  <RuneDial v-if="dialKeys.has(field.key)"
    :field="field" :label="getCleanFieldName(field.name)" :value="value"
    @update:value="$emit('update:value', $event)" />

  <!-- 文本输入 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'text'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ field.key === 'build_code' ? $t('cardEditor.field.code') : getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <n-input v-if="field.key === 'name'" :value="plainName" @update:value="updateName"
      :placeholder="$t('cardEditor.field.pleaseEnter', { name: getCleanFieldName(field.name) })">
      <template #prefix>
        <n-button text size="small" :type="uniqueName ? 'primary' : 'default'"
          :title="t('bodyRichTextEditor.iconLabels.unique')" :aria-label="t('bodyRichTextEditor.iconLabels.unique')"
          :aria-pressed="uniqueName" @mousedown.prevent @click="toggleUnique">
          <span aria-hidden="true" class="unique-symbol" :class="{ inactive: !uniqueName }">🏅</span>
        </n-button>
      </template>
    </n-input>
    <n-input v-else :value="value" @update:value="$emit('update:value', $event)"
      :placeholder="field.key === 'build_code' ? $t('cardEditor.field.autoCode') : $t('cardEditor.field.pleaseEnter', { name: getCleanFieldName(field.name) })" />
  </n-form-item>

  <!-- 正文、风味、背面和标记效果共用同一套输入命令。 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'body-editor' || field.type === 'textarea'" :show-label="!textTab" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <BodyRichTextEditor
      :label="getCleanFieldName(field.name)"
      :placeholder="$t('cardEditor.field.pleaseEnter', { name: getCleanFieldName(field.name) })"
      :compact="!textTab && field.key !== 'body'"
      :maxlength="field.maxlength"
      :value="Array.isArray(value) ? value.join('\n') : (value || '')"
      :card-language="props.cardLanguage || 'zh'"
      @update:value="$emit('update:value', Array.isArray(value) ? $event.split('\n') : $event)"
    />
  </n-form-item>

  <!-- 数字输入 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'number'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <n-input-number :value="value" @update:value="$emit('update:value', $event)" :min="field.min" :max="field.max"
      :placeholder="field.key === 'victory' ? '—' : $t('cardEditor.field.pleaseEnter', { name: getCleanFieldName(field.name) })" />
  </n-form-item>

  <!-- 地点图标：下拉单选（带SVG图标） -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'select' && field.key === 'location_icon'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <n-select :value="value" @update:value="$emit('update:value', $event)" :options="field.options"
      :render-label="renderLocationOptionLabel"
      :consistent-menu-width="false"
      :placeholder="$t('cardEditor.field.pleaseSelect', { name: getCleanFieldName(field.name) })" />
  </n-form-item>

  <!-- 其他下拉单选 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'select'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <n-select :value="field.key === 'art_version' ? (value ?? '2.0') : field.key === 'signature_variant' ? (value ?? '') : value"
      @update:value="$emit('update:value', $event)" :options="field.options"
      :placeholder="$t('cardEditor.field.pleaseSelect', { name: getCleanFieldName(field.name) })" />
  </n-form-item>

  <!-- 多选数组 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'multi-select'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <SkillIconEditor v-if="field.key === 'submit_icon'" :items="Array.isArray(value) ? value : []"
      :options="field.options || []" :label="getCleanFieldName(field.name)" @update:value="$emit('update:value', $event)" />
    <div v-else class="multi-select-container">
      <n-select :value="null" :options="field.options"
        :render-label="field.key === 'location_link' ? renderLocationOptionLabel : undefined"
        :consistent-menu-width="false"
        :placeholder="$t('cardEditor.field.add', { name: getCleanFieldName(field.name) })"
        @update:value="$emit('add-multi-select-item', $event)" clearable />
      <div v-if="value && value.length > 0" class="selected-items">
        <n-tag v-for="(item, index) in value" :key="index" closable @close="$emit('remove-multi-select-item', index)"
          class="item-tag">
          <span class="loc-tag" v-if="field.key === 'location_link'">
            <img v-if="getLocationIconUrl(item)" :src="getLocationIconUrl(item) as string" class="loc-icon" />
            <span>{{ getMultiSelectLabelNoEmoji(item, field) }}</span>
          </span>
          <template v-else>{{ getMultiSelectLabel(item, field) }}</template>
        </n-tag>
      </div>
    </div>
  </n-form-item>

  <!-- 字符串数组 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'string-array'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <TraitEditor :language="props.cardLanguage || 'zh'" :items="Array.isArray(value) ? value : []" :label="getCleanFieldName(field.name)"
      @update:value="$emit('update:value', $event)" />
  </n-form-item>

  <!-- 遭遇组选择 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'encounter-group-select'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <div style="display:flex;gap:8px;width:100%;align-items:center">
      <n-select style="min-width:0;flex:1" :value="value" @update:value="$emit('update:value', $event)" :options="encounterGroupOptions"
      :placeholder="$t('cardEditor.field.pleaseSelect', { name: getCleanFieldName(field.name) })" :loading="loadingEncounterGroups" clearable filterable
        @focus="loadEncounterGroups" />
      <CardIconEditor kind="encounter" :value="value" @saved="useEncounterIcon" />
    </div>
  </n-form-item>

  <!-- 职阶选择器 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'class-selector'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <ClassSelector
      :language="props.cardLanguage || 'zh'"
      :value="value"
      :subclasses="props.subclasses || []"
      @update:value="$emit('update:value', $event)"
      @update:subclasses="$emit('update:subclasses', $event)"
    />
  </n-form-item>

  <!-- 槽位选择器 -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'slot-selector'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <SlotSelector :label="getCleanFieldName(field.name)" :value="value || ''" @update:value="$emit('update:value', $event)" />
  </n-form-item>

  <div v-else-if="field.type === 'image'" class="image-upload-container">
    <template v-if="value">
      <div class="asset-line">
        <img :src="imageSource" :alt="getCleanFieldName(field.name)" class="asset-thumb"
          @load="imageDimensions = ($event.target as HTMLImageElement).naturalWidth + ' × ' + ($event.target as HTMLImageElement).naturalHeight" />
        <div class="asset-details">
          <strong>{{ getCleanFieldName(field.name) }}</strong>
          <n-text depth="3">{{ imageDimensions }} px</n-text>
        </div>
        <n-upload class="replace-upload" :file-list="[]" :show-file-list="false" accept="image/*" @change="handleFileChange" :max="1">
          <n-button size="small">{{ uiText('更换图片', 'Replace') }}</n-button>
        </n-upload>
        <n-popconfirm @positive-click="$emit('remove-image')">
          <template #trigger>
            <n-button size="small" quaternary type="error" :aria-label="$t('cardEditor.field.delete')" :title="$t('cardEditor.field.delete')">
              <template #icon><n-icon :component="TrashOutline" /></template>
            </n-button>
          </template>
          {{ uiText('移除此图片及其布局设置？', 'Remove this image and its layout?') }}
        </n-popconfirm>
      </div>
      <slot name="editor"><img :src="imageSource" class="full-card" :alt="getCleanFieldName(field.name)" /></slot>
    </template>
    <n-upload v-else :file-list="[]" :show-file-list="false" accept="image/*" @change="handleFileChange" :max="1">
      <n-upload-dragger>
        <div class="upload-content">
          <n-icon size="32" :component="ImageOutline" />
          <strong>{{ $t('cardEditor.field.clickOrDragToUpload') }}</strong>
          <n-text depth="3">{{ $t('cardEditor.field.supportedFormats', {size: formatFileSize(field.maxSize || 5*1024*1024)}) }}</n-text>
        </div>
      </n-upload-dragger>
    </n-upload>
    <n-alert v-if="imageError" type="error" class="error-message">{{ imageError }}</n-alert>
  </div>

  <!-- 卡牌选择器：从工作区挑选一张 .card 作为值（如基础签名卡 / 相同卡） -->
  <n-form-item :show-feedback="false" v-else-if="field.type === 'card-select'" :path="field.key">
    <template #label>
      <div class="field-label">
        <span>{{ getCleanFieldName(field.name) }}</span>
        <n-button v-if="field.helpText" text @click="showHelpModal = true" class="help-button"
          :aria-label="$t('cardEditor.field.viewFieldDescription')" :title="$t('cardEditor.field.viewFieldDescription')">
          <template #icon>
            <n-icon :component="HelpCircleOutline" size="14" />
          </template>
        </n-button>
      </div>
    </template>
    <div class="card-link">
      <button type="button" class="link-picker" :title="value || $t('cardEditor.field.clickToSelectCard')"
        :aria-label="$t('cardEditor.field.clickToSelectCard') + (value ? ' ' + value : '')"
        @click="showCardBrowser = true">
        <n-icon :component="LinkOutline" />
        <span :class="{ placeholder: !value }">{{ value ? String(value).split(/[\\/]/).pop() : $t('cardEditor.field.clickToSelectCard') }}</span>
        <n-icon v-if="!value" :component="ChevronDownOutline" />
      </button>
      <button v-if="value" type="button" class="link-clear" :aria-label="$t('cardEditor.field.clear')"
        :title="$t('cardEditor.field.clear')" @click="$emit('update:value', '')">
        <n-icon :component="CloseOutline" />
      </button>
    </div>
    <n-modal v-model:show="showCardBrowser" preset="card" style="width: 80%; max-width: 800px;">
      <template #header>
        <n-text>{{ $t('cardEditor.field.selectCard') }}</n-text>
      </template>
      <div class="card-selector-content">
        <CardFileBrowser :visible="showCardBrowser" :single-select="true"
          @update:visible="showCardBrowser = $event"
          @confirm="onCardSelected" />
      </div>
    </n-modal>
  </n-form-item>

  <!-- 帮助文本模态框 -->
  <n-modal v-model:show="showHelpModal" preset="dialog" :title="$t('cardEditor.field.fieldDescription')" style="width: 600px;">
    <div class="help-content">
      <pre class="help-text">{{ field.helpText }}</pre>
    </div>
    <template #action>
      <n-space>
        <n-button @click="showHelpModal = false" type="primary">{{ $t('cardEditor.field.close') }}</n-button>
      </n-space>
    </template>
  </n-modal>
</template>

<script setup lang="ts">
import { uiText } from '@/locales';
import CardIconEditor from '@/components/CardIconEditor.vue';
import { ref, computed, h } from 'vue';
import type { UploadFileInfo } from 'naive-ui';
import { TrashOutline, ImageOutline, HelpCircleOutline, LinkOutline, ChevronDownOutline, CloseOutline } from '@vicons/ionicons5';
import { useMessage } from 'naive-ui';
import { useI18n } from 'vue-i18n'; // 新增
import type { FormField } from '@/config/cardTypeConfigs';
import { ConfigService } from '@/api';
import { getIconUrlByChinese } from '@/config/locationIcons';
// 导入新的特殊组件
import TraitEditor from './TraitEditor.vue';
import SkillIconEditor from './SkillIconEditor.vue';
import ClassSelector from './ClassSelector.vue';
import SlotSelector from './SlotSelector.vue';
import RuneDial from './RuneDial.vue';
import { dialKeys } from '@/config/cardFieldGroups';
import BodyRichTextEditor from './BodyRichTextEditor.vue';
import CardFileBrowser from './CardFileBrowser.vue';

interface Props {
  field: FormField;
  value: any;
  subclasses?: string[];
  cardLanguage?: string;
  textTab?: boolean;
}

const props = defineProps<Props>();

// 卡牌选择器（card-select 字段）
const showCardBrowser = ref(false);
const onCardSelected = (items: any[]) => {
  const item = (items || []).find((it) => it?.type === 'card');
  if (item?.fullPath) emit('update:value', item.fullPath);
  showCardBrowser.value = false;
};
const emit = defineEmits<{
  'update:value': [value: any];
  'icon-saved': [];
  'update:subclasses': [value: string[]];
  'add-multi-select-item': [value: string];
  'remove-multi-select-item': [index: number];
  'remove-image': [];
}>();

const { t } = useI18n();
const uniqueName = computed(() => /<独特>|🏅/.test(String(props.value ?? '')));
const plainName = computed(() => String(props.value ?? '').replace(/<独特>|🏅/g, ''));
function updateName(name: string) {
  const unique = uniqueName.value || /<独特>|🏅/.test(name);
  emit('update:value', (unique ? '<独特>' : '') + name.replace(/<独特>|🏅/g, ''));
}
function toggleUnique() {
  emit('update:value', (uniqueName.value ? '' : '<独特>') + plainName.value);
}

const message = useMessage();
const imageError = ref('');
const imageDimensions = ref('');
const imageSource = computed(() => !props.value || props.value.startsWith('data:') ? props.value : 'data:image/png;base64,' + props.value);
const showHelpModal = ref(false);
// 遭遇组相关状态
const encounterGroupOptions = ref<Array<{label: string, value: string}>>([]);
const loadingEncounterGroups = ref(false);
const useEncounterIcon = (name: string) => {
  emit('update:value', name);
  emit('icon-saved');
  void loadEncounterGroups();
};

// 加载遭遇组列表
const loadEncounterGroups = async () => {
  if (loadingEncounterGroups.value) {
    return;
  }
  try {
    loadingEncounterGroups.value = true;
    const encounterGroups = await ConfigService.getEncounterGroups();
    
    // 转换为select组件需要的格式
    encounterGroupOptions.value = encounterGroups.map(group => ({
      label: group,
      value: group
    }));
    
  } catch (error) {
    console.error('加载遭遇组列表失败:', error);
    message.error(t('cardEditor.field.loadEncounterGroupsFailed'));
    
    // 提供一个空选项，避免用户无法操作
    encounterGroupOptions.value = [
      { label: t('cardEditor.field.noAvailableEncounterGroups'), value: '' }
    ];
  } finally {
    loadingEncounterGroups.value = false;
  }
};

// 获取多选组件中项目的翻译标签
const getMultiSelectLabel = (itemValue: string, field: FormField): string => {
  if (!field.options || !Array.isArray(field.options)) {
    return itemValue; // 如果没有选项数组，返回原始值
  }

  const option = field.options.find(opt => opt.value === itemValue);
  return option ? option.label : itemValue; // 找到对应选项则返回标签，否则返回原始值
};

// 去掉emoji用于纯文本展示
const stripEmoji = (s: string): string => s.replace(/[^\u4e00-\u9fffa-zA-Z0-9\s]/g, '').trim();

const getMultiSelectLabelNoEmoji = (itemValue: string, field: FormField): string => {
  const label = getMultiSelectLabel(itemValue, field);
  return stripEmoji(label);
};

// 选项渲染：地点图标（带SVG）
const renderLocationOptionLabel = (option: any) => {
  const src = getIconUrlByChinese(option.value as string);
  const text = stripEmoji(String(option.label ?? option.value ?? ''));
  const imgStyle = 'width:14px;height:14px;display:inline-block;vertical-align:middle;object-fit:contain;';
  return h('div', { class: 'loc-opt', style: 'display:inline-flex;align-items:center;gap:6px;margin-top: 5px;' }, [
    src ? h('img', { src, class: 'loc-icon', style: imgStyle }) : null,
    h('span', { style: 'line-height:1;display:inline-block;vertical-align:middle;' }, text)
  ]);
};

const getLocationIconUrl = (value: string): string | null => getIconUrlByChinese(value);

// 去掉emoji和空格，获取纯净的字段名
const getCleanFieldName = (fieldName: string): string => {
  return fieldName.replace(/^[\p{Extended_Pictographic}\uFE0F\u200D\s]+/u, '').trim();
};

// 格式化文件大小
const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

// 验证图片文件
const validateImageFile = (file: File, field: FormField): string | null => {
  const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/svg+xml'];
  if (!validTypes.includes(file.type)) {
    return t('cardEditor.field.unsupportedImageFormat');
  }

  const maxSize = field.maxSize || 5 * 1024 * 1024;
  if (file.size > maxSize) {
    return t('cardEditor.field.fileSizeExceeded', { size: formatFileSize(maxSize) });
  }

  return null;
};

// 将文件转换为 base64
const fileToBase64 = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = reader.result as string;
      resolve(result);
    };
    reader.onerror = () => {
      reject(new Error(t('cardEditor.field.fileReadFailed')));
    };
    reader.readAsDataURL(file);
  });
};

// 处理文件选择
const handleFileChange = async (data: { file: UploadFileInfo; fileList: UploadFileInfo[] }) => {
  const { file } = data;

  if (!file.file) {
    return;
  }

  try {
    imageError.value = '';

    const error = validateImageFile(file.file, props.field);
    if (error) {
      imageError.value = error;
      return;
    }

    const base64 = await fileToBase64(file.file);
    const preview = new Image();
    preview.src = base64;
    await preview.decode();
    emit('update:value', base64);

  } catch (error) {
    console.error('处理图片文件失败:', error);
    imageError.value = t('cardEditor.field.imageProcessFailed');
  }
};
</script>

<style scoped>
.unique-symbol { font: 16px/1 'ArkhamTextIcons'; padding: 3px; }
.unique-symbol.inactive { opacity: .48; }
.card-link {
  display: flex;
  align-items: stretch;
  background: var(--bg-3);
  border: 1px solid var(--line-2);
  border-radius: var(--r);
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  height: 28px;
}
.card-link:hover, .card-link:focus-within { border-color: var(--blue); }
.link-picker, .link-clear {
  display: flex;
  align-items: center;
  padding: 0 9px;
  gap: 7px;
  border-radius: var(--r);
}
.link-picker { flex: 1; min-width: 0; }
.link-picker span {
  flex: 1;
  overflow: hidden;
  white-space: nowrap;
  text-align: left;
  text-overflow: ellipsis;
}
.link-picker .placeholder, .card-link .n-icon { color: var(--fg-3); }
.card-link .n-icon { flex: none; font-size: 15px; }
.link-clear:hover .n-icon { color: var(--red); }
.card-selector-content {
  height: 600px;
  max-height: 70vh;
  overflow: hidden;
}

/* 样式保持不变 */
.multi-select-container,
.image-upload-container {
  width: 100%;
}

.selected-items {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.item-tag {
  margin: 0;
}

/* 字段标签样式 */
.field-label {
  min-height: 20px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.help-button {
  color: var(--fg-3);
  min-width: 22px;
  min-height: 20px;
}
.help-button:hover { color: var(--blue); }

.loc-opt {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.loc-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
:deep(.n-base-select-menu .n-base-select-option) {
  padding: 4px 8px;
}
:deep(.n-base-select-menu .n-base-select-option__content) {
  display: inline-flex;
  align-items: center;
}
:deep(.loc-opt) {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
:deep(.loc-icon) {
  width: 14px;
  height: 14px;
}

/* 帮助文本模态框样式 */
.help-content {
  max-height: 400px;
  overflow-y: auto;
}

.help-text {
  white-space: pre-wrap;
  line-height: 1.6;
  font-family: inherit;
  margin: 0;
  padding: 16px;
  background: var(--bg-3);
  border-radius: 8px;
  word-wrap: break-word;
  font-size: 14px;
  color: var(--fg);
  
  /* --- 新增的核心代码 --- */
  -webkit-user-select: text; /* 兼容 WebKit (pywebview 在 macOS/Linux 上常用) */
  -moz-user-select: text;    /* 兼容 Firefox */
  -ms-user-select: text;     /* 兼容 IE/旧版 Edge */
  user-select: text;         /* 标准属性 */
}


/* 图片上传相关样式 */
.asset-line { display:flex; align-items:center; gap:10px; margin-bottom:12px; font-size:13px; }
.asset-thumb { width:52px; height:40px; object-fit:cover; border-radius:5px; border:1px solid var(--line); }
.asset-details { display:grid; flex:1; min-width:0; }
.asset-details .n-text { font-size:12px; }
.replace-upload { width:auto; }
.full-card { display:block; max-width:100%; max-height:380px; margin:auto; object-fit:contain; }
.upload-content { display:grid; justify-items:center; gap:7px; padding:18px 0; font-size:13px; }
.upload-content .n-icon { color:var(--blue); }
.upload-content .n-text { font-size:12px; }

.error-message {
  margin-top: 12px;
}

/* 上传组件样式优化 */
:deep(.n-upload-dragger) {
  border: 2px dashed var(--line);
  border-radius: 8px;
  transition: border-color 0.3s ease;
}

:deep(.n-upload-dragger:hover) {
  border-color: var(--blue);
}

:deep(.n-upload-dragger.n-upload-dragger--drag-over) {
  border-color: var(--blue);
  background: rgba(24, 144, 255, 0.02);
}
</style>
