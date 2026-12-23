<template>
  <div class="steam-guide">
    <header>
      <h4>{{ guide('steamGuideTitle') }}</h4>
      <select v-model="language" :aria-label="guide('steamGuideTitle')">
        <option v-for="item in interfaceLanguages" :key="item.key" :value="item.key">{{ item.label }}</option>
      </select>
    </header>
    <n-alert type="warning" style="margin-bottom: 1rem;">
      <template #icon>
        <n-icon :component="InformationCircleOutline" />
      </template>
      {{ guide('steamGuideWarning') }}
    </n-alert>

    <ol class="steam-guide-list">
      <li v-for="step in 7" :key="step">{{ guide('steamGuideStep' + step) }}</li>
    </ol>

    <details>
      <summary>{{ guide('help') }}</summary>
      <p>{{ guide('missing') }}</p>
      <p>{{ guide('offline') }}</p>
      <p>{{ guide('sharing') }}</p>
    </details>
    <details>
      <summary>{{ guide('screens') }}</summary>
      <div class="steam-guide-images">
        <figure class="steam-guide-image-card">
          <img loading="lazy" :src="steamCloudGuide01" :alt="guide('steamGuideImage1Alt')" />
          <figcaption>{{ guide('steamGuideImage1Alt') }}</figcaption>
        </figure>
        <figure class="steam-guide-image-card">
          <img loading="lazy" :src="steamCloudGuide02" :alt="guide('steamGuideImage2Alt')" />
          <figcaption>{{ guide('steamGuideImage2Alt') }}</figcaption>
        </figure>
      </div>
    </details>
  </div>
</template>

<script setup lang="ts">
import { InformationCircleOutline } from '@vicons/ionicons5';
import steamCloudGuide01 from '@/assets/steam-cloud/01.png';
import steamCloudGuide02 from '@/assets/steam-cloud/02.png';
import { ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { interfaceLanguages } from '@/locales';

const { t, locale } = useI18n();
const language = ref(locale.value);
function guide(key: string) {
  return t('contentPackage.upload.dialog.' + key, {}, { locale: language.value });
}
</script>

<style scoped>

.steam-guide { line-height: 1.65; margin-block: 12px; }
.steam-guide header { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px; }
.steam-guide h4 { margin: 0; }
.steam-guide select { color: var(--fg); background: var(--bg-3); border: 1px solid var(--line); border-radius: 6px; padding: 4px 6px; }
.steam-guide li { margin: 6px 0; }
summary { color: var(--blue); cursor: pointer; font-weight: 500; padding: 6px 0; }
details p { margin: 4px 0 10px; }
.steam-guide-list {
  margin: 0 0 1rem 1.25rem;
  padding: 0;
  color: var(--fg);
  line-height: 1.7;
}
.steam-guide-images {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1rem;
}
.steam-guide-image-card {
  margin: 0;
  border: 1px solid var(--line);
  border-radius: 12px;
  overflow: hidden;
  background: var(--bg-3);
}
.steam-guide-image-card img {
  width: 100%;
  display: block;
}
.steam-guide-image-card figcaption {
  padding: 0.75rem 0.9rem;
  font-size: 0.875rem;
  color: var(--fg-2);
}
</style>
