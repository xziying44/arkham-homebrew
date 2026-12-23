<template>
  <div class="art-editor">
    <n-alert v-if="error" type="error">{{ error }}</n-alert>
    <n-spin v-else-if="!regions" size="small" />
    <template v-else>
      <div class="art-bar">
        <n-radio-group :value="cropMode ? 'crop' : 'move'" size="small" @update:value="cropMode = $event === 'crop'">
          <n-radio-button value="move">{{ tr('构图','Position') }}</n-radio-button>
          <n-radio-button value="crop">{{ tr('裁剪','Crop') }}</n-radio-button>
        </n-radio-group>
        <n-checkbox size="small" v-model:checked="grid">{{ tr('参考线','Grid') }}</n-checkbox>
        <span class="spacer" />
        <n-button size="small" quaternary :aria-label="large ? tr('缩小画布','Reduce canvas') : tr('放大画布','Enlarge canvas')"
          :title="large ? tr('缩小画布','Reduce canvas') : tr('放大画布','Enlarge canvas')" @click="large=!large">
          <template #icon><n-icon :component="large ? ContractOutline : ExpandOutline" /></template>
        </n-button>
        <n-button size="small" quaternary :disabled="!history.length" @click="undo">{{ tr('撤销','Undo') }}</n-button>
        <n-button size="small" secondary @click="reset">{{ tr('自动居中','Auto center') }}</n-button>
      </div>
      <svg ref="stage" class="stage" :class="{large}" :viewBox="viewBox" tabindex="0" :aria-label="tr('插画构图','Illustration position')"
        @pointerdown="start" @pointermove="drag" @pointerup="end" @pointercancel="cancel"
        @lostpointercapture="cancel" @keydown="nudge" @wheel="wheel">
        <g v-if="cropMode">
          <image :href="src" :width="width" :height="height" />
        </g>
        <g v-else :transform="transform">
          <svg :x="-cw/2" :y="-ch/2" :width="cw" :height="ch" :viewBox="[crop.left,crop.top,cw,ch].join(' ')" overflow="hidden">
            <image :href="src" :width="width" :height="height" :filter="filter === 'grayscale' ? 'grayscale(1)' : undefined" />
          </svg>
        </g>
        <path :d="shade" fill="#0a182bd0" fill-rule="evenodd" pointer-events="none" />
        <g class="guides" pointer-events="none">
          <rect :x="box.x" :y="box.y" :width="box.w" :height="box.h" class="bounds" />
          <template v-if="grid">
            <template v-for="n in [1,2]" :key="n">
              <line :x1="box.x+box.w*n/3" :x2="box.x+box.w*n/3" :y1="box.y" :y2="box.y+box.h" />
              <line :y1="box.y+box.h*n/3" :y2="box.y+box.h*n/3" :x1="box.x" :x2="box.x+box.w" />
            </template>
          </template>
        </g>
        <g v-if="cropMode">
          <line v-for="handle in handles" :key="handle.key" v-bind="handle.coords"
            :data-edge="handle.key" :style="{cursor:handle.cursor}" class="crop-hit" />
          <circle v-for="handle in handles" :key="handle.key + '-dot'" :cx="handle.cx" :cy="handle.cy"
            :r="Math.max(width,height)*.014" class="grip" pointer-events="none" />
        </g>
      </svg>
      <div class="art-caption">
        <span>{{ cropMode ? tr('拖动边缘裁剪原图','Drag edges to crop') : tr('拖动移图 · Alt + 滚轮缩放 · 方向键微调','Drag to move · Alt + wheel to zoom · Arrow keys to nudge') }}</span>
        <span>{{ cropMode ? cw + ' × ' + ch : (value.mode === 'custom' ? tr('自定义','Custom') : tr('自动','Auto')) }}</span>
      </div>
      <template v-if="cropMode">
        <div class="numbers crop-values">
          <label v-for="key in edges" :key="key">
            {{ t('cardEditor.illustrationLayout.'+key) }}
            <n-input-number size="small" :show-button="false" :value="crop[key]" :min="0" :max="limit(key)" :precision="0"
              @update:value="v => setCrop(key,v || 0)" />
          </label>
        </div>
        <div class="art-bar">
          <n-button size="small" @click="commit({...view,crop:emptyCrop()})">{{ tr('清除裁剪','Clear crop') }}</n-button>
          <span class="spacer" />
          <n-button size="small" type="primary" @click="cropMode=false">{{ tr('返回构图','Back to position') }}</n-button>
        </div>
      </template>
      <template v-else>
        <div class="art-bar">
          <n-button-group size="small">
            <n-button @click="resizeTo(true)">{{ tr('填满画幅','Fill') }}</n-button>
            <n-button @click="resizeTo(false)">{{ tr('适应画幅','Fit') }}</n-button>
            <n-button @click="change({offset:anchor})">{{ tr('居中','Center') }}</n-button>
          </n-button-group>
          <span class="spacer" />
          <n-button-group size="small">
            <n-button v-for="action in tools" :key="action.text" :aria-label="action.text" :title="action.text"
              :type="action.active ? 'primary' : 'default'" @click="action.run">
              <template #icon><n-icon :component="action.icon" /></template>
            </n-button>
          </n-button-group>
        </div>
        <div class="slider-row">
          <span>{{ tr('缩放','Zoom') }}</span>
          <n-slider :value="percent" :min="1" :max="maxPercent" :step="1" :tooltip="false" @update:value="zoom" />
          <n-input-number size="small" :show-button="false" :value="percent" :min="1" :max="maxPercent" :precision="2" @update:value="zoom">
            <template #suffix>%</template>
          </n-input-number>
        </div>
        <div class="slider-row">
          <span>{{ tr('旋转','Rotate') }}</span>
          <n-slider :value="view.rotation" :min="-180" :max="180" :step="1" :tooltip="false" @update:value="rotate" />
          <n-input-number size="small" :show-button="false" :value="view.rotation" :min="-180" :max="180" :precision="1" @update:value="rotate">
            <template #suffix>°</template>
          </n-input-number>
        </div>
        <div class="numbers">
          <label v-for="axis in axes" :key="axis">
            {{ axis === 'x' ? tr('水平偏移','X offset') : tr('垂直偏移','Y offset') }}
            <n-input-number size="small" :value="view.offset[axis]" :precision="1"
              @update:value="v => change({offset:{...view.offset,[axis]:v || 0}})" />
          </label>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { uiText } from '@/locales';
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ContractOutline, ExpandOutline, ArrowUndoOutline, ArrowRedoOutline, SwapHorizontalOutline, SwapVerticalOutline } from '@vicons/ionicons5'
import { httpClient } from '@/api/http-client'

const edges = ['left','top','right','bottom'] as const
const axes = ['x','y'] as const
type Edge = typeof edges[number]
type Point = {x:number; y:number}
type Layout = {
  mode:'auto'|'custom'; offset:Point; scale:number; rotation:number; crop:Record<Edge,number>
  flip_horizontal:boolean; flip_vertical:boolean
}
type Area = [number,number,number,number]
type Regions = {auto:Area; custom:Area; rotate:boolean}
const props = defineProps<{
  imageSrc:string; layout?:Partial<Layout>; cardType:string; specialType?:number; miniStyle?:string; seasonOneFrame?:string; artVersion?:string; isBack?:boolean; imageMode?:number; filter?:string
}>()
const emit = defineEmits<{'update:layout':[value:Layout]}>()
const { t } = useI18n()
const tr = uiText;
const emptyCrop = () => ({top:0,left:0,right:0,bottom:0})
function normalize(raw?:Partial<Layout>): Layout {
  return {
    mode:raw?.mode || 'auto', scale:raw?.scale || 1, rotation:raw?.rotation || 0,
    offset:{x:0,y:0,...raw?.offset}, crop:{...emptyCrop(),...raw?.crop},
    flip_horizontal:!!raw?.flip_horizontal, flip_vertical:!!raw?.flip_vertical
  }
}
const src = computed(() => props.imageSrc.startsWith('data:') ? props.imageSrc : 'data:image/png;base64,'+props.imageSrc)
const width = ref(1), height = ref(1)
const stage = ref<SVGSVGElement>()
const large = ref(false)
const grid = ref(true), cropMode = ref(false), error = ref('')
const regions = ref<Regions>()
const history = ref<Layout[]>([])
const value = ref(normalize(props.layout))
watch(() => props.layout, layout => { value.value = normalize(layout) }, {deep:true})
watch([src, () => props.cardType, () => props.specialType, () => props.imageMode, () => props.miniStyle, () => props.seasonOneFrame, () => props.artVersion, () => props.isBack], async (_,__,onCleanup) => {
  let stale = false
  onCleanup(() => { stale = true })
  regions.value = undefined
  history.value = []
  cropMode.value = false
  error.value = ''
  try {
    const image = new Image()
    image.src = src.value
    await image.decode()
    if (stale) return
    width.value = image.naturalWidth
    height.value = image.naturalHeight
    const response = await httpClient.post<Regions>('/api/illustration-region',{
      type:props.cardType, special_type:props.specialType, image_mode:props.imageMode,
      s1_variant:props.seasonOneFrame, art_version:props.artVersion,
      mini_style:props.miniStyle, is_back:props.isBack,
      width:width.value, height:height.value
    })
    if (!stale) regions.value = response.data.data!
  } catch {
    if (!stale) error.value = tr('无法加载插画，请检查原图与渲染服务。','Could not load the illustration or its frame.')
  }
}, {immediate:true})

// 渲染器的偏移量以自定义区域中心为原点，调查员的自动构图区域与它不同。
const anchor = computed(() => {
  const [x,y,w,h] = regions.value!.auto
  const [cx,cy,cw,ch] = regions.value!.custom
  return {x:x+w/2-cx-cw/2, y:y+h/2-cy-ch/2}
})
const view = computed(() => {
  if (value.value.mode === 'custom') return value.value
  const { auto:[,,w,h], rotate } = regions.value!
  const scale = rotate ? Math.max(w/height.value,h/width.value) : Math.max(w/width.value,h/height.value)
  return {...normalize(),mode:'custom' as const, scale, rotation:rotate ? -90 : 0, offset:anchor.value}
})
const crop = computed(() => view.value.crop)
const cw = computed(() => width.value-crop.value.left-crop.value.right)
const ch = computed(() => height.value-crop.value.top-crop.value.bottom)
const box = computed(() => {
  if (cropMode.value) return {x:crop.value.left, y:crop.value.top, w:cw.value, h:ch.value}
  const [,,w,h] = regions.value!.auto
  return {x:-w/2,y:-h/2,w,h}
})
const viewBox = computed(() => {
  const {x,y,w,h} = cropMode.value ? {x:0,y:0,w:width.value,h:height.value} : box.value
  return [x-w*.07,y-h*.07,w*1.14,h*1.14].join(' ')
})
const shade = computed(() => {
  const {x,y,w,h} = box.value
  return 'M-100000 -100000h200000v200000h-200000Z M'+x+' '+y+'h'+w+'v'+h+'h-'+w+'Z'
})
const transform = computed(() => {
  const {offset,rotation,scale,flip_horizontal,flip_vertical} = view.value
  return 'translate('+(offset.x-anchor.value.x)+' '+(offset.y-anchor.value.y)+') rotate('+rotation+') scale('+
    (flip_horizontal ? -scale : scale)+' '+(flip_vertical ? -scale : scale)+')'
})
const percent = computed(() => Math.round(view.value.scale*10000)/100)
// 允许小图填满画幅，限制超大原图在后端缩放时生成的中间图尺寸。
const maxPercent = computed(() => {
  const [,,w,h] = regions.value!.auto
  const cover = Math.ceil(100*Math.max(w/width.value,h/height.value))
  return Math.max(1, Math.min(Math.max(500,cover), Math.floor(100*Math.sqrt(32e6/(width.value*height.value)))))
})
function commit(layout:Layout, before=value.value) {
  if (JSON.stringify(layout) === JSON.stringify(before)) return
  history.value = [...history.value.slice(-29), before]
  value.value = layout
  emit('update:layout', layout)
}
function change(patch:Partial<Layout>) { commit({...view.value,...patch}) }
function undo() {
  const layout = history.value.pop()
  if (layout) { value.value=layout; emit('update:layout',layout) }
}
function reset() { commit(normalize()); cropMode.value=false }
function zoom(n:number|null) {
  if (n) change({scale:Math.min(maxPercent.value, Math.max(1,n))/100})
}
function rotate(n:number|null) {
  const angle = n || 0
  change({rotation:angle > 180 ? angle-360 : angle < -180 ? angle+360 : angle})
}
function resizeTo(fill:boolean) {
  const {w,h} = box.value
  const radians = view.value.rotation*Math.PI/180
  const c = Math.abs(Math.cos(radians)), s = Math.abs(Math.sin(radians))
  const factor = fill ? Math.max((w*c+h*s)/cw.value,(w*s+h*c)/ch.value)
    : Math.min(w/(cw.value*c+ch.value*s), h/(cw.value*s+ch.value*c))
  change({scale:Math.min(factor,maxPercent.value/100),offset:anchor.value})
}
const tools = computed(() => [
  {text:tr('逆时针旋转 90°','Rotate left'),icon:ArrowUndoOutline,run:()=>rotate(view.value.rotation-90)},
  {text:tr('顺时针旋转 90°','Rotate right'),icon:ArrowRedoOutline,run:()=>rotate(view.value.rotation+90)},
  {text:tr('水平翻转','Flip horizontally'),icon:SwapHorizontalOutline,active:view.value.flip_horizontal,run:()=>change({flip_horizontal:!view.value.flip_horizontal})},
  {text:tr('垂直翻转','Flip vertically'),icon:SwapVerticalOutline,active:view.value.flip_vertical,run:()=>change({flip_vertical:!view.value.flip_vertical})}
])
function wheel(e:WheelEvent) {
  if (!e.altKey || cropMode.value) return
  e.preventDefault()
  zoom(percent.value*(e.deltaY>0 ? .95 : 1.05))
}
function nudge(e:KeyboardEvent) {
  const step = e.shiftKey ? 10 : 1
  const x = Number(e.key==='ArrowRight')-Number(e.key==='ArrowLeft')
  const y = Number(e.key==='ArrowDown')-Number(e.key==='ArrowUp')
  if (cropMode.value || !(x || y)) return
  e.preventDefault()
  change({offset:{x:view.value.offset.x+x*step,y:view.value.offset.y+y*step}})
}
function limit(edge:Edge, base=crop.value) {
  return edge==='left' || edge==='right' ? width.value-base[edge==='left'?'right':'left']-1
    : height.value-base[edge==='top'?'bottom':'top']-1
}
function setCrop(edge:Edge,n:number) {
  change({crop:{...crop.value,[edge]:Math.min(limit(edge),Math.max(0,Math.round(n)))}})
}
const handles = computed(() => edges.map(key => {
  const {x,y,w,h} = box.value
  const vertical = key==='left' || key==='right'
  const x1 = key==='right'? x+w : x, y1 = key==='bottom'? y+h : y
  const x2 = vertical ? x1 : x+w, y2 = vertical ? y+h : y1
  return {key,coords:{x1,y1,x2,y2},cx:(x1+x2)/2,cy:(y1+y2)/2,cursor:vertical?'ew-resize':'ns-resize'}
}))

// 使用 SVG 坐标系，窗口变化、横竖卡及触摸屏共用同一套拖动计算。
let gesture: {id:number;point:DOMPoint;before:Layout;start:Layout;edge?:Edge}|undefined
function point(e:PointerEvent) {
  return new DOMPoint(e.clientX,e.clientY).matrixTransform(stage.value!.getScreenCTM()!.inverse())
}
function start(e:PointerEvent) {
  if (e.button!==0 || gesture) return
  const edge = (e.target as SVGElement).dataset.edge as Edge|undefined
  if (cropMode.value && !edge) return
  stage.value!.focus({preventScroll:true})
  stage.value!.setPointerCapture(e.pointerId)
  gesture={id:e.pointerId, point:point(e),before:value.value,start:view.value,edge}
}
function drag(e:PointerEvent) {
  if (!gesture || e.pointerId!==gesture.id) return
  const {start,edge,point:origin} = gesture
  const p = point(e)
  const dx=Math.round(p.x-origin.x), dy=Math.round(p.y-origin.y)
  if (edge) {
    const diff = {top:dy,left:dx,right:-dx,bottom:-dy}[edge]
    const n = Math.max(0,Math.min(limit(edge,start.crop),start.crop[edge]+diff))
    value.value={...start,crop:{...start.crop,[edge]:n}}
  } else {
    value.value={...start,offset:{x:start.offset.x+dx,y:start.offset.y+dy}}
  }
}
function end(e:PointerEvent) {
  if (gesture?.id!==e.pointerId) return
  const before=gesture.before
  gesture=undefined
  commit(value.value,before)
}
function cancel() {
  if (gesture) value.value=gesture.before
  gesture=undefined
}
</script>

<style scoped>
.art-editor { display:grid; gap:10px; grid-template-columns:minmax(0,1fr); container-type:inline-size; font-size:13px; }
.art-bar,.art-caption { display:flex; align-items:center; flex-wrap:wrap; gap:6px; }
.spacer { flex:1; }
.art-caption { justify-content:space-between; color:var(--fg-3); font-size:12px; }
.stage { display:block; width:100%; height:clamp(210px,32vh,385px); border-radius:8px; background:#112339; cursor:grab; touch-action:none; user-select:none; outline-offset:2px; }
.stage.large { height:clamp(330px,60vh,760px); }
.stage:active { cursor:grabbing; }
.stage:focus-visible { outline:2px solid var(--blue); }
.guides line,.bounds,.crop-hit { vector-effect:non-scaling-stroke; }
.guides line { stroke:#ffffff96; stroke-dasharray:5 4; }
.bounds { stroke:#e2eeff; fill:none; stroke-width:1.5; }
.grip { fill:white; stroke:#2067db; stroke-width:2; vector-effect:non-scaling-stroke; }
.crop-hit { stroke:transparent; stroke-width:24; }
.slider-row { display:grid; grid-template-columns:46px minmax(0,1fr) 90px; align-items:center; gap:12px; }
.numbers { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }
.numbers label { display:flex; align-items:center; gap:10px; white-space:nowrap; }
.numbers :deep(.n-input-number) { min-width:0; flex:1; }
.crop-values { grid-template-columns:repeat(4,minmax(0,1fr)); }
@container (max-width:510px) {
  .crop-values { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .numbers label { display:grid; gap:4px; }
  .art-bar { gap:4px; }
}
@container (max-width:380px) {
  .spacer { display:none; }
  .slider-row { grid-template-columns:44px minmax(0,1fr) 76px; gap:8px; }
}
</style>
