<template>
  <div class="stamp-grid">
    <div class="sample">
      <div class="stage">
        <div class="paper" :style="{ aspectRatio: ratio, width: ratio < 1 ? (ratio * 100)+'%' : '100%' }">
          <img v-if="picture" :src="picture" alt="" class="face" @load="measure" />
          <img v-if="proof && kind !== 'none'" class="overlay" :src="proof.image" alt=""
            :style="{ width: Math.min(1,1/ratio)*size+'%',height: Math.min(1,ratio)*size+'%',opacity:opacity/100 }" />
        </div>
      </div>
      <n-radio-group v-if="back" v-model:value="side" size="small">
        <n-radio-button value="front">{{ tr('正面','Front') }}</n-radio-button>
        <n-radio-button value="back">{{ tr('背面','Back') }}</n-radio-button>
      </n-radio-group>
    </div>
    <div class="wm-options">
      <strong>{{ tr('卡图水印','Card watermark') }}</strong>
      <n-radio-group v-model:value="kind" size="small">
        <n-radio-button value="ffg">FFG</n-radio-button>
        <n-radio-button value="svg">{{ tr('自定义 SVG','Custom SVG') }}</n-radio-button>
        <n-radio-button value="none">{{ tr('无','None') }}</n-radio-button>
      </n-radio-group>
      <template v-if="kind === 'svg'">
        <input hidden type="file" ref="picker" accept=".svg,image/svg+xml" @change="choose" />
        <n-button size="small" @click="picker?.click()">{{ tr('选择 SVG 文件','Select SVG') }}</n-button>
        <n-text depth="3" class="file">{{ filename || (svg ? tr('已载入自定义水印','Custom watermark loaded') : tr('纯矢量文件，最大 2 MB','Vector only, up to 2 MB')) }}</n-text>
      </template>
      <n-text type="error" v-if="error">{{ error }}</n-text>
      <template v-if="kind !== 'none'">
        <div class="wm-row">{{ tr('不透明度','Opacity') }} <b>{{ opacity }}%</b></div>
        <n-slider v-model:value="opacity" :min="1" :max="100" :tooltip="false" />
        <div class="wm-row">{{ tr('水印大小','Size') }}
          <n-checkbox v-model:checked="auto">{{ tr('自动适配正反面','Auto by side') }}</n-checkbox>
        </div>
        <template v-if="!auto">
          <n-slider v-model:value="scale" :min="5" :max="100" />
          <n-text depth="3">{{ tr('卡面短边的','Short edge') }} {{ scale }}%</n-text>
        </template>
        <n-text depth="3">{{ tr('水印居中，导出文件名增加 _wm，保留无水印原图。','Centered on each face. The _wm suffix keeps clean exports separate.') }}</n-text>
      </template>
      <n-text v-else depth="3">{{ tr('按原文件名导出无水印卡图。','Export clean images with their original filenames.') }}</n-text>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { httpClient } from '@/api/http-client';
import type { WatermarkOptions } from '@/api/types';
const props = defineProps<{ modelValue?: WatermarkOptions; front?: string; back?: string; side?: string }>();
const emit = defineEmits<{ 'update:modelValue': [value: WatermarkOptions | undefined]; ready: [value:boolean] }>();
const { locale } = useI18n();
const tr = (zh:string, en:string) => locale.value.startsWith('zh') ? zh : en;
const kind = ref<'ffg'|'svg'|'none'>(props.modelValue?.kind ?? 'none');
const opacity = ref(props.modelValue?.opacity ?? 28);
const scale = ref(props.modelValue?.scale ?? 62);
const auto = ref(props.modelValue?.scale === undefined);
const svg = ref(props.modelValue?.svg ?? '');
const filename = ref('');
const picker = ref<HTMLInputElement>();
const error = ref('');
const side = ref(props.side === 'back' ? 'back' : 'front');
const picture = computed(() => side.value === 'back' && props.back ? props.back : props.front);
const ratio = ref(739/1049);
function measure(event:Event) {
  const im = event.target as HTMLImageElement;
  ratio.value = im.naturalWidth/im.naturalHeight;
}
type Proof = {image:string;front:number;back:number};
const proof = ref<Proof>();
const size = computed(() => auto.value && proof.value
  ? 100*(side.value === 'back' && props.back ? proof.value.back : proof.value.front)
  : scale.value);
let upload = 0;
async function choose(event:Event) {
  const input = event.target as HTMLInputElement;
  const f = input.files?.[0];
  input.value = '';
  if (!f) return;
  const id = ++upload;
  emit('ready',false);
  svg.value = '';
  filename.value = f.name;
  try {
    if (!f.name.toLowerCase().endsWith('.svg') || !f.size || f.size>2*1024*1024) throw Error();
    const text = await f.text();
    if (!text.trim()) throw Error();
    if (id === upload) svg.value = text;
  } catch {
    if (id === upload) error.value = tr('请选择有效的 SVG 文件，最大 2 MB。','Choose a valid SVG up to 2 MB.');
  }
}
const options = computed<WatermarkOptions | undefined>(() => kind.value==='none' ? undefined : ({
  kind:kind.value, opacity:opacity.value,
  ...(auto.value ? {} : {scale:scale.value}),
  ...(kind.value==='svg' ? {svg:svg.value} : {})
}));
watch(options, v => emit('update:modelValue',v),{immediate:true});
let version = 0;
watch([kind, svg], async () => {
  const id = ++version;
  error.value = '';
  proof.value = undefined;
  emit('ready',kind.value === 'none');
  if (!options.value || (kind.value==='svg' && !svg.value)) return;
  try {
    const result = await httpClient.post<Proof>('/api/watermark-preview',options.value);
    if (id!==version) return;
    proof.value = result.data.data!;
    emit('ready',true);
  } catch (e) {
    if (id===version) error.value = e instanceof Error ? e.message : tr('读取水印失败','Cannot preview watermark');
  }
},{immediate:true,flush:'sync'});
</script>
<style scoped>
.stamp-grid{display:grid;grid-template-columns: minmax(0, .9fr) minmax(235px, 1fr);gap:20px;align-items:center}
.sample,.wm-options{display:flex;flex-direction:column;align-items:center;gap:10px;min-width:0}
.stage{width:100%;aspect-ratio:1;display:grid;place-items:center}
.paper{position:relative;background:linear-gradient(145deg,#273d54,#638292);overflow:hidden;border-radius:7px;box-shadow:0 3px 12px #0002}
.face{display:block;width:100%;height:100%}
.overlay{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);object-fit:contain}
.wm-options{align-items:stretch;font-size:13px}
.wm-options .wm-row{display:flex;align-items:center;justify-content:space-between}
.wm-options b{font-variant-numeric:tabular-nums}
.file{overflow-wrap:anywhere}
@media(max-width:570px){.stamp-grid{grid-template-columns:1fr;gap:12px}.stage{max-width:155px}}
</style>
