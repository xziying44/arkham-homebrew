import { computed, ref, shallowRef, watch } from 'vue';
import { httpClient } from '@/api/http-client';
import japanese from '@/config/glossary-ja.json';
import builtIn from '@/config/glossary.json';
import type { GlossaryEntry } from './glossary';

const preferenceKey = 'ah.trait-prediction';
export const predictionEnabled = ref(true);
try {
  predictionEnabled.value = localStorage.getItem(preferenceKey) !== 'off';
} catch { /* Storage unavailable; keep the in-memory setting. */ }
watch(predictionEnabled, enabled => {
  try {
    localStorage.setItem(preferenceKey, enabled ? 'on' : 'off');
  } catch { /* Private browsing can block local storage. */ }
});

const overrides = shallowRef<GlossaryEntry[]>([]);
export const entries = computed<GlossaryEntry[]>(() => {
  const merged = new Map((builtIn as GlossaryEntry[]).map(entry => [entry.id, entry]));
  for (const [id, ja] of Object.entries(japanese)) {
    const entry = merged.get(id);
    if (entry) merged.set(id, { ...entry, texts: { ja, ...entry.texts } });
  }
  for (const entry of overrides.value) {
    const texts = { ...merged.get(entry.id)?.texts, ...entry.texts };
    merged.set(entry.id, { ...entry, texts });
  }
  return [...merged.values()];
});

export const loadingGlossary = ref(false);
export const glossaryUnavailable = ref(false);
let request: Promise<void> | undefined;
export function loadGlossary() {
  if (request) return request;
  loadingGlossary.value = true;
  request = httpClient.get<GlossaryEntry[]>('/api/glossary')
    .then(({ data }) => {
      overrides.value = data.data ?? [];
      glossaryUnavailable.value = false;
    })
    .catch(() => {
      // Keep the built-in vocabulary usable and allow a later retry.
      glossaryUnavailable.value = true;
      request = undefined;
    })
    .finally(() => { loadingGlossary.value = false; });
  return request;
}

export async function importGlossary(batch: GlossaryEntry[]) {
  await loadGlossary();
  const { data } = await httpClient.post<GlossaryEntry[]>('/api/glossary', batch);
  overrides.value = data.data ?? [];
  glossaryUnavailable.value = false;
}
