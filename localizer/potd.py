"""Prepare and proof the currently revealed Power of the Dreamlands player cards."""
import argparse
import csv
from html import escape
import json
from pathlib import Path
import re
import shutil
from zipfile import ZipFile

from PIL import Image, ImageChops

from bin.workspace_manager import WorkspaceManager
from .core_batch import DATA, predict_all, finish_all
from .core_cards import prepare
from .core_render import render_card

HERE = Path(__file__).parent
OUT = DATA / 'potd'
TITLE = '幻梦境之力-简中试译'
WORK = OUT / 'workspace'
DECK = WORK / TITLE
TRANSLATION = HERE / 'potd_zh.json'
GUIDE = HERE / 'translation/agent.md'


def localized(records, translations):
    rows = {}
    for k, row in records.items():
        if k != row['code'] or row['pack_code'] != 'potd':
            raise ValueError(f'Unexpected card {k}')
        zh = translations[k]
        keys = {f for f in ('name', 'text', 'traits', 'flavor', 'subname') if row.get('real_' + f)}
        if keys != zh.keys() or any(not v.strip() for v in zh.values()):
            raise ValueError(f'{k} translation fields: {keys ^ zh.keys()}')
        for field in ('text', 'flavor'):
            # Keep engine markup and symbols separate from translated trait/name references.
            markup = r'\[[a-z_]+\]|</?[bi]>'
            if re.findall(markup, row.get('real_' + field, '')) != re.findall(markup, zh.get(field, '')):
                raise ValueError(f'{k} {field} markup')
        if (row.get('cost') == -5) != bool(re.match(r'梦境\d+。', zh['text'])):
            raise ValueError(f'{k} dreaming cost')
        rows[k] = {**row, **zh, 'art_version': '2.0'}
    return rows


def export_catalog(rows, path):
    """Write a standalone, code-sorted cards.json without changing the shared catalog."""
    factions = dict(guardian='守护者', seeker='探求者', rogue='流浪者',
                    mystic='潜修者', survivor='求生者', neutral='中立')
    types = dict(asset='支援', event='事件', skill='技能')
    slots = {'Hand': '手部', 'Ally': '盟友', 'Arcane': '法术', 'Accessory': '饰品'}
    cards = []
    for code, row in sorted(rows.items()):
        card = dict(row, pack_name='幻梦境之力', cycle_code='deckbuilding_expansions',
                    faction_name=factions[row['faction_code']], type_name=types[row['type_code']],
                    url=f'https://arkham.build/card/{code}')
        if row.get('real_slot'):
            card['slot'] = slots.get(row['real_slot'], row['real_slot'])
        cards.append(card)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cards, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def render(rows):
    cards, _ = prepare(rows)
    DECK.mkdir(parents=True, exist_ok=True)
    for sub in ('插画', '卡面', '英文参考'):
        (DECK/sub).mkdir(exist_ok=True)
    shutil.copyfile(HERE/'potd.svg', DECK/'potd.svg')
    wm = WorkspaceManager(str(WORK))
    proofs = []
    for k, card in cards.items():
        row = rows[k]
        art = k+'.png'
        src = OUT/'reference/cards'/art
        if not src.exists():
            src = src.with_suffix('.avif')
        shutil.copyfile(src, DECK/'英文参考'/src.name)
        shutil.copyfile(OUT/'art'/art, DECK/'插画'/art)
        card['footer_icon_path'] = TITLE + '/potd.svg'
        name = row['name']
        dest = DECK/f'{k}-{name}.card'
        render_card(wm, k, card, row, dest, OUT, OUT/'reference',
                    art_folder=TITLE+'/插画', use_scan=lambda *_: False)
        shutil.copyfile(OUT/'render'/art, DECK/'卡面'/art)
        saved = json.loads(dest.read_text())
        if saved['translations']['en']['front']['name'].removeprefix('<独特>') != row['real_name']:
            raise ValueError(k+' English overlay')
        if saved.get('cost') != row.get('cost', -1) or saved['level'] != row['xp']:
            raise ValueError(k+' cost/level')
        test = wm.generate_card_image({**saved, 'is_back': False})
        with Image.open(DECK/'卡面'/art) as image:
            if ImageChops.difference(test.image.convert('RGBA'), image.convert('RGBA')).getbbox(alpha_only=False):
                raise ValueError(k+' image mismatch')
        proof = dict(code=k, name=name, title=row['real_name'], kind=card['type'],
                     faction=row['faction_code'], level=row['xp'], cost=row.get('cost'),
                     copies=row['quantity'], file=dest.name, source=src.name,
                     text=row['text'], original=row['real_text'])
        proofs.append(proof)
        print('OK', k, name, flush=True)
    return proofs


def publish(proofs, rows):
    if {p.name for p in DECK.glob('*.card')} != {p['file'] for p in proofs}:
        raise ValueError('Check workspace for old or additional .card files before packaging')
    export_catalog(rows, DECK/'cards.json')
    for f in (TRANSLATION, GUIDE, OUT/'english.json'):
        shutil.copyfile(f, DECK/f.name)
    with (DECK/'中英校对.csv').open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['卡号','试译','英文','类型','职阶','等级','费用','复本','文件','英文参考','简中规则','原文'])
        writer.writerows(p.values() for p in proofs)
    page = (HERE/'potd.html').read_text()
    page = page.replace('/*CARDS*/',json.dumps(proofs,ensure_ascii=False).replace('</','<\\/'))
    (DECK/'index.html').write_text(page)
    (OUT/'index.html').write_text('<meta charset="utf-8"><meta http-equiv="refresh" content="0;url=workspace/'+escape(TITLE)+'/index.html">')
    with ZipFile(OUT/(TITLE+'.zip'),'w') as z:
        for path in sorted(DECK.rglob('*')):
            if path.is_file():
                z.write(path,path.relative_to(WORK))
    with ZipFile(OUT/(TITLE+'.zip')) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP check failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extract',action='store_true',help='Rebuild the art caches from data/potd/reference/cards')
    parser.add_argument('--json-only', type=Path, metavar='FILE',
                        help='Export translated cards.json without rendering images')
    args = parser.parse_args()
    rows = localized(json.loads((OUT/'english.json').read_text()),json.loads(TRANSLATION.read_text()))
    if args.json_only:
        export_catalog(rows, args.json_only)
        return
    for sub in ('render','cache','art'):
        (OUT/sub).mkdir(parents=True, exist_ok=True)
    if args.extract:
        predict_all(rows, OUT/'reference', OUT/'cache', 3)
        finish_all(rows, OUT/'reference', OUT, 3)
    # Curated replacement illustrations take priority over the raw scan cache.
    for code in rows:
        fixed = OUT/'repaired'/(code+'.png')
        if fixed.is_file():
            shutil.copyfile(fixed, OUT/'art'/fixed.name)
    publish(render(rows), rows)


if __name__ == '__main__':
    main()
