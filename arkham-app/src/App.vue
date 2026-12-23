<script setup lang="ts">
import { ref, shallowRef, computed, watch, defineAsyncComponent, onUnmounted } from 'vue';
import { NConfigProvider, NGlobalStyle, NMessageProvider, darkTheme, zhCN, dateZhCN, zhTW, dateZhTW, enUS, dateEnUS, jaJP, dateJaJP, ruRU, dateRuRU, plPL, datePlPL } from 'naive-ui';
import { useI18n } from 'vue-i18n';
import type { GlobalTheme, GlobalThemeOverrides } from 'naive-ui';
import HomePage from './pages/HomePage.vue';
import { DirectoryService } from '@/api/directory-service';
import { ConfigService } from '@/api';
import { setLanguage } from '@/locales';
import { matchesWorkspace, readPosition, startSession } from '@/utils/workspaceSession';
const componentLocales = {
  zh: [zhCN, dateZhCN], 'zh-CHT': [zhTW, dateZhTW], en: [enUS, dateEnUS],
  ja: [jaJP, dateJaJP], ru: [ruRU, dateRuRU], pl: [plPL, datePlPL],
} as const;
const activeLocale = computed(() => componentLocales[locale.value as keyof typeof componentLocales] ?? componentLocales.zh);
const WorkspacePage = defineAsyncComponent(() => import("./pages/WorkspacePage.vue"));

// 主题状态：优先读本地记录，其次跟随系统（参考 mc-i10n 的双主题）
const THEME_KEY = 'arkham-app-theme';
const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
function readTheme() {
  try {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === 'light' || saved === 'dark') return saved === 'dark';
  } catch { /* 存储不可用时跟随系统 */ }
  return systemTheme.matches;
}
const isDark = ref(readTheme());
const theme = computed<GlobalTheme | null>(() => isDark.value ? darkTheme : null);
function toggleTheme() {
  isDark.value = !isDark.value;
  try { localStorage.setItem(THEME_KEY, isDark.value ? 'dark' : 'light'); }
  catch { /* 本次会话仍可切换 */ }
}
function refreshTheme(event: StorageEvent | MediaQueryListEvent) {
  if ('key' in event && event.key !== null && event.key !== THEME_KEY) return;
  isDark.value = readTheme();
}
window.addEventListener('storage', refreshTheme);
systemTheme.addEventListener('change', refreshTheme);
onUnmounted(() => {
  window.removeEventListener('storage', refreshTheme);
  systemTheme.removeEventListener('change', refreshTheme);
});
const { locale } = useI18n();
// Naive UI 会对传入的颜色计算透明度，读取实际色值而非 CSS var() 表达式。
const overrides = shallowRef<GlobalThemeOverrides>();
watch(isDark, dark => {
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  const css = getComputedStyle(document.documentElement);
  const color = (name: string) => css.getPropertyValue('--' + name).trim();
  overrides.value = { common: {
    fontFamily: color('font'), borderRadius: color('r'), borderRadiusSmall: color('r-sm'),
    primaryColor: color('blue'), primaryColorHover: color('action-hover'),
    primaryColorPressed: color('action-pressed'), primaryColorSuppl: color('blue'),
    bodyColor: color('bg'), cardColor: color('bg-2'), modalColor: color('bg-2'),
    popoverColor: color('bg-2'), hoverColor: color('bg-3'), dividerColor: color('line'),
    borderColor: color('line-2'), textColor1: color('fg'), textColor2: color('fg-2'),
    textColor3: color('fg-3'), placeholderColor: color('fg-3'), iconColor: color('fg-3'),
    inputColor: color('bg-3'), inputColorDisabled: color('bg-4'), actionColor: color('bg-3'),
    tabColor: color('bg-3'), tableColor: color('bg-2'), tableHeaderColor: color('bg-3'),
    tableColorHover: color('blue-bg'), tableColorStriped: color('bg-3'),
    buttonColor2: color('bg-3'), buttonColor2Hover: color('bg-4'), buttonColor2Pressed: color('blue-bg')
  }, Button: {
    colorPrimary: color('action'), colorHoverPrimary: color('action-hover'),
    colorPressedPrimary: color('action-pressed'), colorFocusPrimary: color('action-hover'),
    textColorPrimary: color('on-action'), textColorHoverPrimary: color('on-action'),
    textColorFocusPrimary: color('on-action'), textColorPressedPrimary: color('on-action'),
    borderPrimary: '1px solid transparent', borderHoverPrimary: '1px solid transparent',
    borderFocusPrimary: '1px solid transparent', borderPressedPrimary: '1px solid transparent'
  } };
}, { immediate: true, flush: 'sync' });

// ========== 页面路由状态 ==========
const currentPage = ref<'home' | 'workspace'>('home');

// 工作区页面参数
interface WorkspaceParams {
  mode: 'file' | 'folder';
  projectPath: string;
  projectName: string;
}

const workspaceParams = ref<WorkspaceParams>({
  mode: 'file',
  projectPath: '',
  projectName: ''
});

// 导航到工作区
const navigateToWorkspace = (params: WorkspaceParams) => {
  startSession(params.projectPath);
  workspaceParams.value = params;
  currentPage.value = 'workspace';
};

// 返回首页
const navigateToHome = () => {
  startSession('');
  currentPage.value = 'home';
};

const previous = readPosition();
const restoring = ref(!!previous);
async function restoreWorkspace(path: string) {
  try {
    const status = await DirectoryService.getServiceStatus();
    if (!status.has_workspace || !matchesWorkspace(path, status.workspace_path)) {
      startSession('');
      return;
    }
    const config = await ConfigService.getConfig().catch(() => null);
    if (config?.language) setLanguage(config.language);
    workspaceParams.value = {mode: 'folder', projectPath: path,
      projectName: path.split(/[/\\]/).filter(Boolean).pop() || path};
    currentPage.value = 'workspace';
  } catch {
    // 暂时离线时保留恢复记录，首页仍能重连。
  } finally {
    restoring.value = false;
  }
}
if (previous) void restoreWorkspace(previous.path);
</script>

<template>
  <n-config-provider :theme="theme" :theme-overrides="overrides"
    :locale="activeLocale[0]" :date-locale="activeLocale[1]" >
    <n-global-style />
    <n-message-provider>
      <!-- 首页 -->
      <HomePage 
        v-if="!restoring && currentPage === 'home'"
        :is-dark="isDark" 
        @toggle-theme="toggleTheme"
        @navigate-to-workspace="navigateToWorkspace"
      />
      
      <!-- 工作区页面 -->
      <WorkspacePage
        v-else-if="currentPage === 'workspace'"
        :mode="workspaceParams.mode"
        :project-path="workspaceParams.projectPath"
        :project-name="workspaceParams.projectName"
        :is-dark="isDark"
        @toggle-theme="toggleTheme"
        @navigate-to-home="navigateToHome"
      />
    </n-message-provider>
  </n-config-provider>
</template>

<style>
/* ================= 全局样式重置 ================= */
/* 
  从根源上禁止页面滚动，这是桌面端应用的关键。
  内容滚动应在各自的容器内处理。
*/
html, body, #app {
  height: 100%;
  width: 100%;
  margin: 0;
  padding: 0;
  overflow: hidden; /* 核心：禁止任何滚动 */
  font-family: var(--font);
}
</style>
