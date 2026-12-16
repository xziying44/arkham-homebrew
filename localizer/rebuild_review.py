"""Verify batch outputs, write a searchable local proof and the complete inventory."""
import csv
import json
from collections import Counter
from pathlib import Path
import re
from PIL import Image

from .rebuild_art import FILM_SHARED
from .rebuild_catalog import OUT, ENDIR, FOLDER, inventory, read_catalog, simplified, wanted, has_zh

WORK = OUT / 'workspace'


def verify(rows, targets):
    expected = {(k, i['face'], i['back']) for k, faces in targets.items() for i in faces}
    if len(rows) != len(expected) or {(r['card'], r['face'], r['back']) for r in rows} != expected:
        raise ValueError('Incomplete or duplicated batch')
    refs = set()
    for row in rows:
        card = json.loads((WORK / row['cardPath']).read_text())
        face = card['back'] if row['back'] else card
        key = row['card'] + ('-back' if row['back'] else '')
        if face['type'] != row['type'] or face.get('name', '') != row['title']:
            raise ValueError('Stale manifest ' + key)
        icon = face.get('encounter_group')
        if icon and not (WORK / 'encounter_groups' / (icon + '.svg')).is_file():
            raise ValueError('Missing encounter icon ' + icon)
        if not (WORK / face['footer_icon_path']).is_file():
            raise ValueError('Missing footer ' + key)
        if row['back'] and row['card'] in FILM_SHARED:
            for field in ('type', 'picture_path', 'picture_layout', 'image_mode'):
                if card.get(field) != face.get(field):
                    raise ValueError('Shared illustration mismatch ' + key + ' ' + field)
        if row['art'] != face.get('picture_path', ''):
            raise ValueError('Stale art ' + key)
        for name in ('render', 'art'):
            rel = row[name]
            if not rel or rel in refs:
                continue
            refs.add(rel)
            with Image.open(WORK / rel) as image:
                if name == 'render' and list(image.size) != row['size']:
                    raise ValueError('Incorrect dimensions ' + rel)
                image.verify()
        glyphs = json.loads((OUT / 'cache' / (key + '.glyphs')).read_text())
        w, h = row['size']
        if not glyphs or any(x < -2 or y < -2 or x + width > w + 4 or y + height > h + 5
                             for _, _, _, x, y, width, height in glyphs):
            raise ValueError('Check text bounds ' + key)
        body = re.sub('<[^>]+>', '', face.get('body', ''))
        text = ''.join(g[0] for g in glyphs)
        if re.search('[a-zA-Z]{4}|\\[\\[|\\]\\]', body) or len(re.findall('[一-龥]', body)) > len(re.findall('[一-龥]', text)):
            raise ValueError('Check rules ' + key)
    for suffix, names in [('*.png', refs), ('*.card', {r['cardPath'] for r in rows})]:
        actual = {p.relative_to(WORK).as_posix() for p in (WORK / FOLDER).rglob(suffix)}
        if actual != names:
            raise ValueError('Unexpected file list ' + repr(actual ^ names))
    return len(refs)


def write_reports():
    deck = simplified(read_catalog())
    rows = json.loads((OUT / 'manifest.json').read_text())
    targets = wanted(deck)
    count = verify(rows, targets)
    with (OUT / '卡库清单.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['数据库编号', '名称', '扩展包', '卡型', '含中文字段', '关联背面', '重制文件'])
        cards = {r['face']:r['cardPath'] for r in rows}
        for k, row in sorted(deck.items()):
            writer.writerow([k, row.get('name'), row.get('pack_name'), row['type_code'],
                             '是' if has_zh(row) else '否', row.get('back_link_id'), cards.get(k)])
    with (OUT / '卡面清单.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['实体卡', '卡面', '面别', '扩展包', '遭遇组', '本地图号', '核查结果', '卡牌', '插画', '成品', '复核备注'])
        by_face = {(r['card'], r['face']):r for r in rows}
        for i in inventory(deck):
            r = by_face.get((i['card'], i['face']), {})
            writer.writerow([i['card'], i['face'], '背面' if i['back'] else '正面', i['pack'], i['group'],
                             i['zh'], i['reason'], *(r.get(p) for p in ('cardPath','art','render','note'))])
    template = Path(__file__).with_name('rebuild_review.html').read_text()
    payload = json.dumps(rows, ensure_ascii=False).replace('<', r'\u003c')
    (OUT / 'index.html').write_text(template.replace('__FACES__', payload))
    print(len(deck), len(targets), len(rows), count-len(rows), Counter(r['reason'] for r in rows))


if __name__ == '__main__':
    write_reports()
