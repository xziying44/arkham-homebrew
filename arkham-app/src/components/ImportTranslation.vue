<template>
  <AiTranslate v-if="candidates.length && source !== target" :source="source" :target="target"
    :fields="candidates" :disabled="disabled" @working="emit('working', $event)" @apply="apply" />
</template>
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AiTranslate from './AiTranslate.vue'

const props = defineProps<{
  source: string
  target: string
  card: Record<string, any>
  fields: string[]
  disabled?: boolean
}>()
const emit = defineEmits<{apply: [card: Record<string, any>]; working: [value: boolean]}>()
const { locale } = useI18n()
const labels = { name:['卡名','Name'], subtitle:['副标题','Subtitle'], body:['正文','Rules'], flavor:['风味文本','Flavor'] }
const candidates = computed(() => {
  const result: {key:string; source:string; label:string; current?:string}[] = []
  const card = props.card
  const original = card.translations?.[props.source]?.front || {}
  for (const [key,title] of Object.entries(labels)) {
    if (props.fields?.includes(key) && typeof card[key] === 'string' && card[key].trim()) {
      const source = original[key] || card[key]
      result.push({ key, source, label:title[locale.value==='en'?1:0], current: source !== card[key] ? card[key] : '' })
    }
  }
  if (props.fields?.includes('traits')) {
    for (const trait of card.traits || []) {
      const source = original['trait:' + trait] || trait
      const key = 'trait:' + source
      if (!result.some(f => f.key === key)) result.push({key,source,label:locale.value==='en'?'Trait':'特性',current:source!==trait?trait:''})
    }
  }
  return result
})
function apply(changes:Record<string,string>) {
  const {card,source,target} = props
  const translations = {...card.translations}
  const original = {...translations[source]?.front}
  const next = {...card,language:target,back:{...card.back,language:target},translations} as Record<string,any>
  for (const key of Object.keys(labels)) {
    if (!changes[key]) continue
    original[key] ||= card[key]
    next[key] = changes[key]
    if (['name','subtitle'].includes(key) && card.back?.[key]===card[key]) next.back[key] = changes[key]
  }
  if (Array.isArray(card.traits)) {
    next.traits = card.traits.map((value:string) => {
      const text = original['trait:' + value] || value
      const translated = changes['trait:' + text]
      if (!translated) return value
      original['trait:' + translated] = text
      return translated
    })
  }
  translations[source] = {...translations[source],front:original}
  delete translations[target]
  emit('apply',next)
}
</script>
