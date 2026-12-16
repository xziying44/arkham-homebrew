<template>
  <n-modal :show="true" preset="card" style="width:min(920px,96vw)"
    :title="tr('词汇库', 'Glossary')" :closable="!saving" :close-on-esc="!saving"
    :mask-closable="!saving" @update:show="!$event && emit('close')">
    <section class="glossary">
      <div class="bar">
        <n-input v-model:value="query" class="search" clearable
          :placeholder="tr('搜索各语言词汇或 ID', 'Search all languages or IDs')">
          <template #prefix><n-icon :component="SearchOutline" /></template>
        </n-input>
        <n-select class="category" v-model:value="category" :options="options"
          :aria-label="tr('词汇分类', 'Category')" />
        <label>
          {{ tr('特性输入预测', 'Suggest traits') }}
          <n-switch size="small" v-model:value="predictionEnabled"
            :aria-label="tr('特性输入预测', 'Suggest traits')" />
        </label>
      </div>
      <n-alert v-if="glossaryUnavailable" type="warning" :show-icon="false">
        {{ tr('无法读取自定义词汇，暂时仅显示内置词汇。', 'Only built-in terms are available.') }}
        <n-button text @click="loadGlossary()">{{ tr('重试', 'Retry') }}</n-button>
      </n-alert>
      <div class="results">
        <table>
          <thead>
            <tr>
              <th scope="col">{{ tr('分类', 'Category') }}</th>
              <th v-for="language in columns" :key="language.code" scope="col">
                {{ language.name }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="entry in rows" :key="entry.id" :title="entry.id">
              <td><span class="tag">{{ labels[entry.category] }}</span></td>
              <td v-for="language in columns" :key="language.code">{{ entry.texts[language.code] || '—' }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!rows.length">{{ tr('没有匹配的词条', 'No matching entries') }}</p>
      </div>
      <div class="bar footer">
        <span>{{ filtered.length }} {{ tr('条', 'entries') }}</span>
        <n-pagination v-if="filtered.length > limit" simple size="small" v-model:page="page"
          :item-count="filtered.length" :page-size="limit" />
        <div class="tools">
          <input hidden ref="fileInput" type="file" accept=".json,application/json" @change="stageFile" />
          <n-button size="small" :disabled="busy" @click="fileInput?.click()">
            <template #icon><n-icon :component="CloudUploadOutline" /></template>
            {{ tr('导入 JSON', 'Import JSON') }}
          </n-button>
          <n-button size="small" :disabled="busy" @click="download">
            <template #icon><n-icon :component="DownloadOutline" /></template>
            {{ tr('导出全部', 'Export all') }}
          </n-button>
        </div>
      </div>
      <n-alert v-if="staged" type="info" :show-icon="false">
        {{ tr('即将导入', 'Import') }} {{ staged.length }}
        {{ tr('条词汇。相同 ID 只更新文件中提供的语言，所有工作区共用。', 'entries across workspaces. Only supplied translations for matching IDs will be updated.') }}
        <div class="tools confirm">
          <n-button size="small" :disabled="saving" @click="staged = null">{{ tr('取消', 'Cancel') }}</n-button>
          <n-button size="small" type="primary" :loading="saving" @click="confirmImport">
            {{ tr('确认导入', 'Confirm import') }}
          </n-button>
        </div>
      </n-alert>
      <details v-else>
        <summary>{{ tr('查看导入格式', 'Import format') }}</summary>
        <code>[{"id":"trait:item","category":"trait","texts":{"zh":"道具","en":"Item"}}]</code>
        {{ tr('分类与 ID 前缀需一致，可用 trait、class、type、keyword。缺少译文时省略对应语言。', 'Use trait, class, type or keyword for both the category and ID prefix. Omit unavailable translations.') }}
      </details>
    </section>
  </n-modal>
</template>

<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue';
import { useMessage } from 'naive-ui';
import { useI18n } from 'vue-i18n';
import { CloudUploadOutline, DownloadOutline, SearchOutline } from '@vicons/ionicons5';
import { searchText, type GlossaryEntry } from '@/utils/glossary';
import {
  entries, loadGlossary, importGlossary, predictionEnabled, glossaryUnavailable, loadingGlossary,
} from '@/utils/useGlossary';

const props = defineProps<{ languages: { name: string; code: string }[] }>();
const emit = defineEmits<{ close: [] }>();
const message = useMessage();
const { locale } = useI18n();
const tr = (zh: string, en: string) => locale.value === 'en' ? en : zh;
void loadGlossary();

const query = ref('');
const category = ref('');
const labels = computed(() => ({
  trait: tr('特性', 'Trait'), class: tr('职阶', 'Class'),
  type: tr('卡牌类型', 'Card type'), keyword: tr('关键词', 'Keyword'),
}));
const options = computed(() => [
  { label: tr('全部分类', 'All categories'), value: '' },
  ...Object.entries(labels.value).map(([value, label]) => ({ label, value })),
]);
const columns = computed(() => {
  const names = new Map(props.languages.map(lang => [lang.code, lang.name]));
  const codes = new Set(entries.value.flatMap(entry => Object.keys(entry.texts)));
  const order = new Set(['zh', 'en', 'zh-CHT', 'pl', ...codes]);
  return [...order].filter(code => codes.has(code)).map(code => ({ code, name: names.get(code) || code }));
});

const limit = 40;
const page = ref(1);
const filtered = computed(() => {
  const search = searchText(query.value);
  return entries.value.filter(entry => (!category.value || entry.category === category.value) &&
    (!search || [entry.id, ...Object.values(entry.texts)].some(text => searchText(text).includes(search))));
});
const rows = computed(() => filtered.value.slice((page.value - 1) * limit, page.value * limit));
watch(filtered, () => { page.value = 1; });

const fileInput = ref<HTMLInputElement>();
const staged = shallowRef<GlossaryEntry[] | null>(null);
const saving = ref(false);
const busy = computed(() => saving.value || loadingGlossary.value || glossaryUnavailable.value);

async function stageFile(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = '';
  if (!file) return;
  staged.value = null;
  if (file.size > 2 * 1024 * 1024) {
    message.error(tr('词汇文件不能超过 2 MiB', 'File exceeds 2 MiB'));
    return;
  }
  try {
    const batch = JSON.parse(await file.text());
    if (!Array.isArray(batch) || !batch.length) throw new Error();
    staged.value = batch;
  } catch {
    message.error(tr('请选择包含词条数组的 JSON 文件', 'Choose a JSON array of entries'));
  }
}

async function confirmImport() {
  if (!staged.value || saving.value) return;
  saving.value = true;
  try {
    await importGlossary(staged.value);
    staged.value = null;
    message.success(tr('词汇已导入', 'Glossary imported'));
  } catch (error) {
    message.error(error instanceof Error ? error.message : tr('导入失败', 'Import failed'));
  } finally {
    saving.value = false;
  }
}

function download() {
  const file = new Blob([JSON.stringify(entries.value)], { type: 'application/json' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = 'glossary.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
</script>

<style scoped>
.glossary { display: flex; flex-direction: column; gap: 12px; color: var(--fg); max-height: 74vh; overflow: auto; }
.bar, .tools, label { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
label, .tools { margin-left: auto; }
.search { flex: 1 1 175px; }
.category { width: 138px; }
.results { flex: 1 1 46vh; min-height: 145px; overflow: auto; border: 1px solid var(--line); border-radius: var(--r); }
table { width: 100%; text-align: left; border-collapse: separate; border-spacing: 0; }
td, th { padding: 9px 13px; border-bottom: 1px solid var(--line); white-space: nowrap; }
th { position: sticky; top: 0; background: var(--bg-3); font-weight: 600; }
tbody tr:hover { background: var(--bg-3); }
.tag { color: var(--blue); background: var(--blue-bg); border-radius: var(--r-sm); padding: 2px 7px; font-size: 12px; }
.footer, details, p { color: var(--fg-2); font-size: 13px; }
p { padding: 30px; text-align: center; }
.confirm { justify-content: flex-end; margin-top: 8px; }
summary { cursor: pointer; color: var(--blue); }
code { display: block; margin: 6px 0; overflow-wrap: anywhere; }
</style>
