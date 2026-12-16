<template>
  <div ref="grid" class="text-icon-grid" :style="{ '--columns': Math.min(5, icons.length) || 1 }">
    <button v-for="(icon, index) in icons" :key="icon.key" type="button"
      class="icon-grid-item" :class="{ highlighted: index === active }"
      :title="icon.label + '  /' + icon.shortcut" :aria-label="icon.label + ' /' + icon.shortcut"
      @mousedown.prevent @click="emit('choose', icon.token)">
      <span class="glyph" aria-hidden="true">{{ icon.token }}</span>
      <kbd>/{{ icon.shortcut }}</kbd>
      <span class="name">{{ icon.label }}</span>
    </button>
    <span v-if="!icons.length" class="no-results"><slot /></span>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';
import type { MenuIcon } from '@/utils/textIconMenu';

const props = defineProps<{ icons: MenuIcon[]; active?: number }>();
const emit = defineEmits<{ choose: [token: string] }>();
const grid = ref<HTMLDivElement>();
watch(() => props.active, i => {
  if (i != null) grid.value?.children[i]?.scrollIntoView({ block: 'nearest' });
}, { flush: 'post' });
</script>

<style scoped>
.text-icon-grid {
  display: grid;
  grid-template-columns: repeat(var(--columns), minmax(0, 1fr));
  gap: 3px;
  margin-top: 7px;
  max-height: var(--grid-height, min(330px, 60dvh));
  overflow-y: auto;
  overscroll-behavior: contain;
}
.icon-grid-item {
  display: grid;
  grid-template-columns: auto auto;
  align-items: center;
  justify-content: center;
  gap: 2px 5px;
  min-width: 0;
  padding: 6px 0;
  font: inherit;
  color: var(--fg);
  background: none;
  border: 0;
  border-radius: var(--r);
  cursor: pointer;
}
.glyph { font: 21px/1.2 'ArkhamTextIcons'; }
kbd { color: var(--blue); font: 12px/1.3 ui-monospace, monospace; }
.name { grid-column: 1 / -1; font-size: 12px; line-height: 16px; color: var(--fg-2); }
.no-results { text-align: center; padding: 15px; color: var(--fg-2); }
.icon-grid-item:is(:hover, :focus-visible, .highlighted) {
  color: var(--blue);
  background: var(--blue-bg);
}
@media (max-width: 380px) {
  .glyph { font-size: 18px; }
  .icon-grid-item { column-gap: 2px; }
  kbd { font-size: 11px; }
}
</style>
