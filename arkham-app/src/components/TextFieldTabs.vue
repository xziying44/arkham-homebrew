<template>
  <div v-if="tabs.length > 1" class="text-tabs" role="tablist" :aria-label="$t('cardEditor.groups.text')"
       @keydown="navigate">
    <button v-for="(tab, i) in tabs" :key="tab.key" type="button" role="tab"
        :id="panelId + '-tab-' + i" :aria-controls="panelId" :aria-selected="tab.key === selected"
        :tabindex="tab.key === selected ? 0 : -1" @click="emit('select', tab.key)">
      {{ tab.label }}
      <span v-if="tab.filled" class="indicator" aria-hidden="true"></span>
    </button>
  </div>
  <strong v-else :id="panelId + '-tab-0'" class="single-label">{{ tabs[0]?.label }}</strong>
</template>

<script setup lang="ts">
const props = defineProps<{
  tabs: { key: string; label: string; filled: boolean }[];
  selected: string;
  panelId: string;
}>();
const emit = defineEmits<{ select: [key: string] }>();
function navigate(e: KeyboardEvent) {
  if (e.altKey || e.ctrlKey || e.metaKey) return;
  const n = props.tabs.length;
  const index = props.tabs.findIndex(tab => tab.key === props.selected);
  const next = { ArrowLeft: (index+n-1)%n, ArrowRight: (index+1)%n, Home: 0, End: n-1 };
  if (!Object.prototype.hasOwnProperty.call(next, e.key)) return;
  e.preventDefault();
  const i = next[e.key as keyof typeof next];
  emit('select', props.tabs[i].key);
  (e.currentTarget as HTMLElement).querySelectorAll('button')[i]?.focus({ preventScroll: true });
}
</script>

<style scoped>
.text-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
  padding: 3px;
  max-width: 100%;
  background: var(--bg-3);
  border-radius: var(--r);
  min-width: 0;
}
.text-tabs button {
  display: inline-flex;
  flex: 1 0 auto;
  justify-content: center;
  align-items: center;
  gap: 6px;
  max-width: 100%;
  border: 1px solid transparent;
  padding: 4px 9px;
  min-height: 29px;
  color: var(--fg-2);
  background: transparent;
  cursor: pointer;
  border-radius: var(--r-sm);
  font: 500 var(--fs-sm)/1.45 var(--font);
}
.text-tabs button:hover { color: var(--blue); background: var(--bg-2); }
.text-tabs button:focus-visible { outline: 2px solid var(--blue); outline-offset: 1px; }
.text-tabs button[aria-selected=true] {
  color: var(--blue);
  background: var(--blue-bg);
  border-color: var(--blue-line);
  font-weight: 600;
}
.indicator { width: 5px; height: 5px; border-radius: 50%; background: currentColor; opacity: .72; }
.single-label { color: var(--fg); font-size: var(--fs-sm); }
@media (pointer: coarse) { .text-tabs button { min-height: 36px; } }
</style>
