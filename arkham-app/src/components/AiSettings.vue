<template>
  <section class="ai-settings" :aria-busy="busy" @keydown="shortcut">
    <div v-if="loading" class="row"><n-spin size="small" /> {{ tr('正在读取工作区配置…', 'Loading workspace settings…') }}</div>
    <template v-else-if="model && saved">
      <div class="row">
        <n-radio-group :value="model.provider" :disabled="busy" size="small"
          :aria-label="tr('翻译服务', 'Translation service')" @update:value="switchProvider">
          <n-radio-button value="off">{{ tr('关闭', 'Off') }}</n-radio-button>
          <n-radio-button value="local">{{ tr('本地模型', 'Local') }}</n-radio-button>
          <n-radio-button value="cloud">{{ tr('云端 API', 'Cloud API') }}</n-radio-button>
        </n-radio-group>
        <small class="project" :title="saved.workspace">{{ saved.workspace }}</small>
      </div>

      <p v-if="model.provider === 'off'">
        {{ tr('卡库匹配、OCR 和已安装的插画修复模型仍可使用。选择翻译服务后，可为导入卡牌和多语言文本生成译文。', 'Catalog lookup, OCR and installed art models still work. Select a provider to translate imports and multilingual cards.') }}
      </p>
      <template v-else>
        <p v-if="model.provider === 'local'">
          {{ tr('在制卡器服务器上启动兼容 OpenAI 的推理服务，加载自己的模型，再选择地址或手动填写。', 'Start an OpenAI-compatible server on the card maker host, load your model, then select or enter its address.') }}
        </p>
        <p v-else>
          {{ tr('翻译时会将选中的文字和提示词发送到下方服务。卡图留在制卡器内。', 'Translation sends selected text and prompts to the provider below. Card images stay on the card maker server.') }}
        </p>
        <div class="connection">
          <label>
            <span class="row">
              {{ tr('服务根地址', 'Base URL') }}
              <template v-if="model.provider === 'local'">
                <n-button v-for="preset in presets" :key="preset.name" text type="primary" size="tiny"
                  :disabled="busy" @click.prevent="setUrl(preset.url)">{{ preset.name }}</n-button>
              </template>
            </span>
            <n-input :value="model.baseUrl" :disabled="busy" :placeholder="defaultUrl(model.provider)"
              :input-props="{ spellcheck: false, autocomplete: 'off' }" @update:value="setUrl" />
          </label>
          <label>
            <span>{{ tr('模型 ID', 'Model ID') }}</span>
            <n-input v-model:value="model.model" :disabled="busy"
              :input-props="{ spellcheck: false, autocomplete: 'off' }"
              :placeholder="tr('服务中的精确模型名', 'Exact model name')" @update:value="resetNotice" />
          </label>
        </div>
        <small>{{ tr('填写到 /v1 或服务商指定的前缀，系统自动附加 /chat/completions。', 'Include /v1 or your provider’s prefix. The app appends /chat/completions.') }}</small>
        <label>
          <span class="row">
            API Key {{ model.provider === 'local' ? tr('（可选）', '(optional)') : '' }}
            <n-button v-if="canReuse && model.provider === 'local'" text size="tiny" :disabled="busy"
              @click.prevent="toggleClear">
              {{ clearKey ? tr('撤销移除', 'Undo removal') : tr('移除已存密钥', 'Remove saved key') }}
            </n-button>
          </span>
          <n-input v-model:value="key" type="password" show-password-on="click" :maxlength="4096" :disabled="busy || clearKey"
            :input-props="{ autocomplete: 'new-password', spellcheck: false }"
            :placeholder="clearKey ? tr('保存时移除', 'Remove on save') : canReuse ? tr('已保存，留空沿用', 'Saved · leave blank to reuse') : tr('输入服务密钥', 'Enter API key')"
            @update:value="resetNotice" />
        </label>
        <small>{{ tr('密钥保存在服务器的私有配置目录。更换地址后须重新填写。', 'Keys are saved in the server’s private configuration directory. Enter a new key after changing the address.') }}</small>

        <label class="instructions">
          <span>{{ tr('项目术语与译风（可选）', 'Project terms and style (optional)') }}</span>
          <n-input v-model:value="model.instructions" type="textarea" :disabled="busy" :maxlength="500" show-count
            :autosize="{ minRows: 2, maxRows: 4 }" @update:value="resetNotice"
            :placeholder="tr('例如，Dreamlands 统一译作「幻梦境」。短句更省 token。', 'Example: translate 幻梦境 as Dreamlands. Keep it short to save tokens.')" />
        </label>
      </template>

      <small v-if="model.provider === 'off' && saved.provider !== 'off'" class="warning">
        {{ tr('保存后将移除当前工作区的连接信息和密钥。术语要求会保留。', 'Saving removes the connection and key for this workspace. Project instructions are retained.') }}
      </small>
      <details>
        <summary>{{ tr('内置提示词与本地修复说明', 'Built-in prompts and local art restoration') }}</summary>
        <p class="guide">{{ tr('按所选字段组合提示词。相同的文字、模型、术语与设置会复用本地译文缓存。', 'Prompts follow the selected fields. Matching text, model, terms and settings reuse cached translations.') }}</p>
        <div v-for="(text, id) in saved.prompts" :key="id" class="prompt">
          <strong>{{ titles[id] || id }}</strong>
          <p>{{ text }}</p>
        </div>
      </details>
      <small v-if="model.provider !== 'off'">{{ tr('保存后可测试连接。测试只查询 /models，不提交卡牌文字。', 'Save before testing. The test only requests /models and sends no card text.') }}</small>
      <n-alert v-if="notice" :type="notice.type" :show-icon="false" role="status">{{ notice.text }}</n-alert>
      <footer class="row">
        <n-button v-if="model.provider !== 'off'" :loading="testing" :disabled="busy || dirty" @click="test">
          {{ tr('测试连接', 'Test connection') }}
        </n-button>
        <n-button type="primary" :loading="saving" :disabled="busy || !dirty" @click="save">
          {{ tr('保存 AI 设置', 'Save AI settings') }}
        </n-button>
      </footer>
    </template>
    <n-alert v-else type="error" :show-icon="false">
      {{ notice?.text }}
      <n-button text @click="load">{{ tr('重试', 'Retry') }}</n-button>
    </n-alert>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { getAISettings, saveAISettings, testAISettings, type AISettings } from '@/api/ai';

type Provider = AISettings['provider'];
const emit = defineEmits<{ saved: [settings: AISettings]; busy: [value: boolean] }>();
const { locale } = useI18n();
const tr = (zh: string, en: string) => locale.value === 'en' ? en : zh;
const presets = [
  { name: 'Ollama', url: 'http://127.0.0.1:11434/v1' },
  { name: 'LM Studio', url: 'http://127.0.0.1:1234/v1' },
];
const defaultUrl = (provider: Provider) => provider === 'local' ? presets[0].url : 'https://api.openai.com/v1';
const titles = computed<Record<string, string>>(() => ({
  translation: tr('翻译通则', 'Translation'), rules: tr('规则文本', 'Rules'),
  flavor: tr('风味文本', 'Flavor'), glossary: tr('术语', 'Glossary'), art: tr('本地插画修复', 'Local art restoration'),
}));

const model = ref<AISettings>();
const saved = ref<AISettings>();
const key = ref('');
const clearKey = ref(false);
const notice = ref<{type: 'success' | 'error'; text: string}>();
const loading = ref(true);
const saving = ref(false);
const testing = ref(false);
const busy = computed(() => loading.value || saving.value || testing.value);
watch(busy, value => emit('busy', value), { immediate: true });
const canReuse = computed(() => saved.value?.hasKey && model.value?.provider === saved.value.provider &&
  model.value.baseUrl.trim() === saved.value.baseUrl);
const dirty = computed(() => !!key.value || clearKey.value ||
  (['provider', 'baseUrl', 'model', 'instructions'] as const).some(k => model.value?.[k] !== saved.value?.[k]));

function resetNotice() { notice.value = undefined; }
function fail(text: string) { notice.value = { type: 'error', text }; }
function accept(settings: AISettings) {
  saved.value = settings;
  model.value = { ...settings };
  key.value = '';
  clearKey.value = false;
}
async function load() {
  loading.value = true;
  resetNotice();
  try { accept(await getAISettings()); }
  catch (error) { fail(error instanceof Error ? error.message : tr('无法加载配置', 'Could not load settings')); }
  finally { loading.value = false; }
}
onMounted(load);

function setUrl(url: string) {
  if (!model.value || model.value.baseUrl === url) return;
  model.value.baseUrl = url;
  key.value = '';
  clearKey.value = false;
  resetNotice();
}
function switchProvider(provider: unknown) {
  if (provider !== 'cloud' && provider !== 'local' && provider !== 'off') return;
  if (!model.value || model.value.provider === provider || !saved.value) return;
  const previous = saved.value.provider === provider;
  model.value.provider = provider;
  model.value.baseUrl = previous ? saved.value.baseUrl : provider === 'local' ? defaultUrl(provider) : '';
  model.value.model = previous ? saved.value.model : '';
  key.value = '';
  clearKey.value = provider === 'off' && saved.value.hasKey;
  resetNotice();
}
function toggleClear() {
  key.value = '';
  clearKey.value = !clearKey.value;
  resetNotice();
}
function validate(v: AISettings) {
  if (v.provider === 'off') return '';
  const local = v.provider === 'local';
  try {
    const url = new URL(v.baseUrl);
    const loopback = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
    if (url.username || url.password || url.search || url.hash || local !== loopback ||
        !(local ? ['https:', 'http:'].includes(url.protocol) : url.protocol === 'https:')) throw new Error();
  } catch {
    return local ? tr('本地地址仅支持 localhost、127.0.0.1 或 [::1]。', 'Use localhost, 127.0.0.1 or [::1].')
      : tr('请填写云端 HTTPS 根地址，去掉密钥、参数和片段。', 'Use an HTTPS base URL without credentials, query or fragment.');
  }
  if (/\/(?:chat\/completions|models)\/?$/i.test(v.baseUrl)) return tr('请去掉地址末尾的接口路径。', 'Remove the endpoint suffix.');
  if (!v.model) return tr('请填写模型 ID。', 'Enter the model ID.');
  if (!local && !canReuse.value && !key.value.trim()) return tr('请填写云端 API Key。', 'Enter your cloud API key.');
  return '';
}
async function save() {
  if (!model.value || busy.value || !dirty.value) return;
  const v = { ...model.value, baseUrl: model.value.baseUrl.trim(), model: model.value.model.trim() };
  const error = validate(v);
  if (error) return fail(error);
  saving.value = true;
  resetNotice();
  try {
    const next = await saveAISettings({ ...v, apiKey: key.value.trim() || undefined,
      clearKey: clearKey.value || (!canReuse.value && !key.value.trim() && !!saved.value?.hasKey) });
    accept(next);
    notice.value = { type: 'success', text: tr('已保存到当前工作区。', 'Saved for this workspace.') };
    emit('saved', next);
  } catch (error) { fail(error instanceof Error ? error.message : tr('保存失败', 'Save failed')); }
  finally { saving.value = false; }
}
async function test() {
  if (!saved.value || busy.value || dirty.value) return;
  testing.value = true;
  resetNotice();
  try {
    const result = await testAISettings(saved.value.revision);
    if (!result.ok) return fail(tr('未能访问模型列表。', 'Could not access the model list.'));
    notice.value = { type: 'success', text: tr('已连接，已找到指定模型。', 'Connected. Model found.') };
  } catch (error) { fail(error instanceof Error ? error.message : tr('连接失败', 'Connection failed')); }
  finally { testing.value = false; }
}
function shortcut(e: KeyboardEvent) {
  if (e.code === 'KeyS' && (e.ctrlKey || e.metaKey)) {
    e.stopPropagation();
    e.preventDefault();
    void save();
  }
}
</script>

<style scoped>
.ai-settings { display: grid; gap: 10px; color: var(--fg); container-type: inline-size; min-width: 0; }
.row { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.project { margin-left: auto; max-width: 100%; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.connection { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); gap: 12px; }
label { display: grid; gap: 6px; min-width: 0; }
label > span { min-height: 20px; font-weight: 500; }
p, small { margin: 0; font-size: var(--fs-sm); color: var(--fg-2); overflow-wrap: anywhere; }
label + small, .connection + small { margin-top: -5px; }
details { padding-top: 10px; border-top: 1px solid var(--line); }
summary { color: var(--blue); cursor: pointer; }
.warning { color: var(--amber); }
.prompt, .guide { margin-top: 10px; }
.prompt p { margin-top: 4px; white-space: pre-wrap; }
footer.row { justify-content: flex-end; padding-top: 4px; }
@container (max-width: 490px) { .connection { grid-template-columns: 1fr; gap: 8px; } }
</style>
