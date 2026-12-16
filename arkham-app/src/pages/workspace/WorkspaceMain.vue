<template>
  <div class="workspace-main-container" ref="workArea" :class="{ rows: previewVisible && layout.rows }">
    <Teleport defer to="#workspace-file-dock">
      <FileTreePanel
        v-if="shouldShowFileTree"
        width="100%"
        :selected-file="selectedFile"
        :unsaved-file-paths="unsavedFilePaths"
        ref="fileTreeRef"
        @toggle="toggleFileTree"
        @go-back="goBack"
        @open-templates="openTemplates"
        @import-card="openImport"
        @file-select="handleFileSelect"
      />
    </Teleport>

    <ImagePreviewPanel
      v-if="previewVisible"
      :width="layout.rows ? '100%' : layout.size"
      :style="layout.rows ? { height: layout.size + 'px' } : undefined"
      :rows="layout.rows"
      :can-split="layout.canSplit"
      :can-flip="formEditPanelRef?.canFlip"
      @switch-layout="preferRows = !preferRows"
      :current-image="currentImage"
      :image-key="typeof selectedFile?.path === 'string' ? selectedFile.path : null"
      :current-side="currentPreviewSide"
      :is-mobile="isMobile"
      :is-loading="imagePreviewLoading"
      @toggle="toggleImagePreview"
      @update-side="updatePreviewSideFromImage"
      ref="imagePreviewRef"
      docked
      @expand="showPreview"
    />
    <ResizeSplitter v-if="previewVisible" :horizontal="layout.rows"
        :size="layout.size" :min="layout.min" :max="layout.max"
        :title="t(layout.rows ? 'workspaceMain.imagePreview.adjustHeight' : 'workspaceMain.imagePreview.adjustWidth')"
        @resize="resizePreview" @reset="resizePreview(0)" />

    <FormEditPanel
      ref="formEditPanelRef"
      :show-file-tree="treeVisible"
      :preview-visible="previewVisible"
      :selected-file="selectedFile"
      :is-mobile="isMobile"
      :unsaved-files-count="unsavedFilePaths.length"
      :active="active && !confirmExit && !batchSaving && !showTemplateGallery && !importContext"
      :batch-saving="batchSaving"
      @show-preview="showPreview"
      @toggle-file-tree="toggleFileTree"
      @create-card="createCard"
      @update-preview-image="updatePreviewImage"
      @update-preview-side="updatePreviewSide"
      @update-preview-loading="updatePreviewLoading"
      @refresh-file-tree="refreshFileTree"
      @save-to-cache="saveToCache"
      :read-draft="loadFromCache"
      @clear-cache="clearCache"
      @trigger-save-all="saveAllUnsaved"
    />

    <!-- 2.0 模板库 -->
    <TemplateGallery
      v-model:show="showTemplateGallery"
      :creating="creatingTemplate"
      :blank-name="templateBlankName"
      @create="handleTemplateCreate"
    />

    <!-- 移动端全屏模态框 -->
    <n-modal v-model:show="showMobileFileTree" transform-origin="center">
      <div class="mobile-modal-content file-tree-modal" role="dialog" aria-modal="true"
        :aria-label="t('workspaceMain.fileTree.title')">
        <FileTreePanel
          :width="'100%'"
          :selected-file="selectedFile"
          :unsaved-file-paths="unsavedFilePaths"
          ref="mobileFileTreeRef"
          @toggle="closeMobileFileTree"
          @open-templates="openTemplates"
          @import-card="openImport"
          @file-select="handleMobileFileSelect"
          @go-back="goBack"
        />
      </div>
    </n-modal>

    <NovellaLocalizer v-if="importContext"
      :parent-path="importContext.parent" :initial-name="importContext.filename"
      @close="importContext = null" @open-card="openImported" />

    <n-modal v-model:show="previewDialogOpen" transform-origin="center">
      <div class="mobile-modal-content image-modal" role="dialog" aria-modal="true"
        :aria-label="t('workspaceMain.imagePreview.title')">
        <ImagePreviewPanel
          :width="'100%'"
          :current-image="currentImage"
          :image-key="typeof selectedFile?.path === 'string' ? selectedFile.path : null"
          :current-side="currentPreviewSide"
          :is-mobile="!shouldShowImagePreview"
          :is-loading="imagePreviewLoading"
          @update-side="updatePreviewSideFromImage"
          @toggle="closePreviewDialog"
          ref="mobileImagePreviewRef"
        />
      </div>
    </n-modal>
    <n-modal v-model:show="confirmExit" preset="card" style="width: min(420px, 92vw)"
      :title="t('workspaceMain.exit.title')" :mask-closable="!batchSaving" :closable="!batchSaving" :close-on-esc="!batchSaving">
      <p>{{ t('workspaceMain.exit.hint', { count: unsavedFilePaths.length }) }}</p>
      <ul class="unsaved-list"><li v-for="path in unsavedFilePaths" :key="path">{{ path }}</li></ul>
      <template #footer>
        <n-space justify="end">
          <n-button type="error" text :disabled="batchSaving" @click="emit('go-back')">{{ t('workspaceMain.exit.discard') }}</n-button>
          <n-button :disabled="batchSaving" @click="confirmExit = false">{{ t('workspaceMain.exit.stay') }}</n-button>
          <n-button type="primary" :loading="batchSaving" @click="saveAndExit">{{ t('workspaceMain.exit.save') }}</n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted, computed, watch, defineAsyncComponent } from 'vue';
import { useMessage } from 'naive-ui';
import { useI18n } from 'vue-i18n';
import type { TreeOption } from 'naive-ui';
import TemplateGallery from '@/components/TemplateGallery.vue';
import type { TemplateCard } from '@/config/cardTemplates';
import FileTreePanel from '@/components/FileTreePanel.vue';
import FormEditPanel from '@/components/FormEditPanel.vue';
import ImagePreviewPanel from '@/components/ImagePreviewPanel.vue';
import { previewLayout } from '@/utils/workspaceLayout';
import ResizeSplitter from '@/components/ResizeSplitter.vue';
import { WorkspaceService } from '@/api';
import { readPosition, remember } from '@/utils/workspaceSession';

const NovellaLocalizer = defineAsyncComponent(() => import('@/components/NovellaLocalizer.vue'));

// Props
const props = defineProps<{
  mode: 'file' | 'folder';
  projectPath?: string;
  projectName?: string;
  pendingOpenCard?: string | null;
  active: boolean;
}>();

// Emits
const emit = defineEmits<{
  'go-back': [];
  'update-current-file': [name: string];
  'update-panels': [state: { fileTree: boolean; preview: boolean }];
}>();

const message = useMessage();
const { t } = useI18n();

const collapsed = defineModel<boolean>('collapsed', { required: true });
const windowWidth = ref(window.innerWidth);
const isMobile = computed(() => windowWidth.value <= 768);
const shouldShowFileTree = computed(() => !isMobile.value);
const shouldShowImagePreview = computed(() => !isMobile.value);

// 布局控制
// 面板显隐与上次打开的文件：持久化到 localStorage，重进工作区保持原样
const PANEL_KEY = 'arkham-app-workspace-panels';
const LAST_FILE_KEY = 'arkham-app-last-file:' + props.projectPath;

const savedPanels = (() => {
  try { return JSON.parse(localStorage.getItem(PANEL_KEY) || 'null'); } catch { return null; }
})();
const showFileTree = ref(savedPanels?.fileTree ?? true);
const showImagePreview = ref(savedPanels?.preview ?? true);
const treeVisible = computed(() => shouldShowFileTree.value && showFileTree.value && !collapsed.value);
const workArea = ref<HTMLElement>();
const areaWidth = ref(window.innerWidth);
const areaHeight = ref(window.innerHeight);
const preferRows = ref(savedPanels?.rows === true);
const columnFraction = ref<number>(Number(savedPanels?.columnFraction) || 0);
const rowFraction = ref<number>(Number(savedPanels?.rowFraction) || 0);
const layout = computed(() => previewLayout(areaWidth.value, areaHeight.value, preferRows.value,
  columnFraction.value, rowFraction.value));
function resizePreview(size: number) {
  if (layout.value.rows) rowFraction.value = size / areaHeight.value;
  else columnFraction.value = size / areaWidth.value;
}
watch([showFileTree, showImagePreview, preferRows, columnFraction, rowFraction], () => {
  localStorage.setItem(PANEL_KEY, JSON.stringify({
    fileTree: showFileTree.value,
    preview: showImagePreview.value,
    rows: preferRows.value,
    columnFraction: columnFraction.value,
    rowFraction: rowFraction.value,
  }));
});
// 移动端模态框控制
const showMobileFileTree = ref(false);
const previewDialogOpen = ref(false);
const selectedFile = ref<TreeOption | null>(null);
const previewVisible = computed(() => showImagePreview.value && shouldShowImagePreview.value && !!selectedFile.value);
watch(
  [treeVisible, showImagePreview, shouldShowFileTree, shouldShowImagePreview, showMobileFileTree, previewDialogOpen],
  () => emit('update-panels', {
    fileTree: shouldShowFileTree.value ? treeVisible.value : showMobileFileTree.value,
    preview: shouldShowImagePreview.value ? showImagePreview.value : previewDialogOpen.value
  }), { immediate: true }
);

// 文件选择
watch(selectedFile, (f) => {
  const name = (f as any)?.label || (f as any)?.key || '';
  emit('update-current-file', String(name));
  const p = (f as any)?.path;
  remember({file: typeof p === 'string' ? p : ''});
  if (p && String(p).endsWith('.card')) {
    try { localStorage.setItem(LAST_FILE_KEY, String(p)); } catch { /* 可选记录 */ }
  }
});

// 图片预览
type PreviewImage = string | { front: string; back?: string };
const currentImage = ref<PreviewImage>('');
const currentPreviewSide = ref<'front' | 'back'>('front');

// 图片预览加载状态
const imagePreviewLoading = ref(false);
const imagePreviewRef = ref();
const formEditPanelRef = ref();
const fileTreeRef = ref();
const mobileFileTreeRef = ref();
const mobileImagePreviewRef = ref();

// 多文件编辑暂存管理
const unsavedFilesCache = ref<Map<string, any>>(new Map());

// 计算未保存文件路径列表（用于FileTreePanel显示"*"）
const unsavedFilePaths = computed(() => {
  const paths = new Set(unsavedFilesCache.value.keys());
  const path = selectedFile.value?.path;
  if (typeof path === 'string' && formEditPanelRef.value?.hasUnsavedChanges) paths.add(path);
  return [...paths];
});
const confirmExit = ref(false);
const batchSaving = ref(false);
const preventLostEdits = (event: BeforeUnloadEvent) => {
  if (!unsavedFilePaths.value.length && !batchSaving.value && !formEditPanelRef.value?.saving) return;
  event.preventDefault();
  event.returnValue = true;
};

watch(() => props.active, active => {
  if (!active) {
    showMobileFileTree.value = false;
    previewDialogOpen.value = false;
  }
});

const showPreview = () => { previewDialogOpen.value = true; };

// 窗口大小变化监听
const handleResize = () => {
  windowWidth.value = window.innerWidth;
  
  if (shouldShowFileTree.value) closeMobileFileTree();
};

// 模板草稿独立于文件树，切换到移动布局时仍保留正在编辑的内容。
const showTemplateGallery = ref(false);
const creatingTemplate = ref(false);
const templateParent = ref<string>();
const templateBlankName = ref<string>();
function openTemplates(parent?: string, blankName?: string) {
  templateBlankName.value = blankName;
  templateParent.value = parent === '.' ? undefined : parent;
  showTemplateGallery.value = true;
}

const handleTemplateCreate = async (payload: { card: TemplateCard; name: string }) => {
  if (creatingTemplate.value) return;
  creatingTemplate.value = true;
  try {
    const fileName = `${payload.name}.card`;
    const parentPath = templateParent.value;
    const content = JSON.stringify(payload.card, null, 2);
    await WorkspaceService.createFile(fileName, content, parentPath);

    const newPath = parentPath ? `${parentPath}/${fileName}` : fileName;
    const newNode = {
      label: fileName,
      key: newPath,
      type: 'card',
      path: newPath,
      card_type: String(payload.card.type ?? '')
    };
    fileTreeRef.value?.addCreatedCard(parentPath, newNode);
    await handleFileSelect([newPath], newNode);
    closeMobileFileTree();
    showTemplateGallery.value = false;
    message.success(t('workspaceMain.fileTree.template.created'));
  } catch (error: any) {
    console.error('从模板创建卡牌失败:', error);
    message.error(`${t('workspaceMain.fileTree.template.createFailed')}: ${error?.message ?? error}`);
  } finally {
    creatingTemplate.value = false;
  }
};

// Import belongs to the workspace so resizing cannot unmount the current draft.
const importContext = ref<{ parent?: string; filename?: string } | null>(null);
function openImport(parent?: string, filename?: string) {
  importContext.value = { parent: parent === '.' ? undefined : parent, filename };
}

function openImported(path: string, cardType?: string) {
  const node: TreeOption = {
    path, key: path, type: 'card', label: path.split('/').pop(), card_type: cardType
  };
  const tree = fileTreeRef.value ?? mobileFileTreeRef.value;
  if (tree && !tree.addCreatedCard(importContext.value?.parent, node)) tree.refreshFileTree();
  void handleFileSelect([path], node);
  closeMobileFileTree();
  message.success(t('workspaceMain.fileTree.messages.createCardSuccess'));
}

// 普通新建仍复用文件树的创建对话框。
const createCard = async (kind: 'card' | 'template' | 'import') => {
  if (kind === 'template') return openTemplates();
  if (kind === 'import') return openImport();
  if (shouldShowFileTree.value) {
    collapsed.value = false;
    showFileTree.value = true;
  }
  else showMobileFileTree.value = true;
  await nextTick();
  const tree = shouldShowFileTree.value ? fileTreeRef : mobileFileTreeRef;
  if (tree.value) tree.value.createRootCard();
  else watch(tree, panel => panel?.createRootCard(), { once: true });
};

// 移动端控制函数
const toggleMobileFileTree = () => {
  showMobileFileTree.value = true;
};

const closeMobileFileTree = () => {
  showMobileFileTree.value = false;
};

const closePreviewDialog = () => {
  previewDialogOpen.value = false;
};

const handleMobileFileSelect = async (keys: Array<string | number>, option?: TreeOption) => {
  // 处理文件选择
  await handleFileSelect(keys, option);

  // 图片转到预览，卡牌进入表单。
  if (option && isImageFile(option) && currentImage.value) {
    closeMobileFileTree();
    if (!shouldShowImagePreview.value) previewDialogOpen.value = true;
    else showImagePreview.value = true;
  } else if (option?.type === 'card') {
    // 关闭移动端文件树模态框
    closeMobileFileTree();
  }
  // 文件夹保持打开，允许继续浏览。
};

const toggleFileTree = () => {
  if (!shouldShowFileTree.value) {
    showMobileFileTree.value ? closeMobileFileTree() : toggleMobileFileTree();
  } else {
    showFileTree.value = !treeVisible.value;
    collapsed.value = false;
  }
};

const toggleImagePreview = () => {
  if (!shouldShowImagePreview.value) {
    previewDialogOpen.value ? closePreviewDialog() : showPreview();
  } else {
    showImagePreview.value = !showImagePreview.value;
  }
};

// 注意：必须放在两个函数都定义之后，否则 setup 期间触发 TDZ 报错，整个工作区渲染不出来
defineExpose({ toggleFileTree, toggleImagePreview, requestExit: () => goBack() });

const goBack = () => {
  if (batchSaving.value || formEditPanelRef.value?.saving) return;
  if (unsavedFilePaths.value.length) confirmExit.value = true;
  else emit('go-back');
};

// 检查是否是图片文件
const isImageFile = (option: TreeOption): boolean => {
  if (option.type === 'image') return true;
  
  if (typeof option.path === 'string') {
    const extension = option.path.split('.').pop()?.toLowerCase() || '';
    return ['png', 'jpg', 'jpeg', 'gif', 'svg', 'webp', 'bmp', 'tiff', 'ico'].includes(extension);
  }
  
  return false;
};

// 从文件路径加载图片
const loadImageFromPath = async (imagePath: string): Promise<string | null> => {
  try {
    const fileInfo = await WorkspaceService.getFileInfo(imagePath);
    
    if (!fileInfo.is_image) {
      console.warn(t('workspaceMain.messages.notImageFormat'));
      return null;
    }
    
    const imageContent = await WorkspaceService.getImageContent(imagePath);
    return imageContent;
    
  } catch (error) {
    console.error('加载图片失败:', error);
    message.error(t('workspaceMain.messages.imageLoadFailed'));
    return null;
  }
};

const handleFileSelect = async (_keys: Array<string | number>, option?: TreeOption) => {
  if (batchSaving.value || formEditPanelRef.value?.saving) {
    message.info(t('workspaceMain.exit.saving'));
    return;
  }
  if (option?.path && selectedFile.value?.path === option.path && option.type === 'card' && !formEditPanelRef.value?.loadFailed) return;
  selectedFile.value = option || null;
  currentImage.value = '';
  
  if (option && isImageFile(option)) {
    if (typeof option.path === 'string') {
      const imageData = await loadImageFromPath(option.path);
      if (imageData && selectedFile.value?.path === option.path) {
        currentImage.value = imageData;
        // 移除手动调用 fitToContainer
      }
    }
  } else {
    // 如果选择的不是图片文件（比如一个 .card 文件），清空 currentImage
    // FormEditPanel 会在生成预览时通过 updatePreviewImage 来更新它
    // 这样可以避免切换文件时短暂显示旧图片
    if (option?.type !== 'card') {
      currentImage.value = '';
    }
  }
};

// 从内容包卡片管理跳转过来：选中指定卡牌文件
watch(
  () => props.pendingOpenCard,
  (filename) => {
    if (!filename) return;
    const option: TreeOption = {
      label: filename.split('/').pop() || filename,
      key: filename,
      type: 'card',
      path: filename,
      level: 1,
      mtime: 0,
      size: 0,
    };
    // 独立工具可能刚在根目录创建了卡牌。
    if (!filename.includes('/')) nextTick(() => refreshFileTree());
    handleFileSelect([filename], option);
  },
  { immediate: true }
);

const updatePreviewImage = (image: PreviewImage) => {
  currentImage.value = image;
};

// 处理图片预览加载状态更新
const updatePreviewLoading = (loading: boolean) => {
  imagePreviewLoading.value = loading;
  console.log(`🔄 WorkspaceMain 接收到加载状态更新: ${loading ? '显示' : '隐藏'} 加载动画`);
};

// 处理编辑器端的面切换
const updatePreviewSide = (side: 'front' | 'back') => {
  currentPreviewSide.value = side;
  console.log(`📝 编辑器切换到${side}面，通知图片预览同步切换`);
};

// 处理图片预览端的面切换
const updatePreviewSideFromImage = (side: 'front' | 'back') => {
  currentPreviewSide.value = side;
  // 需要通知FormEditPanel切换
  if (formEditPanelRef.value && formEditPanelRef.value.setSideFromExternal) {
    formEditPanelRef.value.setSideFromExternal(side);
    console.log(`🖼️ 图片预览切换到${side}面，通知编辑器同步切换`);
  }
};

const refreshFileTree = () => {
  const treeRef = shouldShowFileTree.value ? fileTreeRef : mobileFileTreeRef;
  if (treeRef.value && typeof treeRef.value.refreshFileTree === 'function') {
    treeRef.value.refreshFileTree();
  }
};

// 暂存文件数据到缓存
const saveToCache = (filePath: string, data: any) => {
  if (!filePath) return;
  // 深拷贝数据，避免引用问题
  unsavedFilesCache.value.set(filePath, JSON.parse(JSON.stringify(data)));
  console.log(`💾 暂存文件数据: ${filePath}`, unsavedFilesCache.value.size, '个未保存文件');
};

// 从缓存加载文件数据
const loadFromCache = (filePath: string): any | null => {
  if (!filePath) return null;
  const cachedData = unsavedFilesCache.value.get(filePath);
  if (cachedData) {
    console.log(`📂 从暂存加载: ${filePath}`);
    // 返回深拷贝，避免修改缓存数据
    return JSON.parse(JSON.stringify(cachedData));
  }
  return null;
};

// 清除文件的暂存数据
const clearCache = (filePath: string) => {
  if (!filePath) return;
  const hadCache = unsavedFilesCache.value.has(filePath);
  unsavedFilesCache.value.delete(filePath);
  if (hadCache) {
    console.log(`🗑️ 清除暂存: ${filePath}`, unsavedFilesCache.value.size, '个未保存文件');
  }
};

// 保存所有未保存的文件
const saveAllUnsaved = async () => {
  const panel = formEditPanelRef.value;
  if (!panel || batchSaving.value || panel.saving) return false;
  batchSaving.value = true;
  try {
    // 当前卡面可能比切换文件前的快照更新，优先保存编辑器中的实时内容。
    if (panel.hasUnsavedChanges && !await panel.saveCard()) return false;
    const paths = Array.from(unsavedFilesCache.value.keys());
    if (paths.length) await panel.saveAllUnsaved(paths, unsavedFilesCache.value);
    return unsavedFilePaths.value.length === 0;
  } finally {
    batchSaving.value = false;
  }
};

const saveAndExit = async () => {
  if (await saveAllUnsaved()) emit('go-back');
};

let areaObserver: ResizeObserver;

async function restoreFile() {
  let last = readPosition()?.file;
  if (!last) {
    try { last = localStorage.getItem(LAST_FILE_KEY) || ''; } catch { return; }
  }
  if (!last || selectedFile.value) return;
  const info = await WorkspaceService.getFileInfo(last).catch(() => null);
  if (selectedFile.value || !info?.is_file || !(last.endsWith('.card') || info.is_image)) return;
  const label = last.split('/').pop() || last;
  await handleFileSelect([last], {key:last, path:last, type:info.is_image ? 'image' : 'card', label, isLeaf:true});
}

onMounted(() => {
  areaObserver = new ResizeObserver(([entry]) => {
    const { width, height } = entry.contentRect;
    if (!width || !height) return;
    areaWidth.value = Math.floor(width);
    areaHeight.value = Math.floor(height);
  });
  if (workArea.value) areaObserver.observe(workArea.value);
  window.addEventListener('beforeunload', preventLostEdits);
  window.addEventListener('resize', handleResize, { passive: true });
  handleResize(); // 初始化

  void restoreFile();
});

onUnmounted(() => {
  window.removeEventListener('beforeunload', preventLostEdits);
  window.removeEventListener('resize', handleResize);
  areaObserver?.disconnect();
});
</script>

<style scoped>
.unsaved-list { max-height: 32vh; overflow: auto; overflow-wrap: anywhere; padding-left: 20px; color: var(--fg-2); }
.workspace-main-container {
  display: flex;
  height: 100%;
  width: 100%;
  overflow: hidden;
  background: var(--bg);
  position: relative;
}

.workspace-main-container:not(.rows) > :deep(.splitter) {
  margin-inline: -3px;
  position: relative;
  z-index: 2;
}
.workspace-main-container.rows { flex-direction: column; }
.rows :deep(.form-pane) { min-height: 0; }
.rows :deep(.form-wrapper) { padding-bottom: 6px; }
.rows :deep(.form-actions) { padding-block: 6px; }
.rows :deep(.layout-action) { margin-bottom: 6px; }

.mobile-modal-content {
  width: calc(100vw - 24px);
  height: 92vh;
  height: 92dvh;
  overflow: hidden;
  border-radius: var(--r-lg);
  box-shadow: var(--shadow);
}
.file-tree-modal { max-width: 480px; }
.image-modal { max-width: 1100px; }
</style>
