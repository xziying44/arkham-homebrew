<template>
  <n-select :value="value" :aria-label="label" :options="options" :render-label="renderSlot"
    :consistent-menu-width="false"
    :theme-overrides="{ peers: { InternalSelectMenu: { height: 'min(48dvh, 340px)' } } }"
    @update:value="emit('update:value', $event)" />
</template>

<script setup lang="ts">
import { computed, h } from 'vue';
import { useI18n } from 'vue-i18n';
import type { SelectOption } from 'naive-ui';
import empty from '../../../images/slot-empty.png';
// 直接引用 Card.add_slots 的原图，由 Vite 打包为本地资源。
import ally from '../../../images/slot-ally.png';
import body from '../../../images/slot-body.png';
import accessory from '../../../images/slot-accessory.png';
import hand from '../../../images/slot-hand.png';
import twoHands from '../../../images/slot-two-hands.png';
import arcane from '../../../images/slot-spell.png';
import twoArcane from '../../../images/slot-two-spells.png';
import head from '../../../images/slot-head.png';
import tarot from '../../../images/slot-tarot.png';

const { t } = useI18n();
defineProps<{ value: string; label: string }>();
const emit = defineEmits<{ 'update:value': [value: string] }>();

const slots = [
  { value: '', key: 'none', icon: empty },
  { value: '盟友', key: 'ally', icon: ally },
  { value: '身体', key: 'body', icon: body },
  { value: '饰品', key: 'accessory', icon: accessory },
  { value: '头部', key: 'head', icon: head },
  { value: '手部', key: 'hand', icon: hand },
  { value: '双手', key: 'twoHands', icon: twoHands },
  { value: '法术', key: 'arcane', icon: arcane },
  { value: '双法术', key: 'twoArcane', icon: twoArcane },
  { value: '塔罗', key: 'tarot', icon: tarot }
];

const options = computed(() => slots.map(({ value, key }) => ({
  value, label: t('cardEditor.slotSelector.' + key)
})));

function renderSlot(option: SelectOption) {
  const slot = slots.find(item => item.value === option.value);
  const text = String(option.label ?? option.value ?? '');
  if (!slot) return text;
  return h('span', { class: 'card-slot-option' }, [
    h('img', {
      src: slot.icon, alt: '', width: 22, height: 22, draggable: false,
      class: { 'head-slot': slot.key === 'head' }
    }),
    h('span', text)
  ]);
}
</script>

<style>
.card-slot-option {
  display: inline-flex;
  align-items: center;
  min-width: 0;
  gap: 7px;
  vertical-align: middle;
}
.card-slot-option img { flex: none; object-fit: contain; }
.card-slot-option span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.card-slot-option .head-slot {
  background: url('../../../images/slot-empty.png') center / contain no-repeat;
  box-sizing: border-box;
  padding: 4px 3px;
}
</style>
