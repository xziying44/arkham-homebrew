"""Classify rebuilt files by expansion and encounter group, retaining both faces."""
import json
import os
from pathlib import Path
import re
from collections import Counter, defaultdict
from PIL import Image, ImageChops
from bin.workspace_manager import WorkspaceManager
from .core_batch import ROOT,OUTPUT
from .core_render import save_png
from .rebuild_catalog import OUT,FOLDER,read_catalog,simplified,wanted,inventory,chinese
from .rebuild_art import art_code, FILM_SHARED
from .missing_campaign import make_campaign
from .missing_keys import make_key
from .playing_badge import apply_badge
from .pack_footer import printed_footer
from .card_import import make_card
from .recognition import layout

WORK=OUT/'workspace'
GROUPS={'film_fatale':'致命片场','cosmic_journey':'宇宙之旅','abominable_contessa':'可憎的女伯爵',
        'forgotten_island':'遗忘之岛','the_doom_of_arkham_part_2':'诡镇末日·第二部分',
        'machinations_through_time_single_group':'时间骗局·单组模式',
        'machinations_through_time_epic_multiplayer':'时间骗局·史诗多人模式'}
YEARS={'and':2026,'fof':2023,'tskc':2022,'film_fatale':2025,'guardians':2018,'coh':2016,
       'mtt':2021,'tdcc':2025,'fhvc':2024,'blob':2019,'rtptc':2019,'core_2026':2026}
NOTES={'72036b':'背面缺中文数据，采用暂译','72037b':'风味文本暂译','72049b':'背面标题暂译'}
MARKS={'82017','82018','82019','82020','82021','82017b'}

def printed_encounter(pack, group):
    if pack == 'coh' and group == 'venice':
        return 'carnevale'
    return {'machinations_through_time_single_group': 'single_group',
            'machinations_through_time_epic_multiplayer': 'epic_multiplayer'}.get(group, group)

def prepare():
    deck=simplified(read_catalog())
    deck['72036b'].update(name='好奇的月亮',subname='多管闲事的家伙',traits='卫星. 宇宙. 精英.',
        text='巨型。\n<b>强制</b> - 如果成功攻击或躲避好奇的月亮，翻转本卡牌。',
        flavor='你鲁莽的飞行引来了不必要的注意。在解决这颗烦人的小行星之前，你不能冒险起飞。')
    for r in deck.values():
        if 'name' in r and r['name'].startswith('*'):
            r['name']=r['name'].lstrip('*')
            r['is_unique']=True
        link=r.get('back_link_id')
        if link in deck:
            other=deck[link]
            if chinese(r.get('name')) and other.get('real_name')==r.get('real_name') and not chinese(other.get('name')):other['name']=r['name']
    return deck

def safe(name):
    return re.sub(r'<[^>]*>|[*/\\?:"<>|\n\r]', '', name).strip('. ')

def icon_table(kind):
    return {i['code']:i for i in json.loads((ROOT/'arkham-app/public/official-icons'/(kind+'.json')).read_text())}

def install(path,svg):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_file() and path.read_text()!=svg:raise ValueError('Icon conflict '+str(path))
    if not path.exists():path.write_text(svg)

def link(src,dst):
    if not src.exists():raise FileNotFoundError(src)
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists() or not src.samefile(dst):
        tmp=dst.with_suffix('.part')
        os.link(src,tmp)
        tmp.replace(dst)

def build(k,deck,entries,sizes):
    row=deck[k]
    pack=row['pack_code']
    if pack=='core_2026':
        src=next((OUTPUT/'workspace').glob('第二季*/*/'+k+'-*.card'))
        return json.loads(src.read_text())
    if row['type_code']=='key':
        card=make_key(row,deck[row['back_link_id']])
    elif not row.get('encounter_code'):
        card=make_card(row,{},'zh',row['type_code'],layout(row)['faction'])
        card['art_version']=layout(row)['season']
        card['back']['art_version']=card['art_version']
    else:
        card=make_campaign(row,deck)
    for i in entries:
        back=i['back']
        side=card['back'] if back else card
        origin=deck.get(i['face'],row)
        apply_badge(side,origin)
        side['name']=side.get('name','').replace('<独特>*','<独特>')
        side['language']='zh'
        side['footer_copyright']=f'© {YEARS[pack]} FFG'
        side.setdefault('illustrator',origin.get('illustrator',''))
        suffix=''
        if row.get('type_code') in ('scenario','key') or row.get('back_link_id'):
            suffix='b' if back else 'a'
        side['card_number']=str(row['position'])+suffix
        g=row.get('encounter_code')
        if g:
            n=row.get('encounter_position')
            side['encounter_group_number']=f'{n}/{sizes[g]}' if n else ''
            if back and (row['type_code'] in ('act','agenda') or (row['type_code']=='location' and not row.get('back_link_id'))):
                side['card_number']=side['encounter_group_number']=''
        side.update(printed_footer(k, back))
    return card

def export(selected=(),quick=False):
    deck=prepare()
    work=wanted(deck)
    table=icon_table('encounter')
    foot=icon_table('footer')
    sizes=Counter()
    for r in deck.values():
        if not r.get('hidden') and r.get('encounter_code'):
            sizes[r['encounter_code']]+=r.get('quantity',1)
    for g in list(sizes):
        if g.startswith('machinations_through_time_'):sizes[g]=2
    assets=WORK/FOLDER
    assets.mkdir(parents=True,exist_ok=True)
    wm=WorkspaceManager(str(WORK))
    report=[]
    errors=[]
    for k,entries in work.items():
        row=deck[k]
        pack=row['pack_code']
        if selected and pack not in selected and k not in selected:continue
        try:
            card=build(k,deck,entries,sizes)
            g=entries[0]['group']
            symbol=printed_encounter(pack,g)
            group=GROUPS.get(g) or (table[g]['name'] if g else '玩家卡')
            pname=row['pack_name']
            folder=assets/safe(pname)/safe(group)
            folder.mkdir(parents=True,exist_ok=True)
            footer=assets/safe(pname)/(pack+'.svg')
            install(footer,foot[pack]['svg'])
            if g:
                install(WORK/'encounter_groups'/('official-encounter-'+symbol+'.svg'),table[symbol]['svg'])
            path=folder/(k+'-'+safe(card['name'])+'.card')
            results=[]
            for entry in entries:
                b=entry['back']
                side=card['back'] if b else card
                face=entry['face']
                target=k+('-背' if b else '')+'.png'
                if g:side['encounter_group']='official-encounter-'+symbol
                side['footer_icon_path']=footer.relative_to(WORK).as_posix()
                if b and k in FILM_SHARED:
                    side.update(share_front_picture=1, image_filter='normal')
                key=art_code(k,entry)
                if pack=='core_2026':key=Path(side['picture_path']).stem if side.get('picture_path') else None
                if key:
                    src=(OUTPUT if pack=='core_2026' else OUT)/'art'/(key+'.png')
                    dst=folder/'插画'/src.name
                    if not quick:link(src,dst)
                    side['picture_path']=dst.relative_to(WORK).as_posix()
                note=NOTES.get(face,'')
                if pack=='core_2026' and face in ('12115','12109b','12106b','12107b','12108b','12110b','12111b','12112b','12134b','12135b','12136b','12169b','12170b','12171b','12172b','12173b'):note='暂译字段见第二季复核文档'
                if key in MARKS:note='选用无水印图源，低分辨率增强'
                results.append(dict(entry,packName=pname,groupName=group,title=side.get('name',''),type=side['type'],
                    cardPath=path.relative_to(WORK).as_posix(),art=side.get('picture_path',''),
                    render=(folder/'卡面'/target).relative_to(WORK).as_posix(),note=note))
            if quick:
                (OUT/'cache'/(k+'.json')).write_text(json.dumps(card,ensure_ascii=False,indent=2))
                continue
            path.write_text(json.dumps(card,ensure_ascii=False,indent=2))
            pair=wm.generate_double_sided_card_image(json.loads(path.read_text()))
            for result in results:
                side=pair['back' if result['back'] else 'front']
                dest=WORK/result['render']
                dest.parent.mkdir(exist_ok=True)
                if pack=='core_2026':
                    with Image.open(OUTPUT/'render'/(result['face']+'.png')) as f:
                        if ImageChops.difference(f.convert('RGB'),side.image.convert('RGB')).getbbox():
                            raise ValueError('Core mismatch '+result['face'])
                save_png(side,dest)
                meta=side.get_text_layer_metadata() or []
                (OUT/'cache'/(k+('-back' if result['back'] else '')+'.glyphs')).write_text(
                    json.dumps([[v.get(q) for q in ('text','font','font_size','x','y','width','height')] for v in meta],ensure_ascii=False))
                result['size']=side.image.size
                report.append(result)
            (OUT/'cache'/(k+'.review')).write_text(json.dumps(results,ensure_ascii=False))
            print('RENDER',k,len(entries),flush=True)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            errors.append(k)
            print('FAILED',k,repr(exc),flush=True)
    if errors:raise ValueError(errors)
    if not quick and all((OUT/'cache'/(k+'.review')).exists() for k in work):
        rows=[i for k in work for i in json.loads((OUT/'cache'/(k+'.review')).read_text())]
        (OUT/'manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
        print('DONE',len(work),len(rows))

if __name__=='__main__':
    import sys
    export([s for s in sys.argv[1:] if s!='--draft'],'--draft' in sys.argv)
