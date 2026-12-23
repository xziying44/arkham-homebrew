<template>
  <div class="skill-icons">
    <input ref="input" type="text" :value="text" :aria-label="label" :placeholder="t('cardEditor.field.skillHint')"
      :title="t('cardEditor.field.skillHint')" autocomplete="off" spellcheck="false"
      @input="readInput" @compositionend="readInput" @paste="paste" />
    <div class="skill-keys">
      <button v-for="option in options" :key="String(option.value)" type="button"
        :data-skill="option.value" :title="insertLabel(option)" :aria-label="insertLabel(option)"
        @mousedown.prevent @click="insert(token(String(option.value)))">
        <span aria-hidden="true">{{ token(String(option.value)) }}</span>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import type { FieldOption } from '@/config/cardTypeConfigs';
import textIcons from '@/config/textIcons.json';

const props = defineProps<{ items: string[]; label: string; options: FieldOption[] }>();
const emit = defineEmits<{ 'update:value': [value: string[]] }>();
const { t } = useI18n();
const input = ref<HTMLInputElement>();

// 使用与正文相同的 Unicode 字符。原生输入框负责光标、选区和剪贴板。
const keys: Record<string, string> = {
  '意志': 'brain', '战力': 'fist', '敏捷': 'foot', '智力': 'book', '狂野': 'wild'
};
const tokens = new Map(Object.entries(keys).map(([value, key]) =>
  [value, textIcons.find(icon => icon.key === key)!.token] as const));
const names = new Map([...tokens].map(([name, glyph]) => [glyph, name]));
const token = (value: string) => tokens.get(value) ?? value;
const text = computed(() => props.items.map(token).join(''));
const insertLabel = (option: FieldOption) =>
  t('cardEditor.field.insertSkill', { name: option.label.replace(token(String(option.value)), '').trim() });

function normalize(value: string) {
  const aliases: Record<string, string> = { '智慧': '智力', '战斗': '战力', '百搭': '狂野' };
  const symbols = value.replace(/意志|智力|智慧|战力|战斗|敏捷|狂野|百搭/g, name => token(aliases[name] ?? name));
  return Array.from(symbols).filter(symbol => names.has(symbol)).join('');
}

function readInput(event: Event) {
  if (event instanceof InputEvent && event.isComposing) return;
  const el = event.target as HTMLInputElement;
  const symbols = normalize(el.value);
  if (symbols !== el.value) {
    // selectionStart 以 UTF-16 计数，意志等字符占两个码元。
    const caret = normalize(el.value.slice(0, el.selectionStart ?? el.value.length)).length;
    el.value = symbols;
    el.setSelectionRange(caret, caret);
  }
  if (symbols !== text.value) emit('update:value', Array.from(symbols, glyph => names.get(glyph)!));
}

function insert(symbols: string) {
  const el = input.value;
  if (!el || !symbols) return;
  el.focus({ preventScroll: true });
  // 优先沿用浏览器的文本撤销栈，缺少 insertText 的浏览器使用标准选区 API。
  if (!document.execCommand?.('insertText', false, symbols)) {
    el.setRangeText(symbols, el.selectionStart ?? 0, el.selectionEnd ?? 0, 'end');
    el.dispatchEvent(new Event('input', { bubbles: true }));
  }
}

function paste(event: ClipboardEvent) {
  if (!event.clipboardData) return;
  event.preventDefault();
  insert(normalize(event.clipboardData.getData('text/plain')));
}
</script>

<style scoped>
.skill-icons, .skill-keys {
  display: flex;
  align-items: center;
  gap: 4px;
}
.skill-icons {
  width: 100%;
  min-width: 0;
  gap: 6px 12px;
  flex-wrap: wrap;
}
.skill-icons input {
  flex: 1 1 168px;
  min-width: 0;
  box-sizing: border-box;
  height: 34px;
  padding: 0 9px;
  color: var(--fg);
  background: var(--bg-3);
  border: 1px solid var(--line-2);
  border-radius: var(--r);
  caret-color: var(--blue);
  font: 22px/1 'ArkhamTextIcons', var(--font);
  letter-spacing: 5px;
}
input::placeholder {
  color: var(--fg-3);
  font: 13px/1 var(--font);
  letter-spacing: normal;
}
input:focus {
  outline: none;
  border-color: var(--blue);
  box-shadow: 0 0 0 2px var(--blue-bg);
}
.skill-keys { flex-wrap: wrap; }
button {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  color: var(--fg);
  font: 21px/1 'ArkhamTextIcons';
}
[data-skill="意志"] { color: var(--blue); }
[data-skill="战力"] { color: var(--red); }
[data-skill="敏捷"] { color: var(--green); }
[data-skill="智力"] { color: var(--amber); }
button:is(:hover, :focus-visible) span { transform: scale(1.15); }
</style>
