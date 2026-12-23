"""Generate the local, file://-compatible Core 2026 review page from manifest.json."""
import json
import os
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'data/core-2026-full'
SCANS = ROOT.parent / 'ArkhamHorror/frontend/public/img/arkham'


def review_rows(folder, scans):
    rows = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    seen = set()
    for row in rows:
        code = str(row['code'])
        if not re.fullmatch(r'12\d{3}b?', code) or code in seen:
            raise ValueError(f'重复或无效的卡面编号 {code}')
        seen.add(code)
        if row['reference'] not in ('zh', 'en'):
            raise ValueError(f'{code} 缺少参考图语言')
        zh = row['reference'] == 'zh'
        reference = folder / 'reference' / f'{code}.avif'
        if not reference.is_file():
            reference = scans / ('zh/cards' if zh else 'cards') / f'{code}.avif'
        required = [reference, folder / 'render' / f'{code}.png']
        if zh:
            required.append(folder / 'default' / f'{code}.png')
        if row.get('art'):
            required.append(folder / 'art' / f"{row['art']}.png")
        for path in required:
            if not path.is_file():
                raise FileNotFoundError(path)
        row['code'] = code
        row['scan'] = quote(Path(os.path.relpath(reference, folder)).as_posix())
    if not rows:
        raise ValueError('没有可以对照的卡面')
    return sorted(rows, key=lambda row: row['code'])


def build(folder=FOLDER, scans=SCANS):
    rows = review_rows(folder, scans)
    payload = json.dumps(rows, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    (folder / 'index.html').write_text(PAGE.replace('__ROWS__', payload), encoding='utf-8')
    return len(rows)


PAGE = r"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>第二季基础游戏 · 卡面复核</title>
<style>
*{box-sizing:border-box}
:root{--ink:#102d42;--muted:#53697c;--blue:#0c57c0;--paper:#fff;--line:#d5e0e9;--wash:#eef3f7;--focus:#e3efff}
body{margin:0;background:var(--wash);color:var(--ink);font:14px/1.6 system-ui,"Microsoft YaHei",sans-serif}
main,.mast>div{width:min(1740px,95vw);margin:auto}
.mast{background:#10293d;color:#fff;border-bottom:3px solid #448ff5}
.mast>div,.tools,.row,nav,.cap{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.mast>div{padding:16px 0}
h1,h2{margin:0;font-size:20px}
#stats{color:#c2dbf3}
a{color:var(--blue);text-decoration:none}
a:hover{text-decoration:underline}
a,button,input,select,summary{touch-action:manipulation}
button,input,select,.download{font:inherit;color:inherit;background:var(--paper);border:1px solid var(--line);border-radius:7px;padding:6px 12px;min-height:36px}
button,select,summary,.download{cursor:pointer}
button:disabled{opacity:.45;cursor:default}
input{width:min(22vw,300px);min-width:145px}
button:enabled:hover,select:hover,button[aria-pressed=true]{background:var(--focus);border-color:var(--blue);color:var(--blue)}
:focus-visible{outline:3px solid #4c96f1;outline-offset:2px}
.download{margin-left:auto;background:#145fc2;color:white;border-color:#448ff5}
.tools{padding:16px 0}
.tools nav{margin-left:auto}
.row{border-top:1px solid var(--line);padding:13px 0}
small,.muted,summary,#index,#info{color:var(--muted)}
#code{font-size:16px;letter-spacing:.04em;font-weight:700;color:var(--blue)}
#index,#code,#stats{font-variant-numeric:tabular-nums}
#index{min-width:62px;text-align:center}
#quick{margin-left:auto;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
#method{color:var(--blue);background:var(--focus);border-radius:5px;padding:2px 9px;font-size:13px}
#info{margin:0 0 13px}
#grid{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:12px}
figure,details{margin:0;background:var(--paper);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.cap{padding:8px 14px;justify-content:space-between;border-bottom:1px solid var(--line)}
.cap a{font-size:13px}
figure.output{border-color:#5294eb}
.output .cap{background:var(--focus);color:var(--blue)}
.stage{display:grid;place-items:center;padding:12px;overflow:auto}
.stage img{width:100%;max-height:67vh;object-fit:contain;display:block;cursor:zoom-in}
.en .stage img{max-height:69vh}
.native .stage{height:68vh;display:block;padding:0;overscroll-behavior:contain}
.native .stage img{max-height:none;width:auto;cursor:zoom-out}
details{padding:12px 16px;margin:14px 0 28px}
summary{font-weight:600}
table{width:100%;border-collapse:collapse;margin-top:10px}
th,td{text-align:left;padding:8px 12px;border-top:1px solid var(--line);vertical-align:top}
td:first-child{white-space:nowrap;font-weight:600}
td:nth-child(2){width:32%}
[hidden]{display:none!important}
@media(max-width:1020px){.tools nav{margin-left:0}#quick{margin-left:0}.tools{gap:6px}.stage{padding:6px}}
@media(max-width:740px){.mast>div{gap:6px}.mast .download{margin-left:0}#stats{width:100%}
#grid{grid-template-columns:1fr}input{flex:1}select{max-width:45vw}.row{gap:7px}#quick{width:100%}
.tools nav{width:100%;justify-content:space-between}button,input,select,.download{padding:6px 9px}
th,td{padding:6px 4px}details{padding:10px}.native .stage{height:52vh}}
@media(prefers-color-scheme:dark){:root{--ink:#e6edf3;--muted:#a9bece;--blue:#91c4ff;--line:#324b60;--paper:#162b3c;--wash:#0b1c29;--focus:#193d60;color-scheme:dark}}
</style>
<header class="mast"><div>
  <h1>第二季基础游戏 · 卡面复核</h1><span id="stats"></span>
  <a class="download" href="core-2026.zip" download>下载全套重制包</a>
</div></header>
<main>
<div class="tools">
  <input id="query" type="search" aria-label="按卡号或卡名查找" placeholder="输入卡号或卡名，回车跳转">
  <select id="kind" aria-label="卡牌类型"><option value="">全部卡型</option></select>
  <select id="ref" aria-label="参考图语言"><option value="">全部参考图</option><option value="zh">中文扫描图</option><option value="en">英文参考图</option></select>
  <select id="mode" aria-label="校准方式"><option value="">全部校准方式</option></select>
  <select id="changes" aria-label="与默认模板的差异"><option value="">全部分行差异</option></select>
  <button id="reset">重置筛选</button>
  <nav aria-label="切换卡面"><button id="prev" title="方向左键">← 上一张</button><span id="index"></span><button id="next" title="方向右键">下一张 →</button></nav>
</div>
<p id="empty" hidden>没有匹配的卡面，请调整关键词或筛选条件。</p>
<section id="card">
  <div class="row">
    <b id="code"></b><h2 id="name" aria-live="polite"></h2><span id="type" class="muted"></span><span id="method"></span>
    <div id="quick">
      <button id="flip"></button>
      <a id="art" target="_blank" rel="noopener">修复插画</a>
      <a id="png" download>下载卡面</a>
      <button id="zoom" aria-pressed="false">原尺寸联动</button>
    </div>
  </div>
  <p id="info"></p>
  <div id="grid"></div>
</section>
<details>
  <summary>如何比较默认排版和第二季排版</summary>
  <table>
  <thead><tr><th>检查位置</th><th>制卡器默认</th><th>第二季中文卡面</th></tr></thead>
  <tbody>
    <tr><td>卡名</td><td>按卡型预设字号并限制最大宽度。</td><td>调查员标题起始字号增加 3，其他启用校准的标题增加 2。长卡名仍需缩排。</td></tr>
    <tr><td>正文</td><td>按文本框可用空间自动换行，必要时缩小字号。中文常规行高为字号的 1.2 倍，小字进一步收紧。</td><td>调查员正面基础行高系数调至 1.15，背面调至 1.09。对已按扫描图校准的卡面，重点核对行首、行末、段落间距与风味文本位置。</td></tr>
    <tr><td>支援卡</td><td>底边弧线中央较高，长文本靠近槽位时可用高度较小。</td><td>弧线中央下移约 53 像素，末行按槽位数量预留宽度。槽位图标起点右移 9 像素、上移 5 像素。</td></tr>
    <tr><td>图标</td><td>投入图标从纵坐标 167 开始排列。</td><td>投入图标起点上移至 160。页脚包标与编号一起平移，保留相对间距。</td></tr>
  </tbody></table>
  <p class="muted">以上数值采用制卡器模板坐标。扫描图分辨率、裁切与纸张颗粒可能不同。原尺寸模式以各自像素显示，滚动任意一栏可以联动查看其他栏的相对位置。点击栏头的原图链接可以单独查看。</p>
</details>
</main>
<script>
const rows=__ROWS__;
const $=id=>document.getElementById(id), grid=$('grid');
const byCode=new Map(rows.map(row=>[row.code,row]));
const zhCount=rows.filter(r=>r.reference==='zh').length;
const count=new Set(rows.map(r=>r.code.replace(/b$/,''))).size;
$('stats').textContent=count+' 张卡 · '+rows.length+' 个卡面 · '+zhCount+' 面有中文扫描图';
for(const [id,key] of [['kind','kind'],['mode','method'],['changes','layoutChange']]){
  for(const value of new Set(rows.map(row=>row[key]).filter(Boolean))) $(id).add(new Option(value,value));
}
let selected=[],position=0,native=false;
function compare(label,url,output=false){
  const fig=document.createElement('figure'),cap=document.createElement('figcaption');
  if(output) fig.className='output';
  cap.className='cap';
  const title=document.createElement('strong'),link=document.createElement('a');
  title.textContent=label;
  link.href=url; link.target='_blank'; link.rel='noopener'; link.textContent='查看原图 ↗';
  cap.append(title,link);
  const stage=document.createElement('div'),img=document.createElement('img');
  stage.className='stage';
  img.alt=label+' · '+selected[position].code;
  img.onload=()=>{link.textContent=img.naturalWidth+' × '+img.naturalHeight+' ↗'};
  img.onerror=()=>{link.textContent='图片不可用';stage.textContent='请核对本地图片路径'};
  img.src=url;
  img.onclick=toggleZoom;
  stage.addEventListener('scroll',()=>{
    if(!native || stage.syncing) return;
    const x=stage.scrollLeft/Math.max(1,stage.scrollWidth-stage.clientWidth);
    const y=stage.scrollTop/Math.max(1,stage.scrollHeight-stage.clientHeight);
    for(const target of grid.querySelectorAll('.stage')){
      if(target===stage) continue;
      target.syncing=true;
      target.scrollLeft=x*(target.scrollWidth-target.clientWidth);
      target.scrollTop=y*(target.scrollHeight-target.clientHeight);
      requestAnimationFrame(()=>target.syncing=false);
    }
  });
  stage.append(img);fig.append(cap,stage);grid.append(fig);
}
function toggleZoom(){
  native=!native;
  grid.classList.toggle('native',native);
  $('zoom').setAttribute('aria-pressed',String(native));
  $('zoom').textContent=native?'适应窗口':'原尺寸联动';
}
function show(n){
  grid.replaceChildren();
  const item=selected[n];
  $('empty').hidden=Boolean(item);$('card').hidden=!item;
  $('prev').disabled=!item||n===0;
  $('next').disabled=!item||n>=selected.length-1;
  $('index').textContent=(item?n+1:0)+' / '+selected.length;
  if(!item)return;
  position=n;
  const zh=item.reference==='zh',code=item.code,back=code.endsWith('b');
  if(location.hash!=='#'+code)location.replace('#'+code);
  $('code').textContent=code;$('name').textContent=item.name;
  $('type').textContent=item.kind+(back?' · 背面':'');
  $('method').textContent=item.method;
  const alt=back?code.slice(0,-1):code+'b';
  $('flip').hidden=!byCode.has(alt);
  $('flip').textContent=back?'看正面':'看背面';
  $('flip').onclick=()=>jump(alt);
  $('art').hidden=!item.art;
  $('art').href='art/'+item.art+'.png';
  $('png').href='render/'+code+'.png';
  grid.style.setProperty('--n',zh?3:2);
  grid.classList.toggle('en',!zh);
  $('info').textContent=zh?
    (item.lines&&item.defaultLines?'正文行数　默认 '+item.defaultLines+' 行 · 校准 '+item.lines+' 行。':'')+
    (item.layoutChange?' '+item.layoutChange+'。首行'+(item.startDiff===0?'位置相同':(item.startDiff<0?'上移':'下移')+Math.abs(item.startDiff)+' 像素')+'。':'')+
    ' 请核对标题、分行、图标及插画细节。':
    '本地没有对应的中文扫描图。英文参考图可用于核对插画、卡框、数值和图标，中文换行仍需单独检查。';
  if(['12039','12059','12062'].includes(code)) $('info').textContent+=' 参考图为其他印次，重制保留本包编号。';
  if(['12106b','12107b','12108b','12109b','12110b','12111b','12112b','12134b','12135b','12136b','12169b','12170b','12171b','12172b','12173b','12115'].includes(code))
    $('info').textContent+=' 含暂译标题或风味文本，需核对。';
  if(['12071','12095','12096','12097','12100','12101'].includes(code)) $('info').textContent+=' 源图短边小于 600 像素，请放大检查补绘。';
  if(zh)compare('制卡器默认','default/'+code+'.png');
  compare('中文重制',$('png').getAttribute('href'),true);
  compare(zh?'中文扫描图':'英文参考图',item.scan);
}
function filter(){
  const term=$('query').value.trim().toLowerCase();
  selected=rows.filter(r=>(r.code.includes(term)||r.name.toLowerCase().includes(term))
    && (!$('ref').value||r.reference===$('ref').value)
    && (!$('kind').value||r.kind===$('kind').value)
    && (!$('changes').value||r.layoutChange===$('changes').value)
    && (!$('mode').value||r.method===$('mode').value));
  show(Math.max(0,selected.findIndex(r=>r.code===term)));
}
function clearFilters(){
  for(const id of ['query','ref','kind','mode','changes'])$(id).value='';
  selected=rows;
}
function jump(code){
  if(!byCode.has(code))return;
  if(!selected.includes(byCode.get(code)))clearFilters();
  show(selected.indexOf(byCode.get(code)));
}
$('query').oninput=filter;
$('query').onkeydown=e=>{if(e.key==='Enter'){filter();e.target.blur()}};
for(const id of ['kind','ref','mode','changes'])$(id).onchange=filter;
$('prev').onclick=()=>show(position-1);
$('next').onclick=()=>show(position+1);
$('reset').onclick=()=>{const code=selected[position]?.code;clearFilters();show(Math.max(0,rows.findIndex(r=>r.code===code)))};
$('zoom').onclick=toggleZoom;
document.addEventListener('keydown',e=>{
  if(e.target.matches('input,select')||e.altKey||e.ctrlKey||e.metaKey)return;
  if(e.key==='ArrowRight')$('next').click();
  if(e.key==='ArrowLeft')$('prev').click();
});
window.onhashchange=()=>{const key=location.hash.slice(1);if(key!==selected[position]?.code)jump(key)};
clearFilters();
if(byCode.has(location.hash.slice(1)))jump(location.hash.slice(1));else show(0);
</script></html>"""


if __name__ == '__main__':
    print(f'已生成 {build()} 个卡面的复核页')
