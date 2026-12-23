<template>
    <div class="form-pane">
        <!-- 工作区复用路径栏。独立模板编辑器没有工作区顶栏，操作留在本地。 -->
        <div class="pane-header">
            <span v-if="templateDraft" class="pane-title">{{ selectedFile?.label || $t('cardEditor.panel.cardEditor') }}</span>
            <Teleport defer to="#workspace-card-actions" :disabled="!!templateDraft || isMobile">
                <n-select v-if="cardPackages.length" v-model:value="activePackagePath" size="small"
                    :aria-label="$t('contentPackage.editor.tabs.numbering')" style="width: clamp(115px, 11vw, 160px)"
                    :consistent-menu-width="false" :options="packageOptions" />
                <n-radio-group v-if="canFlip && !previewVisible" v-model:value="currentSide" size="small">
                    <n-radio-button value="front">{{ $t('cardEditor.panel.frontSide') }}</n-radio-button>
                    <n-radio-button value="back">{{ $t('cardEditor.panel.backSide') }}</n-radio-button>
                </n-radio-group>
            </Teleport>
            <Teleport defer to="#workspace-card-actions" :disabled="!!templateDraft">
                <div v-if="hasUnsavedChanges || hasUnsavedFiles || canTranslate" class="editor-tools">
                    <span v-if="hasUnsavedChanges" class="unsaved-indicator" :title="$t('workspaceMain.editor.unsaved')">
                        {{ $t('workspaceMain.editor.unsaved') }}
                    </span>
                    <n-button size="small" @click="triggerSaveAll" v-if="hasUnsavedFiles" :loading="batchSaving"
                        :title="saveAllLabel" :aria-label="saveAllLabel" :disabled="saving || (!ready && selectedFile?.type === 'card' && !loadFailed)">
                        <template #icon><n-icon :component="SaveOutline" /></template>
                        <span class="tool-text">{{ $t('cardEditor.panel.saveAll') }} </span>({{ unsavedFilesCount }})
                    </n-button>
                    <n-button v-if="canTranslate" size="small" :title="translationLabel" :aria-label="translationLabel"
                        :type="translationLanguage ? 'primary' : 'default'" @click="toggleTranslations">
                        <template #icon><n-icon :component="LanguageOutline" /></template>
                        <span class="tool-text">{{ translationLabel }}</span>
                    </n-button>
                </div>
            </Teleport>
        </div>

        <div ref="scrollArea" class="form-content">
            <!-- 未选择卡牌文件时的提示 -->
            <div v-if="!selectedFile || selectedFile.type !== 'card'" class="empty-state">
                <div class="welcome-guide">
                    <span class="studio-mark" aria-hidden="true"></span>
                    <h2>{{ $t('cardEditor.panel.noCardSelected') }}</h2>
                    <p>{{ $t('cardEditor.panel.createOrSelectCard') }}</p>
                    <n-button type="primary" block @click="emit('create-card', 'template')">
                        <template #icon><n-icon :component="AlbumsOutline" /></template>
                        {{ $t('workspaceMain.fileTree.template.entry') }}
                    </n-button>
                    <n-button block @click="emit('create-card', 'card')">
                        <template #icon><n-icon :component="AddOutline" /></template>
                        {{ $t('workspaceMain.fileTree.createCard.blank') }}
                    </n-button>
                    <n-button block @click="emit('create-card', 'import')">
                        <template #icon><n-icon :component="ImageOutline" /></template>
                        {{ $t('workspaceMain.fileTree.createCard.importImage') }}
                    </n-button>
                    <n-button v-if="!showFileTree" text @click="emit('toggle-file-tree')">
                        <template #icon><n-icon :component="FolderOpenOutline" /></template>
                        {{ $t('workspace.topbar.showTree') }}
                    </n-button>
                </div>
            </div>

            <div v-else-if="loadFailed" class="empty-state">
                <n-result status="error" :title="$t('cardEditor.panel.loadCardDataFailed')">
                    <template #footer>
                        <n-button @click="loadCardData()">{{ $t('workspaceMain.editor.reload') }}</n-button>
                    </template>
                </n-result>
            </div>
            <div v-else-if="!ready" class="empty-state"><n-spin /></div>
            <div v-else-if="translationLanguage" class="form-wrapper">
                <CardTranslationEditor :card="currentCardData" :side="currentSide" :languages="languageOptions"
                    :configs="cardTypeConfigs" v-model:target="translationLanguage"
                    @update:translations="updateCardSideData('front', 'translations', $event)" />
            </div>
            <!-- 卡牌编辑器内容 -->
            <template v-else>
                <div class="form-wrapper">
                    <!-- 单面卡牌或当前选中面的编辑器 -->
                    <div v-if="!isDoubleSided || currentSide === 'front'">
                        <CardSideEditor
                            :shared="!!hasAnyValidCardData"
                            side="front"
                            :card-data="currentCardData"
                            :card-type-configs="cardTypeConfigs"
                            :card-type-options="cardTypeOptions"
                            :language-options="sourceOptions"
                            :active-field-group-key="getActiveFieldGroupKey('front')"
                            :text-key="textKeys.front" @select-text="selectTextField('front', $event)"
                            @update-card-data="updateCardSideData"
                            @update-card-type="updateCardSideType"
                            @update:active-field-group="updateActiveFieldGroup('front', $event)"
                            @trigger-preview="triggerDebouncedPreviewUpdate" />
                    </div>

                    <!-- 背面编辑器（仅在双面卡牌且选择背面时显示） -->
                    <div v-if="isDoubleSided && currentSide === 'back'">
                        <CardSideEditor
                            :shared="!!hasAnyValidCardData"
                            side="back"
                            :card-data="{ ...currentCardData.back || {}, quantity: currentCardData.quantity || 1 }"
                            :card-type-configs="cardTypeConfigs"
                            :card-type-options="cardTypeOptions"
                            :language-options="languageOptions"
                            :active-field-group-key="getActiveFieldGroupKey('back')"
                            :text-key="textKeys.back" @select-text="selectTextField('back', $event)"
                            @update-card-data="updateCardSideData"
                            @update-card-type="updateCardSideType"
                            @update:active-field-group="updateActiveFieldGroup('back', $event)"
                            @trigger-preview="triggerDebouncedPreviewUpdate" />
                    </div>

                    <!-- 跨卡面保留组件，切换分组时不重置待保存的构筑规则和脚本。 -->
                    <div class="shared-components" v-if="hasAnyValidCardData">
                        <!-- 牌库选项编辑器（调查员的构筑限制在这里） -->
                        <div v-show="activeGroup === 'deck'">
                            <DeckOptionEditor :card-data="currentCardData" :card-type="currentSideType"
                                :is-double-sided="isDoubleSided" :current-side="currentSide"
                                @update-deck-options="updateDeckOptions" />
                        </div>

                        <!-- TTS 选项 -->
                        <div v-show="activeGroup === 'tts'">
                            <TtsScriptEditor :card-data="currentCardData" :card-type="currentCardType"
                                :is-double-sided="isDoubleSided" :current-side="currentSide"
                                @update-tts-script="updateTtsScript">
                                <n-form-item :label="$t('cardEditor.panel.cardRemarks')" label-placement="top" size="small">
                                    <n-input type="textarea" :value="cardRemarks" :maxlength="200" show-count
                                        :placeholder="uiText('导出时显示在 TTS 物品描述中，位于副标题下方', 'Appended to the TTS description')"
                                        :autosize="{ minRows: 2, maxRows: 5 }"
                                        @update:value="updateCardSideData(currentSide, 'requirements', $event)" />
                                </n-form-item>
                                <CardTagsEditor :card-data="currentCardData" :side="currentSide"
                                    @update-tags="updateCardTags" />
                            </TtsScriptEditor>
                        </div>
                    </div>

                </div>
            </template>
        </div>
        <div class="form-actions" v-if="ready">
            <n-button type="primary" @click="saveCard" :loading="saving" :disabled="batchSaving">
                {{ templateDraft ? tr('save') : $t('cardEditor.panel.saveCard') }}
                <kbd class="keyboard-shortcut">{{ $t('cardEditor.panel.ctrlS') }}</kbd>
            </n-button>
            <n-button @click="previewCard" :loading="generating" :disabled="!hasValidCardData">
                {{ $t('cardEditor.panel.previewCard') }}
            </n-button>
            <n-button v-if="!templateDraft || templateDraft.original" @click="openTemplateDialog(true)">
                {{ templateDraft ? tr('copy') : tr('saveAs') }}
            </n-button>
            <n-button v-if="!templateDraft" @click="openExport" :loading="exporting" :disabled="!hasValidCardData">
                {{ $t('cardEditor.panel.exportImage') }}
            </n-button>
            <n-popover trigger="click" placement="top-end">
                <template #trigger>
                    <n-button :title="$t('workspaceMain.editor.more')" :aria-label="$t('workspaceMain.editor.more')">•••</n-button>
                </template>
                <n-space vertical>
                    <n-button text @click="showJsonModal = true">{{ $t('cardEditor.panel.viewJson') }}</n-button>
                    <n-button text v-if="!isDoubleSided && hasValidCardData" @click="showVersionConvertDialog = true">
                        {{ $t('cardEditor.panel.convertToV2') }}
                    </n-button>
                    <n-popconfirm @positive-click="resetForm">
                        <template #trigger>
                            <n-button text type="error">{{ $t('cardEditor.panel.reset') }}</n-button>
                        </template>
                        {{ $t('workspaceMain.editor.reset') }}
                    </n-popconfirm>
                </n-space>
            </n-popover>
        </div>

        <n-modal v-model:show="exportDialog" :mask-closable="!exporting" :close-on-esc="!exporting">
            <n-card style="width:min(590px,95vw);max-height:94vh;overflow:auto" role="dialog" aria-modal="true"
                :title="$t('cardEditor.panel.exportImage')" size="small">
                <WatermarkControl v-model="exportMark" :front="exportPreview?.image" :back="exportPreview?.back_image"
                    :side="currentSide" @ready="markReady = $event" />
                <template #footer>
                    <n-space justify="end">
                        <n-button :disabled="exporting" @click="exportDialog=false">{{ $t('cardEditor.panel.cancel') }}</n-button>
                        <n-button type="primary" @click="exportCard" :loading="exporting" :disabled="!markReady">
                            {{ $t('cardEditor.panel.exportImage') }} · PNG
                        </n-button>
                    </n-space>
                </template>
            </n-card>
        </n-modal>

        <n-modal v-model:show="templateDialog" :mask-closable="!savingTemplate" :close-on-esc="!savingTemplate">
            <n-card style="width:min(420px,94vw)" :title="templateOriginal ? tr('save') : tr('saveAs')" role="dialog" aria-modal="true">
                <n-space vertical>
                    <label for="template-name">{{ tr('templateName') }}</label>
                    <n-input id="template-name" v-model:value="templateName" maxlength="80" show-count
                        :disabled="savingTemplate" @keydown.enter.prevent="submitTemplate" />
                    <n-text depth="3">{{ tr('storage') }}</n-text>
                    <n-text type="error" v-if="templateError">{{ templateError }}</n-text>
                </n-space>
                <template #footer>
                    <n-space justify="end">
                        <n-button @click="templateDialog = false" :disabled="savingTemplate">{{ tr('cancel') }}</n-button>
                        <n-button type="primary" @click="submitTemplate" :loading="savingTemplate"
                            :disabled="!templateName.trim()">{{ tr('save') }}</n-button>
                    </n-space>
                </template>
            </n-card>
        </n-modal>

        <!-- JSON查看模态框 -->
        <n-modal v-model:show="showJsonModal" style="width: 80%; max-width: 800px;">
            <n-card :title="$t('cardEditor.panel.currentJsonData')" :bordered="false" size="huge" role="dialog"
                aria-modal="true">
                <div class="json-modal-content">
                    <div class="json-display-container">
                        <n-scrollbar style="max-height: 60vh;">
                            <n-code :code="filteredJsonData" language="json" class="json-code-display" />
                        </n-scrollbar>
                    </div>
                    <div class="json-actions">
                        <n-button type="primary" @click="copyJsonToClipboard" class="copy-button">
                            <template #icon>
                                <n-icon :component="CopyOutline" />
                            </template>
                            {{ $t('cardEditor.panel.copyJson') }}
                        </n-button>
                    </div>
                </div>
                <template #footer>
                    <n-space justify="end">
                        <n-button @click="showJsonModal = false">{{ $t('cardEditor.panel.close') }}</n-button>
                    </n-space>
                </template>
            </n-card>
        </n-modal>

        <!-- 版本转换确认对话框 -->
        <n-modal v-model:show="showVersionConvertDialog">
            <n-card style="width: 500px" :title="$t('cardEditor.panel.convertToV2Confirm')" :bordered="false"
                size="huge" role="dialog" aria-modal="true">
                <n-space vertical>
                    <n-alert type="info" :title="$t('cardEditor.panel.versionConvertInfo')">
                        <template #icon>
                            <n-icon :component="WarningOutline" />
                        </template>
                        <div>
                            <p>{{ $t('cardEditor.panel.versionConvertDescription') }}</p>
                            <p style="margin-top: 8px; font-weight: 500;">{{
                                $t('cardEditor.panel.convertWillCreateBack') }}</p>
                        </div>
                    </n-alert>
                    <n-space vertical size="small">
                        <p><strong>{{ $t('cardEditor.panel.currentCard') }}:</strong> {{ currentCardData.name || '未命名卡牌'
                            }}</p>
                        <p><strong>{{ $t('cardEditor.panel.currentType') }}:</strong> {{ currentCardData.type || '未知类型'
                            }}</p>
                        <p v-if="currentCardData.type" style="color: var(--fg-3); font-size: 12px;">
                            {{ $t('cardEditor.panel.autoSetBackType') }}: <strong>{{
                                getDefaultBackType(currentCardData.type)?.type || '标准卡背' }}</strong>
                        </p>
                    </n-space>
                </n-space>
                <template #footer>
                    <n-space justify="end">
                        <n-button @click="showVersionConvertDialog = false">{{ $t('cardEditor.panel.cancel')
                            }}</n-button>
                        <n-button type="warning" @click="convertToVersion2" :loading="converting">
                            {{ $t('cardEditor.panel.confirmConvert') }}
                        </n-button>
                    </n-space>
                </template>
            </n-card>
        </n-modal>
    </div>
</template>

<script setup lang="ts">
import { uiText } from '@/locales';
import WatermarkControl from './WatermarkControl.vue';
import type { WatermarkOptions } from '@/api/types';
import { ref, computed, reactive, watch, onMounted, onUnmounted, nextTick } from 'vue';
import {
    AlbumsOutline, AddOutline, FolderOpenOutline, ImageOutline,
    WarningOutline,
    CopyOutline,
    LanguageOutline, SaveOutline
} from '@vicons/ionicons5';
import { useMessage } from 'naive-ui';
import { useI18n } from 'vue-i18n';
import type { TreeOption } from 'naive-ui';
// 【新增】导入新的组件
import IllustrationLayoutEditor from './IllustrationLayoutEditor.vue';
import DeckOptionEditor from './DeckOptionEditor.vue';
import CardTranslationEditor from './CardTranslationEditor.vue';
import CardSideEditor from './CardSideEditor.vue';

// 导入中文和英文配置
import { concealedBack } from '@/config/encounterMini';
import { cardTypeConfigs as cardTypeConfigsZh, cardTypeOptions as cardTypeOptionsZh, cardBackConfigs as cardBackConfigsZh, type CardTypeConfig, getDefaultBackType as getDefaultBackTypeZh } from '@/config/cardTypeConfigs';
import { cardTypeConfigs as cardTypeConfigsEn, cardTypeOptions as cardTypeOptionsEn, cardBackConfigs as cardBackConfigsEn, getDefaultBackType as getDefaultBackTypeEn } from '@/config/cardTypeConfigsEn';

import { WorkspaceService, CardService, ConfigService, LanguageConfigService, TtsScriptService, ContentPackageService } from '@/api';
import type { CardData, CardTranslations } from '@/api/types';
import TtsScriptEditor from './TtsScriptEditor.vue';
import CardTagsEditor from './CardTagsEditor.vue';
import { readPosition, remember } from '@/utils/workspaceSession';
import { generateUpgradePowerWordScript } from '@/config/upgrade-script-generator';

import { TemplateService, type TemplateSummary } from '@/api/template-service';
import type { TemplateDraft } from '@/config/cardTemplates';

interface Props {
    templateDraft?: TemplateDraft;
    active: boolean;
    batchSaving: boolean;
    readDraft: (path: string) => { data: CardData; original: string } | null;
    showFileTree: boolean;
    previewVisible?: boolean;
    selectedFile?: TreeOption | null;
    isMobile?: boolean;
    unsavedFilesCount?: number; // 新增：未保存文件数量
}

const props = defineProps<Props>();

const emit = defineEmits<{
    'template-saved': [item: TemplateSummary];
    'create-card': [kind: 'card' | 'template' | 'import'];
    'toggle-file-tree': [];
    'update-preview-image': [image: string | { front: string; back?: string }];
    'update-preview-side': [side: 'front' | 'back'];
    'update-preview-loading': [loading: boolean];
    'refresh-file-tree': [];
    'save-to-cache': [filePath: string, data: any]; // 新增：保存到暂存
    'show-preview': [];
    'clear-cache': [filePath: string]; // 新增：清除暂存
    'trigger-save-all': []; // 新增：触发保存所有未保存文件
}>();

const { t, locale } = useI18n(); // 添加 locale
const message = useMessage();

// 动态获取当前语言的配置
const cardTypeConfigs = computed(() => {
    if (locale.value === 'en') return { ...cardTypeConfigsEn, ...cardBackConfigsEn };
    const configs = { ...cardTypeConfigsZh, ...cardBackConfigsZh };
    if (locale.value === 'zh') return configs;
    const label = (text: string) => uiText(text, text);
    return Object.fromEntries(Object.entries(configs).map(([key, config]) => [key, {
        ...config,
        field_type_display: config.field_type_display && label(config.field_type_display),
        fields: config.fields.map(field => ({
            ...field, name: label(field.name),
            helpText: field.helpText && label(field.helpText),
            options: field.options?.map(item => ({ ...item, label: label(item.label) })),
        })),
    }]));
});

const cardTypeOptions = computed(() => {
    const options = locale.value === 'en' ? cardTypeOptionsEn : cardTypeOptionsZh;
    return options.map(option => {
        const label = option.label ?? option.value;
        return { ...option, label: uiText(label, label).replace(/^[^\p{L}\p{N}]+/u, '').replace(/ -+$/, '') };
    });
});

// ============== 哈希计算辅助方法 ==============
// 将对象进行深度排序（按键名排序），以获得稳定序列化结果
const deepSortObject = (value: any): any => {
    if (Array.isArray(value)) {
        return value.map(v => deepSortObject(v));
    }
    if (value && typeof value === 'object') {
        const sorted: Record<string, any> = {};
        Object.keys(value).sort().forEach((k) => {
            sorted[k] = deepSortObject(value[k]);
        });
        return sorted;
    }
    return value;
};

// 稳定序列化（排除根级 content_hash 字段）
const stableStringifyExcludingHash = (data: any): string => {
    try {
        // 深拷贝并剔除根级 content_hash
        const cloned = JSON.parse(JSON.stringify(data || {}));
        if (cloned && typeof cloned === 'object') {
            delete cloned.content_hash;
        }
        const sorted = deepSortObject(cloned);
        return JSON.stringify(sorted);
    } catch (e) {
        // 回退到普通序列化
        return JSON.stringify(data || {});
    }
};

// 计算SHA-256（返回hex字符串），若不可用则回退轻量哈希
const computeSHA256Hex = async (text: string): Promise<string> => {
    try {
        // @ts-ignore
        const subtle = (globalThis.crypto && globalThis.crypto.subtle) ? globalThis.crypto.subtle : null;
        if (subtle && typeof TextEncoder !== 'undefined') {
            const enc = new TextEncoder();
            const buf = enc.encode(text);
            const hash = await subtle.digest('SHA-256', buf);
            const bytes = Array.from(new Uint8Array(hash));
            return bytes.map(b => b.toString(16).padStart(2, '0')).join('');
        }
        throw new Error('subtle crypto not available');
    } catch {
        // 简易回退（djb2）
        let h = 5381;
        for (let i = 0; i < text.length; i++) {
            h = ((h << 5) + h) + text.charCodeAt(i);
            h = h >>> 0;
        }
        return ('00000000' + h.toString(16)).slice(-8);
    }
};

// 计算卡牌内容哈希（仅在保存时调用），排除 content_hash 自身
const computeCardContentHash = async (cardObj: any): Promise<string> => {
    const payload = stableStringifyExcludingHash(cardObj);
    return await computeSHA256Hex(payload);
};

// 创建保存用的深拷贝快照，并冻结当次保存的文件路径
const createSaveSnapshot = (filePath?: string | null) => {
    if (!filePath) return null;
    try {
        const snapshot = JSON.parse(JSON.stringify(currentCardData));
        return { filePath, snapshot };
    } catch (error) {
        console.error('创建保存快照失败:', error);
        return null;
    }
};

// 提取 GMNotes 中的脚本 ID
const extractScriptIdFromGMNotes = (gmnotes: string): string => {
    if (!gmnotes || typeof gmnotes !== 'string') return '';
    try {
        const parsed = JSON.parse(gmnotes);
        if (parsed && typeof parsed === 'object' && parsed.id) {
            return String(parsed.id);
        }
    } catch (err) {
        console.warn('解析GMNotes获取脚本ID失败', err);
    }
    return '';
};

// 保存前调用后端生成 GMNotes，写回稳定脚本 ID（保持 v2，不写入旧字段）
const ensureScriptIdByBackend = async (cardObj: any): Promise<string | null> => {
    try {
        const payload = JSON.parse(JSON.stringify(cardObj || {}));
        payload.tts_config = {
            ...(payload.tts_config || {}),
            version: 'v2'
        };
        const result = await TtsScriptService.generateFromCard(payload);
        let sid = extractScriptIdFromGMNotes(result?.GMNotes || '');
        if (!sid && payload.tts_config?.script_id) {
            sid = payload.tts_config.script_id;
        }
        if (sid) {
            if (!cardObj.tts_config || typeof cardObj.tts_config !== 'object') {
                cardObj.tts_config = {};
            }
            cardObj.tts_config.version = 'v2';
            cardObj.tts_config.script_id = sid;
            if ('tts_script' in cardObj) {
                delete cardObj.tts_script;
            }
            return sid;
        }
    } catch (error) {
        console.warn('调用后端生成GMNotes失败，保留现有脚本ID', error);
    }
    return null;
};

// 表单状态
const currentCardData = reactive({
    type: '',
    name: '',
    id: '',
    created_at: '',
    version: '1.0',
    language: 'zh',
    translations: undefined as CardTranslations | undefined,
});

// 双面卡牌状态
type CardSideKey = 'front' | 'back';
const currentSide = ref<CardSideKey>('front');
const isDoubleSided = computed(() => currentCardData.version === '2.0');

// 记忆每张卡各面的字段分组标签
const activeFieldGroupMap = ref<Record<string, Partial<Record<CardSideKey, string>>>>({});
const currentCardKey = computed(() => {
    if (props.selectedFile && props.selectedFile.type === 'card') {
        return String((props.selectedFile as any).path || props.selectedFile.key || '');
    }
    return '';
});

const textKeys = ref({front: '', back: ''});
function selectTextField(side: CardSideKey, key: string) {
    textKeys.value[side] = key;
    if (!props.templateDraft && readPosition()?.file === currentCardKey.value) {
        remember(side === 'back' ? {backText: key} : {frontText: key});
    }
}

const getActiveFieldGroupKey = (side: CardSideKey) => {
    const cardKey = currentCardKey.value;
    if (!cardKey) return '';
    return activeFieldGroupMap.value[cardKey]?.[side] || '';
};

const updateActiveFieldGroup = (side: CardSideKey, tabKey: string) => {
    const cardKey = currentCardKey.value;
    if (!cardKey || !tabKey) return;
    const next = { ...(activeFieldGroupMap.value[cardKey] || {}), [side]: tabKey };
    activeFieldGroupMap.value = { ...activeFieldGroupMap.value, [cardKey]: next };
    if (ready.value && readPosition()?.file === cardKey) remember({ [side]: tabKey });
};


// 当前面的语言
const currentLanguage = computed({
    get: () => {
        if (currentSide.value === 'back' && currentCardData.back) {
            return currentCardData.back.language || 'zh';
        }
        return currentCardData.language || 'zh';
    },
    set: (value) => {
        if (currentSide.value === 'back') {
            if (!currentCardData.back) {
                currentCardData.back = {};
            }
            currentCardData.back.language = value;
        } else {
            currentCardData.language = value;
            if (isDoubleSided.value) {
                if (!currentCardData.back) {
                    currentCardData.back = {};
                }
                const backLang = currentCardData.back.language;
                if (!backLang || backLang.trim() === '') {
                    currentCardData.back.language = value;
                }
            }
        }
    }
});

// 当前面的类型
const currentSideType = computed({
    get: () => {
        if (currentSide.value === 'back' && currentCardData.back) {
            return currentCardData.back.type || '';
        }
        return currentCardData.type || '';
    },
    set: (value) => {
        if (currentSide.value === 'back') {
            if (!currentCardData.back) {
                currentCardData.back = {};
            }
            currentCardData.back.type = value;
        } else {
            currentCardData.type = value;
        }
    }
});


// 新增：语言选项（默认值为当前内置语言，实际加载时会被语言配置覆盖）
const languageOptions = ref<Array<{ label: string; value: string; texts?: Record<string, string> }>>([
    { label: '简体中文', value: 'zh' },
    { label: '繁體中文', value: 'zh-CHT' },
    { label: 'English', value: 'en' },
    { label: 'Polski', value: 'pl' },
    { label: 'Русский', value: 'ru' },
    { label: '日本語', value: 'ja' },
]);

// 获取当前语言对应的默认背面配置函数
const getDefaultBackType = (frontType: string): { type: string; is_back?: boolean } | null => {
    const getDefaultBackTypeFunc = locale.value === 'en' ? getDefaultBackTypeEn : getDefaultBackTypeZh;
    return getDefaultBackTypeFunc(frontType);
};

// 只有空白卡和未编辑的通用卡背可以自动换成钥匙背面。
const initKeyBack = (selectedByUser = false) => {
    const back = currentCardData.back ??= {};
    if (!selectedByUser && back.type?.trim()) {
        if (!['玩家卡背', '遭遇卡背', '定制卡背', '敌库卡背'].includes(back.type)) return;
        const metadata = ['type', 'version', 'language', 'art_version', 'is_back'];
        if (Object.keys(back).some(key => !metadata.includes(key) && back[key])) return;
    }
    back.type = '密钥卡';
    back.is_back = true;
    back.name ||= currentCardData.name;
    back.language ||= currentCardData.language || 'zh';
    back.art_version ||= currentCardData.art_version;
    back.traits ??= ['动荡'];
    back.body ??= '';
    back.flavor ??= '';
    back.share_front_picture ??= back.picture_base64 || back.picture_path ? 0 : 1;
    back.image_filter ||= 'normal';
};

const ensureRuleMiniBack = () => {
    if (!currentCardData.back) {
        currentCardData.back = {};
    }
    currentCardData.back.type = '规则小卡';
    currentCardData.back.is_back = true;
};

// 原始数据状态 - 用于检测修改
const originalCardData = ref<string>('');

const ready = ref(false);
const loadFailed = ref(false);
let loadId = 0;
let previewId = 0;
const scrollArea = ref<HTMLElement | null>(null);
const currentCardType = ref('');
const showJsonModal = ref(false);
const showVersionConvertDialog = ref(false);
const saving = ref(false);
const generating = ref(false);
const exporting = ref(false);
const exportDialog = ref(false);
const markReady = ref(false);
const exportMark = ref<WatermarkOptions | undefined>({kind:'ffg',opacity:28});
const exportPreview = ref<{ image: string; back_image?: string }>();
function openExport() {
    markReady.value = false;
    exportPreview.value = undefined;
    exportDialog.value = true;
    void autoGeneratePreview();
}
const converting = ref(false);

// 新增：图片预览加载状态
const imagePreviewLoading = ref(false);

// 从后端语言配置中加载支持的语言列表
const loadLanguageOptions = async () => {
    try {
        const data = await LanguageConfigService.getLanguageConfig();
        if (Array.isArray(data.config) && data.config.length > 0) {
            languageOptions.value = data.config.map((item) => ({
                label: item.name || item.code,
                value: item.code, texts: item.texts,
            }));
        }
    } catch (error) {
        console.warn('加载语言配置失败，使用默认语言列表', error);
    }
};

const translationLanguage = ref('');
watch([currentSide, translationLanguage], ([side, translation]) => {
    if (ready.value && readPosition()?.file === currentCardKey.value) remember({ side, translation });
});
const renderLanguage = computed(() => translationLanguage.value || currentCardData.language || 'zh');
const targets = computed(() => languageOptions.value.filter(o => o.value !== (currentCardData.language || 'zh')));
const sourceOptions = computed(() => languageOptions.value.map(o => ({
    ...o, disabled: !!currentCardData.translations?.[o.value],
})));
let lastTarget = '';
function toggleTranslations() {
    if (translationLanguage.value) {
        lastTarget = translationLanguage.value;
        translationLanguage.value = '';
        return;
    }
    const choices = targets.value;
    translationLanguage.value = (choices.find(o => o.value === lastTarget)
        || choices.find(o => currentCardData.translations?.[o.value])
        || choices.find(o => o.value === (currentCardData.language === 'en' ? 'zh' : 'en'))
        || choices[0])?.value || '';
}

const activeGroup = computed(() => getActiveFieldGroupKey(currentSide.value));
const canTranslate = computed(() => !!(ready.value && currentCardData.type && targets.value.length));
const translationLabel = computed(() => translationLanguage.value
    ? (uiText('返回原稿', 'Original'))
    : (uiText('多语言', 'Translate')));
const saveAllLabel = computed(() => t('cardEditor.panel.saveAll') + ' (' + props.unsavedFilesCount + ')');
const packageOptions = computed(() => [
    { label: uiText('单卡原稿', 'Source card'), value: '' },
    ...cardPackages.value.map(pkg => ({ label: pkg.name, value: pkg.path }))
]);
const canFlip = computed(() => ready.value && isDoubleSided.value);
watch([activeGroup, currentSide], () => {
    if (scrollArea.value) scrollArea.value.scrollTop = 0;
}, { flush: 'post' });

// 防抖相关状态
const debounceTimer = ref<number | null>(null);
const isUserEditing = ref(false);
const lastDataSnapshot = ref<string>('');

// 【新增】处理面数据更新的函数
const updateCardSideData = (side: string, fieldKey: string, value: any) => {
    if (fieldKey === 'title_fonts' && value === undefined) {
        const face = side === 'back' ? currentCardData.back : currentCardData;
        if (face) delete face.title_fonts;
        triggerDebouncedPreviewUpdate();
        return;
    }
    if (fieldKey === 'art_version' && side === 'front' && isDoubleSided.value && currentCardData.back) {
        currentCardData.back.art_version = value;
    }
    // 检查是否为带索引的字段（如 "attribute[0]"）
    const indexedFieldMatch = fieldKey.match(/^(.+)\[(\d+)\]$/);

    if (indexedFieldMatch) {
        // 处理带索引的字段
        const baseKey = indexedFieldMatch[1];
        const index = parseInt(indexedFieldMatch[2]);

        if (side === 'back') {
            if (!currentCardData.back) {
                currentCardData.back = {};
            }
            if (!Array.isArray(currentCardData.back[baseKey])) {
                currentCardData.back[baseKey] = [];
            }
            // 确保数组长度足够
            while (currentCardData.back[baseKey].length <= index) {
                currentCardData.back[baseKey].push(undefined);
            }
            currentCardData.back[baseKey][index] = value;
        } else {
            if (!Array.isArray(currentCardData[baseKey])) {
                currentCardData[baseKey] = [];
            }
            // 确保数组长度足够
            while (currentCardData[baseKey].length <= index) {
                currentCardData[baseKey].push(undefined);
            }
            currentCardData[baseKey][index] = value;
        }
    } else if (fieldKey.includes('.')) {
        // 处理多级字段（如 "scenario_card.skull"）
        const keys = fieldKey.split('.');
        const targetObj = side === 'back' ?
            (currentCardData.back || (currentCardData.back = {})) :
            currentCardData;

        // 设置深层嵌套值
        let current = targetObj;
        for (let i = 0; i < keys.length - 1; i++) {
            const key = keys[i];
            if (!current[key] || typeof current[key] !== 'object') {
                current[key] = {};
            }
            current = current[key];
        }
        current[keys[keys.length - 1]] = value;
        console.log(`🔧 设置多级字段: ${fieldKey} = ${value}`, targetObj);
    } else {
        // 处理普通字段
        if (side === 'back') {
            if (!currentCardData.back) {
                currentCardData.back = {};
            }
            currentCardData.back[fieldKey] = value;
        } else {
            // 新建空白卡的名字通常在选完类型之后输入，独立命名的背面不跟随。
            if (fieldKey === 'name' && currentCardData.type === '密钥卡' &&
                currentCardData.back?.type === '密钥卡' && currentCardData.back.name === currentCardData.name) {
                currentCardData.back.name = value;
            }
            currentCardData[fieldKey] = value;
            if (fieldKey === 'language' && isDoubleSided.value) {
                if (!currentCardData.back) {
                    currentCardData.back = {};
                }
                const backLang = currentCardData.back.language;
                if (!backLang || backLang.trim() === '') {
                    currentCardData.back.language = value;
                }
            }
        }
    }
    // 触发防抖预览更新
    triggerDebouncedPreviewUpdate();
};

// 【新增】处理面类型更新的函数
const updateCardSideType = (side: string, newType: string) => {
    if (side === 'back') {
        if (!currentCardData.back) {
            currentCardData.back = {};
        }
        currentCardData.back.type = newType;
        if (newType === '密钥卡') initKeyBack(true);
        // 更新当前编辑面的类型
        if (currentSide.value === 'back') {
            currentCardType.value = newType;
        }
    } else {
        currentCardData.type = newType;
        if (newType === '密钥卡') {
            if (!currentCardData.traits?.length) currentCardData.traits = ['稳定'];
            currentCardData.body ??= '';
            currentCardData.flavor ??= '';
            if (isDoubleSided.value) initKeyBack();
        }
        // 更新当前编辑面的类型
        if (currentSide.value === 'front') {
            currentCardType.value = newType;
        }

        // 预设大卡背不适合小卡。保留用户已编辑的独立背面。
        if (isDoubleSided.value && newType === '遭遇小卡' &&
            ['玩家卡背', '遭遇卡背', '定制卡背', '敌库卡背'].includes(currentCardData.back?.type)) {
            Object.assign(currentCardData.back, concealedBack(currentCardData.language));
        }
        // 【新增】当正面类型变更时，如果背面为空则自动设置默认背面
        if (isDoubleSided.value && (!currentCardData.back || !currentCardData.back.type || currentCardData.back.type.trim() === '')) {
            // 确保back对象存在
            if (!currentCardData.back) {
                currentCardData.back = {};
            }

            const defaultBackConfig = getDefaultBackType(newType);
            if (defaultBackConfig) {
                currentCardData.back.type = defaultBackConfig.type;
                if (currentCardData.art_version) currentCardData.back.art_version = currentCardData.art_version;
                // 如果需要设置is_back字段
                if (defaultBackConfig.is_back !== undefined) {
                    currentCardData.back.is_back = defaultBackConfig.is_back;
                }
                // 如果需要设置is_back字段
                if (defaultBackConfig.location_type !== undefined) {
                    currentCardData.back.location_type = defaultBackConfig.location_type;
                }
                console.log(`🔄 自动设置背面类型: ${defaultBackConfig.type}, is_back: ${defaultBackConfig.is_back}`);
            }

            // 针对调查员小卡：自动设置默认参数（前：正常；背：黑白+共享正面插画）
            if (newType === '调查员小卡') {
                // 确保背面标记
                currentCardData.back.type = '调查员小卡';
                currentCardData.back.is_back = true;
                // 前面默认滤镜
                if (!currentCardData.image_filter) {
                    currentCardData.image_filter = 'normal';
                }
                // 背面默认共享插画与设置 + 黑白滤镜
                currentCardData.back.share_front_picture = 1;
                if (!currentCardData.back.image_filter) {
                    currentCardData.back.image_filter = 'grayscale';
                }
            } else if (newType === '遭遇小卡') {
                Object.assign(currentCardData.back, concealedBack(currentCardData.language));
            } else if (newType === '规则小卡') {
                ensureRuleMiniBack();
            }
        }
    }
    // 触发防抖预览更新
    triggerDebouncedPreviewUpdate();
};

// 【新增】处理插画布局更新的函数
const updateIllustrationLayout = (newLayout) => {
    if (currentSide.value === 'back') {
        if (!currentCardData.back) {
            currentCardData.back = {};
        }
        currentCardData.back.picture_layout = newLayout;
    } else {
        currentCardData.picture_layout = newLayout;
    }
    // 触发防抖预览更新，以便实时看到布局变化效果
    triggerDebouncedPreviewUpdate();
};

// 【新增】处理牌库选项更新的函数
const updateDeckOptions = (options) => {
    // 避免重复更新相同数据
    const currentOptions = JSON.stringify(currentCardData.deck_options);
    const newOptions = JSON.stringify(options);

    if (currentOptions === newOptions) {
        return;
    }

    // 保存到根级deck_options字段，无论单面还是双面卡牌
    currentCardData.deck_options = options;
    // 触发防抖预览更新
    triggerDebouncedPreviewUpdate();
};

// 处理卡牌标签更新的函数
const updateCardTags = (tags: { permanent: boolean; exceptional: boolean; myriad: boolean; limit_one_per_deck: boolean; exile: boolean }) => {
    // 避免重复更新相同数据
    const currentSideData = currentSide.value === 'back' ? (currentCardData.back || {}) : currentCardData;
    const currentTags = {
        permanent: currentSideData.permanent || false,
        exceptional: currentSideData.exceptional || false,
        myriad: currentSideData.myriad || false,
        limit_one_per_deck: currentSideData.limit_one_per_deck || false,
        exile: currentSideData.exile || false
    };

    const newTagsString = JSON.stringify(tags);
    const currentTagsString = JSON.stringify(currentTags);

    if (newTagsString === currentTagsString) {
        return;
    }

    if (currentSide.value === 'back') {
        currentCardData.back ??= {};
        Object.assign(currentCardData.back, tags);
    } else {
        Object.assign(currentCardData, tags);
    }

    // 触发防抖预览更新
    triggerDebouncedPreviewUpdate();
};

// 复制JSON到剪贴板
const copyJsonToClipboard = async () => {
    try {
        await navigator.clipboard.writeText(filteredJsonData.value);
        message.success(t('cardEditor.panel.jsonCopiedToClipboard'));
    } catch (error) {
        console.error('复制失败:', error);
        // 如果clipboard API不可用，使用备用方案
        try {
            const textArea = document.createElement('textarea');
            textArea.value = filteredJsonData.value;
            textArea.style.position = 'fixed';
            textArea.style.left = '-999999px';
            textArea.style.top = '-999999px';
            document.body.appendChild(textArea);
            textArea.focus();
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            message.success(t('cardEditor.panel.jsonCopiedToClipboard'));
        } catch (fallbackError) {
            message.error(t('cardEditor.panel.copyFailed'));
        }
    }
};

// 防抖预览更新方法
const triggerDebouncedPreviewUpdate = (force = false) => {
    // 图标布局保存在工作区，卡牌字段可能完全不变。
    if (force) lastDataSnapshot.value = '';
    // 清除之前的定时器
    if (debounceTimer.value !== null) {
        clearTimeout(debounceTimer.value);
        debounceTimer.value = null;
    }

    // 检查是否有有效数据
    if (!hasValidCardData.value) {
        return;
    }

    // 标记用户正在编辑
    isUserEditing.value = true;

    debounceTimer.value = window.setTimeout(() => {
        debounceTimer.value = null;
        isUserEditing.value = false;
        const snapshot = JSON.stringify(currentCardData);
        if (snapshot === lastDataSnapshot.value) return;
        lastDataSnapshot.value = snapshot;
        void autoGeneratePreview();
    }, 500);
};

// 清除防抖定时器
const clearDebounceTimer = () => {
    if (debounceTimer.value !== null) {
        clearTimeout(debounceTimer.value);
        debounceTimer.value = null;
    }
    isUserEditing.value = false;
};

// 初始化配置
onMounted(async () => {
    // 加载可用语言配置（失败时回退到内置默认列表）
    await loadLanguageOptions();
    // AI功能已移除
});

// 检查是否有未保存的修改
const hasUnsavedChanges = computed(() => {
    if (!ready.value) return false;
    if (!props.selectedFile || props.selectedFile.type !== 'card') {
        return false;
    }

    const currentDataString = JSON.stringify(currentCardData);
    return originalCardData.value !== currentDataString;
});

// 检查是否有有效的卡牌数据
const hasValidCardData = computed(() => {
    return currentCardData.type && currentCardData.type.trim() !== '';
});

// 检查是否有未保存的卡牌数据（用于共享组件显示）
const hasAnyValidCardData = computed(() => {
    // 允许调查员小卡在未填写名称时也显示 TTS 配置，用于快速绑定调查员卡
    if ((currentCardData.type || '').trim() === '调查员小卡') {
        return true;
    }

    const hasValidFront = currentCardData.name && currentCardData.name.trim() !== '' &&
        currentCardData.type && currentCardData.type.trim() !== '';

    const hasValidBack = isDoubleSided.value &&
        currentCardData.back &&
        currentCardData.back.name && currentCardData.back.name.trim() !== '' &&
        currentCardData.back.type && currentCardData.back.type.trim() !== '';

    return hasValidFront || hasValidBack;
});

// 检查是否有未保存的文件（用于显示"全部保存"按钮）
const hasUnsavedFiles = computed(() => {
    return (props.unsavedFilesCount ?? 0) > (hasUnsavedChanges.value ? 1 : 0);
});

// 触发保存所有未保存文件
const triggerSaveAll = () => {
    emit('trigger-save-all');
};

const currentFormConfig = computed((): CardTypeConfig | null => {
    return currentCardType.value ? cardTypeConfigs.value[currentCardType.value] : null;
});

// 更新currentCardType计算属性
watch(currentSide, () => {
    const editingData = currentSide.value === 'back' && currentCardData.back ? currentCardData.back : currentCardData;
    currentCardType.value = editingData.type || '';
    console.log(`🔄 切换到${currentSide.value}面，当前类型:`, currentCardType.value);

    // 【重要】只通知图片预览组件切换显示面，不重新生成！
    // 双面卡牌是一次性生成正反面的，切换时不需要重新生成
    emit('update-preview-side', currentSide.value);
}, { immediate: false });

// 更新TTS脚本数据
const updateTtsScript = (ttsData: { GMNotes: string; LuaScript: string; config?: any }) => {
    // 防止循环更新
    if (saving.value) return;

    // v2：仅保存统一配置到顶层 tts_config；不再写入旧版 tts_script 字段
    if (ttsData.config) {
        currentCardData.tts_config = {
            version: 'v2',
            ...(ttsData.config as any),
        };
    }
    // 清理冗余旧数据
    if ('tts_script' in currentCardData) {
        delete currentCardData.tts_script;
    }

    // 触发防抖预览更新
    triggerDebouncedPreviewUpdate();
};

// 添加防抖标志
const isProcessingKeydown = ref(false);
const tr = (key: string) => t('workspaceMain.fileTree.template.' + key);
const templateDialog = ref(false);
const templateName = ref('');
const templateOriginal = ref<TemplateSummary>();
const savingTemplate = ref(false);
const templateError = ref('');

function openTemplateDialog(copy: boolean) {
    if (!currentCardData.type) return message.warning(tr('needType'));
    templateOriginal.value = copy ? undefined : props.templateDraft?.original;
    const name = props.templateDraft?.name || currentCardData.name || '';
    templateName.value = copy && props.templateDraft ? name + tr('copySuffix') : name;
    templateError.value = '';
    templateDialog.value = true;
}

async function submitTemplate() {
    if (!templateName.value.trim() || savingTemplate.value) return;
    savingTemplate.value = true;
    templateError.value = '';
    try {
        const result = await TemplateService.save(templateName.value.trim(), currentCardData, templateOriginal.value);
        templateDialog.value = false;
        message.success(tr('saved'));
        if (props.templateDraft) emit('template-saved', result);
    } catch (err) {
        templateError.value = err instanceof Error ? err.message : tr('failed');
    } finally {
        savingTemplate.value = false;
    }
}

const handleKeydown = async (event: KeyboardEvent) => {
    if (!props.active || !ready.value) return;
    // Ctrl+S 保存
    if ((event.ctrlKey || event.metaKey) && event.code === 'KeyS') {
        event.preventDefault();
        event.stopPropagation();

        if (templateDialog.value) return submitTemplate();
        // 防止重复处理
        if (isProcessingKeydown.value || saving.value) {
            console.log('阻止重复保存');
            return;
        }

        if (props.selectedFile && props.selectedFile.type === 'card') {
            isProcessingKeydown.value = true;
            try {
                await saveCard();
            } finally {
                setTimeout(() => {
                    isProcessingKeydown.value = false;
                }, 100);
            }
        }
    }
};


// 保存原始数据状态
const saveOriginalData = () => {
    originalCardData.value = JSON.stringify(currentCardData);
    lastDataSnapshot.value = originalCardData.value;
};

// 只允许当前卡牌最后一次请求更新预览，避免慢响应覆盖新卡面。
const autoGeneratePreview = async (endLoadingAnimation = false) => {
    if (!ready.value || !currentCardData.type?.trim()) {
        if (endLoadingAnimation) setLoading(false);
        return false;
    }
    const id = ++previewId;
    try {
        const card = await CardService.generateCard(currentCardData as CardData, false, { ...packageContext.value, card_language: renderLanguage.value });
        if (id !== previewId || !card?.image) return false;
        if (exportDialog.value) exportPreview.value = card;
        emit('update-preview-image', card.back_image
            ? { front: card.image, back: card.back_image } : card.image);
        return true;
    } catch {
        return false;
    } finally {
        if (id === previewId && imagePreviewLoading.value) setLoading(false);
    }
};

const setLoading = (state: boolean) => {
    imagePreviewLoading.value = state;
    emit('update-preview-loading', state);
};

const loadCardData = async () => {
    const filePath = props.selectedFile?.path;
    if (props.selectedFile?.type !== 'card' || typeof filePath !== 'string') return;
    const id = ++loadId;
    loadFailed.value = false;
    ready.value = false;
    setLoading(true);
    try {
        const draft = props.readDraft(filePath);
        const cardData = props.templateDraft ? JSON.parse(JSON.stringify(props.templateDraft.card))
            : draft ? draft.data : JSON.parse(await WorkspaceService.getFileContent(filePath) || '{}');
        if (id !== loadId) return;
        if (!cardData || typeof cardData !== 'object' || Array.isArray(cardData)) throw new Error('Invalid card');

        // 加载新数据 - 修复：确保deck_options等关键字段正确加载
        const processedCardData = { ...cardData };

        // 处理调查员属性字段的兼容性
        if (processedCardData.type === '调查员' && processedCardData.attribute !== undefined && !Array.isArray(processedCardData.attribute)) {
            // 如果attribute是单个值，转换为数组格式（向后兼容）
            const oldValue = processedCardData.attribute;
            processedCardData.attribute = [oldValue, undefined, undefined, undefined]; // 意志、智力、战力、敏捷
            console.log('🔄 转换调查员属性为现代数组格式:', processedCardData.attribute);
        }

        Object.assign(currentCardData, {
            type: '',
            name: '',
            id: '',
            created_at: '',
            version: '1.0',
            language: 'zh', // 新增：默认语言
            ...processedCardData
        });

        if (currentCardData.deck_options === undefined) currentCardData.deck_options = [];

        // 设置新的卡牌类型 - 确保在数据加载后设置
        currentCardType.value = cardData.type || '';
        console.log('📋 加载卡牌类型设置:', currentCardType.value, '原始数据:', cardData.type);

        // 如果是双面卡牌，确保背面数据结构完整
        if (cardData.version === '2.0') {
            const back = currentCardData.back ??= {};
            if (!back.language) back.language = cardData.language || 'zh';
            if (!back.type?.trim() && cardData.type === '密钥卡') initKeyBack();
            if (!back.type?.trim()) {
                const defaults = getDefaultBackType(cardData.type || '');
                if (defaults) {
                    back.type = defaults.type;
                    if (defaults.type === '遭遇小卡') Object.assign(back, concealedBack(cardData.language));
                    if (defaults.is_back !== undefined) back.is_back = defaults.is_back;
                }
            }
        }

        const view = readPosition();
        if (!props.templateDraft && view?.file === filePath) {
            textKeys.value = {front: view.frontText || '', back: view.backText || ''};
            if (view.front) updateActiveFieldGroup('front', view.front);
            if (view.back) updateActiveFieldGroup('back', view.back);
            if (isDoubleSided.value && view.side === 'back') currentSide.value = 'back';
            if (view.translation && targets.value.some(item => item.value === view.translation)) {
                translationLanguage.value = view.translation;
            }
        }
        ready.value = true;
        await nextTick();
        if (id !== loadId) return;
        if (draft) {
            originalCardData.value = draft.original;
            lastDataSnapshot.value = JSON.stringify(currentCardData);
            emit('clear-cache', filePath);
        } else {
            saveOriginalData();
        }
        clearDebounceTimer();
        void autoGeneratePreview(true);
    } catch (error) {
        if (id !== loadId) return;
        ready.value = false;
        loadFailed.value = true;
        setLoading(false);
        console.warn('加载卡牌失败', error);
    }
};

// 修改 saveCard 方法
const saveCard = async () => {
    if (props.templateDraft) {
        openTemplateDialog(false);
        return false;
    }
    if (!ready.value) return false;
    const fileToSave = props.selectedFile;
    const frozenPath = fileToSave?.path;
    const frozenLabel = fileToSave?.label;

    if (!frozenPath) {
        message.warning(t('cardEditor.panel.noFileSelected'));
        return false;
    }

    if (saving.value) {
        console.log('已在保存中，跳过');
        return false;
    }

    // 记录保存前的状态签名，用于检测保存过程中是否有进一步修改
    const stateBeforeSave = JSON.stringify(currentCardData);
    const snapshotResult = createSaveSnapshot(frozenPath);
    if (!snapshotResult) {
        message.error(t('cardEditor.panel.saveCardFailed'));
        return false;
    }

    let snapshotData: any | null = snapshotResult.snapshot;

    try {
        saving.value = true;
        if (debounceTimer.value !== null) {
            clearDebounceTimer();
            void autoGeneratePreview();
        }

        // 保存前生成 GMNotes，确保脚本 ID 持久化（仅操作快照，避免污染实时表单数据）
        await ensureScriptIdByBackend(snapshotData);

        // 在保存前计算并写入内容哈希（排除 content_hash 自身）
        try {
            const hash = await computeCardContentHash(snapshotData);
            snapshotData.content_hash = hash;
        } catch (e) {
            console.warn('计算卡牌内容哈希失败，将继续保存:', e);
        }

        // 保存JSON文件（使用冻结路径与快照数据）
        const jsonContent = JSON.stringify(snapshotData, null, 2);
        await WorkspaceService.saveFileContent(snapshotResult.filePath, jsonContent);

        // 【新增】保存成功后清除暂存（按冻结路径）
        emit('clear-cache', snapshotResult.filePath);

        // 若保存期间用户未再修改，则同步关键字段并更新“已保存”状态
        const stateAfterSave = JSON.stringify(currentCardData);
        if (stateAfterSave === stateBeforeSave) {
            if (snapshotData.tts_config !== undefined) {
                (currentCardData as any).tts_config = JSON.parse(JSON.stringify(snapshotData.tts_config));
            }
            if (snapshotData.content_hash !== undefined) {
                (currentCardData as any).content_hash = snapshotData.content_hash;
            }
            saveOriginalData();
        }

        message.success(frozenLabel ? `${frozenLabel} ${t('cardEditor.panel.cardSavedSuccessfully')}` : t('cardEditor.panel.cardSavedSuccessfully'));
        return true;
    } catch (error) {
        console.error('保存卡牌失败:', error);
        message.error(t('cardEditor.panel.saveCardFailed'));
        return false;
    } finally {
        snapshotData = null; // 显式清理快照引用，便于 GC
        saving.value = false;
    }
};

// 清空表单数据
const clearFormData = () => {
    clearDebounceTimer();

    Object.keys(currentCardData).forEach(key => {
        delete currentCardData[key];
    });
    Object.assign(currentCardData, {
        type: '',
        name: '',
        id: '',
        created_at: '',
        version: '1.0',
        language: 'zh', // 新增：默认语言
    });
    currentCardType.value = '';
    saveOriginalData();
};

// 过滤后的JSON数据（排除base64图片字段和tts_script字段）
const filteredJsonData = computed(() => {
    const filteredData = { ...currentCardData };

    // 删除所有base64图片字段
    const imageFields = ['picture_base64', 'avatar_base64', 'background_base64'];

    imageFields.forEach(field => {
        if (field in filteredData) {
            delete filteredData[field];
        }
    });

    // 删除tts_script字段
    if ('tts_script' in filteredData) {
        delete filteredData['tts_script'];
    }

    // 如果有嵌套对象，也要处理嵌套的base64字段和tts_script字段
    const removeBase64FromObject = (obj: any): any => {
        if (typeof obj !== 'object' || obj === null) {
            return obj;
        }

        if (Array.isArray(obj)) {
            return obj.map(item => removeBase64FromObject(item));
        }

        const result = {};
        for (const [key, value] of Object.entries(obj)) {
            // 跳过包含base64的字段和tts_script字段
            if (key === 'tts_script' || key.includes('base64') || (typeof value === 'string' && value.startsWith('data:image'))) {
                continue;
            }
            result[key] = removeBase64FromObject(value);
        }
        return result;
    };

    return JSON.stringify(removeBase64FromObject(filteredData), null, 2);
});

// 预览卡图
const previewCard = async () => {
    if (!hasValidCardData.value) {
        message.warning(t('cardEditor.panel.pleaseEnterCardNameAndType'));
        return;
    }

    try {
        generating.value = true;
        // 清除防抖定时器，避免重复生成
        clearDebounceTimer();

        // 【移除】手动预览时不显示卡牌形状加载动画
        // imagePreviewLoading.value = true;
        // emit('update-preview-loading', true);
        console.log('🔄 手动预览卡图，不显示特殊加载动画');

        // 【重要】调用统一的autoGeneratePreview，不结束加载动画
        const id = loadId;
        const ok = await autoGeneratePreview();
        if (id !== loadId) return;
        if (ok) emit('show-preview');
        else message.error(t('workspaceMain.editor.previewFailed'));
    } catch (error) {
        console.error('预览卡图失败:', error);
    } finally {
        // 【移除】手动预览时不显示卡牌形状加载动画
        // imagePreviewLoading.value = false;
        // emit('update-preview-loading', false);
        console.log('✅ 手动预览完成');
        generating.value = false;
    }
};

// 导出图片
const exportCard = async () => {
    if (!hasValidCardData.value) {
        message.warning(t('cardEditor.panel.pleaseEnterCardNameAndType'));
        return;
    }

    if (!props.selectedFile || !props.selectedFile.path) {
        message.warning(t('cardEditor.panel.noCardFileSelected'));
        return;
    }

    try {
        exporting.value = true;

        // 获取卡牌文件所在的目录
        const filePath = props.selectedFile.path;
        const parentPath = filePath.substring(0, filePath.lastIndexOf('/'));

        // 使用文件名作为导出的图片文件名，去掉.card扩展名
        const suffix = translationLanguage.value.replace(/[^a-zA-Z0-9_-]/g, '_');
        const cardFileName = (props.selectedFile.label?.replace(/\.card$/, '') || 'untitled') + (suffix ? '-' + suffix : '');

        console.log('使用文件名作为导出文件名:', cardFileName);

        // 使用增强版保存卡牌API，支持双面卡牌和格式选择
        const { saved_files: images } = await CardService.saveCardEnhanced(currentCardData as CardData, cardFileName, {
            watermark: exportMark.value,
            cardLanguage: renderLanguage.value,
            packagePath: activePackagePath.value, cardFilename: currentCardKey.value,
            parentPath,
            format: 'PNG', // 可以改为 'JPG' 如果需要
            quality: 95    // 仅对JPG格式有效
        });

        const savedFiles = [images.front_url, images.back_url].filter(Boolean);
        if (savedFiles.length) exportDialog.value=false;
        // 刷新文件树以显示新生成的图片文件
        emit('refresh-file-tree');

        // 根据保存的文件数量显示不同的成功消息
        if (savedFiles.length === 1) {
            message.success(t('cardEditor.panel.imageExported', { filename: savedFiles[0] }));
        } else if (savedFiles.length === 2) {
            message.success(`双面卡牌导出成功: ${savedFiles.join(', ')}`);
        } else {
            message.warning('未保存任何文件');
        }
    } catch (error) {
        console.error('导出图片失败:', error);
        message.error(`${t('cardEditor.panel.exportImageFailed')}: ${error.message || '未知错误'}`);
    } finally {
        exporting.value = false;
    }
};

const resetForm = () => {
    clearDebounceTimer();

    // 保留共享数据和根级字段
    const hiddenFields = ['id', 'created_at', 'version', 'language', 'deck_options', 'quantity', 'footer_copyright', 'tts_script'];
    const hiddenData = {};
    hiddenFields.forEach(field => {
        if (currentCardData[field] !== undefined) {
            hiddenData[field] = currentCardData[field];
        }
    });

    // 保留背面的基础结构
    const backData = currentCardData.back ? { language: currentCardData.back.language || 'zh' } : undefined;

    // 清空当前数据
    Object.keys(currentCardData).forEach(key => {
        delete currentCardData[key];
    });

    // 重新赋值，保留共享数据
    Object.assign(currentCardData, hiddenData, {
        type: '',
        name: '',
        language: hiddenData.language || 'zh',
        quantity: hiddenData.quantity || 1,
        back: backData
    });

    // 如果是调查员卡，重置属性数组
    if (currentCardData.type === '调查员') {
        currentCardData.attribute = [];
    }

    currentCardType.value = '';
    emit('update-preview-image', '');
    message.info(t('cardEditor.panel.formReset'));
};

// 版本转换功能
const convertToVersion2 = async () => {
    if (!currentCardData.type || !currentCardData.name) {
        message.warning(t('cardEditor.panel.needCardNameAndType'));
        return;
    }

    try {
        converting.value = true;

        // 设置版本为2.0
        currentCardData.version = '2.0';

        // 创建背面数据结构
        if (!currentCardData.back) {
            currentCardData.back = {};
        }

        // 设置背面语言与正面一致
        if (currentCardData.type !== '密钥卡') currentCardData.back.language = currentCardData.language || 'zh';

        // 根据正面类型设置默认背面类型
        const defaultBackConfig = getDefaultBackType(currentCardData.type);
        if (currentCardData.type === '密钥卡') {
            initKeyBack();
        } else if (defaultBackConfig) {
            currentCardData.back.type = defaultBackConfig.type;
            if (defaultBackConfig.type === '遭遇小卡') Object.assign(currentCardData.back, concealedBack(currentCardData.language));

            // 如果需要设置is_back字段
            if (defaultBackConfig.is_back !== undefined) {
                currentCardData.back.is_back = defaultBackConfig.is_back;
            }

            // 如果需要设置location_type字段
            if (defaultBackConfig.location_type !== undefined) {
                currentCardData.back.location_type = defaultBackConfig.location_type;
            }

            console.log(`🔄 版本转换完成，设置背面类型: ${defaultBackConfig.type}, is_back: ${defaultBackConfig.is_back}`);
        } else {
            // 如果没有找到特定配置，使用默认卡背
            currentCardData.back.type = '卡背';
            console.log('🔄 版本转换完成，使用默认卡背');
        }

        // 关闭对话框
        showVersionConvertDialog.value = false;


        // 触发防抖预览更新
        triggerDebouncedPreviewUpdate();

        message.success(t('cardEditor.panel.versionConvertSuccess'));

        // 切换到背面编辑面，让用户可以看到新生成的背面
        currentSide.value = 'back';

    } catch (error) {
        console.error('版本转换失败:', error);
        message.error(t('cardEditor.panel.versionConvertFailed'));
    } finally {
        converting.value = false;
    }
};

// 卡牌所属内容包
const cardRemarks = computed(() => {
    const card = currentCardData as CardData;
    return (currentSide.value === 'back' ? card.back : card)?.requirements || '';
});
const activePackagePath = ref('');
const packageContext = computed(() => activePackagePath.value ? {
    package_path: activePackagePath.value, card_filename: currentCardKey.value
} : undefined);
watch(translationLanguage, () => {
    if (!ready.value) return;
    if (scrollArea.value) scrollArea.value.scrollTop = 0;
    clearDebounceTimer();
    void autoGeneratePreview();
});
watch(activePackagePath, () => { void autoGeneratePreview(); });
const cardPackages = ref<Array<{ path: string; name: string }>>([]);
watch(
    [() => props.selectedFile, () => props.active],
    async ([file, active], _, onCleanup) => {
        cardPackages.value = [];
        activePackagePath.value = '';
        if (props.templateDraft || !active || file?.type !== 'card' || typeof file.path !== 'string') return;
        let stale = false;
        onCleanup(() => { stale = true; });
        try {
            const res = await ContentPackageService.getPackagesForCard(file.path);
            if (!stale) {
                cardPackages.value = res?.packages || [];
                if (cardPackages.value.length === 1) activePackagePath.value = cardPackages.value[0].path;
            }
        } catch {
            // 扩展包信息不可用时仍允许编辑卡牌。
        }
    },
    { immediate: true }
);

// 只暂存成功读入且确实改动过的文件。保留磁盘基线，以便回到该卡时仍能判断修改状态。
watch(() => props.selectedFile, async (file, oldFile) => {
    if (ready.value && oldFile?.type === 'card' && typeof oldFile.path === 'string' &&
        originalCardData.value !== JSON.stringify(currentCardData)) {
        emit('save-to-cache', oldFile.path, { data: currentCardData, original: originalCardData.value });
    }
    ++loadId;
    ++previewId;
    ready.value = false;
    loadFailed.value = false;
    translationLanguage.value = '';
    textKeys.value = {front: '', back: ''};
    currentSide.value = 'front';
    clearFormData();
    emit('update-preview-image', '');
    setLoading(false);
    if (scrollArea.value) scrollArea.value.scrollTop = 0;
    if (file?.type !== 'card') return;
    const id = loadId;
    await nextTick();
    if (id === loadId) await loadCardData();
}, { immediate: true });

// 监听卡牌数据变化，触发防抖预览更新
watch(() => currentCardData, () => {
    // 只在用户编辑时触发防抖更新，避免初始加载时触发
    if (ready.value && !saving.value && props.selectedFile) {
        triggerDebouncedPreviewUpdate();
    }
}, { deep: true });


// 组件挂载时添加键盘事件监听器
onMounted(() => {
    document.addEventListener('keydown', handleKeydown);
});

// 从外部设置当前编辑的面（用于图片预览同步）
const setSideFromExternal = (side: 'front' | 'back') => {
    currentSide.value = side;
    console.log(`🔄 从外部设置编辑器面为: ${side}`);
};

// 【新增】保存所有未保存的文件
const saveAllUnsaved = async (unsavedPaths: string[], cacheMap: Map<string, any>) => {
    if (unsavedPaths.length === 0) {
        message.info(t('cardEditor.panel.noUnsavedFiles'));
        return;
    }

    let successCount = 0;
    let failCount = 0;

    console.log(`💾 开始批量保存 ${unsavedPaths.length} 个文件`);

    for (const filePath of unsavedPaths) {
        try {
            const cachedData = cacheMap.get(filePath)?.data;
            if (!cachedData) {
                console.warn(`⚠️ 文件 ${filePath} 没有暂存数据，跳过`);
                continue;
            }

            // 冻结路径并为本次保存创建快照，避免保存过程被后续修改污染
            const frozenPath = filePath;
            let snapshot: any | null = null;
            try {
                snapshot = JSON.parse(JSON.stringify(cachedData));
            } catch (e) {
                console.error('创建批量保存快照失败:', e);
                failCount++;
                continue;
            }

            // 保存前生成 GMNotes，确保脚本 ID 持久化
            await ensureScriptIdByBackend(snapshot);

            // 在保存前计算并写入内容哈希（排除 content_hash 自身）
            try {
                const hash = await computeCardContentHash(snapshot);
                (snapshot as any).content_hash = hash;
            } catch (e) {
                console.warn('计算卡牌内容哈希失败（批量保存）:', e);
            }

            // 直接保存JSON文件（不需要生成预览）
            const jsonContent = JSON.stringify(snapshot, null, 2);
            await WorkspaceService.saveFileContent(frozenPath, jsonContent);

            // 清除暂存
            emit('clear-cache', frozenPath);

            snapshot = null; // 显式清理，便于 GC

            successCount++;
            console.log(`✅ 保存成功: ${frozenPath}`);
        } catch (error) {
            console.error(`❌ 保存失败: ${filePath}`, error);
            failCount++;
        }
    }

    // 刷新文件树
    emit('refresh-file-tree');

    // 显示保存结果
    if (successCount > 0 && failCount === 0) {
        message.success(t('cardEditor.panel.saveAllSuccess', { count: successCount }));
    } else if (successCount > 0 && failCount > 0) {
        message.warning(t('cardEditor.panel.saveAllPartial', { success: successCount, failed: failCount }));
    } else {
        message.error(t('cardEditor.panel.saveAllFailed'));
    }
};

// 导出方法供父组件调用
defineExpose({
    setSideFromExternal, canFlip,
    saveCard, hasUnsavedChanges, saving, loadFailed,
    saveAllUnsaved,
    loadCardData // 暴露loadCardData方法供父组件调用
});

// 组件卸载时移除键盘事件监听器和清理定时器
onUnmounted(() => {
    ++loadId;
    ++previewId;
    document.removeEventListener('keydown', handleKeydown);
    clearDebounceTimer();
});
</script>

<style scoped>
.form-pane {
    flex: 1;
    min-width: min(320px, 100%);
    width: 100%;
    display: flex;
    flex-direction: column;
    background: var(--bg-2);
    box-sizing: border-box;
    position: relative;
}

.pane-header {
    flex-shrink: 0;
    min-height: var(--pane-header-h);
    box-sizing: border-box;
    display: flex;
    align-items: center;
    padding: 8px var(--sp3);
    gap: 8px;
    flex-wrap: wrap;
    background: var(--bg-3);
    color: var(--fg);
    border-bottom: 1px solid var(--line);
}

.pane-title {
    overflow-wrap: anywhere;
    font-weight: 650;
    font-size: var(--fs-md);
    color: var(--fg);
    display: flex;
    align-items: center;
    gap: var(--sp1);
}

.editor-tools {
    display: flex;
    align-items: center;
    gap: 8px;
}
.editor-tools :deep(.n-button) { height: var(--h-ctl-sm); }
.pane-header:empty { display: none; }
@media (max-width: 1080px) {
    .editor-tools { gap: 5px; }
    .editor-tools .tool-text { display: none; }
    .editor-tools :deep(.n-button) { padding-inline: 7px; }
    .editor-tools :deep(.n-button__icon) { margin-right: 0; }
    .editor-tools .unsaved-indicator {
        width: 7px;
        height: 7px;
        background: var(--amber);
        border-radius: 50%;
        overflow: hidden;
        font-size: 0;
    }
}
.unsaved-indicator {
    color: var(--amber);
    font-size: 12px;
    white-space: nowrap;
    font-weight: 500;
}

.keyboard-shortcut {
    font-size: 12px;
    color: inherit;
    border-color: currentColor;
    background: transparent;
    margin-left: 8px;
}

.form-content {
    flex: 1;
    overflow: auto;
    background: var(--bg-2);
    /* 移动端滚动优化 */
    -webkit-overflow-scrolling: touch;
    /* 确保滚动容器在移动端有正确的高度 */
    height: 0;
}

.empty-state {
    min-height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
}

.form-wrapper {
    max-width: 920px;
    margin: auto;
    padding: 0 clamp(14px, 3cqi, var(--pane-gutter)) 22px;
}



/* JSON模态框样式 */
.json-modal-content {
    display: flex;
    flex-direction: column;
    gap: 16px;
    max-width: 95vw;
    width: auto;
}

.json-display-container {
    border: 1px solid var(--line);
    border-radius: 8px;
    background: var(--bg-3);
    overflow: hidden;
}

.json-code-display {
    width: 100%;
    box-sizing: border-box;
    white-space: pre;
    font-family: 'Courier New', monospace;
    font-size: 13px;
    line-height: 1.4;
    padding: 16px;
    margin: 0;
    background: transparent;
}

.json-actions {
    display: flex;
    justify-content: flex-end;
    padding-top: 12px;
    border-top: 1px solid var(--line);
}


.shared-components > div:has(> .form-card) {
    margin-top: 14px;
}
.form-wrapper :deep(.form-card.n-card) {
    border: 0;
    border-radius: 0;
    padding-bottom: 12px;
    --n-padding-left: 0px !important;
    --n-padding-bottom: 0px !important;
    --n-padding-top: 0px !important;
}
.form-wrapper :deep(.form-card > .n-card-header) {
    padding: 0 0 12px;
    font-size: var(--fs-lg);
}

.form-actions {
    box-sizing: border-box;
    min-height: var(--pane-footer-h);
    flex: none;
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    padding: 6px clamp(14px, 3cqi, var(--pane-gutter));
    background: var(--bg-2);
    border-top: 1px solid var(--line);
}
.form-pane { container-type: inline-size; }
@container (max-width: 560px) {
    .keyboard-shortcut { display: none; }
    .form-actions { gap: 5px; padding: 8px; }
    .form-actions :deep(.n-button) { padding-inline: 9px; font-size: 13px; }
}

.welcome-guide {
    width: min(260px, 85%); text-align: center; display: grid; gap: 12px;
    justify-items: center; padding: 26px 0;
}
.welcome-guide .studio-mark { width: 68px; height: 68px; margin-bottom: 10px; }
.welcome-guide h2 { font-size: 20px; }
.welcome-guide p { color: var(--fg-3); margin: 0 0 12px; }

@media (max-width: 480px) {
    .form-pane {
        min-width: 100%;
        width: 100%;
        height: 100%;
        /* 确保移动端占满视口高度 */
        display: flex;
        flex-direction: column;
    }

    .pane-header {
        padding: 8px 12px;
        min-width: auto;
        width: 100%;
        box-sizing: border-box;
        flex-shrink: 0;
        /* 防止头部被压缩 */
    }

    .pane-title {
        font-size: 16px;
    }

    /* 优化移动端滚动容器 */
    .form-content {
        height: 0;
        /* 让flex子元素正确计算高度 */
        flex: 1;
        overflow-y: auto;
        /* 只允许垂直滚动 */
        -webkit-overflow-scrolling: touch;
        /* iOS平滑滚动 */
    }

    .form-wrapper {
        padding: 16px 12px;
        /* 移动端减少内边距 */
        min-height: min-content;
        /* 确保内容能完整显示 */
    }

    /* 模态框移动端适配 */
    .json-modal-content {
        max-width: 95vw;
        width: auto;
    }

}
</style>
