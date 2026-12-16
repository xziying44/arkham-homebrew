<template>
  <n-popover :show="open" trigger="manual" placement="bottom-start" :show-arrow="false"
    :animated="false" style="padding:4px;width:min(270px,86vw)">
    <template #trigger>
      <input ref="input" v-model="value" :aria-label="label" :placeholder="placeholder"
        role="combobox" aria-autocomplete="list" autocomplete="off" :aria-expanded="open"
        :aria-controls="open ? listId : undefined"
        :aria-activedescendant="open ? listId + '-' + active : undefined"
        @input="show" @blur="dismiss" @keydown="keydown"
        @compositionstart="composing = true" @compositionend="composing = false; show()" />
    </template>
    <div :id="listId" role="listbox" class="suggestions" :aria-label="label">
      <button v-for="(item, index) in matches" :id="listId + '-' + index" :key="item.text"
        type="button" role="option" tabindex="-1" :aria-selected="active === index"
        @mousedown.prevent @mouseenter="active = index" @click="choose(item.text)">
        <span>{{ item.text }}</span>
        <small v-if="item.hint">{{ item.hint }}</small>
      </button>
    </div>
    <div class="hint">{{ locale === 'en' ? '↵ Select · Esc Keep typed text' : '↵ 选用 · Esc 保留输入' }}</div>
  </n-popover>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useId } from 'vue';
import { useI18n } from 'vue-i18n';
import { suggestTraits } from '@/utils/glossary';
import { entries, loadGlossary, predictionEnabled } from '@/utils/useGlossary';

const props = defineProps<{
  language: string; label: string; excluded: string[]; placeholder?: string; editing?: boolean;
}>();
const value = defineModel<string>({ required: true });
const emit = defineEmits<{ confirm: []; cancel: [] }>();
const { locale } = useI18n();
const input = ref<HTMLInputElement>();
const listId = useId();
const active = ref(0);
const composing = ref(false);
const visible = ref(false);
const matches = computed(() => {
  if (!predictionEnabled.value || !visible.value || composing.value) return [];
  return suggestTraits(entries.value, value.value, props.language, props.excluded);
});
const open = computed(() => matches.value.length > 0);

onMounted(() => {
  void loadGlossary();
  if (props.editing) input.value?.select();
});
defineExpose({ focus: () => input.value?.focus() });

function show() {
  active.value = 0;
  visible.value = true;
}

function dismiss() {
  visible.value = false;
}

function choose(text: string) {
  dismiss();
  value.value = text;
  emit('confirm');
}

function keydown(event: KeyboardEvent) {
  if (composing.value || event.isComposing || event.keyCode === 229) return;
  const key = event.key;
  if (key === 'ArrowDown' || key === 'ArrowUp') {
    const wasOpen = open.value;
    if (!wasOpen) show();
    const count = matches.value.length;
    if (!count) return;
    active.value = (active.value + (key === 'ArrowDown' ? Number(wasOpen) : -1) + count) % count;
    nextTick(() => document.getElementById(listId + '-' + active.value)?.scrollIntoView({ block: 'nearest' }));
  } else if (key === 'Escape' && (open.value || props.editing)) {
    if (open.value) dismiss();
    else emit('cancel');
  } else if (key === 'Enter' || (key === 'Tab' && !event.shiftKey && open.value)) {
    if (open.value && !event.shiftKey) choose((matches.value[active.value] || matches.value[0]).text);
    else choose(value.value);
  } else return;
  event.preventDefault();
  event.stopPropagation();
}
</script>

<style scoped>
input {
  min-width: 0;
  flex: 1;
  padding: 0 8px;
  border: none;
  background: transparent;
  font: inherit;
  outline: none;
  color: var(--fg);
}
input::placeholder { color: var(--fg-3); }
.suggestions { max-height: min(36vh, 245px); overflow-y: auto; }
.suggestions button {
  cursor: pointer;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  padding: 7px 10px;
  border: none;
  border-radius: var(--r-sm);
  color: var(--fg);
  background: transparent;
  font: inherit;
  text-align: left;
  overflow-wrap: anywhere;
}
.suggestions button[aria-selected="true"] { background: var(--blue-bg); color: var(--blue); }
small, .hint { color: var(--fg-2); font-size: 12px; }
small { text-align: right; }
.hint { margin-top: 3px; padding: 6px 10px 2px; border-top: 1px solid var(--line); }
</style>
