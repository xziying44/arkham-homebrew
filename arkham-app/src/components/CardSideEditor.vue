<template>
    <div class="card-side-editor" :lang="locale" :aria-label="sideTitle">
        <n-tabs v-if="fieldGroupTabs.length" v-model:value="activeFieldGroup" type="line" :animated="false"
            :tabs-padding="0" :tab-style="{ padding: '0', height: 'var(--pane-header-h)', boxSizing: 'border-box' }">
            <n-tab v-for="tab in fieldGroupTabs" :key="tab.key" :name="tab.key">
                <span class="group-name">{{ t(`cardEditor.groups.${tab.key}`) }}</span>
                <span class="group-short" :title="t(`cardEditor.groups.${tab.key}`)">{{ t(`cardEditor.shortGroups.${tab.key}`) }}</span>
            </n-tab>
        </n-tabs>

        <n-form v-if="!activeFieldGroup || activeFieldGroup === 'basic'" label-placement="top" size="small">
            <div class="card-basics">
                <div class="form-field">
                    <n-form-item size="small" :show-feedback="false" :label="$t('cardEditor.panel.language')">
                        <n-select :value="currentLanguage" :options="languageOptions"
                            :placeholder="$t('cardEditor.panel.selectLanguage')" @update:value="updateLanguage" />
                    </n-form-item>
                </div>

                <div class="form-field">
                    <n-form-item size="small" :show-feedback="false" :label="$t('cardEditor.panel.cardType')">
                        <n-select v-model:value="currentSideType" :options="cardTypeOptions"
                            :placeholder="$t('cardEditor.panel.selectCardType')"
                            @update:value="onCardTypeChange" />
                    </n-form-item>
                </div>

                <div v-if="supportsArtVersion && side === 'front'" class="form-field">
                    <n-form-item size="small" :show-feedback="false" :label="$t('cardEditor.panel.artVersion')">
                        <n-select :value="effectiveArtVersion" :options="artVersionOptions"
                            @update:value="updateSideData('art_version', $event)" />
                    </n-form-item>
                </div>
            </div>
            <n-form-item v-if="frameOptions.length" size="small" :show-feedback="false"
                :label="uiText('第一季卡框', 'Season 1 frame')">
                <n-select :options="frameOptions" :value="sideCardData.s1_variant || ''"
                    @update:value="updateSideData('s1_variant', $event)" />
            </n-form-item>
            <n-checkbox v-if="side === 'front' && nightField && effectiveArtVersion === '2.0'"
                class="reward-option" :checked="!!sideCardData[nightField]"
                @update:checked="updateSideData(nightField, $event)">
                {{ t(nightField === 'agenda_night' ? 'cardEditor.panel.agendaNight' : 'cardEditor.panel.locationNight') }}
            </n-checkbox>
            <n-checkbox v-if="canUseReward" class="reward-option" v-model:checked="rewardCard">
                {{ t('cardEditor.panel.rewardCard') }}
            </n-checkbox>
        </n-form>
        <n-form v-for="tab in visibleGroup" :key="tab.key" :model="sideCardData" label-placement="top" size="small">
            <div :class="tab.key + '-fields'">
                <div v-if="tab.key === 'art'" class="art-heading">
                    <n-radio-group v-if="canReplaceArt" :value="Number(useExternal)" size="small"
                        @update:value="updateSideData('use_external_image', $event)">
                        <n-radio-button :value="0">{{ uiText('卡面插画', 'Illustration') }}</n-radio-button>
                        <n-radio-button :value="1">{{ uiText('整卡替换', 'Full card') }}</n-radio-button>
                    </n-radio-group>
                    <n-text v-if="useExternal" depth="3">{{ uiText('整张图片将覆盖卡框和文字，原插画会保留。', 'Replaces the entire face, including text and frame.') }}</n-text>
                </div>
                <InvestigatorBackOrder v-if="tab.key === 'text' && currentSideType === '调查员背面'"
                    :value="sideCardData.card_back?.section_order"
                    @update:value="updateBackOrder" />
                <div v-if="tab.key === 'text'" class="layout-action">
                    <TextFieldTabs :tabs="textTabs" :selected="textTabs[textIndex]?.key || ''"
                        :panel-id="textPanelId" @select="emit('select-text', $event)" />
                    <div class="text-actions">
                        <n-button v-if="showScenarioTokenGroups" size="tiny" secondary
                            :disabled="!hasAvailableScenarioTokens" :title="t('cardEditor.scenarioGroups.tokensHint')"
                            @click="addScenarioGroup">+ {{ t('cardEditor.scenarioGroups.add') }}</n-button>
                        <n-popover v-if="textField?.helpText" trigger="click" placement="bottom-end" scrollable
                            style="max-width: min(380px, 84vw); max-height: 52dvh; white-space: pre-wrap">
                            <template #trigger>
                                <n-button text :aria-label="t('cardEditor.field.viewFieldDescription')" :title="t('cardEditor.field.viewFieldDescription')">
                                    <n-icon size="16" :component="HelpCircleOutline" />
                                </n-button>
                            </template>
                            {{ textField.helpText }}
                        </n-popover>
                        <n-popover v-model:show="showTextBoundaryModal" trigger="click" placement="bottom-end"
                            :show-arrow="false" style="padding: 0; max-width: calc(100vw - 20px)">
                            <template #trigger>
                                <n-button size="small" text type="primary" :aria-expanded="showTextBoundaryModal"
                                    :title="t('cardEditor.panel.advancedTextLayout')" @click="measureLayoutSpace">
                                    <template #icon><n-icon :component="OptionsOutline" /></template>
                                    <span class="layout-caption">{{ t('cardEditor.panel.advancedTextLayout') }}</span>
                                </n-button>
                            </template>
                            <div class="boundary-settings" role="dialog" :aria-label="t('cardEditor.panel.advancedTextLayout')"
                                :style="{ maxHeight: 'min(96dvh, ' + layoutSpace + 'px)' }" @keydown.esc.stop="showTextBoundaryModal = false">
                                <n-button quaternary size="small" class="close-boundary" :aria-label="uiText('关闭', 'Close')"
                                    @click="showTextBoundaryModal = false">
                                    <template #icon><n-icon :component="CloseOutline" /></template>
                                </n-button>
                                <n-checkbox v-if="side === 'front' && nightField && effectiveArtVersion === '2.0'"
                                    class="reward-option" :checked="!!sideCardData[nightField]"
                                    @update:checked="updateSideData(nightField, $event)">
                                    {{ t(nightField === 'agenda_night' ? 'cardEditor.panel.agendaNight' : 'cardEditor.panel.locationNight') }}
                                </n-checkbox>
                                <n-checkbox v-if="canUseReward" class="reward-option" v-model:checked="rewardCard">
                                    {{ t('cardEditor.panel.rewardCard') }}
                                </n-checkbox>
                                <TextBoundaryEditor :card-type="sideCardData.type"
                                    :text-boundary="sideCardData.text_boundary"
                                    @update:text-boundary="updateTextBoundary" />
                            </div>
                        </n-popover>
                    </div>
                </div>
                <div v-if="tab.key === 'text'" :id="textPanelId" role="tabpanel"
                    :aria-labelledby="textPanelId + '-tab-' + textIndex" class="text-pane">
                    <KeepAlive :max="10">
                        <FormFieldComponent v-if="textField" :key="currentSideType + ':' + textField.key"
                            text-tab :field="textField" :value="getFieldValue(textField)"
                            :card-language="currentLanguage" @update:value="setFieldValue(textField, $event)" />
                    </KeepAlive>
                    <template v-if="selectedGroup">
                        <div class="group-controls">
                            <n-select :value="selectedGroup.tokens || []" multiple
                                :aria-label="t('cardEditor.scenarioGroups.tokensLabel')"
                                :options="getScenarioTokenOptions(groupIndex)"
                                :placeholder="t('cardEditor.scenarioGroups.tokensPlaceholder')"
                                @update:value="updateScenarioGroupTokens(groupIndex, $event)" />
                            <n-button quaternary type="error" size="small" @click="removeScenarioGroup(groupIndex)">
                                {{ t('cardEditor.scenarioGroups.remove') }}
                            </n-button>
                        </div>
                        <BodyRichTextEditor :key="groupRevision + ':' + groupIndex" :card-language="currentLanguage"
                            :label="t('cardEditor.scenarioGroups.textLabel')" :value="selectedGroup.text || ''"
                            :placeholder="t('cardEditor.scenarioGroups.textPlaceholder')"
                            @update:value="updateScenarioGroupText(groupIndex, $event)" />
                    </template>
                </div>
                <div v-for="(row, rowIndex) in fieldGroupRows[tab.key] || []" :key="rowIndex" class="form-row"
                    :class="{
                        'stat-strip': dialKeys.has(row[0].key),
                        'short-strip': dialKeys.has(row[0].key) && row.length <= 2,
                        'investigator-stats': row[0].key === 'attribute',
                        'enemy-stats': row[0].key === 'attack',
                        'metadata-row': row.some(f => metadataKeys.has(f.key)),
                        'slot-row': row.every(f => f.type === 'slot-selector'),
                        'compact-row': row.length > 2 || row.some(f => f.key === 'victory')
                    }">
                    <div v-for="field in row"
                        :key="field.key + (field.index !== undefined ? `_${field.index}` : '')"
                        class="form-field" :class="'layout-' + (field.layout || 'full')">
                        <FormFieldComponent :field="field" :value="getFieldValue(field)"
                            :subclasses="sideCardData.subclass || []"
                            :card-language="sideCardData.language || 'zh'" @update:value="setFieldValue(field, $event)"
                            @icon-saved="emit('trigger-preview', true)"
                            @update:subclasses="updateSubclasses"
                            @add-multi-select-item="addMultiSelectItem(field, $event)"
                            @remove-multi-select-item="removeMultiSelectItem(field, $event)"
                            @remove-image="removeImage(field)">
                            <template v-if="field.key === 'picture_base64' && sideCardData.picture_base64" #editor>
                                <IllustrationLayoutEditor
                                    :image-src="sideCardData.picture_base64"
                                    :layout="sideCardData.picture_layout"
                                    :card-type="sideCardData.type"
                                    :special-type="sideCardData.special_type"
                                    :mini-style="sideCardData.mini_style"
                                    :season-one-frame="sideCardData.s1_variant"
                                    :art-version="effectiveArtVersion"
                                    :is-back="sideCardData.is_back"
                                    :image-mode="sideCardData.image_mode"
                                    :filter="sideCardData.image_filter"
                                    @update:layout="updateIllustrationLayout" />
                            </template>
                        </FormFieldComponent>

                        <CardTitleFontPicker v-if="field.key === 'name' && !useExternal"
                            :key="currentSideType" :value="sideCardData.title_fonts"
                            @update:value="updateSideData('title_fonts', $event)" />

                        <!-- 地点卡快捷操作按钮放在“连接地点图标”字段下方 -->
                        <div v-if="isLocationType && field.key === 'location_link'" style="margin-top: 6px; display: flex; justify-content: flex-end;">
                            <n-button tertiary size="small" @click="applyLocationToOtherSide">
                                {{ $t('cardEditor.locationActions.applyToOtherSide') }}
                            </n-button>
                        </div>
                    </div>
                </div>
                <div v-if="tab.key === 'art' && !useExternal" class="info-grid credits">
                    <n-form-item :label="t('cardEditor.panel.illustrator')" :show-feedback="false">
                        <n-input :value="sideCardData.illustrator || ''" placeholder=""
                            @update:value="updateSideData('illustrator', $event)" />
                    </n-form-item>
                    <n-form-item :label="t('cardEditor.panel.copyright')" :show-feedback="false">
                        <n-input :value="sideCardData.footer_copyright || ''" placeholder=""
                            @update:value="updateSideData('footer_copyright', $event)" />
                    </n-form-item>
                    <n-form-item v-if="isInvestigatorType" :label="t('cardEditor.panel.investigatorFooterType')"
                        :show-feedback="false" class="info-wide">
                        <n-radio-group v-model:value="investigatorFooterType" size="small">
                            <n-space>
                                <n-radio value="normal">{{ t('cardEditor.panel.investigatorFooterTypeNormal') }}</n-radio>
                                <n-radio value="big-art">{{ t('cardEditor.panel.investigatorFooterTypeBigArt') }}</n-radio>
                            </n-space>
                        </n-radio-group>
                    </n-form-item>
                </div>
            </div>
        </n-form>
    </div>
</template>

<script setup lang="ts">
import { seasonOneFrames } from '@/config/seasonOneFrames';
import { uiText } from '@/locales';
import { CloseOutline, OptionsOutline, HelpCircleOutline } from '@vicons/ionicons5';

import { ref, computed, reactive, watch, useId } from 'vue';
import { useMessage } from 'naive-ui';
import { useI18n } from 'vue-i18n';
import type { FormField, CardTypeConfig, ShowCondition } from '@/config/cardTypeConfigs';
import { cardFieldGroups, dialKeys, statKeys } from '@/config/cardFieldGroups';

import FormFieldComponent from './FormField.vue';
import CardTitleFontPicker from './CardTitleFontPicker.vue';
import TextFieldTabs from './TextFieldTabs.vue';
import BodyRichTextEditor from './BodyRichTextEditor.vue';
import IllustrationLayoutEditor from './IllustrationLayoutEditor.vue';
import TextBoundaryEditor from './TextBoundaryEditor.vue';
import InvestigatorBackOrder from './InvestigatorBackOrder.vue';

interface Props {
    side: 'front' | 'back';
    cardData: any;
    cardTypeConfigs: Record<string, CardTypeConfig>;
    cardTypeOptions: any[];
    languageOptions: any[];
    shared: boolean;
    activeFieldGroupKey?: string;
    textKey?: string;
}

interface FieldGroupTab {
    key: string;
    fields: FormField[];
}

const props = defineProps<Props>();

const emit = defineEmits<{
    'update-card-data': [side: string, fieldKey: string, value: any];
    'update-card-type': [side: string, type: string];
    'trigger-preview': [force?: boolean];
    'update:active-field-group': [value: string];
    'select-text': [key: string];
}>();

const { t, locale } = useI18n();
const message = useMessage();

// 当前面的数据（使用响应式引用确保数据独立）
const sideCardData = reactive({ ...props.cardData });

// 计算属性
const sideTitle = computed(() => {
    return props.side === 'back' ? t('cardEditor.panel.backSide') : t('cardEditor.panel.frontSide');
});

const currentLanguage = computed({
    get: () => sideCardData.language || 'zh',
    set: (value) => {
        sideCardData.language = value;
        updateSideData('language', value);
    }
});

// 当前面的类型 - 必须在watch之前声明
const currentSideType = ref(sideCardData.type || '');
const isLocationType = computed(() => currentSideType.value === '地点卡');
const isInvestigatorType = computed(() => currentSideType.value === '调查员');
const isScenarioReferenceType = computed(() => currentSideType.value === '冒险参考卡');

/**
 * 所有卡牌都可选择第一季/第二季：
 * - 第二季：正文 [] 按原文显示；有第二季卡图的卡型使用新图，没有则回退第一季卡图。
 * - 第一季：正文 [] 仍转风味文本，卡图/版式保持旧版。
 */
const supportsArtVersion = computed(() =>
    !!currentSideType.value && !currentSideType.value.includes('卡背'),
);
const effectiveArtVersion = computed(() => {
    // 只有显式存档 art_version=2.0 才是第二季；旧卡无字段一律第一季
    return sideCardData.art_version || '1.0';
});
const frameOptions = computed(() => {
    if (effectiveArtVersion.value !== '1.0' || sideCardData.class === '弱点' ||
        Number(sideCardData.use_external_image) === 1) return [];
    const choices = seasonOneFrames(currentSideType.value, !!sideCardData.is_back, sideCardData.class || '');
    if (!choices.length) return [];
    return [{ value: '', label: uiText('标准', 'Standard') },
        ...choices.map(([value, zh, en]) => ({ value, label: uiText(zh, en) }))];
});
const nightField = computed(() => currentSideType.value === '密谋卡' ? 'agenda_night'
    : currentSideType.value === '地点卡' ? 'location_night' : '');
const canUseReward = computed(() => currentSideType.value === '支援卡' &&
    effectiveArtVersion.value === '2.0' && sideCardData.class !== '弱点' &&
    sideCardData.cost !== -5 && sideCardData.level !== -2 && !Number(sideCardData.use_external_image));
const rewardCard = computed({
    get: () => sideCardData.reward_card ?? ['奖励。', '獎勵。', 'Reward.'].includes(
        (sideCardData.body || '').trim().split('\n', 1)[0].trim()),
    set: (checked: boolean) => updateSideData('reward_card', checked),
});
const artVersionOptions = computed(() => [
    { label: t('cardEditor.panel.season2'), value: '2.0' },
    { label: t('cardEditor.panel.season1'), value: '1.0' },
]);
const showScenarioTokenGroups = computed(() => isScenarioReferenceType.value && sideCardData.scenario_type !== 2);

// 监听props变化，更新本地数据
watch(() => props.cardData, (newData) => {
    Object.keys(sideCardData).forEach(key => {
        delete sideCardData[key];
    });
    Object.assign(sideCardData, newData);

    // 确保类型同步更新
    if (newData.type !== currentSideType.value) {
        currentSideType.value = newData.type || '';
        console.log(`🔄 ${props.side}面从props更新卡牌类型:`, currentSideType.value);
    }
}, { deep: true, immediate: true });

// 监听sideCardData的类型变化，同步更新currentSideType
watch(() => sideCardData.type, (newType) => {
    if (newType !== currentSideType.value) {
        currentSideType.value = newType || '';
        console.log(`🔄 ${props.side}面卡牌类型已更新:`, currentSideType.value);
    }
});

const currentFormConfig = computed((): CardTypeConfig | null => {
    return currentSideType.value ? props.cardTypeConfigs[currentSideType.value] : null;
});

// 表单操作状态
const investigatorFooterType = computed({
    get: () => sideCardData.investigator_footer_type || 'normal',
    set: (value: string) => {
        sideCardData.investigator_footer_type = value;
        updateSideData('investigator_footer_type', value);
    }
});

// 冒险参考卡：组合标记配置
const scenarioTokenOptions = computed(() => ([
    { label: `💀 ${t('cardEditor.scenarioGroups.tokenSkull')}`, value: 'skull' },
    { label: `👥 ${t('cardEditor.scenarioGroups.tokenCultist')}`, value: 'cultist' },
    { label: `📜 ${t('cardEditor.scenarioGroups.tokenTablet')}`, value: 'tablet' },
    { label: `👁️ ${t('cardEditor.scenarioGroups.tokenElderThing')}`, value: 'elder_thing' }
]));

const getScenarioCard = (ensure = true) => {
    const current = sideCardData.scenario_card;
    if (!isScenarioReferenceType.value) {
        return ensure ? {} : current;
    }
    if (!current || typeof current !== 'object') {
        if (!ensure) return current;
        sideCardData.scenario_card = {};
    }
    return sideCardData.scenario_card;
};

type ScenarioGroup = { tokens?: string[]; text?: string };
const scenarioGroups = computed<ScenarioGroup[]>(() => {
    if (!showScenarioTokenGroups.value) return [];
    const scenarioCard = getScenarioCard();
    if (!Array.isArray(scenarioCard.groups)) {
        scenarioCard.groups = [];
    }
    return scenarioCard.groups;
});

const isTokenUsed = (token: string, excludeIndex?: number) => {
    return scenarioGroups.value.some((group, index) => {
        if (excludeIndex !== undefined && index === excludeIndex) return false;
        return Array.isArray(group.tokens) && group.tokens.includes(token);
    });
};

const getScenarioTokenOptions = (currentIndex: number) => {
    return scenarioTokenOptions.value.map(option => ({
        ...option,
        disabled: isTokenUsed(option.value, currentIndex)
    }));
};

const getAvailableScenarioTokens = (excludeIndex?: number) => {
    return scenarioTokenOptions.value
        .map(option => option.value as string)
        .filter(token => !isTokenUsed(token, excludeIndex));
};

const hasAvailableScenarioTokens = computed(() => getAvailableScenarioTokens().length > 0);

const commitScenarioGroups = (groups: ScenarioGroup[]) => {
    if (!showScenarioTokenGroups.value) return;
    const scenarioCard = getScenarioCard();
    scenarioCard.groups = groups.map(group => ({
        tokens: Array.isArray(group.tokens) ? group.tokens.filter(Boolean) : [],
        text: group.text || ''
    }));
    updateSideData('scenario_card.groups', scenarioCard.groups);
};

const addScenarioGroup = () => {
    if (!showScenarioTokenGroups.value || !hasAvailableScenarioTokens.value) return;
    const nextGroups = [...scenarioGroups.value.map(group => ({
        tokens: Array.isArray(group.tokens) ? [...group.tokens] : [],
        text: group.text || ''
    }))];
    nextGroups.push({ tokens: [], text: '' });
    commitScenarioGroups(nextGroups);
    emit('select-text', 'group-' + (nextGroups.length - 1));
};

const updateScenarioGroupTokens = (index: number, tokens: string[]) => {
    if (!showScenarioTokenGroups.value) return;
    const sanitizedTokens = Array.from(new Set(tokens || []))
        .filter(token => !isTokenUsed(token, index));
    const nextGroups = scenarioGroups.value.map((group, idx) => {
        if (idx !== index) {
            return {
                tokens: Array.isArray(group.tokens) ? [...group.tokens] : [],
                text: group.text || ''
            };
        }
        return {
            tokens: sanitizedTokens,
            text: group.text || ''
        };
    });
    commitScenarioGroups(nextGroups);
};

const updateScenarioGroupText = (index: number, text: string) => {
    if (!showScenarioTokenGroups.value) return;
    const nextGroups = scenarioGroups.value.map((group, idx) => ({
        tokens: Array.isArray(group.tokens) ? [...group.tokens] : [],
        text: idx === index ? text : (group.text || '')
    }));
    commitScenarioGroups(nextGroups);
};

const groupRevision = ref(0);
const removeScenarioGroup = (index: number) => {
    if (!showScenarioTokenGroups.value) return;
    const nextGroups = scenarioGroups.value.filter((_, idx) => idx !== index)
        .map(group => ({
            tokens: Array.isArray(group.tokens) ? [...group.tokens] : [],
            text: group.text || ''
        }));
    commitScenarioGroups(nextGroups);
    groupRevision.value++;
    emit('select-text', nextGroups.length ? 'group-' + Math.min(index, nextGroups.length - 1) : '');
};

// 文本边界编辑器模态状态
const showTextBoundaryModal = ref(false);
const layoutSpace = ref(460);
function measureLayoutSpace(event: MouseEvent) {
    const {top, bottom} = (event.currentTarget as HTMLElement).getBoundingClientRect();
    layoutSpace.value = Math.min(460, Math.max(top, window.innerHeight - bottom) - 24);
}

const canReplaceArt = computed(() => currentFormConfig.value?.fields.some(f => f.key === 'use_external_image'));
const useExternal = computed(() => canReplaceArt.value && Number(sideCardData.use_external_image) === 1);

// 工具函数：获取深层嵌套值
const getDeepValue = (obj: any, path: string) => {
    const keys = path.split('.');
    let value = obj;
    for (const key of keys) {
        if (value && typeof value === 'object' && key in value) {
            value = value[key];
        } else {
            return undefined;
        }
    }
    return value;
};

// 工具函数：获取字段值
const getFieldValue = (field: FormField) => {
    // 旧场景、密谋卡的正面常省略 is_back。与制图器一致，仅在读取时补默认值。
    if (field.key === 'is_back' && (sideCardData.type === '场景卡' || sideCardData.type === '密谋卡')) {
        return sideCardData.is_back ?? false;
    }
    if (field.index !== undefined) {
        const array = getDeepValue(sideCardData, field.key);
        if (Array.isArray(array)) {
            return array[field.index] !== undefined ? array[field.index] : '';
        }
        // 如果不是数组，尝试从旧的单值格式读取
        const oldValue = getDeepValue(sideCardData, field.key);
        return oldValue !== undefined ? oldValue : '';
    }
    return getDeepValue(sideCardData, field.key);
};

// 检查显示条件
const checkShowCondition = (condition: ShowCondition): boolean => {
    const fieldValue = getFieldValue({ key: condition.field } as FormField);
    const targetValue = condition.value;
    const operator = condition.operator || 'equals';

    switch (operator) {
        case 'equals':
            return fieldValue === targetValue;
        case 'not-equals':
            return fieldValue !== targetValue;
        case 'includes':
            return Array.isArray(fieldValue) ? fieldValue.includes(targetValue) : false;
        case 'not-includes':
            return Array.isArray(fieldValue) ? !fieldValue.includes(targetValue) : true;
        default:
            return fieldValue === targetValue;
    }
};

// 过滤显示的字段
const visibleFields = computed(() => {
    if (!currentFormConfig.value) return [];

    return currentFormConfig.value.fields.filter(field => {
        if (['encounter_group', 'build_code', 'encounter_group_number', 'quantity', 'card_number', 'footer_icon_path'].includes(field.key)) return false;
        // 签名替换关系属于整张卡，导出时从正面读取。
        if (field.key === 'signature_variant' || field.key === 'signature_base') {
            if (props.side !== 'front') return false;
            if (field.key === 'signature_base') return !!(sideCardData.signature_variant || sideCardData.signature_base);
        }
        if (!field.showCondition) return true;
        return checkShowCondition(field.showCondition);
    });
});

watch(currentSideType, (newType) => {
    if (newType === '调查员' && !sideCardData.investigator_footer_type) {
        investigatorFooterType.value = 'normal';
    }
});

const buildFieldRows = (fields: FormField[]) => {
    const rows: FormField[][] = [];
    let currentRow: FormField[] = [];
    let currentRowWidth = 0;

    const layoutWeights: Record<string, number> = {
        'full': 1,
        'half': 0.5,
        'third': 1 / 3,
        'quarter': 0.25
    };

    for (const field of fields) {
        const layout = field.layout || 'full';
        const weight = layoutWeights[layout];

        if (layout === 'full' || currentRowWidth + weight > 1) {
            if (currentRow.length > 0) {
                rows.push(currentRow);
                currentRow = [];
                currentRowWidth = 0;
            }
        }

        currentRow.push(field);
        currentRowWidth += weight;

        if (layout === 'full' || currentRowWidth >= 1) {
            rows.push(currentRow);
            currentRow = [];
            currentRowWidth = 0;
        }
    }

    if (currentRow.length > 0) {
        rows.push(currentRow);
    }

    return rows;
};

// 元数据始终排在基础信息末尾，原卡选择仅在需要关联时显示。
const metadataKeys = new Set(['victory', 'victory_text', 'signature_variant']);

const fieldGroupTabs = computed<FieldGroupTab[]>(() => {
    if (!currentFormConfig.value) return [];

    const groups = cardFieldGroups.default;
    const usedKeys = new Set<string>();

    const tabs = groups
        .map(group => {
            const matchedFields = visibleFields.value.filter(field => !usedKeys.has(field.key) && group.fields.includes(field.key));
            if (group.key === 'art') {
                matchedFields.forEach(field => usedKeys.add(field.key));
                const fields = matchedFields.filter(field => {
                    if (field.key === 'use_external_image') return false;
                    if (useExternal.value) return field.key === 'external_image';
                    return field.key !== 'external_image';
                }).map(f => f.type === 'image' ? {...f, layout: 'full' as const} : f);
                return { key: group.key, fields } as FieldGroupTab;
            }
            if (group.key === 'basic') {
                // 卡名和职阶优先。只调整展示用副本。
                const hasClass = matchedFields.some(f => f.type === 'class-selector');
                const rank = (field: FormField) => {
                    if (hasClass && field.key === 'name') return -2;
                    if (field.type === 'class-selector') return -1;
                    if (field.key === 'victory') return 1;
                    if (field.key === 'victory_text') return 2;
                    if (field.key === 'signature_variant') return 3;
                    if (field.key === 'signature_base') return 4;
                    return 0;
                };
                matchedFields.sort((a, b) => rank(a) - rank(b));
                if (hasClass && matchedFields[0].key === 'name') {
                    const layout = sideCardData.class === '多职阶' ? 'full' : 'half';
                    matchedFields[0] = { ...matchedFields[0], layout };
                    matchedFields[1] = { ...matchedFields[1], layout };
                    if (matchedFields[2]?.key === 'subtitle') {
                        matchedFields[2] = { ...matchedFields[2], layout: 'full' };
                    }
                }
            }
            matchedFields.forEach(field => usedKeys.add(field.key));
            return { key: group.key, fields: matchedFields } as FieldGroupTab;
        })
        .filter(group => group.fields.length > 0 || group.key === 'art' || group.key === 'basic');

    const otherFields = visibleFields.value.filter(field => !usedKeys.has(field.key));
    if (otherFields.length > 0) {
        tabs.push({ key: 'other', fields: otherFields });
    }

    if (props.shared) {
        if (currentSideType.value === '调查员' || currentSideType.value === '调查员背面') {
            tabs.push({ key: 'deck', fields: [] });
        }
        tabs.push({ key: 'tts', fields: [] });
    }
    return tabs;
});

const textPanelId = useId();
const textFields = computed(() => fieldGroupTabs.value.find(group => group.key === 'text')?.fields || []);
const textTabs = computed(() => [
    ...textFields.value.map(field => ({
        key: field.key,
        label: field.name.replace(/^[\p{Extended_Pictographic}\uFE0F\u200D\s]+/u, '').trim(),
        filled: !!String(getFieldValue(field) ?? '').trim()
    })),
    ...scenarioGroups.value.map((group, index) => ({
        key: 'group-' + index, label: t('cardEditor.scenarioGroups.groupLabel', { index: index + 1 }),
        filled: !!group.text?.trim()
    }))
]);
const textIndex = computed(() => Math.max(0, textTabs.value.findIndex(item => item.key === props.textKey)));
const textField = computed(() => textFields.value[textIndex.value]);
const groupIndex = computed(() => textIndex.value - textFields.value.length);
const selectedGroup = computed(() => scenarioGroups.value[groupIndex.value]);

const activeFieldGroup = ref<string>('');
const visibleGroup = computed(() => fieldGroupTabs.value.filter(tab =>
    tab.key === activeFieldGroup.value && tab.key !== 'deck' && tab.key !== 'tts'));

const resolveActiveFieldGroup = (candidate?: string) => {
    const tabs = fieldGroupTabs.value;
    if (!tabs.length) return '';
    if (candidate && tabs.some(tab => tab.key === candidate)) {
        return candidate;
    }
    return tabs[0].key;
};

watch(
    [fieldGroupTabs, () => props.activeFieldGroupKey],
    ([, activeKey]) => {
        const next = resolveActiveFieldGroup(activeKey || activeFieldGroup.value);
        if (activeFieldGroup.value !== next) {
            activeFieldGroup.value = next;
        }

        // 如果父级传入的值无效，回退时通知父级同步
        if (activeKey && activeKey !== next) {
            emit('update:active-field-group', next);
        }
    },
    { immediate: true }
);

watch(activeFieldGroup, (val, oldVal) => {
    showTextBoundaryModal.value = false;
    if (val !== oldVal) {
        emit('update:active-field-group', val);
    }
});

const fieldGroupRows = computed<Record<string, FormField[][]>>(() => {
    const rowsMap: Record<string, FormField[][]> = {};
    fieldGroupTabs.value.forEach(tab => {
        if (tab.key === 'text') return;
        const rows = buildFieldRows(tab.fields.filter(f => !statKeys.has(f.key) &&
            !metadataKeys.has(f.key) && f.key !== 'signature_base'));
        if (tab.key === 'basic') {
            // 数值单独排成完整的行，避免挤入特性、关联卡或胜利点所在的行。
            const stats = tab.fields.filter(f => dialKeys.has(f.key));
            const slots = tab.fields.filter(f => f.type === 'slot-selector');
            const traits = rows.findIndex(row => row.some(field => field.key === 'traits'));
            rows.splice(traits < 0 ? rows.length : traits + 1, 0, ...[stats, slots].filter(row => row.length));
            const metadata = tab.fields.filter(f => metadataKeys.has(f.key));
            const base = tab.fields.find(f => f.key === 'signature_base');
            // 调查员的两项关联设置在同一行，窄屏由网格自动换行。
            const last = rows[rows.length - 1];
            if (last?.length === 1 && last[0].key === 'duplicate_of' &&
                metadata.length === 1 && metadata[0].key === 'signature_variant') {
                last.push(metadata[0]);
            } else if (metadata.length) rows.push(metadata);
            if (base) rows.push([base]);
        }
        rowsMap[tab.key] = rows;
    });
    return rowsMap;
});

function updateBackOrder(order: string[]) {
    sideCardData.card_back = { ...sideCardData.card_back, section_order: order };
    updateSideData('card_back.section_order', order);
}

// 表单操作方法
const setFieldValue = (field: FormField, value: any) => {
    if (field.index !== undefined) {
        setArrayValue(field.key, field.index, value);
        // 对于带索引的字段，传递完整的字段标识符
        updateSideData(`${field.key}[${field.index}]`, value);
    } else {
        if (field.key === 'signature_variant' && !value && sideCardData.signature_base) {
            sideCardData.signature_base = '';
            updateSideData('signature_base', '');
        }
        if (field.key === 'picture_base64' && value !== sideCardData.picture_base64 && sideCardData.picture_layout) {
            updateSideData('picture_layout', {mode: 'auto'});
        }
        setDeepValue(sideCardData, field.key, value);
        // 通知父组件数据变化
        updateSideData(field.key, value);
    }
};

const setDeepValue = (obj: any, path: string, value: any) => {
    const keys = path.split('.');
    let target = obj;

    for (let i = 0; i < keys.length - 1; i++) {
        const key = keys[i];
        if (!target[key] || typeof target[key] !== 'object') {
            target[key] = {};
        }
        target = target[key];
    }

    const finalKey = keys[keys.length - 1];
    target[finalKey] = value;
};

const setArrayValue = (arrayPath: string, index: number, value: any) => {
    let array = getDeepValue(sideCardData, arrayPath);
    if (!Array.isArray(array)) {
        array = [];
        setDeepValue(sideCardData, arrayPath, array);
    }

    // 确保数组长度足够
    while (array.length <= index) {
        array.push(undefined);
    }

    array[index] = value;
};

const updateSubclasses = (value: string[]) => {
    setDeepValue(sideCardData, 'subclass', value);
    updateSideData('subclass', value);
};

const addMultiSelectItem = (field: FormField, value: string) => {
    if (!value) return;
    let currentArray = getFieldValue(field);
    if (!Array.isArray(currentArray)) {
        currentArray = [];
    }
    currentArray.push(value);
    setFieldValue(field, currentArray);
};

const removeMultiSelectItem = (field: FormField, index: number) => {
    const currentArray = getFieldValue(field);
    if (Array.isArray(currentArray)) {
        currentArray.splice(index, 1);
        setFieldValue(field, currentArray);
    }
};

// 更新语言
const updateLanguage = (value: string) => {
    sideCardData.language = value;
    updateSideData('language', value);
};

// 卡牌类型变更处理
const onCardTypeChange = (newType: string) => {
    // 保留需要保留的字段（移除quantity，因为现在是共享的）
    const hiddenFields = ['id', 'created_at', 'version', 'type', 'name', 'language', 'footer_copyright', 'footer_icon_path', 'investigator_footer_type'];
    const newData: Record<string, unknown> = {};

    hiddenFields.forEach(field => {
        if (sideCardData[field] !== undefined) {
            newData[field] = sideCardData[field];
        }
    });

    // 清空其他字段
    Object.keys(sideCardData).forEach(key => {
        if (!hiddenFields.includes(key)) {
            delete sideCardData[key];
        }
    });

    Object.assign(sideCardData, newData);

    // 更新类型
    currentSideType.value = newType;
    sideCardData.type = newType;

    // 应用默认值
    const config = props.cardTypeConfigs[newType];
    if (config) {
        config.fields.forEach(field => {
            if (field.defaultValue !== undefined) {
                setDeepValue(sideCardData, field.key, field.defaultValue);
            }
        });
    }

    // 通知父组件类型变化
    emit('update-card-type', props.side, newType);
    emit('trigger-preview');
};

const updateIllustrationLayout = (layout: object) => updateSideData('picture_layout', layout);

// 更新文本边界
const updateTextBoundary = (newBoundary: any) => {
    sideCardData.text_boundary = newBoundary;
    emit('update-card-data', props.side, 'text_boundary', newBoundary);
    emit('trigger-preview');
};

// 更新面数据
const updateSideData = (fieldKey: string, value: any) => {
    if (fieldKey === 'class' && currentSideType.value === '支援卡' &&
        sideCardData.s1_variant === 'story_asset' &&
        !['守护者', '守卫者', '探求者', '流浪者', '潜修者', '生存者'].includes(value || '')) {
        sideCardData.s1_variant = '';
        emit('update-card-data', props.side, 's1_variant', '');
    }
    emit('update-card-data', props.side, fieldKey, value);
    emit('trigger-preview');
};

// 删除图片
const removeImage = (field: FormField) => {
    setFieldValue(field, '');
};

// 快捷操作：将当前侧的地点图标配置应用到另一侧（卡面字段）
const applyLocationToOtherSide = () => {
    if (!isLocationType.value) return;
    const target = props.side === 'front' ? 'back' : 'front';
    const icon = sideCardData.location_icon ? String(sideCardData.location_icon) : '';
    const links = Array.isArray(sideCardData.location_link) ? sideCardData.location_link as any[] : [];
    if (icon) emit('update-card-data', target, 'location_icon', icon);
    if (Array.isArray(links)) emit('update-card-data', target, 'location_link', [...links]);
    emit('trigger-preview');
    message.success(t('cardEditor.locationActions.applySuccess'));
};

</script>

<style scoped>
.card-side-editor {
    container-type: inline-size;
    display: flex;
    flex-direction: column;
    gap: 15px;
}
.card-side-editor > :deep(.n-tabs .n-tabs-nav-scroll-content) {
    height: var(--pane-header-h);
    box-sizing: border-box;
}
.card-side-editor :deep(.n-tabs-tab-pad) { width: clamp(14px, 3.5cqi, 28px); }
.card-side-editor :deep(.n-tabs-tab--active) { font-weight: 600; }
.group-short { display: none; }
@container (max-width: 465px) {
    .group-short { display: inline; }
    .group-name { display: none; }
    .card-side-editor :deep(.n-tabs-tab) { font-size: var(--fs-sm); }
    .card-side-editor :deep(.n-tabs-tab-pad) { width: clamp(8px, 4cqi, 16px); }
}
.card-side-editor :deep(.n-form-item-label) { font-size: var(--fs-sm); }
.card-side-editor :deep(.n-form-item-label__text) { min-width: 0; }

.card-basics {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr);
    gap: 12px 16px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--line);
}

@container (min-width: 368px) {
    .card-basics:has(> :nth-child(3)) {
        grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr) minmax(0, 1fr);
    }
}

@container (max-width: 367px) {
    .card-basics:has(> :nth-child(3)) {
        grid-template-columns: 1fr 1fr;
    }
    .card-basics > :nth-child(2) {
        grid-column: 1 / -1;
        grid-row: 2;
    }
    .card-basics:not(:has(> :nth-child(3))) > :first-child {
        grid-column: 1 / -1;
    }
}

.form-row {
    display: flex;
    gap: var(--sp4);
    margin-bottom: var(--sp3);
    align-items: flex-start;
    /* 移动端优化 */
    flex-wrap: wrap;
}

.form-field {
    flex: 1;
    min-width: 0;
}

.layout-full {
    flex: 1;
}

.layout-half {
    flex: 0 0 calc(50% - 8px);
}

.layout-third {
    flex: 0 0 calc(33.333% - 11px);
}

.layout-quarter {
    flex: 0 0 calc(25% - 12px);
}

/* 响应式设计 */
@media (max-width: 768px) {
    .form-row {
        flex-direction: column;
        gap: 12px; /* 移动端减少间距 */
        margin-bottom: 12px;
    }

    .layout-full,
    .layout-half,
    .layout-third,
    .layout-quarter {
        flex: 1;
        width: 100%; /* 确保移动端占满宽度 */
    }


    /* 移动端表单字段优化 */
    .form-field {
        min-width: 0;
        width: 100%;
    }
}

.text-fields {
    --body-min-height: clamp(156px, 26dvh, 290px);
    padding-top: 2px;
}
.layout-action, .text-actions, .group-controls {
    display: flex;
    align-items: center;
    gap: 8px;
}
.layout-action { flex-wrap: wrap; margin-bottom: 10px; }
.text-actions { margin-left: auto; gap: 12px; }
.text-pane { min-width: 0; }
.group-controls { margin-bottom: 8px; }
@container (min-width: 451px) and (max-width: 591px) {
    .layout-action:has(.text-tabs button:nth-child(4)) .layout-caption { display: none; }
    .layout-action:has(.text-tabs button:nth-child(4)) :deep(.text-tabs button) { padding-inline: 6px; }
}
@container (max-width: 450px) {
    .layout-action :deep(.text-tabs) { width: 100%; }
    .layout-action :deep(.text-tabs button) { flex-basis: 40%; }
}
.reward-option { margin: 6px 0 10px; padding-right: 26px; }
.boundary-settings {
    width: min(400px, calc(100vw - 24px));
    position: relative;
    padding: 14px;
    box-sizing: border-box;
    overflow-y: auto;
    overscroll-behavior: contain;
}
.close-boundary { position: absolute; top: 12px; right: 8px; }


/* 同一分组使用相同的标签位置和列间距。 */
.basic-fields, .info-grid {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 15px 16px;
}

.basic-fields .form-row { margin: 0; gap: 10px 16px; }
.basic-fields .form-row:not(.compact-row, .stat-strip, .slot-row),
.info-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
}
.basic-fields .form-field:only-child, .info-wide { grid-column: 1 / -1; }
.basic-fields .metadata-row > :only-child :deep(.n-select) { max-width: 100%; }
.basic-fields .compact-row {
    display: grid;
    grid-auto-flow: column;
    grid-auto-columns: minmax(0, 1fr);
    gap: 12px;
}
/* Keep points, an optional override and the signature variant together. */
.basic-fields .compact-row.metadata-row {
    grid-auto-flow: row;
    grid-template-columns: minmax(100px, .7fr) minmax(0, 1.5fr);
    gap: 8px 12px;
}
.basic-fields .compact-row.metadata-row:has(> :nth-child(3)) {
    grid-template-columns: minmax(100px, .7fr) minmax(0, 1.4fr) minmax(124px, 1fr);
}
@container (max-width: 415px) {
    .basic-fields .compact-row.metadata-row:has(> :nth-child(3)) {
        grid-template-columns: minmax(100px, .7fr) minmax(0, 1.4fr);
    }
    .basic-fields .compact-row.metadata-row > :nth-child(3) {
        grid-column: 1 / -1;
    }
}
@container (max-width: 270px) {
    .basic-fields .compact-row.metadata-row,
    .basic-fields .compact-row.metadata-row:has(> :nth-child(3)) {
        grid-template-columns: minmax(0, 1fr);
    }
}
.card-side-editor :deep(.n-form-item-label) {
    padding-bottom: 4px;
    color: var(--fg-2);
    font-weight: 500;
    line-height: 18px;
}
.card-side-editor :deep(.n-input-number) { width: 100%; }
.basic-fields :deep(.field-label) { gap: 3px; }
.card-side-editor :deep(.n-form-item-blank) { min-width: 0; }
@container (max-width: 415px) {
    .basic-fields .form-row:not(.compact-row, .stat-strip, .slot-row), .info-grid {
        grid-template-columns: minmax(0, 1fr);
    }
    .basic-fields .compact-row {
        grid-auto-flow: row;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px 12px;
    }
}
@container (max-width: 680px) {
    .basic-fields:lang(en) .form-row:not(.compact-row, .stat-strip, .slot-row), .info-grid:lang(en) {
        grid-template-columns: minmax(0, 1fr);
    }
}
.basic-fields .form-row.stat-strip {
    display: grid;
    grid-template-columns: none;
    grid-auto-flow: column;
    grid-auto-columns: minmax(0, 1fr);
    align-items: stretch;
    gap: 0;
    padding: 4px 2px;
    background: var(--bg-3);
    border: 1px solid var(--line);
    border-radius: var(--r);
}
.stat-strip .form-field {
    position: relative;
    box-sizing: border-box;
    padding-inline: 2px;
}
.stat-strip .form-field + .form-field::before {
    content: '';
    position: absolute;
    inset: 26% auto 26% -1px;
    border-left: 1px solid var(--line);
}
.investigator-stats .form-field:nth-child(5)::before,
.enemy-stats .form-field:nth-child(4)::before {
    inset-block: 10%;
    border-color: var(--line-2);
}
@container (max-width: 309px) {
    .basic-fields .form-row.investigator-stats,
    .basic-fields .form-row.enemy-stats {
        grid-auto-flow: row;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        row-gap: 4px;
    }
    .basic-fields .form-row.enemy-stats { grid-template-columns: repeat(6, minmax(0, 1fr)); }
    .investigator-stats .form-field:nth-child(n+5),
    .enemy-stats .form-field { grid-column: span 2; }
    .enemy-stats .form-field:nth-child(n+4) { grid-column: span 3; }
    .investigator-stats .form-field:nth-child(5)::before,
    .enemy-stats .form-field:nth-child(4)::before { display: none; }
}
.basic-fields .form-row.slot-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    column-gap: clamp(8px, 3cqi, 16px);
}
.info-grid { padding-top: 12px; }
.art-heading { display:flex; flex-wrap:wrap; align-items:center; gap:8px 14px; font-size:12px; }
.art-heading:not(:empty) { margin-bottom:14px; }
.art-fields .form-row { margin-bottom:12px; }
.art-fields .credits { border-top:1px solid var(--line); margin-top:16px; }
.art-fields .layout-full { min-width:0; width:100%; }
</style>
