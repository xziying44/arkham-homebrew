<template>
  <div class="class-selector">
    <n-select :value="value || null" :options="classes" :render-label="renderClass"
      :theme-overrides="{ peers: { InternalSelectMenu: { height: 'min(50vh, 300px)' } } }"
      :consistent-menu-width="false" @update:value="selectClass" />
    <n-select v-if="value === '多职阶'" multiple :value="subclasses" :options="subclassOptions"
      :render-label="renderClass" :consistent-menu-width="false"
      :placeholder="t('cardEditor.classSelector.selectSubclasses')"
      :aria-label="t('cardEditor.classSelector.selectSubclasses')"
      @update:value="emit('update:subclasses', $event)" />
  </div>
</template>

<script setup lang="ts">
import { computed, h } from 'vue';
import { NIcon, NSelect, type SelectOption } from 'naive-ui';
import { ContrastOutline, SkullOutline, LayersOutline } from '@vicons/ionicons5';
import textIcons from '../config/textIcons.json';
import { useI18n } from 'vue-i18n';
import { entries, loadGlossary } from '@/utils/useGlossary';

void loadGlossary();

const { t } = useI18n();
const props = withDefaults(defineProps<{
  value: string;
  language: string;
  subclasses?: string[];
  maxSubclasses?: number;
}>(), { subclasses: () => [], maxSubclasses: 3 });

const emit = defineEmits<{
  'update:value': [value: string];
  'update:subclasses': [value: string[]];
}>();

// 保留 .card 内部职阶名，界面按语言显示规则书名称。
const factions = [
  { value: '守护者', key: 'guardian', color: '#316bcf' },
  { value: '探求者', key: 'seeker', color: '#c48c10' },
  { value: '流浪者', key: 'rogue', color: '#378e31' },
  { value: '潜修者', key: 'mystic', color: '#853d95' },
  { value: '生存者', key: 'survivor', color: '#c73e3a' }
];
const allClasses = [
  ...factions,
  { value: '中立', key: 'neutral', color: '#858d99', icon: ContrastOutline },
  { value: '弱点', key: 'weakness', color: 'var(--fg)', icon: SkullOutline },
  { value: '多职阶', key: 'multiclass', color: '#d38c22', icon: LayersOutline }
];

const classes = computed(() => allClasses.map(({ key, value }) => ({
  value, label: entries.value.find(item => item.id === 'class:' + key)?.texts[props.language]
    || t('cardEditor.classSelector.' + key)
})));
const subclassOptions = computed(() => classes.value.slice(0, factions.length).map(option => ({
  ...option, disabled: props.subclasses.length >= props.maxSubclasses && !props.subclasses.includes(option.value)
})));

function renderClass(option: SelectOption) {
  const faction = allClasses.find(item => item.value === option.value);
  if (!faction) return String(option.label ?? option.value ?? '');
  const symbol = 'icon' in faction
    ? h(NIcon, { component: faction.icon, size: 17 })
    : textIcons.find(item => item.key === faction.key)?.token;
  return h('span', { class: 'ah-faction-label' }, [
    h('span', { 'aria-hidden': true, style: { '--class-color': faction.color } }, symbol),
    String(option.label)
  ]);
}

function selectClass(value: string) {
  emit('update:value', value);
  if (value !== '多职阶' && props.subclasses.length) emit('update:subclasses', []);
}
</script>

<style scoped>
.class-selector {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  width: 100%;
  gap: 6px;
}
@container (min-width: 400px) {
  .class-selector:has(> :nth-child(2)) {
    grid-template-columns: minmax(126px, 1fr) minmax(0, 2.4fr);
    gap: 10px;
  }
}
</style>

<style>
/* 下拉菜单由 Naive UI 挂载到 body。 */
.ah-faction-label {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  vertical-align: middle;
  white-space: nowrap;
}
.ah-faction-label > span {
  display: inline-flex;
  justify-content: center;
  width: 19px;
  font: 17px/1 'ArkhamTextIcons';
  color: color-mix(in srgb, var(--class-color) 88%, var(--fg));
}
html[data-theme="dark"] .ah-faction-label > span {
  color: color-mix(in srgb, var(--class-color) 60%, var(--fg));
}
</style>
