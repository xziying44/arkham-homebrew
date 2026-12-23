"""Render the editable Core set, the template baseline and a face-level QA manifest."""
import json
import os
from collections import Counter
from pathlib import Path

from PIL import Image

from bin.workspace_manager import WorkspaceManager
from .core_batch import OUTPUT, SCANS, FOLDER, chinese_scan, records
from .core_cards import install_icons, prepare
from .errata import TEXT_CODES
from .scan_layout import bands, ink_mask, match_lines, checked_bands


def inspect_lines(img):
    return sorted({round(i['y']) for i in img.get_text_layer_metadata()
                   if i.get('font') in ('simfang','simfang-Italic','思源黑体') and i['font_size']>=20})


def save_png(img, path):
    tmp=path.with_suffix('.tmp')
    img.image.save(tmp,format='PNG',compress_level=2)
    tmp.replace(path)


def render_card(wm,code,card,row,dst,output,scans, *, art_folder=FOLDER+'/插画', use_scan=chinese_scan):
    both = row.get('double_sided') or row.get('back_link_id')
    result=[]
    art_name=None
    for back in ([False, True] if both else [False]):
        key=code+('b' if back else '')
        side=card['back'] if back else card
        # Regenerate calibration from the current scan, ignoring bundled profiles.
        side.pop('print_layout', None)
        src = output/'art'/(key+'.png')
        art_name = key if src.exists() else (code if back and row['type_code']=='investigator' else None)
        if art_name:
            side['picture_path']=f'{art_folder}/{art_name}.png'
        data={**side, 'is_back':back}
        data.pop('back',None)
        zh=use_scan(key,scans)
        info=dict(code=key, name=side.get('name','').replace('<独特>', ''),kind=card['type'],
                  reference='zh' if zh else 'en', art=art_name, lines=0,defaultLines=0,method='按英文版式重排')
        plan={}
        if zh:
            baseline=data.copy()
            baseline.pop('print_profile',None)
            if back:
                baseline.pop('picture_layout',None)
            normal=wm.generate_card_image(baseline)
            save_png(normal,output/'default'/(key+'.png'))
            info.update(defaultLines=len(inspect_lines(normal)),method='模板校准')
        # The scans of these fronts predate the Grimoire. Their text bands
        # would force new wording into the original, shorter line lengths.
        if zh and key in TEXT_CODES:
            info.update(method='按修订文本重排')
        elif zh:
            ink=ink_mask(scans/'zh/cards'/(key+'.avif'),row['type_code'],back)
            boxes=bands(ink,row['type_code'],back,card['class']=='弱点')
            boxes=checked_bands(key,boxes)
            info['scanLines']=len(boxes)
            def calibrate(digest,items):
                lines=match_lines(items,boxes,key)
                if not lines:return None
                plan.update(key=digest,lines=lines)
                info['breaks']=[]
                start=0
                for stop,x,y,w in lines:
                    info['breaks'].append(''.join(i.obj.text for i in items[start:stop]))
                    start=stop
                return plan
            data['print_layout']=calibrate
        img=wm.generate_card_image(data)
        if img is None:raise ValueError('Render failed '+key)
        if plan:
            side['print_layout']=plan
            info.update(method='行级校准',lines=len(plan['lines']))
        info['renderLines']=len(inspect_lines(img))
        save_png(img,output/'render'/(key+'.png'))
        result.append(info)
    dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_text(json.dumps(card,ensure_ascii=False,indent=2))
    (output/'cache'/(code+'.review.json')).write_text(json.dumps(result,ensure_ascii=False))
    return result


def render(selected=None, output=OUTPUT, scans=SCANS):
    work=output/'workspace'
    for name in ['default','render','cache','workspace']:
        (output/name).mkdir(exist_ok=True,parents=True)
    install_icons(work)
    assets=work/FOLDER/'插画'
    assets.mkdir(exist_ok=True)
    for path in (output/'art').glob('*.png'):
        dst=assets/path.name
        if not dst.exists() or not path.samefile(dst):
            tmp=dst.with_suffix('.part')
            os.link(path,tmp)
            tmp.replace(dst)
    wm=WorkspaceManager(str(work))
    deck=records()
    cards,paths=prepare(deck)
    if selected and set(selected) - cards.keys():
        raise ValueError('请提供正面编号')
    from .core_batch import illustrations
    for key, _ in illustrations(deck):
        if (not selected or key.rstrip('b') in selected) and not (assets/(key+'.png')).is_file():
            raise FileNotFoundError(assets/(key+'.png'))
    for code,card in cards.items():
        if selected and code not in selected:continue
        sides=render_card(wm,code,card,deck[code],work/paths[code],output,scans)
        print('RENDER',code,[i['lines'] for i in sides],flush=True)
    if all((output/'cache'/(k+'.review.json')).exists() for k in cards):
        manifest=[face for k in cards for face in json.loads((output/'cache'/(k+'.review.json')).read_text())]
        (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
        print(Counter(i['method'] for i in manifest))


if __name__=='__main__':
    import sys
    render(sys.argv[1:])
