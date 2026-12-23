<template>
  <div class="traits" @click.self="input?.focus()">
    <template v-for="(trait, index) in items" :key="index">
      <div v-if="editing === index" class="trait-edit" @focusout="leaveEdit">
        <TraitInput v-model="draft" :label="t('cardEditor.field.editItem')" editing
          :language="language" :excluded="items.filter((_, i) => i !== index)"
          @confirm="finish" @cancel="editing = null" />
        <button type="button" :disabled="index === 0" :title="t('cardEditor.field.moveEarlier')"
          @click="move(index, index - 1)"><n-icon :component="ChevronBackOutline" /></button>
        <button type="button" :disabled="index === items.length - 1" :title="t('cardEditor.field.moveLater')"
          @click="move(index, index + 1)"><n-icon :component="ChevronForwardOutline" /></button>
        <button type="button" :title="t('cardEditor.field.confirmEdit')" @click="finish">
          <n-icon :component="CheckmarkOutline" />
        </button>
      </div>
      <div v-else class="trait-chip" :class="{ target: target === index }"
        draggable="true" @dragstart="startDrag($event, index)" @dragend="resetDrag"
        @dragover.prevent="target = index" @drop.prevent="drop(index)">
        <button type="button" class="trait-text" :title="trait + ' · ' + t('cardEditor.field.traitHint')"
          @click="edit(index)" @keydown.alt.left.prevent="move(index, index - 1)"
          @keydown.alt.right.prevent="move(index, index + 1)">{{ trait }}</button>
        <button type="button" class="remove" :aria-label="t('cardEditor.field.delete') + ' ' + trait"
          @click="update(items.filter((_, i) => i !== index))"><n-icon :component="CloseOutline" /></button>
      </div>
    </template>
    <div class="trait-add">
      <TraitInput ref="input" v-model="pending" :placeholder="t('cardEditor.field.input', { name: label })"
        :label="label" :language="language" :excluded="items" @confirm="add" />
      <button type="button" :title="t('cardEditor.field.add', { name: label })" :disabled="!pending.trim()"
        @click="add"><n-icon :component="AddOutline" /></button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import TraitInput from './TraitInput.vue';
import { useI18n } from 'vue-i18n';
import { AddOutline, CheckmarkOutline, ChevronBackOutline, ChevronForwardOutline, CloseOutline } from '@vicons/ionicons5';

const props = defineProps<{ items: string[]; label: string; language: string }>();
const emit = defineEmits<{ 'update:value': [value: string[]] }>();
const { t } = useI18n();
const input = ref<InstanceType<typeof TraitInput>>();
const pending = ref('');
const editing = ref<number | null>(null);
const draft = ref('');
const target = ref<number | null>(null);
let dragging: number | null = null;

function update(items: string[]) {
  emit('update:value', items);
}

function add() {
  const value = pending.value.trim();
  if (!value) return;
  update([...props.items, value]);
  pending.value = '';
  input.value?.focus();
}

function edit(index: number) {
  draft.value = props.items[index];
  editing.value = index;
}

function finish() {
  const i = editing.value;
  editing.value = null;
  if (i !== null && draft.value.trim() && draft.value.trim() !== props.items[i]) {
    update(props.items.map((item, index) => index === i ? draft.value.trim() : item));
  }
}

function leaveEdit(event: FocusEvent) {
  if (!(event.currentTarget as HTMLElement).contains(event.relatedTarget as Node | null)) finish();
}

function move(from: number, to: number) {
  if (to < 0 || to >= props.items.length || from === to) return;
  const items = [...props.items];
  if (editing.value === from && draft.value.trim()) items[from] = draft.value.trim();
  items.splice(to, 0, ...items.splice(from, 1));
  editing.value = null;
  update(items);
}

function startDrag(event: DragEvent, index: number) {
  dragging = index;
  event.dataTransfer?.setData('text/plain', props.items[index]);
}

function resetDrag() {
  dragging = target.value = null;
}

function drop(index: number) {
  if (dragging !== null) move(dragging, index);
  resetDrag();
}
</script>

<style scoped>
.traits, .trait-chip, .trait-add, .trait-edit {
  display: flex;
  align-items: center;
  min-width: 0;
  max-width: 100%;
}
.traits {
  box-sizing: border-box;
  width: 100%;
  flex-wrap: wrap;
  gap: 4px;
  padding: 3px 4px;
  border-radius: var(--r);
  border: 1px solid var(--line-2);
  background: var(--bg-3);
  cursor: text;
}
.traits:focus-within { border-color: var(--blue); }
.trait-chip {
  border-radius: var(--r-sm);
  background: var(--bg-4);
  color: var(--fg);
  cursor: grab;
}
.trait-add { flex: 1 1 110px; }
.trait-edit { flex: 0 1 218px; background: var(--bg-2); border-radius: var(--r-sm); }
.trait-chip.target, .trait-chip:hover {
  background: var(--blue-bg);
  color: var(--blue);
}
.trait-chip button { color: inherit; height: 22px; }
.trait-chip .remove { color: var(--fg-3); }
.trait-chip .remove:hover { color: var(--red); background: var(--red-bg); }
.trait-add button, .trait-edit button { height: 22px; }
.traits :deep(input) { height: 22px; box-sizing: border-box; }
button {
  color: inherit;
  font: inherit;
  background: transparent;
  border: none;
  padding: 0;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 4px;
  font-size: 16px;
  cursor: pointer;
  color: var(--blue);
  flex-shrink: 0;
}
button:disabled { color: var(--fg-3); opacity: .6; cursor: default; }
button:hover:not(:disabled, .trait-text, .remove) { background: var(--bg-4); }
button.trait-text {
  display: block;
  min-width: 0;
  flex: 1 1 auto;
  width: auto;
  padding-left: 9px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  font-weight: 500;
}
.remove { width: 23px; font-size: 14px; }
</style>
