<template>
  <div class="portal">
    <header class="portal-bar">
      <span class="studio-mark" aria-hidden="true"></span>
      <span class="portal-brand">{{ t('home.brand') }}</span>
      <span class="service" :class="{ online }" role="status">
        {{ t(online ? 'home.serviceStatus.connected' : 'home.serviceStatus.disconnected') }}
      </span>
      <n-dropdown :options="languages" @select="changeLanguage($event)" trigger="click">
        <button class="tool-button language" :disabled="savingLanguage">
          <n-icon :component="LanguageOutline" size="18" />
          {{ languages.find(item => item.key === locale)?.label }}
        </button>
      </n-dropdown>
      <button class="tool-button" :aria-label="t(isDark ? 'workspace.topbar.toLight' : 'workspace.topbar.toDark')" :title="t(isDark ? 'workspace.topbar.toLight' : 'workspace.topbar.toDark')"
        @click="emit('toggle-theme')">
        <n-icon :component="isDark ? SunnyOutline : MoonOutline" size="18" />
      </button>
    </header>
    <main class="portal-main">
      <section class="portal-cover">
        <!-- https://cdn.svc.asmodee.net/production-fantasyflightgames/uploads/image-converter/2026/09/FFG_AHC100_Hero-Slider.webp -->
        <img class="portal-art" src="../assets/ffg-ahc100.webp" alt="" width="1920" height="1080" fetchpriority="high" />
        <p class="portal-series">Arkham Horror: The Card Game</p>
        <h1>{{ t('home.title') }}</h1>
        <p class="portal-note">{{ t('home.actions.openProjectDesc') }}</p>
        <button class="portal-action" @click="openProject()" :disabled="busy || !online">
          <n-icon size="21" :component="FolderOpenOutline" />
          {{ t(selecting ? 'home.actions.selecting' : 'home.actions.openProject') }}
        </button>
        <a class="portal-source" target="_blank" rel="noopener noreferrer"
          href="https://www.fantasyflightgames.com/productline/arkham-horror-the-card-game/">
          {{ t('home.artwork') }} · Fantasy Flight Games ↗
        </a>
      </section>
      <section class="portal-panel">
        <button v-if="currentProject && !recent.some(dir => dir.path === currentProject?.path)"
          class="resume" :title="currentProject.path" :disabled="busy" @click="openProject(currentProject)">
          {{ t('home.resume', { name: currentProject.name }) }}
        </button>
        <div class="portal-heading">
          <h2>{{ t('home.recentProjects.title') }}</h2>
          <n-popconfirm v-if="recent.length" @positive-click="clearRecent()">
            <template #trigger>
              <button class="clear" :disabled="busy || !online">
                <n-icon :component="TrashOutline" />{{ t('home.recentProjects.clearRecords') }}
              </button>
            </template>
            {{ t('home.confirmClear') }}
          </n-popconfirm>
        </div>
        <div class="recent-list portal-grid" aria-live="polite">
          <div class="empty" v-if="loading"><n-spin size="small" />{{ t('home.recentProjects.loading') }}</div>
          <div class="empty" v-else-if="!online || loadFailed">
            <n-icon size="32" :component="CloudOfflineOutline" />
            {{ t(online ? 'common.messages.operationFailed' : 'home.messages.serviceOffline') }}
            <button class="retry" @click="refresh(true)">{{ t('home.retry') }}</button>
          </div>
          <div v-else-if="!recent.length" class="empty">
            <n-icon size="38" :component="AlbumsOutline" />
            {{ t('home.recentProjects.emptyState') }}
          </div>
          <div v-else class="recent-row portal-tile" v-for="dir in recent" :key="dir.path">
            <button class="recent-open" :title="dir.path" @click="openProject(dir)" :disabled="busy">
              <span class="portal-glyph"><n-icon size="23" :component="FolderOutline" /></span>
              <span class="info">
                <strong>{{ dir.name }}</strong>
                <span>{{ dir.path }}</span>
                <time>{{ dir.formatted_time }}</time>
                <span class="recent-card" v-if="lastCard(dir.path)">{{ t('home.lastCard', { name: lastCard(dir.path) }) }}</span>
              </span>
            </button>
            <button class="remove" :title="t('home.remove', {name: dir.name})"
              :disabled="busy" @click="clearRecent(dir.path)">
              <n-icon size="17" :component="CloseOutline" />
            </button>
          </div>
        </div>
      </section>
    </main>
    <LanguageWelcomeModal v-model:show="welcome" @language-selected="changeLanguage($event, true)" />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useMessage } from 'naive-ui'
import {
  AlbumsOutline, CloseOutline, CloudOfflineOutline, FolderOpenOutline,
  FolderOutline, LanguageOutline, MoonOutline, SunnyOutline, TrashOutline
} from '@vicons/ionicons5'
import { DirectoryService } from '@/api/directory-service'
import { ConfigService } from '@/api'
import type { RecentDirectoryItem } from '@/api/types'
import { ApiError } from '@/api/http-client'
import { setLanguage } from '@/locales'
import LanguageWelcomeModal from '@/components/LanguageWelcomeModal.vue'

defineProps<{ isDark: boolean }>()
const emit = defineEmits<{
  'toggle-theme': []
  'navigate-to-workspace': [params: { mode: 'folder'; projectPath: string; projectName: string }]
}>()
const { t, locale } = useI18n()
const message = useMessage()
const languages = [{ label: '中文', key: 'zh' }, { label: 'English', key: 'en' }]
const savingLanguage = ref(false)
const welcome = ref(false)
const online = ref(false)
const loading = ref(true)
const loadFailed = ref(false)
const recent = ref<RecentDirectoryItem[]>([])
type Project = Pick<RecentDirectoryItem, 'name' | 'path'>
function lastCard(path: string) {
  try { return localStorage.getItem('arkham-app-last-file:' + path)?.split(/[/\\]/).pop() || '' }
  catch { return '' }
}
const currentProject = ref<Project | null>(null)
const selecting = ref(false)
const pending = ref(false)
const busy = computed(() => pending.value || selecting.value || loading.value)

async function changeLanguage(language: string, firstVisit = false) {
  setLanguage(language)
  savingLanguage.value = true
  try {
    const config = await ConfigService.getConfig()
    await ConfigService.saveConfig({ ...config, language, first_visit_completed: true })
    message.success(t(firstVisit ? 'languageWelcome.success' : 'settings.messages.languageSaved'))
  } catch {
    message.warning(t('settings.messages.languageSaveFailed'))
  } finally {
    savingLanguage.value = false
  }
}

let checking = false
let initialized = false
async function refresh(force = false) {
  if (checking || pending.value) return
  checking = true
  if (force) loading.value = true
  try {
    const status = await DirectoryService.getServiceStatus()
    const connected = !online.value
    online.value = true
    selecting.value = status.is_selecting
    const path = status.workspace_path
    currentProject.value = path ? { path, name: path.split(/[/\\]/).pop() || path } : null
    if (!initialized) {
      try {
        const config = await ConfigService.getConfig()
        if (languages.some(item => item.key === config.language)) setLanguage(config.language)
        welcome.value = !config.first_visit_completed
        initialized = true
      } catch { /* 配置暂不可用时，仍允许打开工作区。 */ }
    }
    if (connected || force || loadFailed) {
      try {
        recent.value = (await DirectoryService.getRecentDirectories()).directories || []
        loadFailed.value = false
      } catch { loadFailed.value = true }
    }
  } catch {
    currentProject.value = null
    online.value = false
    selecting.value = false
  } finally {
    loading.value = false
    checking = false
  }
}

async function clearRecent(path?: string) {
  if (busy.value || !online.value) return
  pending.value = true
  try {
    if (path) {
      await DirectoryService.removeRecentDirectory(path)
      recent.value = recent.value.filter(item => item.path !== path)
    } else {
      await DirectoryService.clearRecentDirectories()
      recent.value = []
      message.success(t('home.recentProjects.clearSuccess'))
    }
  } catch {
    message.error(t('common.messages.operationFailed'))
  } finally { pending.value = false }
}

const errors: Record<number, string> = {
  1001: 'selectInProgress', 1002: 'timeout', 1003: 'userCancelled', 1004: 'selectError',
  1006: 'serverError', 3001: 'workspaceNotExists', 3002: 'accessDenied'
}
async function openProject(dir?: Project) {
  if (busy.value || !online.value) return
  pending.value = true
  selecting.value = !dir
  const notice = message.loading(dir ? t('home.messages.openingRecent', { name: dir.name })
    : t('home.messages.openingFolder'), { duration: 0 })
  try {
    const path = dir?.path ?? (await DirectoryService.selectDirectory())?.directory
    if (!path) return
    if (dir) await DirectoryService.openWorkspace(path)
    emit('navigate-to-workspace', {
      mode: 'folder', projectPath: path, projectName: dir?.name || path.split(/[/\\]/).pop() || path
    })
  } catch (error) {
    const code = error instanceof ApiError ? error.code : 0
    if (code === 1003) message.info(t('home.errors.userCancelled'))
    else message.error(t('home.errors.' + (errors[code] || 'unknownError')))
  } finally {
    notice.destroy()
    pending.value = selecting.value = false
  }
}

let timer: number
onMounted(() => {
  refresh()
  timer = window.setInterval(refresh, 5000)
})
onUnmounted(() => window.clearInterval(timer))
</script>

<style scoped>
.portal { --art-focus: 50% 19%; --mobile-focus: 61% 40%; }
.language { padding: 0 12px; }
.service, .clear, .remove, .recent-open { display:flex; align-items:center; }
.service { gap:9px; margin-right:10px; font-size:var(--fs-sm); }
.service::before { content:""; width:8px; height:8px; background:#ff8992; border-radius:50%; }
.online::before { background:#6fe8bb; box-shadow:0 0 0 4px #55e4b62b; }
.clear { gap:6px; color:var(--fg-3); font-size:var(--fs-sm); }
.empty {
  display:grid; justify-items:center; align-content:center; gap:10px; grid-column:1/-1;
  color:var(--fg-3); text-align:center; min-height:128px; padding:12px;
}
.resume { display:block; color:var(--blue); margin:0 0 18px; max-width:100%; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.retry { color:var(--blue); font-weight:600; }
.recent-open { gap:16px; min-width:0; text-align:left; padding:22px 40px 22px 20px; flex:1; color:var(--fg-3); }
.info { display:grid; grid-template-columns:minmax(0,1fr); gap:4px; min-width:0; flex:1; font-size:13px; }
.info strong { font-size:17px; color:var(--fg); }
.info > * { white-space:nowrap; text-overflow:ellipsis; overflow:hidden; }
.info time { font-size:12px; }
.recent-card { color:var(--blue); }
.remove { position:absolute; top:8px; right:6px; color:var(--fg-3); padding:9px; }
.remove:hover, .clear:hover { color:var(--red); }
.recent-open:focus-visible { outline-offset:-3px; border-radius:6px; }
@media (max-width:760px) {
  .service { font-size:0; margin:0; gap:0; }
  .language { padding:0 7px; }
  .recent-open { padding:14px 40px 14px 14px; gap:12px; }
  .info strong { font-size:15px; }
}
</style>
