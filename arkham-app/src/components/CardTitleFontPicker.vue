<template>
    <n-popover trigger="click" placement="bottom-start" :show="open" @update:show="setOpen">
        <template #trigger>
            <n-button class="title-font-trigger" text size="small" :type="hasOverrides ? 'primary' : 'default'"
                :aria-expanded="open" aria-haspopup="dialog">
                <template #icon><n-icon :component="TextOutline" /></template>
                {{ t('cardEditor.titleFonts.label') }}
            </n-button>
        </template>
        <div class="title-font-panel" role="dialog" :aria-label="t('cardEditor.titleFonts.label')"
            @keydown.esc="closeOnEscape">
            <p class="title-font-hint">{{ t('cardEditor.titleFonts.hint') }}</p>
            <p v-if="loadFailed" role="status">{{ t('cardEditor.titleFonts.loadFailed') }}</p>
            <div v-for="key in parts" :key="key" class="title-font-row">
                <span :id="labelId + '-' + key">{{ t('cardEditor.titleFonts.' + key) }}</span>
                <n-select size="small" filterable :to="false"
                    :input-props="{ 'aria-labelledby': labelId + '-' + key }" :value="value?.[key] || ''"
                    :options="options" :loading="loading" :disabled="loading"
                    @update:value="choose(key, $event)" />
            </div>
            <n-button size="tiny" quaternary :disabled="!hasOverrides"
                @click="emit('update:value', undefined)">
                {{ t('cardEditor.titleFonts.reset') }}
            </n-button>
        </div>
    </n-popover>
</template>

<script setup lang="ts">
import { computed, ref, useId } from 'vue';
import { useI18n } from 'vue-i18n';
import { TextOutline } from '@vicons/ionicons5';
import LanguageConfigService from '@/api/language-config-service';
import type { CardTitleFonts } from '@/api/types';

const props = defineProps<{ value?: CardTitleFonts }>();
const emit = defineEmits<{ 'update:value': [value: CardTitleFonts | undefined] }>();
const { t } = useI18n();
const parts = ['zh', 'latin', 'digit'] as const;
const labelId = useId();
const open = ref(false);
const loading = ref(false);
const loadFailed = ref(false);
const fonts = ref<string[]>([]);
const iconFont = /^(?:arkham-icons$|bodoni-ornaments$|star$|packicon_)/i;

const hasOverrides = computed(() => parts.some(key => !!props.value?.[key]));
// Keep saved values selectable when moving cards between workspaces with different fonts.
const options = computed(() => [
    { label: t('cardEditor.titleFonts.auto'), value: '' },
    ...Array.from(new Set([
        ...fonts.value,
        ...parts.map(key => props.value?.[key]).filter((name): name is string => !!name),
    ])).map(name => ({ label: name, value: name })),
]);

async function setOpen(show: boolean) {
    open.value = show;
    if (!show || loading.value) return;
    loading.value = true;
    loadFailed.value = false;
    try {
        const data = await LanguageConfigService.getLanguageConfig();
        fonts.value = data.fonts.filter(name => !iconFont.test(name));
        loadFailed.value = !fonts.value.length;
    } catch {
        fonts.value = [];
        loadFailed.value = true;
    } finally {
        loading.value = false;
    }
}

function choose(key: keyof CardTitleFonts, font: string) {
    const next = { ...props.value };
    if (font) next[key] = font;
    else delete next[key];
    emit('update:value', parts.some(part => !!next[part]) ? next : undefined);
}

function closeOnEscape(event: KeyboardEvent) {
    if (event.defaultPrevented) return;
    open.value = false;
}
</script>

<style scoped>
.title-font-trigger {
    margin-top: 4px;
}

.title-font-panel {
    display: grid;
    width: min(16rem, calc(100vw - 36px));
    gap: 8px;
}

.title-font-panel > p {
    margin: 0;
    font-size: var(--fs-sm);
    color: var(--fg-3);
}

.title-font-row {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
    align-items: center;
    gap: 8px;
}

.title-font-panel > .n-button {
    justify-self: end;
}
</style>
