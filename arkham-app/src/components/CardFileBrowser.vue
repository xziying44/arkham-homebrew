<template>
  <div class="card-file-browser">
    <div class="browser-header">
      <div class="breadcrumb">
        <n-button text @click="navigateToParent" v-if="canGoUp" :title="t('fileBrowser.actions.back')">
          <template #icon>
            <n-icon :component="ArrowBackOutline" />
          </template>
        </n-button>
        <span class="path-text">{{ canGoUp ? currentPath : t('fileBrowser.labels.root') }}</span>
      </div>
      <div class="browser-actions">
        <!-- 全选/取消全选按钮（非单选模式下显示） -->
        <template v-if="!singleSelect">
          <n-button size="small" @click="selectAllCards" :disabled="allCardsSelected">
            {{ t('fileBrowser.actions.selectAll') }}
          </n-button>
          <n-button size="small" @click="deselectAllCards" :disabled="selectedItems.length === 0">
            {{ t('fileBrowser.actions.deselectAll') }}
          </n-button>
        </template>
        <n-button type="primary" size="small" @click="confirmSelection" :disabled="selectedItems.length === 0">
          {{ confirmLabel }}
        </n-button>
      </div>
    </div>

    <div class="browser-content">
      <n-scrollbar class="content-scroll">
        <div v-if="loading" class="loading-container">
          <n-spin size="large" />
        </div>
        <div v-else-if="currentItems.length === 0" class="empty-container">
          <n-empty :description="t('fileBrowser.empty.description')">
            <template #icon>
              <n-icon :component="FolderOpenOutline" />
            </template>
            <template #extra>
              <n-text depth="3">{{ t('fileBrowser.empty.currentPath') }}: {{ currentPath }}</n-text>
              <br>
              <n-text depth="3">{{ t('fileBrowser.empty.folderCount') }}: {{ folders.length }}</n-text>
              <br>
              <n-text depth="3">{{ t('fileBrowser.empty.fileCount') }}: {{ cardFiles.length }}</n-text>
            </template>
          </n-empty>
        </div>
        <div v-else class="file-grid">
          <!-- 返回上层文件夹项目 -->
          <div v-if="canGoUp" class="file-item back-folder" @dblclick="navigateToParent">
            <div class="item-icon">
              <n-icon :component="ArrowUpOutline" size="32" />
            </div>
            <div class="item-name">{{ t('fileBrowser.labels.up') }}</div>
          </div>

          <!-- 文件夹项目 -->
          <div
            v-for="folder in folders"
            :key="folder.path"
            class="file-item folder"
            :class="{ 'selected': isSelected(folder) }"
            @dblclick="enterFolder(folder)"
            @click="toggleSelection(folder)"
          >
            <div class="item-icon">
              <n-icon :component="FolderOutline" size="32" />
            </div>
            <div class="item-name">{{ folder.name }}</div>
            <div class="selection-indicator" v-if="isSelected(folder)">
              <n-icon :component="CheckmarkCircle" />
            </div>
          </div>

          <!-- 卡牌文件项目 -->
          <div
            v-for="file in cardFiles"
            :key="file.path"
            class="file-item card-file"
            :class="{ 'selected': isSelected(file) }"
            @click="toggleSelection(file)"
          >
            <div class="item-icon">
              <n-icon :component="DocumentTextOutline" size="32" />
            </div>
            <div class="item-name">{{ file.name }}</div>
            <div class="selection-indicator" v-if="isSelected(file)">
              <n-icon :component="CheckmarkCircle" />
            </div>
          </div>
        </div>
      </n-scrollbar>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useMessage } from 'naive-ui';
import { useI18n } from 'vue-i18n';
import {
  ArrowBackOutline,
  ArrowUpOutline,
  FolderOutline,
  DocumentTextOutline,
  CheckmarkCircle,
  FolderOpenOutline
} from '@vicons/ionicons5';
import { WorkspaceService, type TreeOption } from '@/api';

interface FileNode {
  label: string;
  path?: string;
  type: TreeOption['type'] | 'file';
  children?: FileNode[];
}

interface BrowserItem {
  name: string;
  path: string;
  type: 'directory' | 'card';
  fullPath: string;
}

interface Props {
  visible: boolean;
  singleSelect?: boolean;
}

interface Emits {
  (e: 'update:visible', value: boolean): void;
  (e: 'confirm', items: BrowserItem[]): void;
}

const props = defineProps<Props>();
const emit = defineEmits<Emits>();

const message = useMessage();
const { t } = useI18n();
const confirmLabel = computed(() => t('fileBrowser.actions.confirmWithCount', { count: selectedItems.value.length }))

// 状态管理
const loading = ref(false);
const selectedItems = ref<BrowserItem[]>([]);

// 栈底为工作空间根节点，按进入顺序记录目录，不依赖路径分隔符或同级目录顺序。
const folderStack = ref<FileNode[]>([]);
const canGoUp = computed(() => folderStack.value.length > 1);
const currentFolder = computed(() => folderStack.value[folderStack.value.length - 1]);
const currentPath = computed(() => canGoUp.value ? currentFolder.value.path : '');
const currentItems = computed(() => (currentFolder.value?.children ?? [])
  .filter((item): item is FileNode & { path: string } => !!item.path));

const folders = computed(() => {
  return currentItems.value
    .filter(item => item.type === 'directory')
    .map(folder => ({
      name: folder.label,
      path: folder.path,
      type: 'directory' as const,
      fullPath: folder.path // 直接使用完整路径
    }));
});

const cardFiles = computed(() => {
  return currentItems.value
    .filter(item => item.type === 'card' || (item.type === 'file' && item.label.endsWith('.card')))
    .map(file => ({
      name: file.label.replace('.card', ''),
      path: file.path,
      type: 'card' as const,
      fullPath: file.path // 直接使用完整路径
    }));
});

// 当前目录所有可选项（文件夹和卡牌文件）
const allCardFiles = computed(() => {
  return [...folders.value, ...cardFiles.value];
});

// 是否已全选当前目录所有项
const allCardsSelected = computed(() => {
  return allCardFiles.value.length > 0 &&
         allCardFiles.value.every(item => selectedItems.value.some(selected => selected.path === item.path));
});

// 方法
const navigateToParent = () => {
  if (canGoUp.value) folderStack.value.pop();
};

const enterFolder = (folder: BrowserItem) => {
  const child = currentItems.value.find(item => item.type === 'directory' && item.path === folder.path);
  if (child) folderStack.value.push(child);
};

const isSelected = (item: BrowserItem) => {
  return selectedItems.value.some(selected => selected.path === item.path);
};

const toggleSelection = (item: BrowserItem) => {
  const index = selectedItems.value.findIndex(selected => selected.path === item.path);
  if (props.singleSelect) {
    if (index > -1) {
      // deselect if clicking the same item
      selectedItems.value = [];
    } else {
      selectedItems.value = [item];
    }
    return;
  }
  if (index > -1) {
    selectedItems.value.splice(index, 1);
  } else {
    selectedItems.value.push(item);
  }
};

const clearSelection = () => {
  selectedItems.value = [];
};

const selectAllCards = () => {
  // 全选当前目录的所有文件夹和卡牌文件
  selectedItems.value = [...allCardFiles.value];
};

const deselectAllCards = () => {
  selectedItems.value = [];
};

const confirmSelection = () => {
  if (selectedItems.value.length === 0) {
    message.warning(t('fileBrowser.messages.selectAtLeastOne'));
    return;
  }

  emit('confirm', [...selectedItems.value]);
  emit('update:visible', false);
  clearSelection();
};

watch(() => props.visible, async (visible, _, onCleanup) => {
  if (!visible) return;
  folderStack.value = [];
  clearSelection();

  // 快速关闭再打开时，旧请求不能把新会话的目录重置到根节点。
  let stale = false;
  onCleanup(() => { stale = true; });
  loading.value = true;
  try {
    const response = await WorkspaceService.getFileTree(false);
    if (!stale) folderStack.value = [response.fileTree];
  } catch (error) {
    if (stale) return;
    console.error('加载文件树失败:', error);
    message.error(t('fileBrowser.messages.loadFailed'));
  } finally {
    if (!stale) loading.value = false;
  }
}, { immediate: true });
</script>

<style scoped>
.card-file-browser {
  display: flex;
  flex-direction: column;
  height: 600px;
  max-height: 80vh;
  background: var(--bg-2);
  border-radius: 8px;
  overflow: hidden;
}

.browser-header {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem;
  border-bottom: 1px solid var(--line);
  background: var(--bg-3);
}

.breadcrumb {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.path-text {
  font-weight: 500;
  color: var(--fg);
}

.browser-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.browser-content {
  flex: 1;
  min-height: 0;
}

.content-scroll {
  height: 100%;
}

.loading-container,
.empty-container {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 300px;
}

.file-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 1rem;
  padding: 1.5rem;
  align-items: start;
}

.file-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 1rem 0.5rem;
  border: 2px solid transparent;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
  background: var(--bg-3);
  min-height: 100px;
}

.file-item:hover {
  background: var(--bg-3);
  border-color: var(--line);
}

.file-item.selected {
  background: var(--blue-bg);
  border-color: var(--blue);
}

.file-item.back-folder {
  background: var(--amber-bg);
  border-color: var(--amber);
}

.file-item.back-folder:hover {
  background: var(--amber-bg);
  border-color: var(--amber);
}

.item-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border-radius: 8px;
  margin-bottom: 0.5rem;
  color: var(--blue);
  background: var(--blue-bg);
}

.file-item.back-folder .item-icon {
  color: var(--amber);
  background: rgba(255, 152, 0, 0.1);
}

.file-item.card-file .item-icon {
  color: var(--green);
  background: rgba(76, 175, 80, 0.1);
}

.item-name {
  text-align: center;
  font-size: 0.75rem;
  font-weight: 500;
  color: var(--fg);
  word-break: break-word;
  line-height: 1.2;
  max-width: 100%;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.selection-indicator {
  position: absolute;
  top: 0.5rem;
  right: 0.5rem;
  width: 20px;
  height: 20px;
  background: var(--blue);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--bg-2);
  font-size: 12px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .file-grid {
    grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
    gap: 0.5rem;
    padding: 1rem;
  }

  .file-item {
    padding: 0.5rem 0.25rem;
    min-height: 80px;
  }

  .item-icon {
    width: 32px;
    height: 32px;
  }

  .item-name {
    font-size: 0.65rem;
  }

  .browser-header {
    flex-direction: column;
    gap: 0.5rem;
    align-items: stretch;
  }

  .browser-actions {
    justify-content: center;
  }
}
</style>
