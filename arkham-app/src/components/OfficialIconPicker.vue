<template>
  <section class="bank">
    <div class="filters">
      <n-input v-model:value="query" size="small" clearable :placeholder="t('cardEditor.icons.search')" />
      <n-checkbox v-model:checked="core">{{ t('cardEditor.icons.core') }}</n-checkbox>
      <span>{{ matches.length }}</span>
    </div>
    <n-spin v-if="pending" size="small" />
    <n-alert v-else-if="failed" type="error">{{ t('cardEditor.icons.error') }}</n-alert>
    <n-empty v-else-if="!matches.length" size="small" />
    <div v-else :key="query + core" class="choices" :class="{ footer: kind === 'footer' }">
      <button v-for="icon in matches" :key="icon.code" type="button"
              :title="[icon.name, ...icon.aliases].join(' · ')" @click="select(icon)">
        <img loading="lazy" alt="" :src="'data:image/svg+xml,' + encodeURIComponent(icon.svg)" />
        <span>{{ locale.startsWith('zh') ? icon.name : icon.aliases.find(a => /[A-Z]/.test(a)) || icon.name }}</span>
      </button>
    </div>
    <small>{{ t('cardEditor.icons.credit') }} · <a href="/official-icons/NOTICE.txt" target="_blank" rel="noopener">arkham.build</a></small>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import type { IconKind, IconSource } from '@/api/card-icons'

interface SymbolEntry {
  code: string
  glyph: string
  name: string
  aliases: string[]
  core: boolean
  svg: string
}
const props = defineProps<{kind: IconKind}>()
const emit = defineEmits<{choose: [icon: IconSource]}>()
const { t, locale } = useI18n()
const entries = shallowRef<SymbolEntry[]>([])
const pending = ref(true), failed = ref(false), query = ref(''), core = ref(false)
const matches = computed(() => {
  const term = query.value.trim().toLowerCase()
  return entries.value.filter(i => (!core.value || i.core) &&
    (!term || [i.name, i.glyph, ...i.aliases].join(' ').toLowerCase().includes(term)))
})
onMounted(async () => {
  try {
    const response = await fetch('/official-icons/' + props.kind + '.json')
    if (!response.ok) throw new Error()
    entries.value = await response.json()
  } catch {
    failed.value = true
  } finally {
    pending.value = false
  }
})
function select(icon: SymbolEntry) {
  emit('choose', { filename: 'official-' + props.kind + '-' + icon.code + '.svg', svg: icon.svg })
}
</script>

<style scoped>
.bank { display:grid; gap:12px; padding-top:16px }
.filters { display:flex; align-items:center; gap:12px; white-space:nowrap }
.filters .n-input { flex:1; min-width:0 }
.filters span,small { color:var(--text-2) }
.choices { display:grid; grid-template-columns:repeat(auto-fill,minmax(82px,1fr)); gap:6px; max-height:min(44dvh,366px); overflow:auto; padding:3px }
button { display:grid; justify-items:center; gap:5px; background:transparent; color:inherit; cursor:pointer; padding:8px 3px; border-radius:6px; border:1px solid var(--line-2); font-size:12px; min-width:0 }
button:is(:hover,:focus-visible) { outline:2px solid var(--primary,#2878da); outline-offset:-2px }
button span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; width:100% }
img { box-sizing:content-box; width:32px; height:32px; padding:6px; background:#edf3f8; border-radius:5px }
.footer img { background:#132b42 }
a { color:inherit }
</style>
