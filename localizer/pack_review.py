"""Assemble independent, offline, self-contained proofs for both complete sets."""
import csv
import json
import re
from pathlib import Path
from zipfile import ZipFile

from .core_batch import DATA
from . import deck_batch, rougarou_art
from .rougarou import prepare_deck


def plain(row, back):
    prefix = 'back_' if back else ''
    text = '\n'.join(row.get(prefix+key) is not None and str(row[prefix+key]) or ''
                     for key in ('name','subname','traits','text','flavor'))
    return re.sub(r'\n+', '\n', re.sub('<[^>]*>', '', text)).strip()


def table(path, header, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(header)
        writer.writerows(rows)


def review(wolf):
    batch = rougarou_art if wolf else deck_batch
    root = batch.OUT
    work = root/'workspace'
    deck = prepare_deck() if wolf else batch.records()
    raw = {i['code']:i for i in json.loads((DATA/'cards.json').read_text())}
    faces, cards, comparisons = [], [], []
    files = {p.name[:5]:p for p in (work/batch.FOLDER).rglob('*.card')}
    assert set(files)==set(deck) and len(files)==(36 if wolf else 163)
    for code,path in sorted(files.items()):
        card = json.loads(path.read_text())
        row = deck[code]
        pack = '狼人诅咒' if wolf else row['pack_name']
        group = path.parent.name if wolf else '玩家卡'
        relative = path.relative_to(work).as_posix()
        cards.append([code,pack,group,card['name'],card['type'],card['quantity'],relative])
        methods = {} if wolf else {r['code']:r['method'] for r in json.loads(
            (root/'cache'/(code+'.review.json')).read_text())}
        for back in ([False,True] if row.get('double_sided') else [False]):
            side = card['back'] if back else card
            key = code + ('b' if back else '')
            dest = path.parent/'卡面'/(key+'.png')
            art = side.get('picture_path', '')
            assert dest.is_file() and (not art or (work/art).is_file())
            face = dict(face=key, card=code, back=back, packName=pack, groupName=group,
                        title=side['name'], type=side['type'], cardPath=relative, art=art,
                        render=dest.relative_to(work).as_posix(), note='',
                        reason='简中校订 · 工作译文' if wolf else methods[key])
            if wolf:
                face.update(original=plain(raw[code], back), revised=plain(row, back))
                comparisons.append([key,side['name'],face['original'],face['revised']])
            faces.append(face)
    assert len(faces)==(54 if wolf else 168)
    assert sum(r[5] for r in cards)==(57 if wolf else 300)
    table(root/'卡库清单.csv', ['编号','扩展包','分组','卡名','类型','张数','卡牌文件'], cards)
    fields = ['face','packName','groupName','title','type','reason','render','art','cardPath']
    table(root/'卡面清单.csv', ['卡面','扩展包','分组','卡名','类型','排版','成品','插画','卡牌文件'],
          [[r[key] for key in fields] for r in faces])
    html = Path(__file__).with_name('rebuild_review.html').read_text()
    html = html.replace('阿卡姆 · 简中卡面校样','狼人诅咒 · 简中校订' if wolf else '第二季 · 调查员扩展')
    html = html.replace('<select id="note"', '<select hidden id="note"')
    html = html.replace('<select id="pack"' if wolf else '<select id="group"',
                        '<select hidden id="pack"' if wolf else '<select hidden id="group"')
    if wolf:
        table(root/'简中校订对照.csv', ['卡面','卡名','本地卡库原文','简中工作译文'],comparisons)
        html = html.replace('</header>', '<a href="简中校订对照.csv">简中校订对照</a></header>')
        html = html.replace('<section id="panels">', '''<details id="copy">
<summary>对照卡库原文和简中校订稿</summary>
<section><div><b>卡库原文</b><p id="original"></p></div>
<div><b>简中校订</b><p id="revised"></p></div></section></details>
<section id="panels">''').replace('</style>', '''details{margin:12px 0;padding:10px 14px;background:#fff;border-radius:8px}
summary{cursor:pointer;color:#144672}details p{white-space:pre-wrap;overflow-wrap:anywhere}
details section{margin-top:10px}</style>''')
        html = html.replace('if(!r)return;', """$('copy').hidden=!r;
 if(!r)return;
 $('original').textContent=r.original;
 $('revised').textContent=r.revised;""")
    encoded = json.dumps(faces,ensure_ascii=False).replace('<',r'\u003c')
    (root/'index.html').write_text(html.replace('__FACES__',encoded))
    dest = root.parent/(batch.FOLDER+'.zip')
    with ZipFile(dest,'w') as archive:
        for path in [root/'index.html', *root.glob('*.csv'), *work.rglob('*')]:
            if path.is_file() and '.cache' not in path.parts:
                archive.write(path,path.relative_to(root))
    with ZipFile(dest) as archive:
        assert archive.testzip() is None
    print(dest,len(faces))


if __name__ == '__main__':
    review(True)
    review(False)
