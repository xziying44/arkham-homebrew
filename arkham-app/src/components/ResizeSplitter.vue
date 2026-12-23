<template>
  <div class="splitter" :class="{ horizontal, dragging }" role="separator" tabindex="0"
    :aria-orientation="horizontal ? 'horizontal' : 'vertical'" :aria-label="title" :title="title"
    :aria-valuemin="min" :aria-valuemax="max" :aria-valuenow="size"
    @pointerdown="start" @pointermove="move" @lostpointercapture="dragging = false"
    @keydown="onKey" @dblclick="emit('reset')"></div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ horizontal?: boolean; title: string; size: number; min: number; max: number }>()
const emit = defineEmits<{ resize: [number]; reset: [] }>()
const dragging = ref(false)
let origin = 0
const coordinate = (e: PointerEvent) => props.horizontal ? e.clientY : e.clientX
const resize = (value: number) => emit('resize', Math.round(Math.max(props.min, Math.min(props.max, value))))

function start(e: PointerEvent) {
  if (e.button !== 0 || !e.isPrimary) return
  const handle = e.currentTarget as HTMLElement
  handle.setPointerCapture(e.pointerId)
  origin = coordinate(e) - props.size
  dragging.value = true
}
function move(e: PointerEvent) {
  if (dragging.value && e.isPrimary) resize(coordinate(e) - origin)
}
function onKey(e: KeyboardEvent) {
  const keys = props.horizontal ? ['ArrowUp', 'ArrowDown'] : ['ArrowLeft', 'ArrowRight']
  if (e.key === 'Enter') emit('reset')
  else if (keys.includes(e.key)) resize(props.size + (e.key === keys[0] ? -16 : 16))
  else return
  e.preventDefault()
}
</script>

<style scoped>
.splitter {
  cursor: col-resize;
  flex: none;
  width: 6px;
  /* Keep the full hit area, with a single divider at the panel boundary. */
  background: linear-gradient(to right, transparent 3px, var(--line) 3px 4px, transparent 4px);
  display: grid;
  place-items: center;
  user-select: none;
  touch-action: none;
}
.horizontal { width: 100%; height: 6px; cursor: row-resize; background: var(--bg-3); }
.splitter:not(.horizontal)::after { transform: translateX(.5px); }
.splitter::after {
  content: "";
  width: 2px;
  height: 34px;
  background: var(--line-2);
  border-radius: 2px;
}
.horizontal::after { width: 34px; height: 2px; }
.splitter:is(:hover, :focus-visible, .dragging)::after { background: var(--blue); }
</style>
