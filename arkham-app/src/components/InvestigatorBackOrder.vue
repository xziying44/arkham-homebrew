<template>
    <section class="section-order" :aria-labelledby="headingId">
        <div class="order-header">
            <h3 :id="headingId">{{ t('cardEditor.backOrder.heading') }}</h3>
            <button type="button" class="order-reset" :disabled="isDefault"
                @click="reset">{{ t('cardEditor.backOrder.reset') }}</button>
        </div>
        <ol ref="rows" class="order-rows">
            <li v-for="(key, index) in order" :key="key">
                <span>{{ label(key) }}</span>
                <div class="order-actions">
                    <button type="button" :disabled="index === 0"
                        :aria-label="t('cardEditor.backOrder.up', { section: label(key) })"
                        :title="t('cardEditor.backOrder.up', { section: label(key) })"
                        @click="move(index, -1)">↑</button>
                    <button type="button" :disabled="index === order.length - 1"
                        :aria-label="t('cardEditor.backOrder.down', { section: label(key) })"
                        :title="t('cardEditor.backOrder.down', { section: label(key) })"
                        @click="move(index, 1)">↓</button>
                </div>
            </li>
        </ol>
        <p>{{ t('cardEditor.backOrder.storyLast') }}</p>
        <span class="order-announcement" aria-live="polite">{{ announcement }}</span>
    </section>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, useId } from 'vue';
import { useI18n } from 'vue-i18n';

const defaultOrder = ['size', 'option', 'requirement', 'other'] as const;
type Section = typeof defaultOrder[number];

const props = defineProps<{ value?: unknown }>();
const emit = defineEmits<{ 'update:value': [order: Section[]] }>();

const { t } = useI18n();
const headingId = useId();
const rows = ref<HTMLOListElement | null>(null);
const announcement = ref('');
const label = (key: Section) => t(`cardEditor.backOrder.sections.${key}`);

const order = computed(() => {
    const supplied: unknown[] = Array.isArray(props.value) ? props.value : [];
    const valid = supplied.filter((key): key is Section => defaultOrder.some(section => section === key));
    return [...new Set([...valid, ...defaultOrder])];
});
const isDefault = computed(() => order.value.every((section, index) => section === defaultOrder[index]));

async function move(index: number, direction: -1 | 1) {
    const target = index + direction;
    if (target < 0 || target >= order.value.length) return;

    const next = [...order.value];
    const [section] = next.splice(index, 1);
    next.splice(target, 0, section);
    emit('update:value', next);
    announcement.value = t('cardEditor.backOrder.moved', { section: label(section), position: target + 1 });

    await nextTick();
    const buttons = rows.value?.children[target]?.querySelectorAll<HTMLButtonElement>('button');
    const preferred = buttons?.[direction < 0 ? 0 : 1];
    const fallback = buttons?.[direction < 0 ? 1 : 0];
    (preferred?.disabled ? fallback : preferred)?.focus();
}

async function reset() {
    emit('update:value', [...defaultOrder]);
    announcement.value = t('cardEditor.backOrder.reset');
    await nextTick();
    rows.value?.querySelector<HTMLButtonElement>('button:not(:disabled)')?.focus();
}
</script>

<style scoped>
.section-order {
    padding: 0.7rem 0.85rem;
    margin-bottom: 0.8rem;
    border: 1px solid var(--n-border-color, #b5b9bec0);
    border-radius: 6px;
}
.order-header,
.order-rows li,
.order-actions {
    display: flex;
    align-items: center;
    gap: 0.4rem;
}
.order-header,
.order-rows li {
    justify-content: space-between;
}
.order-header {
    flex-wrap: wrap;
}
.order-header h3,
.section-order p {
    margin: 0;
    font-size: 0.8rem;
}
.order-rows {
    display: grid;
    gap: 0.2rem;
    padding: 0;
    margin: 0.45rem 0;
    list-style: none;
}
.order-rows li {
    font-size: 0.85rem;
}
.order-actions {
    flex-shrink: 0;
}
.section-order button {
    min-width: 2rem;
    min-height: 2rem;
    color: inherit;
    background: transparent;
    border: 1px solid var(--n-border-color, #b5b9bec0);
    border-radius: 4px;
    cursor: pointer;
}
.section-order button:hover:not(:disabled) {
    background: #80808022;
}
.section-order button:disabled {
    opacity: 0.42;
    cursor: default;
}
.order-announcement {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
}
</style>
