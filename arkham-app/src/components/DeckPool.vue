<template>
  <n-button size="small" secondary type="primary" @click="open">{{ label('title') }}</n-button>
  <n-modal v-model:show="visible" preset="card" class="deck-pool" :title="label('title')"
    style="width: min(900px, 96vw)" :bordered="false">
    <div class="pool-body">
      <header>
        <div>
          <strong v-if="cards.length && !result.error">{{ label('summary', { n: result.rows.length, total: cards.length }) }}</strong>
          <div class="source">{{ source }}</div>
        </div>
        <n-space size="small">
          <n-button size="small" :loading="loading" @click="reload">{{ label('reset') }}</n-button>
          <n-button size="small" :disabled="loading" @click="input?.click()">{{ label('load') }}</n-button>
        </n-space>
        <input ref="input" type="file" hidden accept=".json,application/json" @change="importFile" />
      </header>
      <n-alert v-if="error" type="warning">{{ error }}</n-alert>
      <n-alert v-if="result.error" type="error">{{ label('error') }} {{ result.error }}</n-alert>
      <template v-if="cards.length">
        <div v-for="branch in branches" :key="branch.index" class="branch">
          {{ ruleName(branch.index) }}
          <n-select v-model:value="choices[branch.index]" clearable size="small"
            :options="branch.options" :placeholder="label('choice')" />
        </div>
        <div class="rules">
          <n-button size="small" :type="selected === null ? 'primary' : 'default'" @click="selected = null">
            {{ label('all') }}
          </n-button>
          <template v-for="(rule, i) in rules" :key="i">
            <n-button v-if="!rule.virtual && !rule.deck_size_select?.length" size="small"
              :type="rule.not ? 'error' : (selected === i ? 'primary' : 'default')" :secondary="!!rule.not && selected !== i"
              @click="selected = selected === i ? null : i">
              {{ ruleName(i) }} · {{ rule.not ? label('excluded', {n: result.counts[i] ?? 0}) : result.counts[i] ?? 0 }}
            </n-button>
          </template>
        </div>
        <div class="source">{{ label(rules.length ? 'hint' : 'noRules') }}</div>
        <div class="filters">
          <n-input v-model:value="query" clearable :placeholder="label('query')" />
          <n-select v-model:value="faction" clearable :options="factions" :placeholder="label('faction')" />
          <n-select v-model:value="type" clearable :options="types" :placeholder="label('type')" />
          <n-select v-model:value="level" clearable :options="levels" :placeholder="label('level')" />
        </div>
        <div v-if="selected != null && rules[selected]?.not" class="review">{{ label('blocked') }}</div>
        <div ref="scroll" class="results">
          <div v-if="!filtered.length" class="empty">{{ label('empty') }}</div>
          <details v-for="{card, index} in pageRows" :key="card.code">
            <summary>
              <span><b>{{ card.name }}</b> <small>{{ card.code }}</small></span>
              <span>{{ card.factions.map(factionName).join(' / ') }}</span>
              <span>{{ types.find(o => o.value === card.type_code)?.label }} · {{ card.level }}</span>
              <span>{{ ruleName(index) }}
                <small v-if="rules[index]?.limit">{{ label('limit', { n: rules[index].limit }) }}</small>
                <small v-if="card.restrictions && !card.requiredTraits.length" class="review">{{ label('review') }}</small>
              </span>
            </summary>
            <div class="detail">
              <b>{{ card.traits || card.real_traits }}</b>
              <div v-if="card.restrictions" class="review">{{ label('review') }} · {{ card.requiredTraits.join(' / ') || card.restrictions }}</div>
              <p>{{ card.text || card.real_text }}</p>
              <a v-if="/^[0-9]{5}[a-z]*$/i.test(card.code)" :href="'https://arkham.build/card/' + card.code"
                target="_blank" rel="noopener noreferrer">{{ label('open') }} ↗</a>
            </div>
          </details>
        </div>
        <footer>
          <span>{{ label('results', {n: filtered.length}) }}</span>
          <n-pagination v-model:page="page" :item-count="filtered.length" :page-size="pageSize" :page-slot="5" size="small" />
        </footer>
      </template>
    </div>
  </n-modal>
</template>

<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { evaluatePool, readCardPool, type DeckRule, type PoolCard } from '../utils/deckPool';

type Option = { value: string; label: string };
const props = defineProps<{ rules: DeckRule[]; traits?: string[]; factions: Option[]; types: Option[] }>();
const { t } = useI18n();
const label = (key: string, args = {}) => t('deckOptionEditor.pool.' + key, args);
const cards = shallowRef<PoolCard[]>([]);
const visible = ref(false);
const source = ref('');
const error = ref('');
const loading = ref(false);
const input = ref<HTMLInputElement>();
const scroll = ref<HTMLElement>();
const query = ref('');
const type = ref<string | null>(null);
const faction = ref<string | null>(null);
const level = ref<number | null>(null);
const selected = ref<number | null>(null);
const choices = ref<Record<number, string>>({});
const page = ref(1);
const pageSize = 30;
const levels = computed(() => [...new Set(cards.value.map(c => c.level))].sort((a,b) => a-b)
  .map(value => ({ label: String(value), value })));
const factionName = (f: string) => props.factions.find(o => o.value === f)?.label ?? f;
const ruleName = (i: number) => {
  const rule = props.rules[i];
  return rule?.name && rule.name !== rule.id ? (i + 1) + ' · ' + rule.name : rule?.id || '#' + (i + 1);
};
const branches = computed(() => props.rules.map((rule, index) => ({
  index,
  options: rule.faction_select?.length
    ? rule.faction_select.map(value => ({ label: factionName(value), value }))
    : (rule.option_select ?? []).map((o, i) => ({ label: o.name || o.id || '#' + (i+1), value: o.id }))
})).filter(b => b.options.length));

function setCards(data: unknown) {
  cards.value = readCardPool(data);
  query.value = '';
  selected.value = null;
  faction.value = type.value = null;
  level.value = null;
}
async function open() {
  visible.value = true;
  selected.value = null;
  choices.value = {};
  if (!cards.value.length && !loading.value) await reload();
}
async function reload() {
  loading.value = true;
  error.value = '';
  try {
    const response = await fetch('/api/deck/cards', { cache: 'no-store' });
    if (response.status === 404) {
      error.value = label('missing');
      return;
    }
    if (!response.ok) throw new Error();
    setCards(await response.json());
    source.value = label(response.headers.get('X-Card-Source') === 'workspace' ? 'workspace' : 'local') + ' · cards.json';
  } catch {
    error.value = label('invalid');
  } finally {
    loading.value = false;
  }
}
async function importFile() {
  const file = input.value?.files?.[0];
  if (!file) return;
  loading.value = true;
  try {
    setCards(JSON.parse(await file.text()));
    source.value = file.name;
    error.value = '';
  } catch {
    error.value = label('invalid');
  } finally {
    loading.value = false;
    if (input.value) input.value.value = '';
  }
}
const result = computed(() => {
  try {
    return { ...evaluatePool(visible.value ? cards.value : [], props.rules, choices.value, props.traits), error: '' };
  } catch (e) {
    return { rows: [], excluded: [], counts: [], error: (e as Error).message };
  }
});
const filtered = computed(() => {
  const q = query.value.trim().toLowerCase();
  const list = selected.value != null && props.rules[selected.value]?.not ? result.value.excluded : result.value.rows;
  return list.filter(({card, index}) =>
    (selected.value == null || index === selected.value) &&
    (!type.value || card.type_code === type.value) &&
    (!faction.value || card.factions.includes(faction.value)) &&
    (level.value == null || card.level === level.value) &&
    (!q || card.search.includes(q)));
});
const pageRows = computed(() => filtered.value.slice((page.value-1)*pageSize, page.value*pageSize));
watch(filtered, () => { page.value = 1; });
watch([page, filtered], () => scroll.value?.scrollTo(0, 0));
</script>

<style scoped>
.pool-body { display: grid; gap: 12px; max-height: 76vh; overflow: auto; grid-template-rows: auto; }
.pool-body > * { min-width: 0; }
header, footer, .rules, .branch { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
header, footer { justify-content: space-between; }
.source, small, footer { font-size: var(--fs-sm); color: var(--fg-3); }
.filters { display: grid; gap: 8px; grid-template-columns: 2fr 1fr 1fr .8fr; }
.branch .n-select { max-width: 240px; }
.results { min-height: 120px; max-height: 46vh; overflow: auto; border-block: 1px solid var(--line); }
details + details { border-top: 1px solid var(--line); }
summary { display: grid; grid-template-columns: 2fr 1.2fr 1fr 1.6fr; align-items: center; gap: 8px; cursor: pointer; padding: 10px; overflow-wrap: anywhere; }
summary::marker { content: ''; }
summary span:first-child::before { content: '▸'; color: var(--fg-3); margin-right: 8px; }
details[open] summary span:first-child::before { content: '▾'; }
summary:hover, details[open] { background: var(--bg-2); }
.detail { padding: 0 24px 14px; overflow-wrap: anywhere; }
.detail p { white-space: pre-line; }
.review { color: var(--fg-2); font-weight: bold; }
a { color: var(--blue); }
.empty { padding: 28px; text-align: center; }
@media (max-width: 660px) {
  .filters, summary { grid-template-columns: 1fr 1fr; }
  .pool-body { font-size: 13px; }
}
</style>
