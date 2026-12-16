<template>
  <aside class="workspace-sidebar" :class="{ collapsed, docked: filesOpen }"
    :style="{ '--dock-width': dockWidth + 'px' }">
    <div class="sidebar-header studio-rail">
      <span class="studio-mark" aria-hidden="true"></span>
      <strong>{{ t('home.brand') }}<small>Arkham Horror</small></strong>
    </div>
    <button class="collapse-btn studio-rail" :aria-expanded="!collapsed" :title="t(collapsed ? 'home.expand' : 'home.collapse')"
      @click="collapsed = !collapsed">
      <n-icon :component="collapsed ? ChevronForwardOutline : ChevronBackOutline" />
    </button>
    <nav class="studio-rail" :aria-label="t('workspace.sidebar.title')">
      <button v-for="item in items" :key="item.key" class="nav-item"
        :title="item.label" :aria-label="item.label" :aria-current="activeItem === item.key ? 'page' : undefined"
        @click="emit('item-select', item.key)">
        <n-icon size="19" :component="item.icon" />
        <span>{{ item.label }}</span>
      </button>
    </nav>
    <div id="workspace-file-dock" v-show="filesOpen && !collapsed"></div>
    <ResizeSplitter v-if="filesOpen && !collapsed" class="dock-resize"
      :title="t('workspaceMain.fileTree.adjustWidth')" :size="dockWidth" :min="240" :max="maxWidth"
      @resize="preferredWidth = $event" @reset="preferredWidth = 0" />
    <footer class="studio-rail">
      <button class="nav-item home" :title="t('workspace.sidebar.backToHome')" @click="emit('go-back')">
        <n-icon size="19" :component="HomeOutline" />
        <span>{{ t('workspace.sidebar.backToHome') }}</span>
      </button>
    </footer>
  </aside>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  AlbumsOutline, CubeOutline, LanguageOutline, SettingsOutline, InformationCircleOutline,
  ChevronForwardOutline, ChevronBackOutline, HomeOutline
} from '@vicons/ionicons5'

import ResizeSplitter from './ResizeSplitter.vue'

defineProps<{ activeItem: string; filesOpen: boolean }>()
const collapsed = defineModel<boolean>('collapsed', { required: true })
const emit = defineEmits<{ 'item-select': [key: string]; 'go-back': [] }>()
const { t } = useI18n()
const widthKey = 'arkham-app-dock-width'
const preferredWidth = ref(Number(localStorage.getItem(widthKey)) || 0)
watch(preferredWidth, value => localStorage.setItem(widthKey, String(value)))
const viewport = ref(window.innerWidth)
function onResize() { viewport.value = window.innerWidth }
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))
const maxWidth = computed(() => Math.max(240, Math.min(480, Math.floor(viewport.value * .32))))
const dockWidth = computed(() => Math.min(maxWidth.value, Math.max(240,
  preferredWidth.value || Math.min(320, Math.round(viewport.value * .19)))))
const items = computed(() => [
  { key: 'workspace', label: t('workspace.sidebar.navItems.workspace'), icon: AlbumsOutline },
  { key: 'content-package', label: t('workspace.sidebar.navItems.contentPackage'), icon: CubeOutline },
  { key: 'language-config', label: t('workspace.sidebar.navItems.languageConfig'), icon: LanguageOutline },
  { key: 'settings', label: t('workspace.sidebar.navItems.settings'), icon: SettingsOutline },
  { key: 'about', label: t('workspace.sidebar.navItems.about'), icon: InformationCircleOutline }
])
</script>

<style scoped>
.workspace-sidebar {
  display: flex; flex-direction: column; position: relative; flex: 0 0 var(--rail-w);
  background: var(--bg-2); min-width: 0; min-height: 0; box-sizing: border-box; border-right: 1px solid var(--line);
}
.sidebar-header, nav, footer { background: var(--rail-bg); }
nav { border-bottom: 1px solid var(--line); }
footer { border-top: 1px solid var(--line); display: flex; flex-direction: column; }
#workspace-file-dock { flex: 1; min-height: 0; overflow: hidden; }
.dock-resize { position: absolute; top: var(--topbar-h); bottom: 0; right: -3px; z-index: 4; }
@media (min-width: 769px) {
  .docked:not(.collapsed) { flex-basis: var(--dock-width); }
  .docked:not(.collapsed) nav { flex: none; padding: 8px 10px; }
  .docked:not(.collapsed) .nav-item { min-height: 32px; padding: 5px 10px; margin-bottom: 1px; }
  .docked:not(.collapsed) .home { margin: 6px 10px; }
  .docked:not(.collapsed) .nav-item:nth-child(4) { margin-top: 9px; }
  .docked:not(.collapsed) .nav-item:nth-child(4)::before { inset-block-start: -5px; }
  .docked:not(.collapsed) .collapse-btn { top: calc(var(--topbar-h) + 14px); }
}
@media (min-width: 769px) and (max-height: 760px) {
  .docked:not(.collapsed) nav { display: grid; grid-template-columns: repeat(5, 1fr); padding: 6px 10px; }
  .docked:not(.collapsed) nav .nav-item:nth-child(4),
  .docked:not(.collapsed) nav .nav-item { justify-content: center; margin: 0; padding: 0; }
  .docked:not(.collapsed) nav span, .docked:not(.collapsed) nav .nav-item::before { display: none; }
  .docked:not(.collapsed) .collapse-btn { top: calc(var(--topbar-h) + 11px); }
}
.sidebar-header {
  display: flex; align-items: center; gap: 10px; padding: 0 16px;
  flex: 0 0 var(--topbar-h); box-sizing: border-box; border-bottom: 1px solid var(--line);
  font-size: 16px;
}
.sidebar-header strong { line-height:1.25; }
.sidebar-header small { display:block; font-size:12px; font-weight:500; color:var(--rail-accent); letter-spacing:.04em; margin-top:3px; }
.collapse-btn {
  position: absolute; top: calc(var(--topbar-h) + 23px); right: -11px; z-index: 5;
  background: var(--bg-2); border: 1px solid var(--line-2); color: var(--fg-2);
  border-radius: 50%; width: 22px; height: 22px; display: grid; place-items: center;
}
nav { flex: 1; overflow: auto; padding: 14px 10px; }
.nav-item {
  display: flex; align-items: center; gap: 12px; text-align: left; width: 100%;
  min-height: 38px; padding: 8px 12px; margin-bottom: 4px; border-radius: var(--r); color: var(--fg-2);
}
.home { margin: 12px 10px; width: auto; }
.nav-item:hover, .collapse-btn:hover { background: var(--bg-3); color: var(--blue); }
.nav-item[aria-current] { color: var(--blue); background: var(--blue-bg); font-weight: 600; }
@media (min-width: 769px) {
  .nav-item:nth-child(4) { margin-top:16px; position:relative; }
  .nav-item:nth-child(4)::before { content:""; position:absolute; inset:-9px 8px auto; border-top:1px solid var(--line); }
  .collapsed { flex-basis: var(--rail-mini); }
  .collapsed .sidebar-header { padding: 0; justify-content: center; }
  .collapsed strong, .collapsed button span { display: none; }
  .collapsed .nav-item { justify-content: center; }
}
@media (max-width: 768px) {
  .workspace-sidebar { order: 1; flex: none; border-top: 1px solid var(--line); padding-bottom: env(safe-area-inset-bottom); }
  #workspace-file-dock, .dock-resize, footer, .sidebar-header, .collapse-btn { display: none; }
  nav { display: grid; grid-template-columns: repeat(5, minmax(0,1fr)); padding: 4px; }
  .nav-item { flex-direction: column; padding: 6px 0; margin: 0; gap: 4px; font-size: 11px; }
  .nav-item[aria-current] { box-shadow: inset 0 2px var(--rail-accent); }
  .nav-item span { text-overflow: ellipsis; white-space: nowrap; overflow: hidden; max-width: 100%; }
}
</style>
