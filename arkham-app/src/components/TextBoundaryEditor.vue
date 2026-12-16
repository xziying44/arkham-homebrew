<template>
  <div class="text-boundary-editor">
    <figure class="diagram">
      <div class="sample" aria-hidden="true">
        <div class="default-box"></div>
        <div class="current-box" :style="boxStyle">
          <i></i><i></i><i></i>
          <i class="flavor-line" :style="{ marginInline: padding * 0.36 + 'px' }"></i>
        </div>
      </div>
      <figcaption>
        <span>{{ english ? 'Default' : '默认边界' }}</span>
        <span class="current">{{ english ? 'Current' : '当前边界' }}</span>
      </figcaption>
    </figure>

    <section>
      <header>
        <strong>{{ t('cardEditor.textBoundary.body.title') }}</strong>
        <n-button text size="small" type="primary" :disabled="!hasOffsets" @click="resetBody">
          {{ t('cardEditor.panel.reset') }}
        </n-button>
      </header>
      <p>{{ english ? 'Positive expands, negative shrinks (−50 to +50 px).'
        : '正数外扩，负数内缩。范围为 −50 到 +50 px。' }}</p>
      <div v-for="edge in edges" :key="edge" class="boundary-row">
        <span>{{ label(edge) }}</span>
        <n-slider :value="body[edge]" :min="-50" :max="50" :aria-label="label(edge)"
          :format-tooltip="pixels" @update:value="update(edge, $event)" />
        <n-input-number size="small" :value="body[edge]" :min="-50" :max="50" :precision="0"
          :input-props="{ 'aria-label': label(edge) + ' (px)' }"
          @update:value="update(edge, $event)" />
      </div>
    </section>

    <section>
      <header>
        <strong>{{ t('cardEditor.textBoundary.flavor.title') }}</strong>
        <n-button text size="small" type="primary" :disabled="padding === defaultPadding" @click="update('padding', defaultPadding)">
          {{ t('cardEditor.panel.reset') }}
        </n-button>
      </header>
      <p>{{ english ? 'Inset both sides of the flavor text (0 to 100 px).'
        : '同时调整风味文本左右留白。范围为 0 到 100 px。' }}</p>
      <div class="boundary-row">
        <span>{{ paddingLabel }}</span>
        <n-slider :value="padding" :min="0" :max="100" :aria-label="paddingLabel"
          :format-tooltip="pixels" @update:value="update('padding', $event)" />
        <n-input-number size="small" :value="padding" :min="0" :max="100" :precision="0"
          :input-props="{ 'aria-label': paddingLabel + ' (px)' }"
          @update:value="update('padding', $event)" />
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

const edges = ['top', 'bottom', 'left', 'right'] as const;
type Edge = typeof edges[number];
interface TextBoundary {
  body: Record<Edge, number>;
  flavor: { padding: number };
}

const props = defineProps<{ cardType: string; textBoundary?: TextBoundary }>();
const emit = defineEmits<{ 'update:text-boundary': [value: TextBoundary] }>();
const { t, locale } = useI18n();
const english = computed(() => locale.value === 'en');
const label = (edge: Edge) => t('cardEditor.textBoundary.body.' + edge).replace(/ Boundary$/, '');
const paddingLabel = computed(() => t('cardEditor.textBoundary.flavor.padding'));
const pixels = (value: number) => value + ' px';

const defaultPadding = 20;
const defaultBody = { top: 0, bottom: 0, left: 0, right: 0 };
const body = computed(() => ({ ...defaultBody, ...props.textBoundary?.body }));
const padding = computed(() => props.textBoundary?.flavor?.padding ?? defaultPadding);
const hasOffsets = computed(() => edges.some(edge => body.value[edge] !== 0));
const boxStyle = computed(() => Object.fromEntries(edges.map(edge => [
  edge, (14 - body.value[edge] * 0.22) + 'px',
])));

function apply(nextBody: TextBoundary['body'], nextPadding: number) {
  emit('update:text-boundary', {
    ...props.textBoundary,
    body: nextBody,
    flavor: { ...props.textBoundary?.flavor, padding: nextPadding },
  });
}

function resetBody() {
  apply({ ...body.value, ...defaultBody }, padding.value);
}

function update(key: Edge | 'padding', value: number | null) {
  if (key === 'padding') apply({ ...body.value }, value ?? defaultPadding);
  else apply({ ...body.value, [key]: value ?? 0 }, padding.value);
}
</script>

<style scoped>
.text-boundary-editor {
  container-type: inline-size;
  color: var(--fg);
  font-size: 13px;
}
.diagram {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 34px 12px 0;
  padding: 3px 12px 3px 4px;
  background: var(--bg-3);
  border-radius: 8px;
}
.sample { position: relative; height: 90px; flex: 1; min-width: 0; }
.default-box { position: absolute; inset: 14px; border: 1px dashed var(--fg-3); }
.current-box {
  position: absolute;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 6px 8px;
  border: 1px solid var(--blue);
  background: var(--blue-bg);
}
.current-box i { height: 3px; background: var(--fg-2); opacity: 0.45; border-radius: 2px; }
.current-box i:nth-child(3) { width: 67%; }
.current-box .flavor-line { background: var(--blue); opacity: 0.85; }
figcaption {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  color: var(--fg-2);
}
figcaption span { display: flex; align-items: center; gap: 6px; }
figcaption span::before { content: ''; width: 16px; border-top: 1px dashed currentColor; }
figcaption .current { color: var(--blue); }
figcaption .current::before { border-top-style: solid; }
section + section { border-top: 1px solid var(--line); margin-top: 9px; padding-top: 10px; }
header { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 14px; }
p { margin: 3px 0 5px; line-height: 1.5; font-size: 12px; color: var(--fg-2); }
.boundary-row {
  display: grid;
  grid-template-columns: 54px minmax(0, 1fr) 96px;
  align-items: center;
  gap: 14px;
  min-height: 36px;
}
.boundary-row > * { min-width: 0; }
@container (max-width: 290px) {
  figcaption { display: none; }
  .boundary-row { gap: 8px; grid-template-columns: 50px minmax(0, 1fr) 88px; }
}
@media (max-height: 590px) {
  .diagram { display: none; }
  section:first-of-type header { padding-right: 34px; min-height: 32px; }
}
</style>
