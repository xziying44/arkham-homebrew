<template>
  <section class="translation-editor">
    <div class="languages">
      <strong>{{ sourceLabel }}</strong><span aria-hidden="true">→</span>
      <n-select :value="target" :options="choices" :aria-label="tr('译文语言', 'Target language')"
        @update:value="emit('update:target', $event)" />
      <n-button v-if="fillCount" type="primary" size="small" secondary @click="fillTraits">
        {{ tr('词库填入', 'Fill traits') }} ({{ fillCount }})
      </n-button>
      <AiTranslate :source="source.language || sourceCode" :target="target" :fields="translationFields"
        @apply="updateFields({ ...values, ...$event })" />
      <span class="count">{{ done }} / {{ fields.length }}</span>
      <n-button v-if="done < fields.length" text type="primary" @click="nextEmpty">
        {{ tr('下一处待译', 'Next empty') }}
      </n-button>
    </div>
    <div class="presets">
      <span v-if="preset">{{ preset }}</span>
      {{ tr('卡型名称自动切换，属性与插画共用。译文留空时沿用原文。', 'Card labels switch automatically. Stats and art are shared. Blank fields use the original.') }}
    </div>
    <div v-if="!fields.length" class="empty">{{ tr('此面没有需要翻译的文本', 'No text to translate on this side') }}</div>
    <div v-for="field in fields" :key="side + field.key" class="field">
      <div class="caption">
        <strong>{{ field.label }}</strong>
        <n-button v-if="!values[field.key]" text size="tiny" type="primary" @click="edit(field.key, field.source)">
          {{ tr('复制原文', 'Copy original') }}
        </n-button>
      </div>
      <div class="pair">
        <div class="original">{{ field.source }}</div>
        <BodyRichTextEditor v-if="field.long" :ref="(el: unknown) => inputs[field.key] = el"
          compact :card-language="target" :label="field.label" :value="values[field.key] || ''"
          :placeholder="placeholder(field.key)" @update:value="edit(field.key, $event)" />
        <n-input v-else :ref="(el: unknown) => inputs[field.key] = el" :value="values[field.key] || ''"
          :input-props="{ 'aria-label': field.label }" size="small" clearable
          :placeholder="placeholder(field.key)" @update:value="edit(field.key, $event)" />
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import AiTranslate from './AiTranslate.vue';
import BodyRichTextEditor from './BodyRichTextEditor.vue';
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { missingTraitTranslations } from '@/utils/glossary';
import { entries, loadGlossary, loadingGlossary } from '@/utils/useGlossary';
import type { CardTranslations } from '@/api/types';
import type { CardTypeConfig } from '@/config/cardTypeConfigs';

const props = defineProps<{
  card: Record<string, any>;
  side: 'front' | 'back';
  target: string;
  configs: Record<string, CardTypeConfig>;
  languages: { label: string; value: string; texts?: Record<string, string> }[];
}>();
const emit = defineEmits<{
  'update:target': [code: string];
  'update:translations': [value?: CardTranslations];
}>();
const { locale } = useI18n();
const tr = (zh: string, en: string) => locale.value === 'en' ? en : zh;
const source = computed(() => props.side === 'front' ? props.card : props.card.back || {});
const sourceCode = computed(() => props.card.language || 'zh');
const sourceLabel = computed(() => {
  const code = source.value.language || sourceCode.value;
  return props.languages.find(o => o.value === code)?.label || code;
});
const choices = computed(() => props.languages.filter(o => o.value !== sourceCode.value));
const preset = computed(() => {
  const types: Record<string, string> = { 支援卡: 'asset', 事件卡: 'event', 技能卡: 'skill', 地点卡: 'location',
    诡计卡: 'treachery', 敌人卡: 'enemy', 故事卡: 'story', 密谋卡: 'agenda', 场景卡: 'act' };
  const key = types[source.value.type?.replace(/^大画-/, '')];
  return choices.value.find(o => o.value === props.target)?.texts?.[key];
});
const overlay = computed(() => props.card.translations?.[props.target] || {});
const values = computed(() => overlay.value[props.side] || {});
const fields = computed(() => {
  const data = source.value;
  const result: { key: string; source: string; label: string; long: boolean }[] = [];
  const add = (key: string, text: unknown, label: string, long = false) => {
    if (typeof text !== 'string' || !text.trim() || result.some(f => f.key === key)) return;
    result.push({ key, source: text, label, long });
  };
  const labels: Record<string, string> = {
    name: tr('卡名', 'Name'), subtitle: tr('副标题', 'Subtitle'), body: tr('正文', 'Rules'),
    flavor: tr('风味文本', 'Flavor'), victory_text: tr('胜利点文本', 'Victory text'),
    'card_back.option': tr('构筑选项', 'Deckbuilding options'), 'card_back.requirement': tr('构筑需求', 'Requirements'),
    'card_back.other': tr('其他', 'Other'), 'card_back.story': tr('背景故事', 'Story'),
    'scenario_card.resource_name': tr('资源名称', 'Resource name'), 'scenario_card.skull': tr('骷髅', 'Skull'),
    'scenario_card.cultist': tr('异教徒', 'Cultist'), 'scenario_card.tablet': tr('石板', 'Tablet'),
    'scenario_card.elder_thing': tr('古神', 'Elder thing'), requirements: tr('TTS 备注', 'TTS notes'),
  };
  const config = props.configs[data.type]?.fields || [];
  for (const [key, fallback] of Object.entries(labels)) {
    if (key === 'body' && Array.isArray(data.traits)) {
      for (const trait of data.traits) add('trait:' + trait, trait, tr('特性', 'Trait'));
    }
    const text = key.split('.').reduce((value, part) => value?.[part], data);
    const label = config.find(f => f.key === key)?.name.replace(/^[^\p{L}\p{N}]+/u, '') || fallback;
    if (key === 'card_back.option' && Array.isArray(text)) {
      for (const option of text) add('option:' + option, option, label, true);
    } else {
      add(key, text, label, !['name', 'subtitle', 'victory_text', 'scenario_card.resource_name'].includes(key));
    }
  }
  for (const group of data.scenario_card?.groups || []) {
    if (!Array.isArray(group.tokens)) continue;
    const id = [...group.tokens].sort().join('+');
    add('group:' + id, group.text, id, true);
  }
  return result;
});
const translationFields = computed(() => fields.value.map(field => ({ ...field, current: values.value[field.key] })));
void loadGlossary();
const traitChanges = computed(() => missingTraitTranslations(
  entries.value, fields.value.filter(field => field.key.startsWith('trait:')).map(field => field.source),
  source.value.language || sourceCode.value, props.target, values.value,
));
const fillCount = computed(() => loadingGlossary.value ? 0 : Object.keys(traitChanges.value).length);
function fillTraits() {
  updateFields({ ...values.value, ...traitChanges.value });
}
function placeholder(key: string) {
  if (key === 'name' && props.side === 'back' && source.value.name === props.card.name && overlay.value.front?.name)
    return overlay.value.front.name;
  return tr('沿用原文', 'Use original');
}
const done = computed(() => fields.value.filter(f => values.value[f.key]?.trim()).length);
const inputs: Record<string, any> = {};
function nextEmpty() {
  const field = fields.value.find(f => !values.value[f.key]?.trim());
  if (field) inputs[field.key]?.focus();
}
function edit(key: string, text: string) {
  const fields = { ...values.value, [key]: text };
  if (!text) delete fields[key];
  updateFields(fields);
}
function updateFields(fields: Record<string, string>) {
  const language = { ...overlay.value, [props.side]: fields };
  if (!Object.keys(fields).length) delete language[props.side];
  const changes = { ...props.card.translations, [props.target]: language };
  if (!Object.keys(language).length) delete changes[props.target];
  emit('update:translations', Object.keys(changes).length ? changes : undefined);
}
</script>

<style scoped>
.translation-editor { container-type: inline-size; color: var(--fg); }
.languages, .caption { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.languages .n-select { flex: 1; min-width: 120px; max-width: 240px; }
.count { margin-left: auto; color: var(--fg-2); font-variant-numeric: tabular-nums; }
.presets { padding: 11px 0 17px; color: var(--fg-2); font-size: 13px; }
.presets span { padding: 2px 6px; margin-right: 6px; color: var(--blue); background: var(--blue-bg); border-radius: 4px; }
.empty { padding: 42px 0; text-align: center; color: var(--fg-2); }
.field { padding: 14px 0; border-top: 1px solid var(--line); }
.caption { justify-content: space-between; margin-bottom: 7px; min-height: 22px; }
.pair { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr); gap: 14px; align-items: start; }
.original { white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.65; color: var(--fg-2); padding: 5px 0; }
@container (max-width: 610px) {
  .pair { grid-template-columns: minmax(0, 1fr); gap: 4px; }
  .languages { gap: 8px; }
}
</style>
