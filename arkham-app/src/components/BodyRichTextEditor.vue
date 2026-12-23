<template>
  <div class="body-rich-text-editor" :class="{ compact }">
    <div class="editor-toolbar" role="group" :aria-label="tr('文本工具栏', 'Text toolbar')">
      <div class="toolbar-group">
        <button type="button" class="tool" v-for="key in formatKeys" :key="key"
          :title="tip(key)" :aria-label="tip(key)" @mousedown.prevent @click="insertTag(key)">
          <strong v-if="key === 'bold'">B</strong>
          <em v-else-if="key === 'italic'">I</em>
          <n-icon v-else-if="key === 'trait'" :component="PricetagOutline" />
          <span v-else class="align-icon" :class="'align-icon--' + key" aria-hidden="true">
            <span></span><span></span><span></span>
          </span>
        </button>
        <button type="button" class="tool" :title="tip('flavor')" :aria-label="tip('flavor')"
          @mousedown.prevent @click="showFlavorModal = true">
          <n-icon :component="ChatbubbleEllipsesOutline" />
        </button>
      </div>
      <div class="toolbar-group">
        <n-popover trigger="click" placement="bottom-start" :width="252" v-model:show="showKeywordPopover">
          <template #trigger>
            <button type="button" class="tool menu" :title="t('bodyRichTextEditor.keywords')" :aria-label="t('bodyRichTextEditor.keywords')" :aria-expanded="showKeywordPopover" @mousedown.prevent>
              <n-icon :component="SparklesOutline" />
              <span>{{ t('bodyRichTextEditor.keywords') }}</span>
              <n-icon class="caret" :component="ChevronDownOutline" />
            </button>
          </template>
          <div class="keyword-list">
            <button type="button" v-for="keyword in keywordList" :key="keyword.value"
              class="keyword-item" @click="handleKeywordSelect(keyword.value)">
              <span>{{ keyword.label }}</span>
              <span class="keyword-tag">{{ keyword.value }}</span>
            </button>
          </div>
        </n-popover>
        <n-popover trigger="click" placement="bottom-start" style="width: min(422px, 96vw); box-sizing: border-box; padding: 10px"
          v-model:show="showIconPopover">
          <template #trigger>
            <button type="button" class="tool menu" :title="t('bodyRichTextEditor.icons')" :aria-label="t('bodyRichTextEditor.icons')" :aria-expanded="showIconPopover" @mousedown.prevent>
              <n-icon :component="GridOutline" />
              <span>{{ t('bodyRichTextEditor.icons') }}</span>
              <n-icon class="caret" :component="ChevronDownOutline" />
            </button>
          </template>
          <n-input ref="iconSearch" v-model:value="query" size="small" clearable
            :placeholder="tr('搜索图标，或在正文输入 / 调出', 'Search icons or type / in the editor')"
            @keydown.enter="insertFirstMatch" @keydown.esc="showIconPopover = false">
            <template #prefix><n-icon :component="SearchOutline" /></template>
          </n-input>
          <TextIconGrid :icons="filteredIcons" @choose="handleIconSelect">
            {{ tr('没有匹配的图标', 'No matching icons') }}
          </TextIconGrid>
        </n-popover>
      </div>
      <div class="toolbar-group actions">
        <n-dropdown trigger="click" placement="bottom-end" :options="insertOptions" @select="runAction">
          <button type="button" class="tool menu" :aria-label="tr('更多插入', 'Insert more')" :title="tr('更多插入', 'Insert more')" @mousedown.prevent>
            <n-icon :component="AddOutline" /><span>{{ tr('插入', 'Insert') }}</span>
            <n-icon class="caret" :component="ChevronDownOutline" />
          </button>
        </n-dropdown>
        <n-dropdown trigger="click" placement="bottom-end" :options="toolOptions" @select="runAction">
          <button type="button" class="tool menu" :aria-label="tr('工具', 'Tools')" :title="tr('工具', 'Tools')" @mousedown.prevent>
            <n-icon :component="OptionsOutline" /><span>{{ tr('工具', 'Tools') }}</span>
            <n-icon class="caret" :component="ChevronDownOutline" />
          </button>
        </n-dropdown>
      </div>
      <span v-if="compact" class="compact-count">{{ characterCount }}{{ maxlength ? '/' + maxlength : tr(' 字', ' chars') }}</span>
    </div>

    <!-- Editor with Line Numbers -->
    <div class="editor-container">
      <div v-show="numbered" class="line-numbers" aria-hidden="true" ref="lineNumbersRef">
        <div class="line-number-spacer" :style="{ height: lineNumberPaddingTop + 'px' }" />
        <div v-for="(lineInfo, index) in visibleLineInfoList" :key="lineNumberStartIndex + index"
          class="line-number" :style="{ height: lineInfo.height + 'px' }">
          {{ lineInfo.lineNum > 0 ? lineInfo.lineNum : '' }}
        </div>
        <div class="line-number-spacer" :style="{ height: lineNumberPaddingBottom + 'px' }" />
      </div>
      <textarea
        ref="textareaRef"
        class="editor-textarea"
        :value="value"
        :spellcheck="spellcheckEnabled"
        :aria-label="label || tr('卡牌文本', 'Card text')"
        :maxlength="maxlength"
        :placeholder="placeholder"
        @pointerdown="closeSlash"
        @blur="closeSlash"
        @compositionstart="closeSlash"
        @selectionchange="updateLastCursor"
        @select="updateLastCursor"
        @keyup="updateLastCursor"
        @input="handleInput"
        @scroll="syncScroll"
        @keydown="handleKeydown"
      />
    </div>

    <n-popover v-if="slash && slashIcons.length" trigger="manual" :show="true"
      :x="slashBounds.left" :y="slash.anchor.y" :placement="slash.anchor.placement"
      :flip="false" :show-arrow="false" :animated="false"
      :style="{ width: slashBounds.width + 'px',
        boxSizing: 'border-box', padding: '10px', '--grid-height': slash.anchor.available + 'px' }">
      <div class="slash-heading" @mousedown.prevent>
        <strong>/{{ slash.query }}</strong>
        <span>{{ slash.query ? tr('回车插入 · Esc 取消', 'Enter to insert · Esc to dismiss')
          : tr('输入简码 · 空格保留 /', 'Type a code · Space keeps /') }}</span>
      </div>
      <TextIconGrid :icons="slashIcons" :active="highlight" @choose="chooseSlash" />
    </n-popover>

    <div v-if="!compact" class="editor-status">
      <span>{{ tr('第 ' + activeLine + ' 行', 'Ln ' + activeLine) }}</span>
      <span v-if="selectionCount">{{ tr('选中 ' + selectionCount, selectionCount + ' selected') }}</span>
      <span>{{ characterCount }} {{ tr('字', 'chars') }}</span>
      <button v-if="!isEnglishCard" type="button" class="check-toggle" :aria-expanded="showCheck"
        @click="showCheck = !showCheck">{{ checkLabel }}</button>
      <label v-else>{{ t('bodyRichTextEditor.spellcheck') }}
        <n-switch v-model:value="spellcheckEnabled" size="small" :aria-label="t('bodyRichTextEditor.spellcheck')" />
      </label>
    </div>

    <section v-if="showCheck && !isEnglishCard" class="term-check" :aria-label="checkLabel">
      <div class="check-row">
        <span role="status">{{ suggestions.length
          ? tr('点击建议定位原文，空格显示为 ·', 'Select a suggestion to locate it. · marks a space.')
          : tr('未发现关键词格式或职阶用词问题', 'No keyword format or class name issues found') }}</span>
        <button v-if="suggestions.length > 1" type="button" :disabled="overLimit(suggestions)"
          @click="correct(suggestions)">{{ tr('全部应用', 'Apply all') }}</button>
        <button type="button" @click="showCheck = false">{{ tr('收起', 'Close') }}</button>
      </div>
      <div class="check-list">
        <div class="check-row" v-for="item in suggestions" :key="item.start">
          <button type="button" class="check-example" @click="locate(item)">
            <span>{{ tr('第 ' + item.line + ' 行', 'Ln ' + item.line) }} · {{ checkReasons[item.kind] }}</span>
            <span>{{ visibleSpaces(item.original) }} → {{ visibleSpaces(item.replacement) }}</span>
          </button>
          <button type="button" :disabled="overLimit([item])" @click="correct([item])">
            {{ overLimit([item]) ? tr('超出字数', 'Too long') : tr('应用', 'Apply') }}
          </button>
        </div>
      </div>
    </section>

    <!-- Flavor Config Modal -->
    <n-modal
      v-model:show="showFlavorModal"
      preset="dialog"
      :title="t('bodyRichTextEditor.flavorModal.title')"
      style="width: min(480px, 94vw); max-height: 92dvh; overflow-y: auto;"
    >
      <n-form label-placement="left" label-width="120px">
        <n-form-item :label="t('bodyRichTextEditor.flavorModal.align')">
          <n-select
            v-model:value="flavorConfig.align"
            :options="alignOptions"
            style="width: 100%;"
          />
        </n-form-item>
        <n-form-item :label="t('bodyRichTextEditor.flavorModal.padding')">
          <n-input-number
            v-model:value="flavorConfig.padding"
            :min="0"
            :max="99"
            style="width: 100%;"
          />
        </n-form-item>
        <n-form-item :label="t('bodyRichTextEditor.flavorModal.quote')">
          <n-switch v-model:value="flavorConfig.quote" />
        </n-form-item>
        <n-form-item :label="t('bodyRichTextEditor.flavorModal.flex')">
          <n-switch v-model:value="flavorConfig.flex" />
        </n-form-item>
      </n-form>
      <template #action>
        <n-space>
          <n-button @click="showFlavorModal = false">{{ t('bodyRichTextEditor.common.cancel') }}</n-button>
          <n-button type="primary" @click="insertFlavorTag">{{ t('bodyRichTextEditor.common.confirm') }}</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- Icon Block Modal -->
    <n-modal
      v-model:show="showIblockModal"
      preset="dialog"
      :title="t('bodyRichTextEditor.iblockModal.title')"
      style="width: min(720px, 94vw); max-height: 92dvh; overflow-y: auto;"
    >
      <n-form label-placement="left" label-width="120px">
        <n-form-item :label="t('bodyRichTextEditor.iblockModal.icon')">
          <div class="icon-grid icon-grid--selectable">
            <button type="button"
              v-for="icon in iconList"
              :key="icon.key"
              class="icon-grid-item"
              :title="icon.label"
              :aria-pressed="icon.value === iblockConfig.icon"
              :class="{ active: icon.value === iblockConfig.icon }"
              @click="iblockConfig.icon = icon.value"
            >
              <span class="card-symbol" aria-hidden="true">{{ icon.token }}</span>
              <span class="icon-label">{{ icon.label }}</span>
            </button>
          </div>
        </n-form-item>
        <n-form-item :label="t('bodyRichTextEditor.iblockModal.gap')">
          <n-input-number
            v-model:value="iblockConfig.gap"
            :min="0"
            :max="200"
            style="width: 100%;"
          />
        </n-form-item>
      </n-form>
      <template #action>
        <n-space>
          <n-button @click="showIblockModal = false">{{ t('bodyRichTextEditor.common.cancel') }}</n-button>
          <n-button type="primary" @click="insertIblockTag">{{ t('bodyRichTextEditor.common.confirm') }}</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- Column Layout Modal -->
    <n-modal
      v-model:show="showColumnModal"
      preset="dialog"
      :title="t('bodyRichTextEditor.columnModal.title')"
      style="width: min(760px, 94vw); max-height: 92dvh; overflow-y: auto;"
    >
      <n-form label-placement="left" label-width="120px">
        <n-form-item :label="t('bodyRichTextEditor.columnModal.gap')">
          <n-input-number
            :value="columnConfig.gap"
            :min="0"
            :max="100"
            :precision="0"
            style="width: 100%;"
            @update:value="handleGapChange"
          />
        </n-form-item>
        <n-form-item :label="t('bodyRichTextEditor.columnModal.count')">
          <n-input-number
            :value="columnConfig.colCount"
            :min="2"
            :max="4"
            :precision="0"
            style="width: 100%;"
            @update:value="handleColumnCountChange"
          />
        </n-form-item>
        <div class="column-config-list">
          <div
            v-for="(col, index) in visibleColumns"
            :key="index"
            class="column-config-item"
          >
            <div class="column-config-header">
              <n-text strong>{{ t('bodyRichTextEditor.columnModal.columnTitle', { index: index + 1 }) }}</n-text>
              <n-text depth="3">{{ t('bodyRichTextEditor.columnModal.weightHint') }}</n-text>
            </div>
            <n-space vertical size="small">
              <n-input-number
                v-model:value="col.weight"
                :min="1"
                :max="99"
                :precision="0"
                style="width: min(220px, 100%);"
              >
                <template #suffix>wt</template>
              </n-input-number>
              <n-checkbox v-model:checked="col.wrapIblock">
                {{ t('bodyRichTextEditor.columnModal.wrapIblock') }}
              </n-checkbox>
              <n-input
                v-model:value="col.text"
                type="textarea"
                :autosize="{ minRows: 2, maxRows: 5 }"
                :placeholder="t('bodyRichTextEditor.columnModal.textPlaceholder')"
              />
            </n-space>
          </div>
        </div>
      </n-form>
      <template #action>
        <n-space>
          <n-button @click="closeColumnModal">{{ t('bodyRichTextEditor.common.cancel') }}</n-button>
          <n-button type="primary" @click="insertColumnLayout">{{ t('bodyRichTextEditor.columnModal.confirm') }}</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- Font Size Modal -->
    <n-modal
      v-model:show="showSizeModal"
      preset="dialog"
      :title="t('bodyRichTextEditor.sizeModal.title')"
      style="width: min(320px, 94vw); max-height: 92dvh; overflow-y: auto;"
    >
      <n-form label-placement="left" label-width="80px">
        <n-form-item :label="t('bodyRichTextEditor.sizeModal.value')">
          <n-input-number
            v-model:value="fontSizeValue"
            :min="-99"
            :max="99"
            style="width: 100%;"
          />
        </n-form-item>
      </n-form>
      <template #action>
        <n-space>
          <n-button @click="showSizeModal = false">{{ t('bodyRichTextEditor.common.cancel') }}</n-button>
          <n-button type="primary" @click="insertSizeTag">{{ t('bodyRichTextEditor.common.confirm') }}</n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { uiText } from '@/locales';
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue';
import { useI18n } from 'vue-i18n';
import { createCardTextChecker, applySuggestions, type TextSuggestion } from '@/utils/cardTextCheck';
import { entries, loadGlossary } from '@/utils/useGlossary';
import TextIconGrid from './TextIconGrid.vue';
import { iconAnchor, iconCommand, iconMenuBounds, matchingIcons } from '@/utils/textIconMenu';
import textIcons from '../config/textIcons.json';
import {
  PricetagOutline, ChatbubbleEllipsesOutline, SparklesOutline, ChevronDownOutline,
  GridOutline, SearchOutline, AddOutline, OptionsOutline
} from '@vicons/ionicons5';

interface Props {
  value: string;
  cardLanguage?: string;
  label?: string;
  placeholder?: string;
  compact?: boolean;
  maxlength?: number;
}

interface Emits {
  (e: 'update:value', value: string): void;
}

const props = withDefaults(defineProps<Props>(), {
  cardLanguage: 'zh'
});
const emit = defineEmits<Emits>();

const { t } = useI18n();
const tr = uiText;
const formatKeys = ['bold', 'italic', 'trait', 'center', 'right'] as const;
const tip = (key: string) => t('bodyRichTextEditor.tooltip.' + key) +
  (key === 'bold' ? ' (Ctrl+B)' : key === 'italic' ? ' (Ctrl+I)' : '');
const numbered = ref(!props.compact);
const activeLine = ref(1);
const selectionCount = ref(0);
const countChars = (text: string) => Array.from(text.replace(/[\uFE0E\uFE0F\r\n]/g, '')).length;
const characterCount = computed(() => countChars(props.value || ''));

// Refs
const textareaRef = ref<HTMLTextAreaElement | null>(null);
const lineNumbersRef = ref<HTMLDivElement | null>(null);
defineExpose({ focus: () => textareaRef.value?.focus() });

// Constants
const DEFAULT_FLAVOR_CONFIG = {
  align: 'left' as 'left' | 'center' | 'right',
  padding: 20,
  quote: false,
  flex: false
};

const DEFAULT_IBLOCK_CONFIG = {
  icon: '',
  gap: 5
};

const DEFAULT_COLUMN_GAP = 20;
const DEFAULT_COLUMN_COUNT = 2;
const DEFAULT_COLUMN_WEIGHT = 5;

interface ColumnItem {
  weight: number;
  text: string;
  wrapIblock: boolean;
}

interface ColumnConfig {
  gap: number;
  colCount: number;
  columns: ColumnItem[];
}

const createDefaultColumnItem = (): ColumnItem => ({
  weight: DEFAULT_COLUMN_WEIGHT,
  text: '',
  wrapIblock: true
});

const createDefaultColumnConfig = (colCount = DEFAULT_COLUMN_COUNT): ColumnConfig => ({
  gap: DEFAULT_COLUMN_GAP,
  colCount,
  columns: Array.from({ length: colCount }, () => createDefaultColumnItem())
});

// State
const showFlavorModal = ref(false);
const showSizeModal = ref(false);
const showIconPopover = ref(false);
const showKeywordPopover = ref(false);
const showIblockModal = ref(false);
const showColumnModal = ref(false);
const fontSizeValue = ref(2);
const spellcheckEnabled = ref(false);
const iblockConfig = ref({ ...DEFAULT_IBLOCK_CONFIG });
const columnConfig = ref<ColumnConfig>(createDefaultColumnConfig());

// Undo/Redo history management
interface HistoryState {
  value: string;
  cursorBeforeStart: number;  // 操作前的光标位置
  cursorBeforeEnd: number;
  cursorAfterStart: number;   // 操作后的光标位置
  cursorAfterEnd: number;
}

const history = ref<HistoryState[]>([]);
const historyIndex = ref(-1);
const isUndoRedo = ref(false);
const MAX_HISTORY = 100;

// Push state to history
// cursorBefore: 操作前光标位置, cursorAfter: 操作后光标位置
const pushHistory = (
  value: string,
  cursorBeforeStart: number,
  cursorBeforeEnd: number,
  cursorAfterStart: number,
  cursorAfterEnd: number
) => {
  if (isUndoRedo.value) return;

  // Remove any future states if we're not at the end
  if (historyIndex.value < history.value.length - 1) {
    history.value = history.value.slice(0, historyIndex.value + 1);
  }

  // Don't push if the value is the same as the last state
  const lastState = history.value[history.value.length - 1];
  if (lastState && lastState.value === value) {
    return;
  }

  history.value.push({
    value,
    cursorBeforeStart,
    cursorBeforeEnd,
    cursorAfterStart,
    cursorAfterEnd
  });

  // Limit history size
  if (history.value.length > MAX_HISTORY) {
    history.value.shift();
  }

  historyIndex.value = history.value.length - 1;
};

// Undo action
const undo = () => {
  if (historyIndex.value <= 0) return;

  isUndoRedo.value = true;

  // 当前条目的 cursorBefore 是"这次操作前"的光标位置
  const currentState = history.value[historyIndex.value];

  historyIndex.value--;
  const prevState = history.value[historyIndex.value];

  emit('update:value', prevState.value);

  nextTick(() => {
    const textarea = textareaRef.value;
    if (textarea) {
      textarea.focus({ preventScroll: true });
      // 恢复到操作前的光标位置
      textarea.selectionStart = currentState.cursorBeforeStart;
      textarea.selectionEnd = currentState.cursorBeforeEnd;
    }
    isUndoRedo.value = false;
  });
};

// Redo action
const redo = () => {
  if (historyIndex.value >= history.value.length - 1) return;

  isUndoRedo.value = true;
  historyIndex.value++;
  const state = history.value[historyIndex.value];

  emit('update:value', state.value);

  nextTick(() => {
    const textarea = textareaRef.value;
    if (textarea) {
      textarea.focus({ preventScroll: true });
      // 恢复到操作后的光标位置
      textarea.selectionStart = state.cursorAfterStart;
      textarea.selectionEnd = state.cursorAfterEnd;
    }
    isUndoRedo.value = false;
  });
};

// Initialize history with initial value
watch(
  () => props.value,
  (newValue) => {
    if (!isUndoRedo.value && history.value.length === 0) {
      pushHistory(newValue || '', 0, 0, 0, 0);
    }
  },
  { immediate: true }
);

// Flavor config
const flavorConfig = ref({ ...DEFAULT_FLAVOR_CONFIG });

// Align options for flavor modal
const alignOptions = [
  { label: 'left', value: 'left' },
  { label: 'center', value: 'center' },
  { label: 'right', value: 'right' }
];

const isEnglishCard = computed(() => {
  const lang = props.cardLanguage?.toLowerCase() || '';
  return !(lang === 'zh' || lang === 'zh-cht');
});

const showCheck = ref(false);
const checker = computed(() => createCardTextChecker(entries.value, props.cardLanguage));
const suggestions = computed(() => isEnglishCard.value ? [] : checker.value(props.value || ''));
const checkLabel = computed(() => tr('术语检查', 'Terminology') +
  (suggestions.value.length ? ' · ' + suggestions.value.length : ''));
const checkReasons = computed(() => ({
  heading: tr('关键词加粗，横线两侧留空', 'Bold keyword and spaced hyphen'),
  macro: tr('标记已含横线和空格', 'Tag already includes separator'),
  class: tr('职阶名称', 'Class name')
}));
const visibleSpaces = (text: string) => text.replace(/[ \t　]/g, '·');
const overLimit = (items: TextSuggestion[]) => props.maxlength != null &&
  props.value.length + items.reduce((n, item) => n + item.replacement.length - item.original.length, 0) > props.maxlength;

function locate(item: TextSuggestion) {
  const textarea = textareaRef.value;
  if (!textarea) return;
  textarea.focus();
  textarea.setSelectionRange(item.start, item.end);
  updateLastCursor();
}

function correct(items: TextSuggestion[]) {
  const textarea = textareaRef.value;
  if (!textarea || !items.length || overLimit(items) || textarea.value !== props.value) return;
  const start = items[0].start;
  const end = items[items.length - 1].end;
  const updated = applySuggestions(props.value, items);
  textarea.setSelectionRange(start, end);
  insertText(updated.slice(start, updated.length - (props.value.length - end)));
}

const defaultIblockIcon = computed(() => 'bul');

const keywordList = computed(() => {
  if (isEnglishCard.value) {
    return [
      { value: ({ ja: '迅速。', ru: 'Быстро.', pl: 'Szybka.' } as Record<string, string>)[props.cardLanguage || 'en'] || 'Fast.', label: t('bodyRichTextEditor.keywordLabels.fast') },
      { value: '<pre>', label: t('bodyRichTextEditor.keywordLabels.pre') },
      { value: '<spa>', label: t('bodyRichTextEditor.keywordLabels.spa') },
      { value: '<for>', label: t('bodyRichTextEditor.keywordLabels.forced') },
      { value: '<hau>', label: t('bodyRichTextEditor.keywordLabels.haunted') },
      { value: '<obj>', label: t('bodyRichTextEditor.keywordLabels.objective') },
      { value: '<pat>', label: t('bodyRichTextEditor.keywordLabels.patrol') },
      { value: '<rev>', label: t('bodyRichTextEditor.keywordLabels.revelation') }
    ];
  }

  return [
    { value: '快速。', label: t('bodyRichTextEditor.keywordLabels.fast') },
    { value: '<猎物>', label: t('bodyRichTextEditor.keywordLabels.pre') },
    { value: '<生成>', label: t('bodyRichTextEditor.keywordLabels.spa') },
    { value: '<强制>', label: t('bodyRichTextEditor.keywordLabels.forced') },
    { value: '<闹鬼>', label: t('bodyRichTextEditor.keywordLabels.haunted') },
    { value: '<目标>', label: t('bodyRichTextEditor.keywordLabels.objective') },
    { value: '<巡逻>', label: t('bodyRichTextEditor.keywordLabels.patrol') },
    { value: '<显现>', label: t('bodyRichTextEditor.keywordLabels.revelation') }
  ];
});

const insertOptions = computed(() => [
  'fullname', 'fullnameBack', 'hr', 'upg', ...(isEnglishCard.value ? ['nbsp'] : []), 'iblock'
].map(key => ({ key, label: tip(key) })));
const toolOptions = computed(() => [
  ...['paragraph', 'fontSize', 'column'].map(key => ({ key, label: tip(key) })),
  { key: 'plain', label: tr('清除选区格式', 'Clear selected formatting'), disabled: !selectionCount.value },
  ...(props.compact ? [isEnglishCard.value
    ? { key: 'spellcheck', label: (spellcheckEnabled.value ? '✓ ' : '') + t('bodyRichTextEditor.spellcheck') }
    : { key: 'terms', label: checkLabel.value }] : []),
  { key: 'numbers', label: numbered.value ? tr('隐藏行号', 'Hide line numbers') : tr('显示行号', 'Show line numbers') },
  { key: 'sep', type: 'divider' as const },
  { key: 'undo', label: tr('撤销', 'Undo') + '  Ctrl+Z', disabled: historyIndex.value <= 0 },
  { key: 'redo', label: tr('重做', 'Redo') + '  Ctrl+Y', disabled: historyIndex.value >= history.value.length - 1 }
]);
function runAction(key: string) {
  switch (key) {
    case 'paragraph': return wrapWithParagraph();
    case 'fontSize': showSizeModal.value = true; return;
    case 'column': return openColumnModal();
    case 'iblock': showIblockModal.value = true; return;
    case 'undo': return undo();
    case 'redo': return redo();
    case 'plain': {
      const { selectedText } = getSelection();
      // Only unwrap paired formatting. Never remove icons, card references or layout blocks.
      const plain = selectedText.replace(/<([iIpP]|center|right)>([\s\S]*?)<\/\1>/g, '$2')
        .replace(/【([^【】]+)】|\{([^{}]+)\}/g, (_, bold, trait) => bold ?? trait);
      if (plain !== selectedText) insertText(plain);
      return;
    }
    case 'terms': showCheck.value = !showCheck.value; return;
    case 'spellcheck': spellcheckEnabled.value = !spellcheckEnabled.value; return;
    case 'numbers': numbered.value = !numbered.value; nextTick(syncScroll); return;
    case 'fullnameBack': return insertText('<fullnameb>');
    case 'fullname': case 'hr': case 'upg': case 'nbsp': return insertText('<' + key + '>');
  }
}

const resolveIblockIcon = () => {
  const options = iconList.value;
  if (options.length === 0) return '';

  const matchedCurrent = options.find((option) => option.value === iblockConfig.value.icon);
  if (matchedCurrent) return matchedCurrent.value;

  const matchedDefault = options.find((option) => option.value === defaultIblockIcon.value);
  return (matchedDefault || options[0]).value;
};

// 保存原有字符，图标菜单与正文通过同一套字体展示卡面字形。
const iconList = computed(() => textIcons.map(icon => ({
  key: icon.key, zh: icon.zh, en: icon.en, shortcut: icon.shortcut,
  token: icon.token,
  label: t(`bodyRichTextEditor.iconLabels.${icon.key}`),
  value: isEnglishCard.value ? icon.en : icon.zh
})));

const query = ref('');
const iconSearch = ref<{focus: () => void} | null>(null);
watch(showIconPopover, (open) => {
  query.value = '';
  if (open && window.matchMedia('(pointer: fine)').matches) nextTick(() => iconSearch.value?.focus());
});
const filteredIcons = computed(() => matchingIcons(iconList.value, query.value));

type SlashState = NonNullable<ReturnType<typeof iconCommand>> & { anchor: ReturnType<typeof iconAnchor> };
const slash = ref<SlashState | null>(null);
const slashIcons = computed(() => slash.value ? matchingIcons(iconList.value, slash.value.query) : []);
const slashBounds = computed(() => iconMenuBounds(slash.value?.anchor.x ?? 0, slashIcons.value.length, window.innerWidth));
const highlight = ref(0);

watch(() => Boolean(slash.value), (open, _, cleanup) => {
  if (!open) return;
  const reposition = (event: Event) => {
    const field = textareaRef.value;
    if (!slash.value || !field) return;
    if (event.target instanceof Element && !event.target.contains(field)) return;
    slash.value.anchor = iconAnchor(field);
  };
  window.addEventListener('scroll', reposition, true);
  window.addEventListener('resize', reposition);
  window.visualViewport?.addEventListener('resize', reposition);
  cleanup(() => {
    window.removeEventListener('scroll', reposition, true);
    window.removeEventListener('resize', reposition);
    window.visualViewport?.removeEventListener('resize', reposition);
  });
});

function closeSlash() {
  slash.value = null;
}

function updateSlash(field: HTMLTextAreaElement, event: InputEvent) {
  if (event.isComposing || field.selectionStart !== field.selectionEnd ||
      !['insertText', 'deleteContentBackward'].includes(event.inputType)) return closeSlash();
  const command = iconCommand(field.value, field.selectionStart, event.data, slash.value?.start);
  if (!command) return closeSlash();
  highlight.value = 0;
  slash.value = { ...command, anchor: iconAnchor(field) };
}

function chooseSlash(token: string) {
  const field = textareaRef.value;
  const command = slash.value;
  closeSlash();
  if (!field || !command || field.value.slice(command.start, command.end) !== '/' + command.query) return;
  field.setSelectionRange(command.start, command.end);
  insertText(token);
}

function slashKeydown(e: KeyboardEvent) {
  const command = slash.value;
  if (!command) return false;
  const count = slashIcons.value.length;
  if (e.ctrlKey || e.metaKey || e.altKey || (e.shiftKey && e.key.length > 1 && e.key !== 'Shift')) {
    closeSlash();
    return false;
  }
  if (e.key === 'Escape' || (e.key === ' ' && !command.query)) {
    closeSlash();
  } else if (count && (e.key === 'Enter' || e.key === 'Tab')) {
    chooseSlash(slashIcons.value[highlight.value].token);
  } else if (count && e.key.startsWith('Arrow')) {
    const columns = count <= 5 ? 1 : 5;
    const steps: Record<string, number> = { ArrowDown: columns, ArrowUp: -columns, ArrowRight: 1, ArrowLeft: -1 };
    highlight.value = (highlight.value + steps[e.key] + count) % count;
  } else {
    if (e.key !== 'Backspace' && e.key !== 'Shift' && !/^[a-z]$/i.test(e.key)) closeSlash();
    return false;
  }
  e.preventDefault();
  e.stopPropagation();
  return true;
}

function insertFirstMatch(e: KeyboardEvent) {
  if (e.isComposing || !filteredIcons.value.length) return;
  e.preventDefault();
  handleIconSelect(filteredIcons.value[0].token);
}

watch(
  iconList,
  (options) => {
    if (options.length === 0) {
      iblockConfig.value.icon = DEFAULT_IBLOCK_CONFIG.icon;
      return;
    }

    const resolvedIcon = resolveIblockIcon();
    if (iblockConfig.value.icon !== resolvedIcon) {
      iblockConfig.value.icon = resolvedIcon;
    }
  },
  { immediate: true }
);

const clampColumnCount = (count: number | null | undefined) => {
  if (!Number.isFinite(count as number)) return DEFAULT_COLUMN_COUNT;
  const value = Math.round(count as number);
  return Math.min(4, Math.max(2, value));
};

const clampGap = (gap: number | null | undefined) => {
  if (!Number.isFinite(gap as number)) return DEFAULT_COLUMN_GAP;
  const value = Math.round(gap as number);
  return Math.min(100, Math.max(0, value));
};

const clampWeight = (weight: number | null | undefined) => {
  if (!Number.isFinite(weight as number)) return DEFAULT_COLUMN_WEIGHT;
  const value = Math.round(weight as number);
  return Math.min(99, Math.max(1, value));
};

const ensureColumnLength = (targetCount: number) => {
  const cols = [...columnConfig.value.columns];
  if (cols.length > targetCount) {
    cols.length = targetCount;
  } else {
    while (cols.length < targetCount) {
      cols.push(createDefaultColumnItem());
    }
  }
  columnConfig.value.columns = cols;
};

const handleColumnCountChange = (count: number | null) => {
  const target = clampColumnCount(count);
  columnConfig.value.colCount = target;
  ensureColumnLength(target);
};

const handleGapChange = (gap: number | null) => {
  columnConfig.value.gap = clampGap(gap);
};

const visibleColumns = computed(() => columnConfig.value.columns.slice(0, columnConfig.value.colCount));

const resetColumnConfig = () => {
  columnConfig.value = createDefaultColumnConfig();
};

const openColumnModal = () => {
  resetColumnConfig();
  showColumnModal.value = true;
};

const closeColumnModal = () => {
  showColumnModal.value = false;
  resetColumnConfig();
};

// Initialize spellcheck based on language
watch(
  () => props.cardLanguage,
  (newLang) => {
    const isEnglish = newLang?.toLowerCase().startsWith('en') || false;
    spellcheckEnabled.value = isEnglish;
    showCheck.value = false;
    if (!isEnglishCard.value) void loadGlossary();
  },
  { immediate: true }
);

// Line height constant (matches CSS: 14px * 1.6 = 22.4px)
const LINE_HEIGHT = 22.4;
const MIN_VISIBLE_LINE_COUNT = 10;
const LINE_BUFFER_COUNT = 5;
const textareaHeight = ref(0);
const textareaScrollTop = ref(0);

// Measure helper canvas for text width calculation
let measureCanvas: HTMLCanvasElement | null = null;
let measureContext: CanvasRenderingContext2D | null = null;

const getMeasureContext = (): CanvasRenderingContext2D | null => {
  if (!measureContext) {
    measureCanvas = document.createElement('canvas');
    measureContext = measureCanvas.getContext('2d');
    if (measureContext) {
      // Match the textarea font
      measureContext.font = '14px "ArkhamTextIcons", "Fira Code", "Consolas", "Monaco", monospace';
    }
  }
  return measureContext;
};

// Get textarea width for text wrap calculation
const textareaWidth = ref(0);

const updateTextareaMetrics = () => {
  if (textareaRef.value) {
    // Subtract padding (12px left + 12px right = 24px)
    textareaWidth.value = textareaRef.value.clientWidth - 24;
    textareaHeight.value = textareaRef.value.clientHeight;
  }
};

// Line info list computed with visual wrap handling
interface LineInfo {
  lineNum: number; // Actual line number (0 for continuation rows)
  height: number;  // Height in pixels
}

const lineInfoList = computed<LineInfo[]>(() => {
  if (!numbered.value) return [];
  const lines = (props.value || '').split('\n');
  const result: LineInfo[] = [];
  const ctx = getMeasureContext();
  const containerWidth = textareaWidth.value > 0 ? textareaWidth.value : 300; // Fallback width

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    if (!ctx || containerWidth <= 0) {
      // Fallback: assume no wrap
      result.push({ lineNum: i + 1, height: LINE_HEIGHT });
      continue;
    }

    // Measure text width
    const textWidth = ctx.measureText(line).width;

    // Calculate how many visual rows this line occupies
    const visualRows = line.length === 0 ? 1 : Math.max(1, Math.ceil(textWidth / containerWidth));

    // First visual row shows the line number
    result.push({ lineNum: i + 1, height: LINE_HEIGHT });

    // Additional visual rows (continuation) show empty line number
    for (let j = 1; j < visualRows; j++) {
      result.push({ lineNum: 0, height: LINE_HEIGHT });
    }
  }

  return result;
});

const lineNumberVirtualData = computed(() => {
  const total = lineInfoList.value.length;
  const viewportLineCount = Math.max(
    MIN_VISIBLE_LINE_COUNT,
    Math.ceil((textareaHeight.value || 0) / LINE_HEIGHT)
  );
  const rawStartIndex = Math.max(
    0,
    Math.floor((textareaScrollTop.value || 0) / LINE_HEIGHT) - LINE_BUFFER_COUNT
  );
  const startIndex = Math.min(rawStartIndex, Math.max(total - viewportLineCount, 0));
  const endIndex = Math.min(total, startIndex + viewportLineCount + LINE_BUFFER_COUNT * 2);

  return {
    items: lineInfoList.value.slice(startIndex, endIndex),
    paddingTop: startIndex * LINE_HEIGHT,
    paddingBottom: Math.max(0, (total - endIndex) * LINE_HEIGHT),
    startIndex
  };
});

const visibleLineInfoList = computed(() => lineNumberVirtualData.value.items);
const lineNumberPaddingTop = computed(() => lineNumberVirtualData.value.paddingTop);
const lineNumberPaddingBottom = computed(() => lineNumberVirtualData.value.paddingBottom);
const lineNumberStartIndex = computed(() => lineNumberVirtualData.value.startIndex);

// Setup resize observer for textarea width changes
let resizeObserver: ResizeObserver | null = null;

onMounted(() => {
  updateTextareaMetrics();

  if (textareaRef.value) {
    resizeObserver = new ResizeObserver(() => {
      updateTextareaMetrics();
    });
    resizeObserver.observe(textareaRef.value);

    // Track cursor position for undo/redo
    textareaRef.value.addEventListener('mouseup', updateLastCursor);
    textareaRef.value.addEventListener('focus', updateLastCursor);
  }

  nextTick(() => {
    textareaScrollTop.value = textareaRef.value?.scrollTop || 0;
  });
});

onUnmounted(() => {
  if (resizeObserver) {
    resizeObserver.disconnect();
    resizeObserver = null;
  }
  if (textareaRef.value) {
    textareaRef.value.removeEventListener('mouseup', updateLastCursor);
    textareaRef.value.removeEventListener('focus', updateLastCursor);
  }
  measureCanvas = null;
  measureContext = null;
});

// Track last cursor position for handleInput
let lastCursorStart = 0;
let lastCursorEnd = 0;

// Update last cursor position on various events
const updateLastCursor = () => {
  if (textareaRef.value) {
    lastCursorStart = textareaRef.value.selectionStart;
    lastCursorEnd = textareaRef.value.selectionEnd;
    if (slash.value && (lastCursorStart !== slash.value.end || lastCursorStart !== lastCursorEnd)) closeSlash();
    const text = textareaRef.value.value;
    activeLine.value = text.slice(0, lastCursorStart).split('\n').length;
    selectionCount.value = countChars(text.slice(lastCursorStart, lastCursorEnd));
  }
};

// Handlers
const handleInput = (e: Event) => {
  const target = e.target as HTMLTextAreaElement;
  const input = e as InputEvent;
  // Soft keyboards may insert a space without sending a usable keydown.
  if (slash.value?.query === '' && input.data === ' ' && target.selectionStart === slash.value.end + 1) {
    target.setRangeText('', slash.value.end, target.selectionStart, 'end');
    closeSlash();
  } else {
    updateSlash(target, input);
  }
  const newValue = target.value;
  const cursorAfter = target.selectionStart;

  emit('update:value', newValue);

  // Push to history with cursor before (from lastCursor) and after
  nextTick(() => {
    pushHistory(newValue, lastCursorStart, lastCursorEnd, cursorAfter, cursorAfter);
    // Update last cursor for next operation
    updateLastCursor();
    syncScroll();
  });
};

const syncScroll = () => {
  if (textareaRef.value) {
    const { scrollTop } = textareaRef.value;
    textareaScrollTop.value = scrollTop;
    if (lineNumbersRef.value) {
      lineNumbersRef.value.scrollTop = scrollTop;
    }
  }
};

const handleKeydown = (e: KeyboardEvent) => {
  // Update last cursor position before any key action
  updateLastCursor();

  if (e.isComposing || e.keyCode === 229) return;
  if (slashKeydown(e)) return;
  const key = e.key.toLowerCase();
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && (key === 'b' || key === 'i')) {
    e.preventDefault();
    insertTag(key === 'b' ? 'bold' : 'italic');
    return;
  }

  // Handle Ctrl+Z for undo
  if ((e.ctrlKey || e.metaKey) && key === 'z' && !e.shiftKey) {
    e.preventDefault();
    undo();
    return;
  }

  // Handle Ctrl+Y or Ctrl+Shift+Z for redo
  if ((e.ctrlKey || e.metaKey) && (key === 'y' || (key === 'z' && e.shiftKey))) {
    e.preventDefault();
    redo();
    return;
  }

  if (key === 'tab' && !props.compact && !e.ctrlKey && !e.metaKey && !e.altKey) {
    const textarea = textareaRef.value;
    if (!textarea) return;
    const { selectionStart: start, selectionEnd: end, value } = textarea;
    if (!e.shiftKey && start === end) {
      e.preventDefault();
      insertText('  ');
      return;
    }
    // Keep all selected lines intact. Allow reverse focus when no outdent is possible.
    const first = value.slice(0, start).lastIndexOf('\n') + 1;
    const last = end > start && value[end - 1] === '\n' ? end - 1 : end;
    const lineEnd = value.indexOf('\n', last);
    const stop = lineEnd < 0 ? value.length : lineEnd;
    const lines = value.slice(first, stop).split('\n');
    const adjusted = lines.map(line => e.shiftKey ? line.replace(/^(?: {1,2}|\t)/, '') : '  ' + line);
    const newValue = value.slice(0, first) + adjusted.join('\n') + value.slice(stop);
    if (newValue === value) return;
    e.preventDefault();
    const newStart = Math.max(first, start + adjusted[0].length - lines[0].length);
    const newEnd = Math.max(newStart, end + newValue.length - value.length);
    emit('update:value', newValue);
    nextTick(() => {
      textarea.setSelectionRange(newStart, newEnd);
      pushHistory(newValue, start, end, newStart, newEnd);
    });
  }
};

const getSelection = (): { start: number; end: number; selectedText: string } => {
  const textarea = textareaRef.value;
  if (!textarea) return { start: 0, end: 0, selectedText: '' };

  return {
    start: textarea.selectionStart,
    end: textarea.selectionEnd,
    selectedText: props.value.substring(textarea.selectionStart, textarea.selectionEnd)
  };
};

const insertAtCursor = (before: string, after: string, moveInsideIfNoSelection = true) => {
  const textarea = textareaRef.value;
  if (!textarea) return;

  const { start, end, selectedText } = getSelection();
  const value = props.value;

  let newValue: string;
  let newCursorPos: number;

  if (selectedText) {
    // Wrap selected text
    newValue = value.substring(0, start) + before + selectedText + after + value.substring(end);
    newCursorPos = start + before.length + selectedText.length + after.length;
  } else {
    // Insert at cursor
    newValue = value.substring(0, start) + before + after + value.substring(end);
    newCursorPos = moveInsideIfNoSelection ? start + before.length : start + before.length + after.length;
  }

  emit('update:value', newValue);

  nextTick(() => {
    textarea.focus({ preventScroll: true });
    textarea.selectionStart = textarea.selectionEnd = newCursorPos;
    // 记录操作前光标(start, end)和操作后光标(newCursorPos)
    pushHistory(newValue, start, end, newCursorPos, newCursorPos);
  });
};

const insertText = (text: string) => {
  const textarea = textareaRef.value;
  if (!textarea) return;

  const { start, end } = getSelection();
  const value = props.value;

  const newValue = value.substring(0, start) + text + value.substring(end);
  const newCursorPos = start + text.length;
  emit('update:value', newValue);

  nextTick(() => {
    textarea.focus({ preventScroll: true });
    textarea.selectionStart = textarea.selectionEnd = newCursorPos;
    // 记录操作前光标(start, end)和操作后光标(newCursorPos)
    pushHistory(newValue, start, end, newCursorPos, newCursorPos);
  });
};

const wrapWithParagraph = () => {
  insertAtCursor('<p>', '</p>');
};

const insertTag = (tagType: 'bold' | 'trait' | 'italic' | 'center' | 'right') => {
  const tagMap = {
    bold: { before: '【', after: '】' },
    trait: { before: '{', after: '}' },
    italic: { before: '<i>', after: '</i>' },
    center: { before: '<center>', after: '</center>' },
    right: { before: '<right>', after: '</right>' }
  };

  const tag = tagMap[tagType];
  insertAtCursor(tag.before, tag.after);
};

const insertFlavorTag = () => {
  const { align, padding, quote, flex } = flavorConfig.value;

  const alignValue = align || DEFAULT_FLAVOR_CONFIG.align;
  const paddingValue = Number.isFinite(padding) ? padding : DEFAULT_FLAVOR_CONFIG.padding;
  const quoteValue = typeof quote === 'boolean' ? quote : DEFAULT_FLAVOR_CONFIG.quote;
  const flexValue = typeof flex === 'boolean' ? flex : DEFAULT_FLAVOR_CONFIG.flex;

  const attrs: string[] = [
    `align="${alignValue}"`,
    `flex="${flexValue}"`,
    `padding="${paddingValue}"`,
    `quote="${quoteValue}"`
  ];

  const attrStr = ' ' + attrs.join(' ');
  const before = `<flavor${attrStr}>`;
  const after = '</flavor>';

  insertAtCursor(before, after);
  showFlavorModal.value = false;

  // Reset config
  flavorConfig.value = { ...DEFAULT_FLAVOR_CONFIG };
};

const insertSizeTag = () => {
  insertText(`<size "${fontSizeValue.value}">`);
  showSizeModal.value = false;
  fontSizeValue.value = 2;
};

const insertIblockTag = () => {
  const icon = resolveIblockIcon();
  const rawGap = Number.isFinite(iblockConfig.value.gap) ? Math.round(iblockConfig.value.gap) : DEFAULT_IBLOCK_CONFIG.gap;
  const gap = Math.min(200, Math.max(0, rawGap));

  if (!icon) {
    showIblockModal.value = false;
    iblockConfig.value = { ...DEFAULT_IBLOCK_CONFIG };
    return;
  }

  insertAtCursor(`<iblock icon="${icon}" gap="${gap}">`, '</iblock>');
  showIblockModal.value = false;
  iblockConfig.value = { ...DEFAULT_IBLOCK_CONFIG, icon };
};

const indentMultiline = (text: string, indent: string) => {
  return text
    .split('\n')
    .map((line) => `${indent}${line}`)
    .join('\n');
};

const buildColumnLayoutMarkup = () => {
  const gap = clampGap(columnConfig.value.gap);
  const colCount = clampColumnCount(columnConfig.value.colCount);
  ensureColumnLength(colCount);

  const colBlocks = columnConfig.value.columns.slice(0, colCount).map((col) => {
    const weight = clampWeight(col.weight);
    const rawText = col.text ?? '';
    const content = col.wrapIblock !== false ? `<iblock icon=bul gap=5>${rawText}</iblock>` : rawText;
    const contentIndented =
      content.indexOf('\n') >= 0 ? indentMultiline(content, '    ') : `    ${content}`;
    return `  <col weight=${weight}>\n${contentIndented}\n  </col>`;
  });

  return `<column gap=${gap}>\n${colBlocks.join('\n')}\n</column>`;
};

const insertColumnLayout = () => {
  const textarea = textareaRef.value;
  if (!textarea) return;

  const markup = buildColumnLayoutMarkup();
  const { start, end } = getSelection();
  const value = props.value;

  const newValue = value.substring(0, start) + markup + value.substring(end);
  const newCursorPos = start + markup.length;

  emit('update:value', newValue);

  nextTick(() => {
    textarea.focus({ preventScroll: true });
    textarea.selectionStart = textarea.selectionEnd = newCursorPos;
    pushHistory(newValue, start, end, newCursorPos, newCursorPos);
  });

  showColumnModal.value = false;
  resetColumnConfig();
};

const handleIconSelect = (token: string) => {
  insertText(token);
  showIconPopover.value = false;
};

const handleKeywordSelect = (value: string) => {
  insertText(value);
  showKeywordPopover.value = false;
};
</script>

<style scoped>
.body-rich-text-editor {
  container-type: inline-size;
  display: flex;
  flex-direction: column;
  width: 100%;
  min-width: 0;
  border: 1px solid var(--line);
  border-radius: var(--r);
  overflow: hidden;
  background: var(--bg-2);
}
.body-rich-text-editor:focus-within { border-color: var(--blue); }
.editor-toolbar, .toolbar-group, .editor-status, .editor-status label, .tool {
  display: flex;
  align-items: center;
}
.editor-toolbar {
  padding: 5px 7px;
  border-bottom: 1px solid var(--line);
  background: var(--bg-3);
  flex-wrap: wrap;
  gap: 4px;
}
.toolbar-group { gap: 1px; flex-shrink: 0; }
.toolbar-group + .toolbar-group { border-left: 1px solid var(--line); padding-left: 5px; }
.tool {
  color: var(--fg-2);
  min-width: 29px;
  height: 29px;
  justify-content: center;
  background: none;
  border: none;
  border-radius: 5px;
  cursor: pointer;
  padding: 0 5px;
  font: inherit;
  font-size: 17px;
}
.tool:hover, .tool:focus-visible, .tool[aria-expanded="true"] {
  color: var(--blue);
  background: var(--blue-bg);
}
.tool strong { font: 750 16px/1 Arial, sans-serif; }
.tool em { font: italic 700 18px/1 Georgia, serif; }
.tool.menu { font-size: 13px; white-space: nowrap; gap: 4px; }
.menu .n-icon { font-size: 16px; }
.menu .caret { font-size: 11px; }
.editor-status {
  gap: 12px;
  padding: 6px 10px;
  border-top: 1px solid var(--line);
  background: var(--bg-3);
  color: var(--fg-2);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  flex-wrap: wrap;
}
.check-toggle, .term-check button {
  color: var(--blue);
  background: transparent;
  border: 0;
  cursor: pointer;
  font: inherit;
  padding: 2px 0;
  white-space: nowrap;
}
.check-toggle { margin-left: auto; }
.check-toggle:hover, .term-check button:hover { text-decoration: underline; }
.term-check { padding: 6px 10px; font-size: 12px; color: var(--fg-2); border-top: 1px solid var(--line); }
.term-check button:disabled { color: var(--fg-3); cursor: default; text-decoration: none; }
.check-list { max-height: min(172px, 30dvh); overflow: auto; }
.check-row { display: flex; align-items: center; gap: 10px; }
.check-row > :first-child { flex: 1; min-width: 0; }
.check-list .check-row { border-top: 1px solid var(--line); margin-top: 4px; padding-top: 4px; }
.term-check .check-example { text-align: left; display: flex; flex-wrap: wrap; gap: 2px 12px; white-space: normal; overflow-wrap: anywhere; }
.check-example span:first-child { color: var(--fg-2); }
.editor-status label { gap: 8px; margin-left: auto; }
@container (max-width: 555px) {
  .menu .caret { display: none; }
}
@container (max-width: 498px) {
  .actions .menu span { display: none; }
}
@container (max-width: 370px) {
  .menu span { display: none; }
}
@container (max-width: 440px) {
  .editor-toolbar { gap: 4px 2px; }
  .toolbar-group + .toolbar-group { padding-left: 2px; }
  .tool { min-width: 26px; padding: 0 3px; }
}
@container (max-width: 308px) {
  .toolbar-group:first-child { width: 100%; }
  .toolbar-group { gap: 5px; }
  .tool { min-height: 32px; }
  .toolbar-group:nth-child(2) { border-left: none; padding-left: 0; }
  .editor-status { gap: 5px; }
}

/* Short fields keep the same commands without repeating the full status bar. */
.compact .editor-toolbar { padding: 3px 5px; gap: 3px; }
.compact .tool { min-width: 26px; height: 26px; padding-inline: 4px; }
.compact-count { margin-left: auto; font-size: 12px; color: var(--fg-3); font-variant-numeric: tabular-nums; }
.compact .editor-container { --body-min-height: 62px; }
@supports (field-sizing: content) {
  .compact .editor-container { height: auto; max-height: min(210px, 48dvh); }
  .compact .editor-textarea { field-sizing: content; }
}
@container (max-width: 540px) { .compact-count { display: none; } }
@container (max-width: 210px) { .toolbar-group { flex-wrap: wrap; flex-shrink: 1; } }
.editor-textarea::placeholder { color: var(--fg-3); }
.editor-container {
  display: flex;
  min-height: var(--body-min-height, 140px);
  height: var(--body-min-height, 140px);
  max-height: 65dvh;
  resize: vertical;
  overflow: hidden;
  position: relative;
}

.line-numbers {
  min-width: 32px;
  padding: 8px 4px;
  background: var(--bg-3);
  border-right: 1px solid var(--line);
  text-align: right;
  user-select: none;
  overflow: hidden;
  font-family: 'Fira Code', 'Consolas', 'Monaco', monospace;
  font-size: 14px;
  line-height: 1.6;
}

.line-number {
  color: var(--fg-3);
  font-size: 12px;
  padding-right: 8px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  box-sizing: border-box;
}

.line-number-spacer {
  width: 100%;
  flex-shrink: 0;
}

.editor-textarea {
  min-width: 0;
  flex: 1;
  padding: 8px 12px;
  border: none;
  outline: none;
  resize: none;
  font-family: 'ArkhamTextIcons', 'Fira Code', 'Consolas', 'Monaco', monospace;
  font-size: 14px;
  line-height: 1.6;
  background: transparent;
  color: var(--fg);
  overflow-y: auto;
}

.editor-textarea:focus {
  outline: none;
}

.align-icon {
  display: inline-flex;
  flex-direction: column;
  justify-content: center;
  gap: 3px;
  width: 18px;
  height: 14px;
}

.align-icon span {
  display: block;
  height: 1.6px;
  background: currentColor;
  border-radius: 1px;
  opacity: 0.85;
  width: 14px;
}

.align-icon--center span {
  align-self: center;
}

.align-icon--center span:nth-child(2) {
  width: 7px;
}

.align-icon--right span {
  align-self: flex-end;
}

.align-icon--right span:nth-child(2) {
  width: 7px;
}

.column-config-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 4px;
}

.column-config-item {
  border: 1px solid var(--n-border-color);
  border-radius: 6px;
  padding: 12px;
  background: rgba(128, 128, 128, 0.04);
}

.column-config-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.slash-heading {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  color: var(--fg-2);
  font-size: 12px;
}
.slash-heading strong { color: var(--blue); font-family: monospace; }

/* Icon grid styles */
.icon-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(66px, 1fr));
  gap: 4px;
  max-height: min(354px, 45dvh);
  overflow-y: auto;
}

.icon-grid-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 5px 2px;
  min-width: 0;
  background: transparent;
  color: var(--fg);
  border-radius: var(--r);
  cursor: pointer;
  transition: background-color 0.2s;
  min-height: 52px;
  border: 1px solid transparent;
}

.icon-grid-item:hover,
.icon-grid-item:focus-visible,
.icon-grid-item.active {
  background-color: var(--blue-bg);
  color: var(--blue);
}

.card-symbol {
  font: 22px/1.25 'ArkhamTextIcons';
  margin-bottom: 4px;
}

.icon-label {
  font-size: 12px;
  color: var(--fg-2);
  text-align: center;
  line-height: 1.2;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.icon-grid--selectable {
  margin-top: 4px;
  width: 100%;
  grid-template-columns: repeat(auto-fit, minmax(90px, 1fr));
  gap: 8px;
}

.icon-grid--selectable .icon-grid-item.active {
  border-color: var(--blue);
}

.keyword-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: min(316px, 48dvh);
  overflow-y: auto;
}

.keyword-item {
  font: inherit;
  border: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px;
  background: transparent;
  color: var(--fg);
  border-radius: var(--r);
  cursor: pointer;
  transition: background-color 0.2s;
}

.keyword-item:hover, .keyword-item:focus-visible {
  color: var(--blue);
  background-color: var(--blue-bg);
}

.keyword-tag {
  font-family: 'Fira Code', 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  color: var(--fg);
}

</style>
