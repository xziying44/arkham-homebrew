"""Publish Chapter Two campaign cards and optional Taboo replacements."""
import csv
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

from bin.build_glossary import TABOO_KEYWORDS
from bin.workspace_manager import WorkspaceManager
from .core_batch import DATA, ROOT
from .core_render import save_png
from .errata import BASE_CODES, apply_base

OUT = DATA/'taboo12'
ART = OUT/'materials'
WORK = OUT/'魔典1.2-Taboo与勘误'
TABOO = ('12082','60362','60375','60370','60373','60563','13093a')
CAMPAIGN = ('13051','13093a')
GROUPS = (('Taboo', TABOO), ('战役', CAMPAIGN))
BLOOD = '<font name="blood-icon">B</font>'
NOTES = {
'12001':'旧印效果的伤害改为可选。',
'12020':'只有攻击成功且该敌人是唯一与你交战的敌人，才可横置以追加伤害。',
'12082':'失败改为恰好成功，成功幅度为0。',
'60178':'保留战力和敏捷，补上1个百搭投入图标。',
'60563':'明确调查所附属的地点，保留技能值+1及快速。',
'60565':'轮末反应改为强制，调查员仍可选择是否获益。',
'60566':'攻击成功才可弃掉本卡追加伤害。',
'60574':'没有补给时弃掉本卡。',
'13051':'攻击行动补上战力图标，目标为孜卜拉牟特。',
'13093a':'正反面将血滴封印在所有者身上。反面释放及翻面均检查你身上的标记。修正版本保留−1。'}
OPTIONAL = {
'12082':'束缚，额外花费2经验值，印刷等级仍为1。',
'60362':'强制效果改为横置或受到1点恐惧。费用3，神智值2。',
'60375':'强制效果改为横置或受到1点恐惧。费用2，神智值3。',
'60370':'移除百搭，仅保留敏捷。获得或失去2资源。',
'60373':'移除百搭，仅保留敏捷。获得或失去4资源。',
'60563':'应用地点勘误，并移除快速。',
'13093a':'应用所有者勘误，并将正反面的血滴修正值改为−2。'}


def load_card(k):
    home = DATA/('core-2026-full' if k.startswith('12') else 'investigator-2026')/'workspace'
    src, = home.glob('*/*/'+k+'-*.card')
    card = json.loads(src.read_text())
    for side in (card,card['back']):
        for key in ('picture_path','footer_icon_path'):
            if side.get(key):
                file = home/side[key]
                dest = WORK/'素材'/file.name
                shutil.copyfile(file,dest)
                side[key] = dest.relative_to(WORK).as_posix()
    # This standalone replacement deck does not include unrelated signature cards.
    card.get('tts_config',{}).pop('signatures',None)
    card.pop('print_layout',None)
    return card


def campaign(k,taboo):
    common = dict(version='2.0',art_version='2.0',language='zh', footer_copyright='© 2026 FFG',
                  footer_icon_path='素材/cob.svg',quantity=1,flavor='')
    if k=='13051':
        common.update(type='地点卡',illustrator='Walter Brocca',location_icon='绿菱',
                      location_link=['红十'],encounter_group='new_horizons')
        back = dict(common,name='下行隧道',location_type='未揭示',traits=['洞穴','中央'],
                    picture_path='素材/13051b.png',body='',card_number='',encounter_group_number='')
        back['flavor']='与洞穴的其他地方不同，这条隧道缓缓向下，隐入黑暗。前方某处传来滴答的水声。'
        body=('【强制】-揭示[孜卜拉牟特的巢穴]时：将放在一边的孜卜拉牟特敌人生成在本地点。将2个'+BLOOD+'标记加入混乱袋。\n'
              '<启动>本地点的调查员共同花费1<调查员>个线索：【攻击】(<战斗>)。攻击孜卜拉牟特。本次攻击自动成功，且造成伤害+1。')
        return dict(common,name='孜卜拉牟特的巢穴',body=body,location_type='已揭示',shroud='3',
                    clues='1<调查员>',traits=['洞穴','巢穴'],picture_path='素材/13051.png',
                    card_number='51',encounter_group_number='21/46',back=back,source_code=k)
    common.update(name='<独特>孜卜拉牟特的选民',type='支援卡',illustrator='Eli Ring',
                  traits=['状态','枯疫'],permanent=True,health=-1,horror=-1,cost=-1,level=-1,
                  submit_icon=[],picture_path='素材/13093.png',encounter_group_number='34/34',
                  encounter_group='blood_money',reward_card=True,print_profile='core_2026')
    common['class']='中立'
    prefix=(TABOO_KEYWORDS['Mutated']+'。' if taboo else '')+'永久。奖励。'
    effect='每位调查员将技能检定期间揭示的每个'+BLOOD+'标记视<br>为“-'+('2' if taboo else '1')+'。再揭示一个标记。本次检定结算后，'
    face=(prefix+'[孜卜拉牟特的选民]每场游戏开始时以<i>（忍耐饥饿）</i>面朝上。\n'
          '【强制】 - 在游戏开始时：本场游戏期间在混乱袋中加入5个'+BLOOD+'标记。\n'
          +effect+'将[孜卜拉牟特的选民]支援翻至<i>（被迫捕食）</i>面朝上，将本标记封印在该支援的所有者身上。”')
    reverse=(prefix+'\n你得到+1<战斗>和+1<敏捷>。\n'+effect+'将本标记封印在[孜卜拉牟特的选民]支援的所有者身上。”\n'
             '<免费>横置本卡牌并且释放封印在你身上的1个'+BLOOD+'标记：对你所在地点的一个敌人造成1点伤害，治愈1点伤害。如果你身上没有封印的'+BLOOD+'标记，将其翻面。')
    back = dict(common,subtitle='被迫捕食',card_number='93b',body=reverse)
    return dict(common,subtitle='忍耐饥饿',card_number='93a',body=face,source_code=k,back=back)


def revise(k,taboo):
    if k.startswith('13'):
        return campaign(k,taboo)
    c = load_card(k)
    en = c['translations']['en']['front']
    apply_base(k, c, 'zh')
    if k != '60178':  # Icons are shared across languages.
        apply_base(k, en, 'en')
    if not taboo:
        return c
    if k=='60563':
        c['body'] = c['body'].removeprefix('快速。')
        en['body'] = en['body'].removeprefix('Fast. ')
    elif k in ('60362','60375'):
        c['body']='补给阶段期间你获得额外1资源。\n【强制】-你技能检定失败后：横置[马库斯·森斯塔克]，或对其造成1点恐惧。'
        en['body']='You gain 1 additional resource during the upkeep phase.\n【Forced】 - After you fail a skill test: Either exhaust Marcus Sengstacke or deal 1 horror to him.'
    elif k in ('60370','60373'):
        c['submit_icon']=['敏捷']
        c['body']=c['body'].replace('资源，如果','资源。如果')
    if k=='12082':
        c['taboo_xp']=2
        c['body']=TABOO_KEYWORDS['Chained']+'(+2经验值)。\n'+c['body']
        en['body']='Chained (+2 experience).\n'+en['body']
    else:
        c['body']=TABOO_KEYWORDS['Mutated']+'。\n'+c['body']
        en['body']='Mutated.\n'+en['body']
    return c


def build():
    for name in ['素材','fonts','encounter_groups','Taboo/卡图','战役/卡图']:
        (WORK/name).mkdir(exist_ok=True,parents=True)
    for f in ART.glob('13*.png'):
        shutil.copyfile(f,WORK/'素材'/f.name)
    shutil.copyfile(ART/'blood-icon.ttf',WORK/'fonts/blood-icon.ttf')
    for kind,folder,keys in [('footer','素材',{'cob'}),('encounter','encounter_groups',{'new_horizons','blood_money'})]:
        catalog=json.loads((ROOT/'arkham-app/public/official-icons'/(kind+'.json')).read_text())
        for r in catalog:
            if r['code'] in keys:
                (WORK/folder/(r['code']+'.svg')).write_text(r['svg'])
    (WORK/'.icon-layouts.json').write_text(json.dumps({
        'encounter_groups/blood_money.svg':dict(scale=78,x=0,y=7)}))
    wm=WorkspaceManager(str(WORK))
    audit=[]
    for k in BASE_CODES:
        c = load_card(k)
        audit.append(['基础', k, c['name'].replace('<独特>', ''), '第42页', NOTES[k]])
    for group,keys in GROUPS:
        tab=group=='Taboo'
        for k in keys:
            c=revise(k,tab)
            name=c['name'].replace('<独特>','')
            file=WORK/group/(k+'-'+name+'.card')
            file.write_text(json.dumps(c,ensure_ascii=False,indent=2))
            saved=json.loads(file.read_text())
            pair=wm.generate_double_sided_card_image(saved)
            if not pair or not pair['front']:
                raise ValueError(k)
            photos=WORK/group/'卡图'
            save_png(pair['front'],photos/(k+'.png'))
            if k in CAMPAIGN:
                save_png(pair['back'],photos/(k.removesuffix('a')+'b.png'))
            print('OK',group,k,flush=True)
            audit.append([group,k,name,('PDF 第%d页'%(keys.index(k)*2+1) if tab else '第42页'),
                          (OPTIONAL if tab else NOTES)[k]])
    with (WORK/'核对清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['版本','卡号','卡名','来源','修订内容'])
        w.writerows(audit)


def publish():
    html = ['''<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>阿卡姆魔典 1.2 · 简中校对</title>
<style>
body{margin:auto;max-width:1370px;padding:1.2rem 4%;font:16px/1.65 system-ui,sans-serif;color:#172f3d;background:#edf2f4}
h1{font:600 1.6rem serif}h2{margin-top:2rem}h3{font-size:1rem;margin:0}
a{color:#145a78}section{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,280px),1fr));gap:16px}
article{padding:14px;background:white;border-radius:10px}img{display:block;width:100%;max-height:530px;object-fit:contain;margin:10px auto;border-radius:9px}
p{margin:.4rem 0;color:#435769}small{color:#506879}nav{display:flex;flex-wrap:wrap;gap:1rem}
</style><h1>阿卡姆魔典 1.2 · 简中校对</h1>
<nav><a href="#Taboo">Taboo · 7 种</a><a href="#战役">战役 · 2 种</a><a href="核对清单.csv">核对清单</a></nav>
<p>第二季基础和调查员卡已合并勘误，直接使用原编号卡图。仅在使用禁限表时替换同号卡。13093 的标记封印在所有者身上，通常为 −1，Taboo 为 −2。</p>''']
    for group,keys in GROUPS:
        html.append(f'<h2 id="{group}">{group}</h2><section>')
        for k in keys:
            folder = WORK/group/'卡图'
            images = [folder/(k+'.png')]
            if k in CAMPAIGN:
                images.append(folder/(k.removesuffix('a')+'b.png'))
            path,=(WORK/group).glob(k+'-*.card')
            name=path.stem.split('-',1)[1]
            title=('PDF 第%d页'%(keys.index(k)*2+1) if group=='Taboo' else '第 42 页')
            note=(OPTIONAL if group=='Taboo' else NOTES)[k]
            html.append(f'<article><small>{title} · {k}</small><h3>{name}</h3>')
            for pic in images:
                img=pic.relative_to(WORK).as_posix()
                html.append(f'<a href="{img}"><img src="{img}" alt="{pic.stem}"></a>')
            html.append(f'<p>{note}</p><a href="{path.relative_to(WORK).as_posix()}" download>可编辑文件</a></article>')
        html.append('</section>')
    html.append('''<h2>核对说明</h2><p>第 42 页的 10 项卡牌勘误均已纳入原编号。13051 地点名为暂译。血滴图标来自 arkham.build。</p>
<p>Taboo 关键词为束缚、解缚、突变、禁止。《苦苦支撑》保留原印刷等级，束缚使其额外花费 2 经验值。《远眺》仅在 Taboo 下移除快速。</p></html>''')
    (WORK/'index.html').write_text('\n'.join(html))
    dest=OUT/'魔典1.2-仅卡图.zip'
    with ZipFile(dest,'w') as z:
        for group,keys in GROUPS:
            for k in keys:
                for face in ([k,k.removesuffix('a')+'b'] if k in CAMPAIGN else [k]):
                    z.write(WORK/group/'卡图'/(face+'.png'),group+'/'+face+'.png')
        for k in BASE_CODES:
            pack = 'core-2026-full' if k.startswith('12') else 'investigator-2026'
            for face in ([k, k+'b'] if k == '12001' else [k]):
                z.write(DATA/pack/'render'/(face+'.png'), '基础/'+face+'.png')
        # Keep the previously distributed three Dreamlands fixes when available.
        potd=DATA/'potd/workspace/幻梦境之力-简中试译/卡面'
        if potd.is_dir():
            for k in ('14048','14052','14070'):
                z.write(potd/(k+'.png'),'幻梦境之力-修复/'+k+'.png')
    with ZipFile(dest) as z:
        assert z.testzip() is None


if __name__=='__main__':
    build()
    publish()
