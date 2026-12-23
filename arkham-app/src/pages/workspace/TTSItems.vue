<template>
  <div class="content-package-manager-container">
    <div class="package-manager-header">
      <h2>{{ $t('contentPackage.title') }}</h2>
      <div class="header-actions">
        <n-button type="primary" @click="showCreatePackageDialog = true" size="large">
          <template #icon>
            <n-icon :component="AddOutline" />
          </template>
          {{ $t('contentPackage.actions.newPackage') }}
        </n-button>
      </div>
    </div>

    <div class="package-manager-content">
      <!-- 左侧内容包列表 -->
      <div v-if="loading || packageList.length" class="package-list-panel">
        <div class="panel-header">
          <h3>{{ $t('contentPackage.panels.myPackages') }}</h3>
          <n-button text @click="loadPackages(true)" :loading="loading" :title="$t('contentPackage.actions.refresh')">
            <n-icon :component="RefreshOutline" />
          </n-button>
        </div>
        <n-scrollbar class="package-list">
          <div v-for="pkg in packageList" :key="pkg.path" class="package-item"
            :class="{ 'active': selectedPackage?.path === pkg.path }" @click="selectPackage(pkg)">
            <n-icon class="package-icon" :component="CubeOutline" color="var(--blue)" />
            <div class="package-info">
              <div class="package-name">{{ pkg.meta.name }}</div>
              <div class="package-meta">
                {{ languageLabel(pkg.meta.language) }} · {{ formatPackageTypes(pkg.meta.types) }}
                <span class="author">{{ pkg.meta.author }}</span>
              </div>
            </div>
            <n-button text type="error" @click.stop="showDeleteConfirm(pkg)" :title="$t('contentPackage.actions.delete')" size="small">
              <n-icon :component="TrashOutline" />
            </n-button>
          </div>
        </n-scrollbar>
      </div>

      <!-- 右侧内容包编辑器 -->
      <PackageEditor ref="editor" :language-options="languageOptions" v-if="selectedPackage" :key="selectedPackage.path" :package="selectedPackage" :saving="saving"
        @save="savePackage" @update:package="updateSelectedPackage" @open-card="handleOpenCard" />

      <!-- 当没有选择内容包时显示的提示 -->
      <div v-else class="no-package-selected">
        <n-spin v-if="loading" />
        <n-empty v-else-if="!packageList.length" :description="$t('contentPackage.packageList.empty')">
          <template #icon><n-icon :component="FolderOpenOutline" /></template>
          <template #extra>
            <n-space vertical align="center">
              <n-text depth="3">{{ $t('contentPackage.packageList.emptyDesc') }}</n-text>
              <n-button @click="loadPackages(true)">{{ $t('contentPackage.actions.refresh') }}</n-button>
            </n-space>
          </template>
        </n-empty>
        <n-empty v-else :description="$t('contentPackage.noSelection.title')">
          <template #icon>
            <n-icon :component="FolderOpenOutline" size="64" />
          </template>
          <template #extra>
            <n-text depth="3">{{ $t('contentPackage.noSelection.description') }}</n-text>
          </template>
        </n-empty>
      </div>
    </div>

    <!-- 新建内容包对话框 -->
    <n-modal v-model:show="showCreatePackageDialog" preset="dialog" :title="$t('contentPackage.forms.newPackage.title')" style="width: min(600px, 94vw);">
      <n-form ref="createFormRef" :model="newPackageForm" :rules="createRules" label-placement="left" label-width="100px">
        <n-form-item path="name" :label="$t('contentPackage.forms.newPackage.name')">
          <n-input v-model:value="newPackageForm.name" :placeholder="$t('contentPackage.forms.newPackage.namePlaceholder')" clearable />
        </n-form-item>
        <n-form-item path="slug" :label="$t('contentPackage.editor.fields.slug')">
          <n-input v-model:value="newPackageForm.slug" :placeholder="$t('contentPackage.editor.editMeta.slugPlaceholder')" clearable />
        </n-form-item>
        <n-form-item path="description" :label="$t('contentPackage.forms.newPackage.description')">
          <n-input v-model:value="newPackageForm.description" type="textarea" :placeholder="$t('contentPackage.forms.newPackage.descriptionPlaceholder')"
            :rows="3" clearable />
        </n-form-item>
        <n-form-item path="author" :label="$t('contentPackage.forms.newPackage.author')">
          <n-input v-model:value="newPackageForm.author" :placeholder="$t('contentPackage.forms.newPackage.authorPlaceholder')" clearable />
        </n-form-item>
        <n-grid cols="1 560:2" :x-gap="12">
          <n-grid-item>
            <n-form-item path="language" :label="$t('contentPackage.forms.newPackage.language')">
              <n-select v-model:value="newPackageForm.language" :options="languageOptions" clearable />
            </n-form-item>
          </n-grid-item>
          <n-grid-item>
            <n-form-item path="types" :label="$t('contentPackage.forms.newPackage.types')">
              <n-select v-model:value="newPackageForm.types" :options="packageTypeOptions" multiple clearable />
            </n-form-item>
          </n-grid-item>
        </n-grid>
        <n-form-item path="external_link" :label="$t('contentPackage.forms.newPackage.externalLink')">
          <n-input v-model:value="newPackageForm.external_link" :placeholder="$t('contentPackage.forms.newPackage.externalLinkPlaceholder')" clearable />
        </n-form-item>
        <n-form-item :label="$t('contentPackage.forms.newPackage.banner')">
          <n-tabs type="line" default-value="url">
            <n-tab-pane name="url" :tab="$t('contentPackage.forms.newPackage.bannerUrl')">
              <n-input v-model:value="newPackageForm.banner_url" :placeholder="$t('contentPackage.forms.newPackage.bannerUrlPlaceholder')" clearable />
            </n-tab-pane>
            <n-tab-pane name="file" :tab="$t('contentPackage.forms.newPackage.bannerFile')">
              <div class="banner-upload-container">
                <div v-if="!newPackageForm.banner_base64" class="upload-area">
                  <n-upload
                    :max="1"
                    accept="image/*"
                    @change="handleBannerUpload"
                    :show-download-button="false"
                    :default-upload="false"
                    :show-file-list="false"
                  >
                    <n-upload-dragger>
                      <div style="margin-bottom: 12px">
                        <n-icon size="48" :depth="3">
                          <CloudUploadOutline />
                        </n-icon>
                      </div>
                      <n-text style="font-size: 16px">
                        {{ $t('contentPackage.forms.newPackage.dragToUpload') }}
                      </n-text>
                      <n-p depth="3" style="margin: 8px 0 0 0">
                        {{ $t('contentPackage.forms.newPackage.uploadHint') }}
                      </n-p>
                    </n-upload-dragger>
                  </n-upload>
                </div>
                <div v-else class="banner-preview" @click="triggerFileInput">
                  <img :src="newPackageForm.banner_base64" alt="封面预览" />
                  <div class="banner-preview-overlay">
                    <n-button circle type="error" @click.stop="handleBannerRemove">
                      <template #icon>
                        <n-icon :component="TrashOutline" />
                      </template>
                    </n-button>
                    <n-button circle type="primary" @click.stop="triggerFileInput">
                      <template #icon>
                        <n-icon :component="CreateOutline" />
                      </template>
                    </n-button>
                  </div>
                </div>
                <!-- 隐藏的文件输入框，用于重新上传 -->
                <input
                  ref="fileInputRef"
                  type="file"
                  accept="image/*"
                  style="display: none"
                  @change="handleFileInputChange"
                />
              </div>
            </n-tab-pane>
          </n-tabs>
        </n-form-item>
      </n-form>
      <template #action>
        <n-space>
          <n-button @click="closeCreateDialog">{{ $t('contentPackage.actions.cancel') }}</n-button>
          <n-button type="primary" @click="createPackage" :loading="creating">
            {{ $t('contentPackage.actions.create') }}
          </n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- 删除确认对话框 -->
    <n-modal v-model:show="showDeleteDialog" preset="dialog" :title="$t('contentPackage.deleteDialog.title')">
      <n-alert type="warning" :title="$t('contentPackage.deleteDialog.warning')">
        <template #icon>
          <n-icon :component="WarningOutline" />
        </template>
        {{ $t('contentPackage.deleteDialog.message', { name: packageToDelete?.meta.name }) }}
      </n-alert>
      <template #action>
        <n-space>
          <n-button @click="showDeleteDialog = false">{{ $t('contentPackage.actions.cancel') }}</n-button>
          <n-button type="error" @click="confirmDeletePackage" :loading="deleting">
            {{ $t('contentPackage.actions.delete') }}
          </n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed, watch } from 'vue';
import { readPosition, remember } from '@/utils/workspaceSession';
import {
  useMessage,
  type FormInst,
  type FormRules,
  type UploadFileInfo
} from 'naive-ui';
import { useI18n } from 'vue-i18n';
import {
  AddOutline,
  RefreshOutline,
  TrashOutline,
  CubeOutline, FolderOpenOutline,
  WarningOutline,
  CloudUploadOutline,
  CreateOutline
} from '@vicons/ionicons5';
import { v4 as uuidv4 } from 'uuid';
import { packageFiles } from '@/utils/packageFiles';
import { ApiError, WorkspaceService } from '@/api';
import { LanguageConfigService } from '@/api/language-config-service';
import { getLanguageOptions } from '@/types/content-package';
import PackageEditor from '@/components/PackageEditor.vue';
import type {
  ContentPackage,
  ContentPackageFile,
  CreatePackageForm,
  ContentPackageMeta,
  PackageType
} from '@/types/content-package';
import {
  createDefaultMeta,
  createDefaultPackage,
  PACKAGE_TYPE_OPTIONS,
  LANGUAGE_OPTIONS
} from '@/types/content-package';

const message = useMessage();
const { t } = useI18n();

const emit = defineEmits<{
  'open-card': [filename: string];
}>();

// 内容包卡片列表点击 → 通知父级跳转到该卡编辑页
const handleOpenCard = (filename: string) => {
  emit('open-card', filename);
};

// 状态管理
const loading = ref(false);
const saving = ref(false);
const creating = ref(false);
const deleting = ref(false);

// 内容包相关
const packageList = ref<ContentPackageFile[]>([]);
const selectedPackage = ref<ContentPackageFile | null>(null);
watch(() => selectedPackage.value?.path, pack => remember({pack: pack || ''}), { flush: 'sync' });

// 新建内容包表单
const showCreatePackageDialog = ref(false);
const createFormRef = ref<FormInst | null>(null);
const newPackageForm = ref<CreatePackageForm>({
  name: '',
  slug: '',
  description: '',
  author: '',
  language: 'zh',
  types: [],
  external_link: '',
  banner_url: '',
  banner_base64: ''
});

// 删除确认对话框
const showDeleteDialog = ref(false);
const packageToDelete = ref<ContentPackageFile | null>(null);

// 文件输入框引用
const fileInputRef = ref<HTMLInputElement | null>(null);

// 表单验证规则
const createRules = computed((): FormRules => ({
  name: [
    { required: true, message: t('contentPackage.forms.validation.nameRequired'), trigger: ['input', 'blur'] },
    { min: 1, max: 100, message: t('contentPackage.forms.validation.nameLength'), trigger: ['input', 'blur'] },
    {
      pattern: /^[^\\/:*?"<>|]+$/,
      message: t('contentPackage.forms.validation.namePattern'),
      trigger: ['input', 'blur']
    }
  ],
  description: [
    { required: true, message: t('contentPackage.forms.validation.descriptionRequired'), trigger: ['input', 'blur'] },
    { min: 1, max: 1000, message: t('contentPackage.forms.validation.descriptionLength'), trigger: ['input', 'blur'] }
  ],
  author: [
    { required: true, message: t('contentPackage.forms.validation.authorRequired'), trigger: ['input', 'blur'] },
    { min: 1, max: 100, message: t('contentPackage.forms.validation.authorLength'), trigger: ['input', 'blur'] }
  ],
  language: [
    { required: true, message: t('contentPackage.forms.validation.languageRequired'), trigger: ['change', 'blur'] }
  ],
  types: [
    {
      required: true,
      validator: (rule: any, value: any) => {
        if (!value || !Array.isArray(value) || value.length === 0) {
          return new Error(t('contentPackage.forms.validation.typesRequired'));
        }
        return true;
      },
      trigger: ['change', 'blur']
    }
  ]
}));

// 本地化的语言选项
const configuredLanguages = ref<{ code: string; name: string }[]>([]);
const languageOptions = computed(() => {
  const fallback = getLanguageOptions(t);
  if (!configuredLanguages.value.length) return fallback;
  return configuredLanguages.value.map(({ code, name }) => ({
    value: code, label: fallback.find(item => item.value === code)?.label || name || code
  }));
});
const languageLabel = (code: string) => languageOptions.value.find(item => item.value === code)?.label || code;
onMounted(async () => {
  try {
    const { config } = await LanguageConfigService.getLanguageConfig();
    if (Array.isArray(config)) configuredLanguages.value = config;
  } catch (error) {
    console.warn('Could not load card languages', error);
  }
});

// 本地化的内容包类型选项
const packageTypeOptions = computed(() => [
  { label: t('contentPackage.packageTypes.investigators'), value: 'investigators' as PackageType },
  { label: t('contentPackage.packageTypes.player_cards'), value: 'player_cards' as PackageType },
  { label: t('contentPackage.packageTypes.campaign'), value: 'campaign' as PackageType }
]);

// 格式化内容包类型显示
const formatPackageTypes = (types: PackageType[]): string => {
  if (!Array.isArray(types) || !types.length) return t('contentPackage.messages.uncategorized');
  return types.map(type => {
    const option = packageTypeOptions.value.find(opt => opt.value === type);
    return option ? option.label : type;
  }).join('、');
};

// 确保ContentPackage目录存在
const ensureContentPackageDirectory = async () => {
  try {
    await WorkspaceService.createDirectory('ContentPackage');
  } catch (error) {
    console.log('ContentPackage目录已存在或创建失败:', error);
  }
};

// 加载所有内容包
const loadPackages = async (notify = false) => {
  loading.value = true;
  try {
    await ensureContentPackageDirectory();

    const response = await WorkspaceService.getFileTree();
    const packages: ContentPackageFile[] = [];
    for (const file of packageFiles(response.fileTree)) {
      try {
        const content = await WorkspaceService.getFileContent(file.path);
        const packageData: ContentPackage = JSON.parse(content);

        if (!Array.isArray(packageData.meta.types)) packageData.meta.types = [];
        packages.push({
          name: packageData.meta.name,
          path: file.path,
          meta: packageData.meta,
          banner_base64: packageData.banner_base64,
          cards: packageData.cards || [],
          encounter_sets: packageData.encounter_sets || []  // ✅ 添加这行
        });
      } catch (error) {
        console.error(`加载内容包文件失败: ${file.path}`, error);
      }
    }

    packageList.value = packages;

    if (!selectedPackage.value && !notify) {
      const last = readPosition()?.pack;
      selectedPackage.value = packageList.value.find(item => item.path === last) || null;
    }
    if (notify) message.success(t('contentPackage.messages.refreshSuccess'));
  } catch (error) {
    console.error('加载内容包列表失败:', error);
    message.error(t('contentPackage.messages.loadFailed'));
  } finally {
    loading.value = false;
  }
};

// 选择内容包
const selectPackage = async (pkg: ContentPackageFile) => {
  if (editor.value && !await editor.value.beforeTabChange()) return;
  selectedPackage.value = pkg;
};

// 更新选中的内容包
const updateSelectedPackage = (updatedPackage: ContentPackageFile) => {
  if (!updatedPackage || !updatedPackage.path) {
    console.error('updateSelectedPackage: updatedPackage 或 path 为空', updatedPackage);
    return;
  }

  if (selectedPackage.value && selectedPackage.value.path === updatedPackage.path) {
    Object.assign(selectedPackage.value, updatedPackage);
    const index = packageList.value.findIndex(pkg => pkg.path === updatedPackage.path);
    if (index > -1) {
      Object.assign(packageList.value[index], updatedPackage);
    }
  } else {
    selectedPackage.value = updatedPackage;
  }
};

// 处理封面上传
const handleBannerUpload = async (data: { file: UploadFileInfo, fileList: UploadFileInfo[] }) => {
  if (data.file.file) {
    handleFileUpload(data.file.file);
  }
};

// 处理封面移除
const handleBannerRemove = () => {
  newPackageForm.value.banner_base64 = '';
};

// 触发文件输入框
const triggerFileInput = () => {
  fileInputRef.value?.click();
};

// 处理文件输入框变化
const handleFileInputChange = (event: Event) => {
  const target = event.target as HTMLInputElement;
  if (target.files && target.files.length > 0) {
    const file = target.files[0];
    handleFileUpload(file);
  }
  // 清空输入框，允许重复选择同一个文件
  target.value = '';
};

// 处理文件上传
const handleFileUpload = (file: File) => {
  try {
    const reader = new FileReader();
    reader.onload = (e) => {
      if (e.target?.result) {
        newPackageForm.value.banner_base64 = e.target.result as string;
      }
    };
    reader.readAsDataURL(file);
  } catch (error) {
    console.error('读取封面文件失败:', error);
    message.error(t('contentPackage.messages.readBannerFailed'));
  }
};

// 创建新内容包
const createPackage = async () => {
  if (!createFormRef.value || creating.value) return;

  try {
    creating.value = true;
    await createFormRef.value.validate();
    const slug = newPackageForm.value.slug.trim();
    if (slug && (!/^[a-zA-Z0-9_-]+$/.test(slug) ||
        packageList.value.some(p => (p.meta.slug || p.meta.code) === slug))) {
      message.error(t('contentPackage.messages.invalidSlug'));
      return;
    }

    await ensureContentPackageDirectory();

    const meta: ContentPackageMeta = {
      ...createDefaultMeta(),
      code: uuidv4(),
      slug,
      name: newPackageForm.value.name,
      description: newPackageForm.value.description,
      author: newPackageForm.value.author,
      language: newPackageForm.value.language,
      types: newPackageForm.value.types,
      external_link: newPackageForm.value.external_link || '',
      banner_url: newPackageForm.value.banner_url || ''
    };

    const packageData: ContentPackage = {
      meta,
      banner_base64: newPackageForm.value.banner_base64,
      cards: []
    };

    const fileName = `${newPackageForm.value.name}.pack`;
    const filePath = `ContentPackage/${fileName}`;

    await WorkspaceService.createFile(fileName, JSON.stringify(packageData, null, 2), 'ContentPackage');

    const newPackage: ContentPackageFile = {
      name: packageData.meta.name,
      path: filePath,
      meta: packageData.meta,
      banner_base64: packageData.banner_base64,
      cards: []
    };

    packageList.value.push(newPackage);
    closeCreateDialog();
    message.success(t('contentPackage.messages.createSuccess'));
    selectPackage(newPackage);
  } catch (error) {
    if (error && typeof error === 'object' && 'errors' in error) {
      return;
    }
    if (error instanceof ApiError && error.code === 3021) {
      message.error(t('contentPackage.messages.duplicateName'));
      return;
    }
    console.error('创建内容包失败:', error);
    message.error(t('contentPackage.messages.createFailed'));
  } finally {
    creating.value = false;
  }
};

// 关闭创建对话框
const closeCreateDialog = () => {
  showCreatePackageDialog.value = false;
  newPackageForm.value = {
    name: '',
    slug: '',
    description: '',
    author: '',
    language: 'zh',
    types: [],
    external_link: '',
    banner_url: '',
    banner_base64: ''
  };
  createFormRef.value?.restoreValidation();
};

// 保存内容包
const editor = ref<InstanceType<typeof PackageEditor>>()
const savePackage = async (silent: boolean = false) => {
  if (!selectedPackage.value) return;
  saving.value = true;
  try {
    const packageData: ContentPackage = {
      meta: selectedPackage.value.meta,
      banner_base64: selectedPackage.value.banner_base64,
      cards: selectedPackage.value.cards || [],
      encounter_sets: selectedPackage.value.encounter_sets || []
    };
    await WorkspaceService.saveFileContent(
      selectedPackage.value.path,
      JSON.stringify(packageData, null, 2)
    );
    // 只有非静默模式才显示提示
    if (!silent) {
      message.success(t('contentPackage.messages.saveSuccess'));
    }
  } catch (error) {
    console.error('保存内容包失败:', error);
    message.error(t('contentPackage.messages.saveFailed'));
  } finally {
    saving.value = false;
  }
};

// 显示删除确认对话框
const showDeleteConfirm = (pkg: ContentPackageFile) => {
  packageToDelete.value = pkg;
  showDeleteDialog.value = true;
};

// 确认删除内容包
const confirmDeletePackage = async () => {
  if (!packageToDelete.value) return;

  deleting.value = true;
  try {
    await WorkspaceService.deleteItem(packageToDelete.value.path);

    const index = packageList.value.findIndex(p => p.path === packageToDelete.value!.path);
    if (index > -1) {
      packageList.value.splice(index, 1);
    }

    if (selectedPackage.value?.path === packageToDelete.value.path) {
      selectedPackage.value = null;
    }

    showDeleteDialog.value = false;
    packageToDelete.value = null;
    message.success(t('contentPackage.messages.deleteSuccess'));
  } catch (error) {
    console.error('删除内容包失败:', error);
    message.error(t('contentPackage.messages.deleteFailed'));
  } finally {
    deleting.value = false;
  }
};

// 键盘快捷键处理
const handleKeydown = (event: KeyboardEvent) => {
  if ((event.ctrlKey || event.metaKey) && event.code === 'KeyS') {
    event.preventDefault();
    if (selectedPackage.value && !saving.value) {
      editor.value?.handleSave();
    }
  }
};

// 组件挂载时加载数据
onMounted(() => {
  loadPackages();
  document.addEventListener('keydown', handleKeydown);
});

// 组件卸载时清理
onUnmounted(() => {
  document.removeEventListener('keydown', handleKeydown);
});
</script>

<style scoped>
.content-package-manager-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--bg-3);
}

.package-manager-header {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--sp5);
  background: var(--bg-3);
  color: var(--fg);
  border-bottom: 1px solid var(--line);
  height: var(--topbar-h);
}

.package-manager-header h2 {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 600;
  line-height: 1.1;
}

.header-actions .n-button {
  height: 32px;
}

.package-manager-content {
  flex: 1;
  display: flex;
  overflow: hidden;
  min-height: 0;
}

.package-list-panel {
  width: 320px;
  background: var(--bg-2);
  border-right: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.panel-header {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem 1.5rem;
  border-bottom: 1px solid var(--line);
  background: var(--bg-3);
}

.panel-header h3 {
  margin: 0;
  color: var(--fg);
  font-size: 1.1rem;
}

.package-list {
  flex: 1;
  min-height: 0;
  padding: 0.5rem;
}

.package-item {
  display: flex;
  align-items: center;
  padding: 1rem;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  margin-bottom: 0.5rem;
  position: relative;
  border: 1px solid transparent;
}

.package-item:hover {
  background: var(--bg-3);
  border-color: var(--fg-3);
}

.package-item.active {
  background: var(--blue-bg);
  border-left: 3px solid var(--blue);
  border-color: var(--blue);
}

.package-icon {
  font-size: 1.5rem;
  margin-right: 1rem;
  flex-shrink: 0;
}

.package-info {
  flex: 1;
  min-width: 0;
}

.package-name {
  font-weight: 500;
  color: var(--fg);
  margin-bottom: 0.25rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.package-meta {
  font-size: 0.75rem;
  color: var(--fg-2);
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.author {
  background: var(--blue-bg);
  color: var(--blue);
  padding: 0.125rem 0.375rem;
  border-radius: 4px;
  font-weight: 500;
  font-size: 0.7rem;
}

.no-package-selected {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-2);
  margin: 1rem;
  border-radius: 12px;
  border: 1px solid var(--line);
}

/* 表单对话框样式 */
.n-modal .n-form {
  max-height: 70vh;
  overflow-y: auto;
  scrollbar-width: none; /* Firefox */
  -ms-overflow-style: none; /* IE and Edge */
}

/* 隐藏滚动条 - Webkit浏览器 */
.n-modal .n-form::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
}

/* 上传区域样式 */
.n-upload-dragger {
  border: 2px dashed var(--line);
  border-radius: 6px;
  padding: 20px;
  text-align: center;
  background: var(--bg-3);
  transition: all 0.3s;
}

.n-upload-dragger:hover {
  border-color: var(--blue);
  background: var(--blue-bg);
}

/* 封面上传容器 */
.banner-upload-container {
  width: 100%;
}

.banner-upload-container .n-upload {
  width: 100%;
}

.upload-area {
  width: 100%;
}

.upload-area .n-upload {
  width: 100%;
}

/* 封面预览 */
.banner-preview {
  position: relative;
  width: 100%;
  max-width: 400px;
  height: 225px; /* 16:9 比例 */
  border-radius: 8px;
  overflow: hidden;
  border: 2px solid var(--line);
  background: var(--bg-3);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  cursor: pointer;
  transition: all 0.3s ease;
}

.banner-preview:hover {
  border-color: var(--blue);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.banner-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.banner-preview-overlay {
  position: absolute;
  top: 0;
  right: 0;
  padding: 8px;
  background: rgba(0, 0, 0, 0.5);
  border-bottom-left-radius: 8px;
  opacity: 0;
  transition: opacity 0.3s ease;
  display: flex;
  gap: 8px;
}

.banner-preview:hover .banner-preview-overlay {
  opacity: 1;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .package-list-panel {
    width: 280px;
  }
}

@media (max-width: 768px) {
  .package-manager-content {
    flex-direction: column;
  }

  .package-list-panel {
    width: 100%;
    max-height: 300px;
  }

  .package-list {
    padding: 0.25rem;
  }

  .package-item {
    padding: 0.75rem;
    margin-bottom: 0.25rem;
  }

  .package-icon {
    font-size: 1.25rem;
    margin-right: 0.75rem;
  }
}

/* 动画效果 */
.package-item {
  animation: fadeInUp 0.3s ease-out;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 滚动条样式 */
.n-scrollbar::-webkit-scrollbar {
  width: 6px;
}

.n-scrollbar::-webkit-scrollbar-track {
  background: var(--bg-3);
  border-radius: 3px;
}

.n-scrollbar::-webkit-scrollbar-thumb {
  background: var(--line-2);
  border-radius: 3px;
}

.n-scrollbar::-webkit-scrollbar-thumb:hover {
  background: var(--line-2);
}
</style>
