<template>
  <n-popover v-model:show="open" trigger="click" placement="bottom" :animated="false"
    :show-arrow="false" style="padding: 10px; max-width: calc(100vw - 20px)">
    <template #trigger>
      <button ref="trigger" type="button" class="stat" :class="kind" :data-skill="field.index"
        :aria-label="label + ' ' + display(current)" aria-haspopup="dialog" :aria-expanded="open"
        :title="current === DREAM ? t('cardEditor.field.dreamingHint') : label + ' ' + display(current)">
        <span class="face" :class="{ word: isWord, wide: amount.length > 1, scaled: per }" aria-hidden="true">
          <span class="number">{{ amount }}</span>
          <span v-if="per" class="glyph per">{{ investigator }}</span>
          <span v-if="skill" class="glyph">{{ skill }}</span>
          <span v-else-if="limited" class="symbol hit" />
          <img v-else-if="current === DREAM" src="../assets/dreaming-cost.svg" alt="" class="symbol" />
          <span v-else-if="vital || kind === 'enemy_health'" class="symbol vital" />
          <n-icon v-else-if="symbol" :component="symbol" class="symbol" />
        </span>
        <span class="caption">{{ label }}</span>
      </button>
    </template>
    <div class="picker" role="dialog" :aria-label="label" @keydown.esc.stop.prevent="close"
      @vue:mounted="focusCurrent" @focusout="onFocusOut">
      <strong>{{ label }}</strong>
      <div ref="grid" class="choices" :class="{ vital, level: kind === 'level', limited }">
        <button v-for="option in choices" :key="option" type="button" :aria-pressed="current === option"
          :title="option === DREAM ? t('cardEditor.field.dreamingHint') : undefined"
          @click="choose(option)">{{ display(option) }}</button>
      </div>
      <div v-if="kind !== 'level' && !limited" class="custom">
        <input v-if="compound" v-model="custom" type="text" :aria-label="label"
          placeholder="2&lt;调查员&gt;" @keydown.enter.prevent="confirm" />
        <input v-else v-model="custom" type="number" inputmode="numeric" :min="minimum" :max="maximum"
          :aria-label="label" :placeholder="minimum + ' – ' + maximum" @keydown.enter.prevent="confirm" />
        <n-button size="small" type="primary" :disabled="!valid" @click="confirm">
          {{ locale === 'en' ? 'Apply' : '确定' }}
        </n-button>
      </div>
      <template v-if="compound">
        <button type="button" class="scale" :disabled="!canScale" :aria-pressed="!!customPer" @click="toggleScale">
          <span class="glyph" aria-hidden="true">{{ investigator }}</span>
          {{ locale === 'en' ? 'Per investigator' : '按调查员人数计算' }}
        </button>
        <details v-if="field.helpText">
          <summary>{{ locale === 'en' ? 'Examples' : '查看示例' }}</summary>
          {{ field.helpText.trim() }}
        </details>
      </template>
    </div>
  </n-popover>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import type { FormField } from '@/config/cardTypeConfigs';
import icons from '@/config/textIcons.json';
import { EyeOffOutline, SearchOutline, HourglassOutline, LayersOutline, StarOutline } from '@vicons/ionicons5';
import { DREAM, perInvestigator, statChoices, statValue } from '@/utils/cardStats';

const props = defineProps<{ field: FormField; label: string; value?: number | string | null }>();
const emit = defineEmits<{ 'update:value': [value: number | string] }>();
const { locale, t } = useI18n();

const kind = computed(() => props.field.key);
const compound = computed(() => props.field.type === 'text');
const limited = computed(() => props.field.type === 'select');
const current = computed(() => statValue(props.field, props.value));
const per = computed(() => String(current.value).match(perInvestigator));
const amount = computed(() => per.value?.[1] ?? display(current.value));
const isWord = computed(() => current.value === DREAM || (kind.value === 'level' && current.value === -2)
  || amount.value.length > 3 || current.value === '');
const vital = computed(() => props.field.type === 'stat-badge');
const investigator = icons.find(icon => icon.key === 'investigator')?.token;
const skill = computed(() => {
  const key = props.field.index != null ? ['brain', 'book', 'fist', 'foot'][props.field.index]
    : kind.value === 'attack' ? 'fist' : kind.value === 'evade' ? 'foot' : '';
  return icons.find(icon => icon.key === key)?.token;
});
const symbol = computed(() => {
  switch (kind.value) {
    case 'shroud': return EyeOffOutline;
    case 'clues': return SearchOutline;
    case 'threshold': return props.field.statType === 'clue' ? SearchOutline : HourglassOutline;
    case 'cost': return LayersOutline;
    case 'level': return StarOutline;
  }
});
const minimum = computed(() => props.field.min ?? (vital.value ? 1 : 0));
const maximum = computed(() => props.field.max ?? 99);
const choices = computed(() => statChoices(props.field));

function display(value: number | string) {
  if (value === '') return locale.value === 'en' ? 'Blank' : '留空';
  if (value === DREAM) return t('cardEditor.field.dreaming');
  if (value === -2) {
    if (kind.value === 'cost') return 'X';
    if (kind.value === 'level') return locale.value === 'en' ? 'Custom' : '定制';
    return '∞';
  }
  return value === -1 ? '–' : String(value);
}

const open = ref(false);
const trigger = ref<HTMLButtonElement>();
const grid = ref<HTMLElement>();
const custom = ref<number | string>('');
const customPer = computed(() => String(custom.value).match(perInvestigator));
const canScale = computed(() => !!customPer.value || /^[1-9]\d*$/.test(String(custom.value)));
function toggleScale() {
  custom.value = customPer.value?.[1] ?? String(custom.value) + '<调查员>';
}
const valid = computed(() => compound.value || (typeof custom.value === 'number' && Number.isInteger(custom.value) &&
  custom.value >= minimum.value && custom.value <= maximum.value));
watch(open, show => {
  if (show) custom.value = typeof current.value === 'string' || current.value >= minimum.value ? current.value : '';
});
function focusCurrent() {
  const el = grid.value;
  (el?.querySelector<HTMLButtonElement>('[aria-pressed="true"]') ?? el?.querySelector('button'))?.focus({ preventScroll: true });
}
function onFocusOut(event: FocusEvent) {
  const target = event.relatedTarget as Node | null;
  if (target && target !== trigger.value && !(event.currentTarget as HTMLElement).contains(target)) open.value = false;
}
function close() {
  open.value = false;
  trigger.value?.focus({ preventScroll: true });
}
function choose(value: number | string) {
  if (value !== current.value) emit('update:value', value);
  close();
}
function confirm() {
  if (valid.value) choose(custom.value);
}
</script>

<style scoped>
@font-face {
  font-family: 'CardStat';
  src: url('../../../fonts/Bolton.ttf') format('truetype');
  font-display: swap;
}
.stat {
  --accent: var(--blue);
  display: grid;
  justify-items: center;
  align-content: center;
  gap: 4px;
  width: 100%;
  height: 100%;
  min-width: 0;
  border-radius: var(--r-sm);
  padding: 6px 0 4px;
}
.stat[data-skill="1"], .shroud { --accent: light-dark(#793782, #d8a3e2); }
.stat[data-skill="2"], .attack, .health, .enemy_health, .enemy_damage { --accent: var(--red); }
.stat[data-skill="3"], .evade, .cost, .clues { --accent: var(--green); }
.level, .threshold { --accent: var(--amber); }
.face {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: clamp(2px, .9cqi, 6px);
  max-width: 100%;
  min-width: 0;
  height: 1em;
  color: var(--fg);
  font: clamp(18px, 4.8cqi, 24px)/1 CardStat, Georgia, serif;
  font-variant-numeric: tabular-nums;
}
.number { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; line-height: 1.4; }
.face.word .number { font: 600 12px/1.4 var(--font); }
/* Bolton's digit baseline sits lower than the symbols in the icon font. */
.face:not(.word) .number { transform: translateY(-.16em); }
.caption { color: var(--fg-3); font-size: 12px; line-height: 16px; overflow-wrap: anywhere; }
.glyph { font: .94em/1 'ArkhamTextIcons'; color: var(--accent); }
.glyph.per { font-size: .65em; color: var(--fg-2); margin-left: -1px; }
.symbol { flex: none; height: 1em; width: 1em; object-fit: contain; color: var(--accent); }
.symbol.hit {
  background: var(--accent);
  mask: url('../../../images/UI-damage.png') center / contain no-repeat;
}
.enemy_damage_horror .symbol.hit { mask-image: url('../../../images/UI-horror.png'); }
.symbol.vital {
  width: 1.1em;
  height: 1.1em;
  background: url('../../../images/UI-health-horror.png') -11.54% center / auto 100% no-repeat;
}
.horror .symbol.vital { background-position-x: 90.38%; }
.short-strip .stat {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 36px;
  padding: 4px;
}
.short-strip .caption { order: -1; color: var(--fg-2); font-size: 13px; }
@container (max-width: 400px) {
  .face.wide, .face.scaled { font-size: 16px; }
}
@container (max-width: 470px) {
  :is(.investigator-stats, .enemy-stats) .caption:lang(en) { display: none; }
  .stat:lang(en) { min-height: 44px; }
}
.stat:hover, .stat[aria-expanded="true"] {
  background: color-mix(in srgb, var(--accent) 10%, var(--bg-2));
  box-shadow: inset 0 0 0 1px var(--accent);
}
.picker { width: min(240px, 100vw - 48px); max-height: 75dvh; overflow: auto; padding: 2px; }
.picker strong { font-size: 13px; color: var(--fg-2); }
.choices { display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; margin-top: 8px; }
.choices.vital, .choices.level { grid-template-columns: repeat(4, 1fr); }
.choices.limited { grid-template-columns: repeat(3, 1fr); }
.choices button {
  min-height: 34px;
  border-radius: var(--r-sm);
  background: var(--bg-3);
  color: var(--fg);
  font-size: 14px;
}
.choices button:hover { background: var(--blue-bg); color: var(--blue); }
.choices button[aria-pressed="true"] { background: var(--action); color: var(--on-action); }
.custom { display: flex; gap: 6px; margin-top: 8px; }
.custom input {
  min-width: 0;
  flex: 1;
  padding: 0 8px;
  border: 1px solid var(--line-2);
  border-radius: var(--r-sm);
  background: var(--bg-3);
  color: var(--fg);
  font: inherit;
}
.scale {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 6px 8px;
  border-radius: var(--r-sm);
  color: var(--fg-2);
  font-size: 13px;
}
.scale[aria-pressed="true"], .scale:enabled:hover { background: var(--blue-bg); color: var(--blue); }
.scale:disabled { opacity: .5; cursor: default; }
details { font-size: 12px; white-space: pre-line; margin-top: 6px; color: var(--fg-2); }
summary { cursor: pointer; }
</style>
