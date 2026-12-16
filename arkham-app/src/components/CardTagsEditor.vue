<template>
  <section class="tags-card">
    <header>
      <strong>{{ t('cardEditor.tags.title') }}</strong>
      <span class="tags-note">{{ t('cardEditor.tags.description') }}</span>
    </header>
    <div class="tag-list">
      <div v-for="key in keys" :key="key" class="tag-row">
        <div>
          <strong>{{ t(`cardEditor.tags.${key}.label`) }}</strong>
          <p :id="id + key">{{ t(`cardEditor.tags.${key}.description`) }}</p>
        </div>
        <n-switch :value="tags[key]" :aria-label="t(`cardEditor.tags.${key}.label`)"
          :aria-describedby="id + key" @update:value="toggle(key, $event)" />
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, useId } from 'vue';
import { NSwitch } from 'naive-ui';
import { useI18n } from 'vue-i18n';

const keys = ['permanent', 'exceptional', 'myriad', 'limit_one_per_deck', 'exile'] as const;
type TagKey = typeof keys[number];
type CardTags = Record<TagKey, boolean>;
const props = defineProps<{
  cardData: Partial<CardTags> & { type: string; back?: Partial<CardTags> };
  side?: 'front' | 'back';
}>();
const emit = defineEmits<{ 'update-tags': [tags: CardTags] }>();
const { t } = useI18n();
const id = useId();

const tags = computed<CardTags>(() => {
  const face = props.side === 'back' ? props.cardData.back : props.cardData;
  return {
    permanent: !!face?.permanent,
    exceptional: !!face?.exceptional,
    myriad: !!face?.myriad,
    limit_one_per_deck: !!face?.limit_one_per_deck,
    exile: !!face?.exile
  };
});

function toggle(key: TagKey, value: boolean) {
  emit('update-tags', { ...tags.value, [key]: value });
}
</script>

<style scoped>
.tags-card header { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; padding-bottom: 8px; }
.tags-note { font-size: var(--fs-sm); color: var(--fg-3); }
.tag-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 285px), 1fr)); column-gap: 28px; }
.tag-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
  border-top: 1px solid var(--line);
}
.tag-row strong { font-weight: 550; }
.tag-row p { margin: 4px 0 0; color: var(--fg-3); font-size: var(--fs-sm); line-height: 1.55; }
.tag-row :deep(.n-switch) { flex: none; margin-top: 2px; }
</style>
