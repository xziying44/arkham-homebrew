<template>
  <div class="workspace-container">
    <!-- 左侧侧边导航栏 -->
    <WorkspaceSidebar
      v-model:collapsed="collapsed"
      :files-open="activeTab === 'workspace' && panels.fileTree"
      :active-item="activeTab"
      @item-select="handleTabSelect"
      @go-back="goBack"
    />

    <!-- 右侧：全局顶栏 + 主内容 -->
    <div class="workspace-column">
      <header class="workspace-topbar">
        <div class="topbar-left">
          <button class="topbar-back" :title="t('workspace.sidebar.backToHome')" @click="goBack">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z"/>
            </svg>
          </button>
          <nav class="topbar-crumbs">
            <span class="crumb-current" :title="projectPath || projectName">{{ activeLabel }}</span>
            <template v-if="activeTab === 'workspace' && currentFile">
              <span class="crumb-sep">/</span>
              <span class="crumb-file" :title="currentFile">{{ currentFile }}</span>
            </template>
          </nav>
        </div>
        <div class="topbar-right">
          <div id="workspace-card-actions" v-show="activeTab === 'workspace'"></div>
          <!-- 面板开关：只有工作区页需要，且移动端以弹层显示 -->
          <template v-if="activeTab === 'workspace'">
            <button class="topbar-icon panel-toggle" :aria-pressed="panels.fileTree" :class="{ 'is-on': panels.fileTree }"
              :title="panels.fileTree ? t('workspace.topbar.hideTree') : t('workspace.topbar.showTree')"
              @click="togglePanel('fileTree')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="4" width="18" height="16" rx="2"/>
                <line x1="9" y1="4" x2="9" y2="20"/>
              </svg>
            </button>
            <button class="topbar-icon panel-toggle" :aria-pressed="panels.preview" :class="{ 'is-on': panels.preview }"
              :title="panels.preview ? t('workspace.topbar.hidePreview') : t('workspace.topbar.showPreview')"
              @click="togglePanel('preview')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="4" width="18" height="16" rx="2"/>
                <rect x="7" y="7" width="10" height="10" rx="1" fill="currentColor" stroke="none"/>
              </svg>
            </button>
          </template>
          <button class="topbar-icon" :title="isDark ? t('workspace.topbar.toLight') : t('workspace.topbar.toDark')"
            @click="$emit('toggle-theme')">
            <svg v-if="isDark" width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 18a6 6 0 1 1 0-12 6 6 0 0 1 0 12zm0-16a1 1 0 0 1 1 1v2a1 1 0 1 1-2 0V3a1 1 0 0 1 1-1zm0 18a1 1 0 0 1 1 1v2a1 1 0 1 1-2 0v-2a1 1 0 0 1 1-1zM2 12a1 1 0 0 1 1-1h2a1 1 0 1 1 0 2H3a1 1 0 0 1-1-1zm17 0a1 1 0 0 1 1-1h2a1 1 0 1 1 0 2h-2a1 1 0 0 1-1-1zM4.2 4.2a1 1 0 0 1 1.4 0l1.4 1.4a1 1 0 1 1-1.4 1.4L4.2 5.6a1 1 0 0 1 0-1.4zm12.8 12.8a1 1 0 0 1 1.4 0l1.4 1.4a1 1 0 0 1-1.4 1.4l-1.4-1.4a1 1 0 0 1 0-1.4zm2.8-12.8a1 1 0 0 1 0 1.4l-1.4 1.4a1 1 0 1 1-1.4-1.4l1.4-1.4a1 1 0 0 1 1.4 0zM7 17.6a1 1 0 0 1 0 1.4l-1.4 1.4a1 1 0 0 1-1.4-1.4l1.4-1.4a1 1 0 0 1 1.4 0z"/>
            </svg>
            <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>
            </svg>
          </button>
        </div>
      </header>

      <div class="workspace-main">
        <WorkspaceMain v-show="activeTab === 'workspace'" ref="mainRef"
          v-model:collapsed="collapsed"
          :active="activeTab === 'workspace'"
          :mode="mode"
          :project-path="projectPath"
          :project-name="projectName"
          :pending-open-card="pendingOpenCard"
          @go-back="emit('navigate-to-home')"
          @update-current-file="currentFile = $event"
          @update-panels="panels = $event"
        />
        <component v-if="activeTab !== 'workspace'" :is="currentComponent"
          :mode="mode" :project-path="projectPath" :project-name="projectName"
          @go-back="goBack" @open-card="handleOpenCard" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, markRaw, defineAsyncComponent, watch } from 'vue';
import { readPosition, remember } from '@/utils/workspaceSession';
import { useI18n } from 'vue-i18n';
import WorkspaceSidebar from '@/components/WorkspaceSidebar.vue';
import WorkspaceMain from './workspace/WorkspaceMain.vue';
const DeckBuilder = defineAsyncComponent(() => import('./workspace/DeckBuilder.vue'));
const ContentPackageManager = defineAsyncComponent(() => import('./workspace/TTSItems.vue'));
const Settings = defineAsyncComponent(() => import('./workspace/Settings.vue'));
const About = defineAsyncComponent(() => import('./workspace/About.vue'));
const LanguageConfig = defineAsyncComponent(() => import('./workspace/LanguageConfig.vue'));

// 国际化
const { t } = useI18n();

// Props
const props = defineProps<{
  mode: 'file' | 'folder';
  projectPath?: string;
  projectName?: string;
  isDark?: boolean;
}>();

// Emits
const emit = defineEmits<{
  'navigate-to-home': [];
  'toggle-theme': [];
}>();

// 顶栏面包屑：当前分区名称
const NAV_LABELS: Record<string, string> = {
  'workspace': 'workspace.sidebar.navItems.workspace',
  'deck-builder': 'workspace.sidebar.navItems.deckBuilder',
  'content-package': 'workspace.sidebar.navItems.contentPackage',
  'language-config': 'workspace.sidebar.navItems.languageConfig',
  'settings': 'workspace.sidebar.navItems.settings',
  'about': 'workspace.sidebar.navItems.about',
};
const isDark = computed(() => props.isDark === true);

// 当前活跃的标签页，默认显示工作区主页面
const activeTab = ref(readPosition()?.section || 'workspace');
watch(activeTab, section => remember({ section }), { flush: 'sync' });

const activeLabel = computed(() => t(NAV_LABELS[activeTab.value] || NAV_LABELS.workspace));

// 当前正在编辑的文件（由 WorkspaceMain 冒泡上来）
const currentFile = ref('');

// 工作区面板开关：状态由 WorkspaceMain 广播，操作通过 ref 调回去
const collapsed = ref(localStorage.getItem('arkham-app-rail-collapsed') === '1');
watch(collapsed, value => localStorage.setItem('arkham-app-rail-collapsed', value ? '1' : '0'));
const mainRef = ref<any>(null);
const panels = ref({ fileTree: true, preview: true });

const togglePanel = (which: 'fileTree' | 'preview') => {
  if (which === 'fileTree') mainRef.value?.toggleFileTree?.();
  else mainRef.value?.toggleImagePreview?.();
};

// 待打开的卡牌（用于从内容包 tab 跳转到卡牌编辑页）
const pendingOpenCard = ref<string | null>(null);

// 处理内容包里的卡牌点击：切到工作区并让 WorkspaceMain 选中该卡
const handleOpenCard = (filename: string) => {
  if (!filename) return;
  pendingOpenCard.value = filename;
  activeTab.value = 'workspace';
};

// 组件映射
const componentMap = {
  'workspace': markRaw(WorkspaceMain),
  'deck-builder': markRaw(DeckBuilder),
  'content-package': markRaw(ContentPackageManager),
  'language-config': markRaw(LanguageConfig),
  'settings': markRaw(Settings),
  'about': markRaw(About)
};

// 当前组件
const currentComponent = computed(() => {
  return componentMap[activeTab.value as keyof typeof componentMap] || WorkspaceMain;
});

// 处理标签页切换
const handleTabSelect = (key: string) => {
  if (key !== 'workspace') {
    pendingOpenCard.value = null;
  }
  activeTab.value = key;
};

// 返回首页
const goBack = () => mainRef.value?.requestExit();
</script>

<style scoped>
.workspace-container {
  display: flex;
  height: 100%;
  width: 100vw;
  overflow: hidden;
  background: var(--bg);
}

.workspace-column {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

/* ===== 全局顶栏（mc-i10n 的 topbar 模式） ===== */
.workspace-topbar {
  flex: 0 0 var(--topbar-h);
  height: var(--topbar-h);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp3);
  padding: 0 var(--sp4) 0 var(--pane-gutter);
  background: var(--bg-2);
  border-bottom: 1px solid var(--line);
  box-sizing: border-box;
}

.topbar-back { flex: none; }
.topbar-left {
  display: flex;
  align-items: center;
  gap: var(--sp3);
  min-width: 0;
}

.topbar-back,
.topbar-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: var(--h-ctl-sm);
  height: var(--h-ctl-sm);
  border-radius: var(--r);
  border: 1px solid var(--line-2);
  background: transparent;
  color: var(--fg-2);
  cursor: pointer;
  transition: background var(--dur) var(--ease), color var(--dur) var(--ease),
    border-color var(--dur) var(--ease);
}

.topbar-icon.is-on {
  background: var(--blue-bg);
  border-color: var(--blue-line);
  color: var(--blue);
}

#workspace-card-actions { display: flex; align-items: center; gap: var(--sp2); }
#workspace-card-actions:empty { display: none; }
.topbar-right {
  flex: none;
  display: flex;
  align-items: center;
  gap: var(--sp2);
}

.topbar-back:hover,
.topbar-icon:hover {
  background: var(--bg-3);
  border-color: var(--blue);
  color: var(--fg);
}

.topbar-crumbs {
  display: flex;
  align-items: center;
  gap: var(--sp2);
  min-width: 0;
  font-size: var(--fs-sm);
}

.crumb-sep {
  color: var(--fg-3);
}

.crumb-current {
  color: var(--fg);
  font-weight: 650;
  white-space: nowrap;
}

.crumb-file {
  color: var(--fg-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 32vw;
}

.workspace-main {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

@media (max-width: 768px) {
  .workspace-container {
    flex-direction: column;
    height: 100%;
    width: 100vw;
    overflow: hidden;
    position: relative;
  }

  /* 移动端保留顶栏：返回 + 当前文件 + 主题切换，底部导航仍负责分区切换 */
  .workspace-topbar {
    flex-basis: 48px;
    height: 48px;
    padding: 0 var(--sp3);
  }

  .topbar-right, #workspace-card-actions, .topbar-left { gap: 5px; }
  .topbar-crumbs:has(.crumb-file) .crumb-current { display: none; }
  .crumb-sep {
    display: none;
  }

  .crumb-file {
    max-width: 46vw;
  }



  .workspace-main {
    flex: 1;

    min-height: 0;
    width: 100%;
    -webkit-overflow-scrolling: touch; /* iOS平滑滚动优化 */
  }
}
@media (min-width:769px) { .topbar-back { display:none; } }
</style>
