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
                <div class="language-info">
                  <h3 class="language-name">{{ language.label }}</h3>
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
import { interfaceLanguages as languageOptions, setLanguage } from '@/locales';
import { ref, computed, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import {
  LanguageOutline,
  CheckmarkCircle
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

const selectedLanguage = ref<string>(locale.value);


// 选择语言
const selectLanguage = (languageKey: string) => {
  selectedLanguage.value = languageKey;
  setLanguage(languageKey);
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
.language-welcome-content { color: var(--fg); text-align: center; padding: 4px 0; max-height: 78dvh; overflow-y: auto; }
.welcome-title { font-size: 21px; margin-top: 8px; }
.welcome-subtitle { color: var(--fg-3); margin: 6px 0; }
.language-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(144px, 1fr)); gap: 10px; margin: 24px 0; }
.language-option { text-align: left; padding: 12px 16px; border: 1px solid var(--line); border-radius: 10px; }
.language-option:hover, .selected { border-color: var(--blue-line); background: var(--blue-bg); }
.language-card { display: flex; align-items: center; gap: 14px; }
.language-name { font-size: 15px; margin: 0; }
.language-check { margin-left: auto; }
.confirm-btn { width: 100%; }
</style>
