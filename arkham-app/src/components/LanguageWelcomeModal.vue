<template>
  <n-modal
    v-model:show="showLanguageModal"
    :mask-closable="false"
    :closable="false"
    :auto-focus="false"
    :block-scroll="true"
    transform-origin="center"
    preset="card"
    class="language-welcome-modal"
    :style="{ 
      maxWidth: '460px',
      width: '90vw',
      margin: '0 auto'
    }"
  >
    <template #default>
      <div class="language-welcome-content">
        <!-- 欢迎图标和标题 - 固定在顶部 -->
        <div class="welcome-header">
          <div class="welcome-icon">
            <n-icon size="36" :component="LanguageOutline" color="var(--blue)" />
          </div>
          <h2 class="welcome-title">{{ $t('languageWelcome.title') }}</h2>
          <p class="welcome-subtitle">{{ $t('languageWelcome.subtitle') }}</p>
        </div>

        <!-- 语言选择区域 - 可滚动 -->
        <div class="language-selection-area">
          <div class="language-grid">
            <button
              v-for="language in languageOptions"
              :key="language.key"
              class="language-option"
              :class="{ 'selected': selectedLanguage === language.key }"
              :aria-pressed="selectedLanguage === language.key" @click="selectLanguage(language.key)"
            >
              <div class="language-card">
                <div class="language-flag">
                  <n-icon size="32" :component="language.icon" />
                </div>
                <div class="language-info">
                  <h3 class="language-name">{{ language.label }}</h3>
                  <p class="language-native">{{ language.nativeName }}</p>
                </div>
                <div class="language-check" v-if="selectedLanguage === language.key">
                  <n-icon size="20" :component="CheckmarkCircle" color="var(--blue)" />
                </div>
              </div>
            </button>
          </div>
        </div>

        <!-- 确认按钮 - 固定在底部 -->
        <div class="welcome-actions">
          <n-button
            type="primary"
            size="large"
            :disabled="!selectedLanguage"
            @click="confirmLanguage"
            class="confirm-btn"
          >
            <template #icon>
              <n-icon :component="CheckmarkCircle" />
            </template>
            {{ $t('languageWelcome.confirm') }}
          </n-button>
        </div>
      </div>
    </template>
  </n-modal>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import {
  LanguageOutline,
  CheckmarkCircle,
  GlobeOutline,
  LanguageSharp
} from '@vicons/ionicons5';


// Props 和 Emits
const props = defineProps<{
  show: boolean;
}>();

const emit = defineEmits<{
  'update:show': [value: boolean];
  'language-selected': [language: string];
}>();

// 国际化
const { locale } = useI18n();


// 组件状态
const showLanguageModal = computed({
  get: () => props.show,
  set: (value) => emit('update:show', value)
});

const selectedLanguage = ref<string>('');


// 语言选项配置
const languageOptions = [
  {
    key: 'zh',
    label: '中文',
    nativeName: '简体中文',
    icon: LanguageSharp
  },
  {
    key: 'en',
    label: 'English',
    nativeName: 'English',
    icon: GlobeOutline
  }
];

// 选择语言
const selectLanguage = (languageKey: string) => {
  selectedLanguage.value = languageKey;
};

const confirmLanguage = () => {
  if (!selectedLanguage.value) return
  emit('language-selected', selectedLanguage.value)
  showLanguageModal.value = false
}

// 监听弹窗显示状态，重置选择
watch(() => props.show, (newShow) => {
  if (newShow) {
    // 获取当前语言作为默认选择
    selectedLanguage.value = locale.value;
  }
});
</script>

<style scoped>
.language-welcome-content { color: var(--fg); text-align: center; padding: 12px 0; }
.welcome-title { font-size: 21px; margin-top: 8px; }
.welcome-subtitle, .language-native { color: var(--fg-3); margin: 6px 0; }
.language-grid { display: grid; gap: 10px; margin: 24px 0; }
.language-option { text-align: left; padding: 12px 16px; border: 1px solid var(--line); border-radius: 10px; }
.language-option:hover, .selected { border-color: var(--blue-line); background: var(--blue-bg); }
.language-card { display: flex; align-items: center; gap: 14px; }
.language-flag { color: var(--blue); }
.language-name { font-size: 16px; }
.language-native { margin: 2px 0 0; font-size: 13px; }
.language-check { margin-left: auto; }
.confirm-btn { width: 100%; }
</style>
