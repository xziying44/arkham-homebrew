<template>
  <div class="steam-guide">
    <h4>{{ $t('contentPackage.upload.dialog.steamGuideTitle') }}</h4>
    <n-alert type="warning" style="margin-bottom: 1rem;">
      <template #icon>
        <n-icon :component="InformationCircleOutline" />
      </template>
      {{ $t('contentPackage.upload.dialog.steamGuideWarning') }}
    </n-alert>

    <ol class="steam-guide-list">
      <li v-for="step in 7" :key="step">{{ $t('contentPackage.upload.dialog.steamGuideStep' + step) }}</li>
    </ol>

    <details>
      <summary>{{ $t('contentPackage.upload.dialog.help') }}</summary>
      <p>{{ $t('contentPackage.upload.dialog.missing') }}</p>
      <p>{{ $t('contentPackage.upload.dialog.offline') }}</p>
      <p>{{ $t('contentPackage.upload.dialog.sharing') }}</p>
    </details>
    <details>
      <summary>{{ $t('contentPackage.upload.dialog.screens') }}</summary>
      <div class="steam-guide-images">
        <figure class="steam-guide-image-card">
          <img loading="lazy" :src="steamCloudGuide01" :alt="$t('contentPackage.upload.dialog.steamGuideImage1Alt')" />
          <figcaption>{{ $t('contentPackage.upload.dialog.steamGuideImage1Alt') }}</figcaption>
        </figure>
        <figure class="steam-guide-image-card">
          <img loading="lazy" :src="steamCloudGuide02" :alt="$t('contentPackage.upload.dialog.steamGuideImage2Alt')" />
          <figcaption>{{ $t('contentPackage.upload.dialog.steamGuideImage2Alt') }}</figcaption>
        </figure>
      </div>
    </details>
  </div>
</template>

<script setup lang="ts">
import { InformationCircleOutline } from '@vicons/ionicons5';
import steamCloudGuide01 from '@/assets/steam-cloud/01.png';
import steamCloudGuide02 from '@/assets/steam-cloud/02.png';
</script>

<style scoped>

.steam-guide { line-height: 1.65; margin-block: 12px; }
.steam-guide h4 { margin: 0 0 8px; }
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
