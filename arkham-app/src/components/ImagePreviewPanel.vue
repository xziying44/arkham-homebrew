<template>
  <div class="image-pane" :class="{ rows }" :style="{ width: typeof width === 'number' ? width + 'px' : width }">
    <div class="pane-header">
      <div class="preview-heading" :class="{ 'has-switch': canFlip }">
        <span class="pane-title">{{ $t('workspaceMain.imagePreview.title') }}</span>
        <div v-if="canFlip" class="face-strip">
          <button v-for="side in sides" :key="side" type="button"
            :aria-pressed="side === currentDisplaySide" @click="switchSide(side)">
            <img v-if="!paired && isDoubleSided && faceImage(side)" :src="faceImage(side)" alt="" draggable="false" />
            {{ sideLabel(side) }}
          </button>
        </div>
        <n-space align="center" :size="4" :wrap="false" class="preview-actions">
          <n-button v-if="docked && canSplit" size="small" quaternary @click="$emit('switch-layout')"
            :title="layoutLabel" :aria-label="layoutLabel">
            <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6">
              <rect x="2" y="3" width="16" height="14" rx="2" />
              <path :d="rows ? 'M10 3V17' : 'M2 10H18'" />
            </svg>
          </n-button>
          <n-button v-if="docked && displayedImage" size="small" quaternary @click="$emit('expand')"
            :title="t('workspaceMain.imagePreview.controls.expand')"
            :aria-label="t('workspaceMain.imagePreview.controls.expand')">
            <n-icon :component="ExpandOutline" />
          </n-button>
          <n-button :title="$t('workspaceMain.modals.close')" size="tiny" quaternary @click="$emit('toggle')">
            <n-icon :component="Close" />
          </n-button>
        </n-space>
      </div>
    </div>

    <div class="image-content">
      <!-- 双面卡牌切换按钮 - 仅PC端显示 -->
      <div v-if="isDoubleSided && !isMobile && !docked" class="card-side-switch">
        <n-button-group size="small">
          <n-button
            :type="currentDisplaySide === 'front' ? 'primary' : 'default'"
            @click="switchSide('front')"
          >
            {{ $t('workspaceMain.imagePreview.frontSide') }}
          </n-button>
          <n-button
            :type="currentDisplaySide === 'back' ? 'primary' : 'default'"
            @click="switchSide('back')"
          >
            {{ $t('workspaceMain.imagePreview.backSide') }}
          </n-button>
        </n-button-group>
      </div>

      <!-- 加载动画 - 卡牌形状毛玻璃背景 -->
      <div v-if="props.isLoading" class="card-loading-animation">
        <div class="card-shape">
          <div class="card-content">
            <div class="loading-spinner"></div>
            <div class="loading-text">{{ $t('workspaceMain.imagePreview.loadingText') }}</div>
          </div>
        </div>
      </div>

      <template v-else-if="displayedImage">
        <div ref="canvasArea" class="canvas-area" :class="{ paired }">
          <div v-for="side in visibleSides" :key="side" class="image-viewer" :data-side="side"
            :class="{ 'is-dragging': isDragging && side === currentDisplaySide, 'is-mobile': isMobile }"
            :role="paired ? 'button' : undefined" :tabindex="paired ? 0 : undefined"
            :aria-pressed="paired ? side === currentDisplaySide : undefined"
            :style="{ '--ratio': views[side].ratio }"
            @click="switchSide(side)" @keydown.enter.prevent="switchSide(side)" @keydown.space.prevent="switchSide(side)"
            @wheel="handleImageWheel($event, side)" @mousedown="startImageDrag($event, side)"
            @touchstart="handleTouchStart"
            @touchmove="handleTouchMove"
            @touchend="handleTouchEnd"
            @touchcancel="handleTouchEnd"
          >
            <img
              :src="faceImage(side)"
              :alt="sideLabel(side)"
              :style="{
                transform: `translate(${views[side].x}px, ${views[side].y}px) scale(${views[side].scale})`,
                '--edge': 2 / views[side].scale + 'px',
                transformOrigin: 'center center',
                cursor: isMobile ? 'default' : 'grab'
              }"
              draggable="false"
              class="preview-image"
              @load="onImageLoad($event, side)"
            />
          </div>
        </div>
        <div v-if="!isMobile" class="image-controls">
          <n-button-group size="small">
            <n-button @click="zoomIn" :title="$t('workspaceMain.imagePreview.controls.zoomIn')">
              <n-icon :component="AddOutline" />
            </n-button>
            <n-button @click="resetImageView">
              {{ Math.round(activeView.scale * 100) }}%
            </n-button>
            <n-button @click="zoomOut" :title="$t('workspaceMain.imagePreview.controls.zoomOut')">
              <n-icon :component="RemoveOutline" />
            </n-button>
            <n-button @click="fitToContainer" :aria-label="t('workspaceMain.imagePreview.controls.fitToWindow')" :title="$t('workspaceMain.imagePreview.controls.fitToWindow')">
              <n-icon :component="ScanOutline" />
              <span class="tool-label">{{ $t('workspaceMain.imagePreview.controls.fitToWindow') }}</span>
            </n-button>
            <n-button @click="copyImageToClipboard" :loading="isCopying" :aria-label="t('workspaceMain.imagePreview.controls.copyImage')"
              :title="$t('workspaceMain.imagePreview.controls.copyImage')">
              <n-icon :component="CopyOutline" />
              <span class="tool-label">{{ $t('workspaceMain.imagePreview.controls.copyImage') }}</span>
            </n-button>
          </n-button-group>
        </div>
      </template>

      <!-- 空状态占位符 -->
      <div v-else class="image-placeholder">
        <n-empty :description="$t('workspaceMain.imagePreview.emptyText')" size="large">
          <template #icon>
            <n-icon :component="ImageOutline" />
          </template>
        </n-empty>
      </div>


      <!-- 移动端简化控制 - 显示双面切换按钮 -->
      <div v-if="displayedImage && isMobile" class="mobile-controls">
        <div class="mobile-card-side-switch">
          <n-button-group size="medium">
            <n-button v-if="isDoubleSided"
              :type="currentDisplaySide === 'front' ? 'primary' : 'default'"
              @click="switchSide('front')"
              round
            >
              {{ $t('workspaceMain.imagePreview.frontSide') }}
            </n-button>
            <n-button
              v-if="isDoubleSided"
              :type="currentDisplaySide === 'back' ? 'primary' : 'default'"
              @click="switchSide('back')"
              round
            >
              {{ $t('workspaceMain.imagePreview.backSide') }}
            </n-button>
            <n-button @click="fitToContainer">
              {{ $t('workspaceMain.imagePreview.controls.fitToWindow') }}
            </n-button>
          </n-button-group>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onUnmounted, watch, nextTick } from 'vue';
import { ExpandOutline, ScanOutline, ImageOutline, Close, AddOutline, RemoveOutline, CopyOutline } from '@vicons/ionicons5';
import { useMessage } from 'naive-ui';
import { useI18n } from 'vue-i18n';

interface Props {
  width: number | string;
  currentImage: string | { front: string; back?: string };
  // 新增：用于识别图片是否为新文件的唯一标识
  imageKey: string | null;
  // 新增：当前要显示的面
  currentSide: 'front' | 'back';
  // 新增：是否显示加载动画
  isLoading?: boolean;
  isMobile?: boolean;
  docked?: boolean;
  canSplit?: boolean;
  canFlip?: boolean;
  rows?: boolean;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  'toggle': [];
  'expand': [];
  'switch-layout': [];
  'update-side': [side: 'front' | 'back'];
}>();

const message = useMessage();
const { t } = useI18n();

// 移动端检测
const isMobile = computed(() => props.isMobile);

// 双面卡牌状态
const currentDisplaySide = computed(() => props.currentSide);

// 移动端触摸状态
const touchStartDistance = ref(0);
const touchStartScale = ref(1);
const touchStartX = ref(0);
const touchStartY = ref(0);
const touchStartOffsetX = ref(0);
const touchStartOffsetY = ref(0);
const isTouching = ref(false);

const switchSide = (side: 'front' | 'back') => {
  if (side !== currentDisplaySide.value) emit('update-side', side);
};

// 判断是否为双面卡牌
const isDoubleSided = computed(() => {
  return typeof props.currentImage === 'object' && !!props.currentImage.back;
});

type Side = Props['currentSide'];
const sides: Side[] = ['front', 'back'];
const paired = computed(() => props.rows && props.canFlip && isDoubleSided.value);
const visibleSides = computed(() => paired.value ? sides : [currentDisplaySide.value]);
const layoutLabel = computed(() => t(props.rows ? 'workspaceMain.imagePreview.split' : 'workspaceMain.imagePreview.stack'));
const sideLabel = (side: Side) => props.canFlip || isDoubleSided.value
  ? t('workspaceMain.imagePreview.' + side + 'Side')
  : t('workspaceMain.imagePreview.title');
const faceImage = (side: Side) => {
  const image = props.currentImage;
  return typeof image === 'string' ? image : image[side] || image.front;
};
const displayedImage = computed(() => faceImage(currentDisplaySide.value));

const createView = () => ({ ratio: .71, scale: 1, x: 0, y: 0, manual: false });
const views = reactive({ front: createView(), back: createView() });
const activeView = computed(() => views[currentDisplaySide.value]);
const canvasArea = ref<HTMLElement>();
const isDragging = ref(false);
const isCopying = ref(false);

let dragSide: Side = 'front';
let dragStartX = 0;
let dragStartY = 0;
let dragStartOffsetX = 0;
let dragStartOffsetY = 0;
let dragAnimationFrameId: number;

// The viewer changes size when switching orientation, hiding the sidebar or loading a new card.
const observer = new ResizeObserver(() => fitAutomaticView());
watch(canvasArea, (element, previous) => {
  if (previous) observer.unobserve(previous);
  if (element) observer.observe(element);
}, { flush: 'post' });

// 将 JPEG Blob 转为 PNG Blob（其他类型原样返回）
const convertBlobToPng = async (blob: Blob): Promise<Blob> => {
  // 仅在 JPG/JPEG 时进行转换
  const isJpeg = /^image\/jpe?g$/i.test(blob.type);
  if (!isJpeg) return blob;

  // 优先使用 createImageBitmap，失败则回退到 <img>
  try {
    const bitmap = await (window as any).createImageBitmap?.(blob);
    if (bitmap) {
      const canvas = document.createElement('canvas');
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      const ctx = canvas.getContext('2d');
      if (!ctx) throw new Error('Canvas context not available');
      ctx.drawImage(bitmap, 0, 0);
      const pngBlob: Blob = await new Promise((resolve, reject) => {
        canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('PNG conversion failed'))), 'image/png');
      });
      return pngBlob;
    }
  } catch (e) {
    // fallthrough to <img> fallback
  }

  // Fallback: 使用 <img> + objectURL
  const url = URL.createObjectURL(blob);
  try {
    const img = new Image();
    // 对于 blob: URL 跨域设置无影响，保持安全
    const loadPromise = new Promise<HTMLImageElement>((resolve, reject) => {
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error('Image load failed'));
    });
    img.src = url;
    await loadPromise;
    const canvas = document.createElement('canvas');
    canvas.width = img.naturalWidth || img.width;
    canvas.height = img.naturalHeight || img.height;
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('Canvas context not available');
    ctx.drawImage(img, 0, 0);
    const pngBlob: Blob = await new Promise((resolve, reject) => {
      canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('PNG conversion failed'))), 'image/png');
    });
    return pngBlob;
  } finally {
    URL.revokeObjectURL(url);
  }
};

// 复制图片到剪贴板（JPG 时自动转为 PNG）
const copyImageToClipboard = async () => {
  if (!displayedImage.value || isCopying.value) return;

  try {
    isCopying.value = true;

    // 检查浏览器是否支持 Clipboard API
    if (!navigator.clipboard || !navigator.clipboard.write) {
      message.warning(t('workspaceMain.imagePreview.messages.copyNotSupported'));
      return;
    }

    // 获取图片数据
    const response = await fetch(displayedImage.value);
    if (!response.ok) {
      throw new Error('获取图片失败');
    }

    const blob = await response.blob();

    // 检查是否为图片类型
    if (!blob.type.startsWith('image/')) {
      throw new Error('不是有效的图片格式');
    }

    // JPG 转 PNG（解决部分浏览器/站点复制 JPG 的限制）
    const targetBlob = await convertBlobToPng(blob);

    // 复制到剪贴板
    await navigator.clipboard.write([
      new ClipboardItem({
        [targetBlob.type]: targetBlob
      })
    ]);

    message.success(t('workspaceMain.imagePreview.messages.copySuccess'));
  } catch (error) {
    console.error('复制图片失败:', error);

    // 如果是权限错误，给出特殊提示
    if (error instanceof Error && error.name === 'NotAllowedError') {
      message.error(t('workspaceMain.imagePreview.messages.copyPermissionDenied'));
    } else if (error instanceof Error && error.message.includes('获取图片失败')) {
      message.error(t('workspaceMain.imagePreview.messages.copyImageFetchFailed'));
    } else if (error instanceof Error && error.message.includes('不是有效的图片格式')) {
      message.error(t('workspaceMain.imagePreview.messages.copyInvalidFormat'));
    } else {
      message.error(t('workspaceMain.imagePreview.messages.copyFailed'));
    }
  } finally {
    isCopying.value = false;
  }
};

// 使用布局尺寸，避免弹窗入场动画影响缩放比例。图片本身保持原始尺寸。
const fitSide = (side: Side) => {
  const container = canvasArea.value?.querySelector<HTMLElement>(`[data-side="${side}"]`);
  const img = container?.querySelector<HTMLImageElement>('.preview-image');
  if (!container || !img?.naturalWidth || !img.naturalHeight) return;
  const width = container.clientWidth - 24;
  const height = container.clientHeight - 16;
  if (width <= 0 || height <= 0) return;
  const view = views[side];
  view.manual = false;
  view.scale = Math.min(width / img.naturalWidth, height / img.naturalHeight, 1);
  view.x = view.y = 0;
};

const fitToContainer = () => fitSide(currentDisplaySide.value);
const fitAutomaticView = () => {
  for (const side of visibleSides.value) {
    if (!views[side].manual) fitSide(side);
  }
};
function onImageLoad(event: Event, side: Side) {
  const image = event.target as HTMLImageElement;
  if (image.naturalHeight) views[side].ratio = image.naturalWidth / image.naturalHeight;
  nextTick(fitAutomaticView);
}
watch(currentDisplaySide, fitAutomaticView, { flush: 'post' });
watch([() => props.rows, paired], () => {
  views.front.manual = views.back.manual = false;
  nextTick(fitAutomaticView);
});

// 【修复】鼠标滚轮缩放 - PC端专用
const handleImageWheel = (event: WheelEvent, side: Side) => {
  // 如果是移动端，阻止PC端的滚轮缩放
  if (isMobile.value) return;

  event.preventDefault();
  switchSide(side);
  const view = views[side];
  view.manual = true;
  const delta = event.deltaY > 0 ? -0.1 : 0.1;
  view.scale = Math.max(0.1, Math.min(5, view.scale + delta));
};

// 【核心修改】放大 - 标记为用户控制
const zoomIn = () => {
  activeView.value.manual = true;
  activeView.value.scale = Math.min(5, activeView.value.scale + 0.2);
};

// 【核心修改】缩小 - 标记为用户控制
const zoomOut = () => {
  activeView.value.manual = true;
  activeView.value.scale = Math.max(0.1, activeView.value.scale - 0.2);
};

// 【核心修改】重置视图 - 标记为用户控制
const resetImageView = () => {
  activeView.value.manual = true;
  activeView.value.scale = 1;
  activeView.value.x = 0;
  activeView.value.y = 0;
};

// 【修复】开始拖拽 - PC端专用
const startImageDrag = (event: MouseEvent, side: Side) => {
  // 如果是移动端，阻止PC端的拖拽
  if (isMobile.value) return;

  if (event.button !== 0) return;
  dragSide = side;
  isDragging.value = true;
  dragStartX = event.clientX;
  dragStartY = event.clientY;
  dragStartOffsetX = views[side].x;
  dragStartOffsetY = views[side].y;

  document.addEventListener('mousemove', handleImageDrag, { passive: true });
  document.addEventListener('mouseup', stopImageDrag);
  event.preventDefault();
};

const handleImageDrag = (event: MouseEvent) => {
  if (!isDragging.value) return;

  if (dragAnimationFrameId) {
    cancelAnimationFrame(dragAnimationFrameId);
  }

  dragAnimationFrameId = requestAnimationFrame(() => {
    const deltaX = event.clientX - dragStartX;
    const deltaY = event.clientY - dragStartY;

    if (!deltaX && !deltaY) return;
    switchSide(dragSide);
    views[dragSide].manual = true;
    views[dragSide].x = dragStartOffsetX + deltaX;
    views[dragSide].y = dragStartOffsetY + deltaY;
  });
};

const stopImageDrag = () => {
  isDragging.value = false;
  document.removeEventListener('mousemove', handleImageDrag);
  document.removeEventListener('mouseup', stopImageDrag);

  if (dragAnimationFrameId) {
    cancelAnimationFrame(dragAnimationFrameId);
  }
};

// 计算两点之间的距离
const getDistance = (touch1: Touch, touch2: Touch) => {
  const dx = touch1.clientX - touch2.clientX;
  const dy = touch1.clientY - touch2.clientY;
  return Math.sqrt(dx * dx + dy * dy);
};

// 移动端触摸开始事件
const handleTouchStart = (event: TouchEvent) => {
  if (!isMobile.value) return;

  // 强制阻止所有默认行为
  event.preventDefault();
  event.stopPropagation();
  isTouching.value = true;

  if (event.touches.length === 1) {
    // 单指触摸 - 准备拖动
    const touch = event.touches[0];
    touchStartX.value = touch.clientX;
    touchStartY.value = touch.clientY;
    touchStartOffsetX.value = activeView.value.x;
    touchStartOffsetY.value = activeView.value.y;
    console.log('👆 单指触摸开始，位置:', touch.clientX, touch.clientY);
  } else if (event.touches.length === 2) {
    // 双指触摸 - 准备缩放
    touchStartDistance.value = getDistance(event.touches[0], event.touches[1]);
    touchStartScale.value = activeView.value.scale;
    console.log('🤚 双指触摸开始，初始距离:', touchStartDistance.value);
  }
};

// 移动端触摸移动事件
const handleTouchMove = (event: TouchEvent) => {
  if (!isMobile.value || !isTouching.value) return;

  // 强制阻止所有默认行为，包括页面滚动
  event.preventDefault();
  event.stopPropagation();

  if (event.touches.length === 1) {
    // 单指拖动
    const touch = event.touches[0];
    const deltaX = touch.clientX - touchStartX.value;
    const deltaY = touch.clientY - touchStartY.value;

    activeView.value.x = touchStartOffsetX.value + deltaX;
    activeView.value.y = touchStartOffsetY.value + deltaY;

    // 标记为用户控制
    activeView.value.manual = true;
  } else if (event.touches.length === 2) {
    // 双指缩放
    const currentDistance = getDistance(event.touches[0], event.touches[1]);
    const scale = currentDistance / Math.max(1, touchStartDistance.value);

    activeView.value.scale = Math.max(0.1, Math.min(5, touchStartScale.value * scale));

    // 标记为用户控制
    activeView.value.manual = true;
    console.log('🔍 双指缩放:', activeView.value.scale.toFixed(2));
  }
};

// 移动端触摸结束事件
const handleTouchEnd = (event: TouchEvent) => {
  if (!isMobile.value) return;

  event.preventDefault();
  event.stopPropagation();
  isTouching.value = event.touches.length > 0;
  if (event.touches.length === 1) {
    touchStartX.value = event.touches[0].clientX;
    touchStartY.value = event.touches[0].clientY;
    touchStartOffsetX.value = activeView.value.x;
    touchStartOffsetY.value = activeView.value.y;
  }
};

// 同一张卡的两个预览各自保留缩放和拖动位置。
watch(() => props.imageKey, () => {
  views.front = createView();
  views.back = createView();
  nextTick(fitAutomaticView);
});

// 导出方法供父组件调用
defineExpose({
  resetImageView,
  fitToContainer,
  copyImageToClipboard
});

// 清理事件监听器
onUnmounted(() => {
  document.removeEventListener('mousemove', handleImageDrag);
  document.removeEventListener('mouseup', stopImageDrag);
  observer.disconnect();

  if (dragAnimationFrameId) {
    cancelAnimationFrame(dragAnimationFrameId);
  }
});
</script>


<style scoped>
.image-pane {
  display: flex;
  flex-direction: column;
  background: var(--bg-2);
  flex: none;
  container-type: inline-size;
  position: relative;
  height: 100%;
  min-height: 0;
}

.pane-header {
  flex-shrink: 0;
  min-height: var(--pane-header-h);
  box-sizing: border-box;
  display: flex;
  align-items: center;
  padding: 0 var(--sp3) 0 var(--pane-gutter);
  background: var(--bg-3);
  color: var(--fg);
  border-bottom: 1px solid var(--line);
}

.pane-title {
  font-weight: 650;
  font-size: var(--fs-md);
  color: var(--fg);
}

.image-content {
  flex: 1;
  overflow: hidden;
  background: var(--stage) radial-gradient(var(--stage-dot) 0.8px, transparent 1px) center / 18px 18px;
  display: flex;
  flex-direction: column;
  min-height: 0; /* 确保flex子元素能正确计算高度 */
}

.image-viewer {
  width: 100%;
  height: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  cursor: grab;
  overflow: hidden;

  flex: 1; /* 确保image-viewer能占据所有可用空间 */
  min-height: 0; /* 确保flex子元素能正确计算高度 */
}

.image-viewer:active,
.image-viewer.is-dragging {
  cursor: grabbing;
}

.preview-image {
  flex: none;
  max-width: none;
  max-height: none;
  user-select: none;
  border-radius: 8px;
  box-shadow: var(--shadow);
  will-change: transform;
}

.image-placeholder :deep(.n-empty__description),
.image-placeholder :deep(.n-empty__icon) { color: var(--fg-3); }

.image-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}

.card-side-switch, .image-controls {
  display: flex;
  justify-content: center;
  padding: 10px;
  flex: none;
}
.card-side-switch { padding-bottom: 2px; }
.card-side-switch :deep(.n-button) { min-width: 64px; }
.image-controls { padding-top: 4px; padding-bottom: 14px; }
.tool-label { margin-left: 6px; }
@container (max-width: 435px) {
  .tool-label { display: none; }
}
.canvas-area {
  min-height: 0;
  display: flex;
  flex: 1;
  align-items: stretch;
  padding: 10px 6px;
}
.image-viewer { min-width: 0; }
.canvas-area.paired {
  container-type: size;
  justify-content: center;
  gap: clamp(4px, 1vw, 20px);
}
.paired .image-viewer {
  max-width: calc(100cqh * var(--ratio) * 1.22 + 24px);
  border-radius: var(--r);
}
.paired .image-viewer[aria-pressed="true"] .preview-image {
  outline: var(--edge) solid var(--blue);
  outline-offset: var(--edge);
}
.paired .image-viewer[aria-pressed="false"]:hover .preview-image {
  outline: var(--edge) solid var(--blue-line);
  outline-offset: var(--edge);
}
.preview-heading {
  display: grid;
  width: 100%;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
}
.preview-actions { grid-column: 3; justify-self: end; }
.face-strip {
  display: inline-flex;
  gap: 2px;
  background: var(--bg-2);
  border: 1px solid var(--line-2);
  border-radius: var(--r);
  padding: 2px;
}
.face-strip button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 30px;
  min-width: 62px;
  padding: 0 10px;
  color: var(--fg-2);
  font-size: var(--fs-sm);
  border-radius: var(--r-sm);
  cursor: pointer;
}
.face-strip button:hover { color: var(--blue); background: var(--bg-3); }
.face-strip button[aria-pressed="true"] {
  color: var(--blue);
  background: var(--blue-bg);
  font-weight: 600;
}
.face-strip img { width: 28px; height: 24px; object-fit: contain; }
.rows .has-switch .pane-title { display: none; }
.rows .face-strip { justify-self: start; }
@container (max-width: 495px) {
  .has-switch .pane-title { display: none; }
  .face-strip { justify-self: start; }
}
@container (max-width: 390px) {
  .face-strip img { display: none; }
}
.image-controls {
  box-sizing: border-box;
  height: var(--pane-footer-h);
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 10px;
  border-top: 1px solid var(--line);
  background: var(--bg-2);
}
.rows .image-controls {
  height: var(--pane-header-h);
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  border: none;
  background: transparent;
}
@container (max-width: 680px) {
  .rows .face-strip img { display: none; }
}
@container (max-width: 740px) {
  .rows .tool-label { display: none; }
}
@container (max-width: 495px) {
  .rows .face-strip img { display: none; }
  .rows .image-controls { left: 56%; }
}

/* 卡牌加载动画样式 */
.card-loading-animation {
  width: 100%;
  height: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}

.card-shape {
  width: 280px;
  height: 390px;
  background: linear-gradient(135deg,
    rgba(255, 255, 255, 0.1) 0%,
    rgba(255, 255, 255, 0.05) 50%,
    rgba(255, 255, 255, 0.1) 100%);
  backdrop-filter: blur(20px);
  border-radius: 16px;
  border: 2px solid rgba(255, 255, 255, 0.2);
  box-shadow:
    0 20px 40px rgba(0, 0, 0, 0.1),
    0 0 80px var(--blue-bg),
    inset 0 0 20px rgba(255, 255, 255, 0.1);
  position: relative;
  overflow: hidden;
  animation: cardFloat 3s ease-in-out infinite;
}

.card-shape::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(45deg,
    transparent 30%,
    var(--blue-bg) 50%,
    transparent 70%);
  animation: cardShine 4s ease-in-out infinite;
}

.card-content {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  position: relative;
  z-index: 2;
}

.loading-spinner {
  width: 48px;
  height: 48px;
  border: 4px solid var(--blue-bg);
  border-top: 4px solid var(--blue);
  border-radius: 50%;
  animation: spinnerRotation 1s linear infinite;
  margin-bottom: 20px;
}

.loading-text {
  font-size: 16px;
  font-weight: 500;
  color: var(--blue);
  text-align: center;
  animation: textPulse 2s ease-in-out infinite;
}

/* 加载动画关键帧 */
@keyframes cardFloat {
  0%, 100% {
    transform: translateY(0px) scale(1);
  }
  50% {
    transform: translateY(-8px) scale(1.02);
  }
}

@keyframes cardShine {
  0% {
    transform: translateX(-100%) translateY(-100%) rotate(45deg);
  }
  50% {
    transform: translateX(100%) translateY(100%) rotate(45deg);
  }
  100% {
    transform: translateX(-100%) translateY(-100%) rotate(45deg);
  }
}

@keyframes spinnerRotation {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

@keyframes textPulse {
  0%, 100% {
    opacity: 0.7;
    transform: scale(1);
  }
  50% {
    opacity: 1;
    transform: scale(1.05);
  }
}

/* 操作区独占一行，横屏时也不会挡住卡面。 */
.mobile-controls {
  flex: none;
  text-align: center;
  background: var(--bg-2);
  border-top: 1px solid var(--line);
  padding: 10px 0 max(10px, env(safe-area-inset-bottom));
}

.image-viewer.is-mobile {
  cursor: default;
  touch-action: none; /* 防止浏览器默认的触摸行为 */
  user-select: none; /* 防止文本选择 */
  -webkit-user-select: none; /* Safari兼容 */
  -moz-user-select: none; /* Firefox兼容 */
  -ms-user-select: none; /* IE兼容 */
  overscroll-behavior: contain; /* 防止滚动传播 */
}

.image-viewer.is-mobile .preview-image {
  cursor: default;
}

/* 确保PC端光标样式不受影响 */
.image-viewer:not(.is-mobile) {
  cursor: grab;
}

.image-viewer:not(.is-mobile):active,
.image-viewer:not(.is-mobile).is-dragging {
  cursor: grabbing;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .card-shape {
    width: 220px;
    height: 308px;
  }

  .loading-spinner {
    width: 36px;
    height: 36px;
    border-width: 3px;
    margin-bottom: 16px;
  }

  .loading-text {
    font-size: 14px;
  }

  /* 移动端隐藏PC端控件 - 只在小屏幕设备上生效 */
  .card-side-switch {
    display: none;
  }

  .image-controls {
    display: none;
  }

  /* 移动端内容区域优化 - 只在移动设备上生效 */
  .image-content {
    overflow: hidden;
  }

  /* 移动端图片查看器优化 - 只在移动设备上生效 */
  .image-viewer {
    box-sizing: border-box;
    touch-action: none;
    position: relative;
    /* 强制阻止所有触摸行为 */
    -webkit-touch-callout: none;
    -webkit-tap-highlight-color: transparent;
    flex: 1; /* 确保移动端也能占满空间 */
    min-height: 0; /* 确保flex子元素能正确计算高度 */
  }

  .preview-image {
    pointer-events: none;
  }
}

@media (max-width: 480px) {
  .card-shape {
    width: 180px;
    height: 252px;
  }

  .loading-spinner {
    width: 32px;
    height: 32px;
    margin-bottom: 12px;
  }

  .loading-text {
    font-size: 12px;
  }

  /* 更小的标题栏 */
  .pane-header {
    padding: 6px 10px;
    min-height: 35px;
  }

  .pane-title {
    font-size: 12px;
  }
}
</style>
