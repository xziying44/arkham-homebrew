"""Index reviewed Chinese faces. Keep all editor and illustration paths intact."""
import csv
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
LIB = ROOT / 'output/阿卡姆卡库'
WATERMARK = '第二季核心与调查员扩展-FFG水印'
TABOO = DATA / 'taboo12/魔典1.2-Taboo与勘误'
CORE = DATA / 'core-2026-full'
DECKS = DATA / 'investigator-2026'
POD = DATA / 'rougarou'
PACKS = DATA / 'zh-rebuild'
DREAM = DATA / 'potd/workspace'
NOVELS = DATA / 'novella-review'
HD = DATA / 'hd-pilot'
WORKSPACES = {
    '01-第二季基础': CORE / 'workspace', '02-第二季调查员': DECKS / 'workspace',
    '03-幻梦境之力': DREAM, '04-狼人诅咒': POD / 'workspace',
    '05-小说卡': NOVELS / 'cards', '06-扩展补图': PACKS / 'workspace',
    '07-魔典1.2': TABOO, '08-高清重绘': HD / 'workspace',
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def rows(root):
    with (root / '卡面清单.csv').open(encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)


def numbered(root):
    cards = {}
    for f in sorted(root.rglob('*.card')):
        code = f.stem.split('-',1)[0]
        if code in cards:
            raise ValueError(f'Duplicate {code} in {root}')
        cards[code] = f
    return cards


def faces():
    icons = {e['code']: e['name'] for e in read(ROOT / 'arkham-app/public/official-icons/encounter.json')}
    cards = numbered(CORE / 'workspace')
    season = {}
    for r in read(CORE / 'manifest.json'):
        key = r['code']
        card = cards[key.removesuffix('b')]
        icon = read(card).get('encounter_group','').removeprefix('official-encounter-')
        group = '遭遇卡/' + icons[icon] if icon else '玩家卡'
        season[key] = card
        yield '01-第二季基础/' + group, key, card, CORE / 'render' / (key+'.png')
    for root, label in [(DECKS, '02-第二季调查员/'), (POD, '04-狼人诅咒/')]:
        for r in rows(root):
            key = r['卡面']
            card = root / 'workspace' / r['卡牌文件']
            if root == DECKS:
                season[key] = card
            yield label + (r['扩展包'] if root == DECKS else r['分组']), key, card, root / 'workspace' / r['成品']
    for key, card in numbered(DREAM).items():
        yield '03-幻梦境之力', key, card, card.parent / '卡面' / (key+'.png')
    novels = numbered(NOVELS / 'cards')
    for f in sorted(NOVELS.glob('*.png')):
        yield '05-小说卡', f.stem, novels[f.stem.removesuffix('b')], f
    for r in read(PACKS / 'manifest.json'):
        if r['face'] in season:
            continue
        # Carnival enemies share the 82017b data record. Keep each physical pair together.
        key = r['card']+'b' if r['back'] and r['face']=='82017b' else r['face']
        folder = '06-扩展补图/' + r['packName'] + '/' + r['groupName']
        yield folder, key, PACKS / 'workspace' / r['cardPath'], PACKS / 'workspace' / r['render']
    for group in ('战役', 'Taboo'):
        variants = numbered(TABOO / group)
        for f in sorted((TABOO / group / '卡图').glob('*.png')):
            code = f.stem.removesuffix('b')
            yield '07-魔典1.2/'+group, f.stem, variants[code if code in variants else code+'a'], f
    for r in read(HD / 'manifest.json'):
        key = r['code']+'b' if r['back'] and r['face']=='82017b' else r['face']
        yield '08-高清重绘', key, HD / r['card'], HD / r['image']
    for k, card in season.items():
        yield '09-第二季FFG水印', k, card, DATA / WATERMARK / (k+'.png')


def link(folder, name, target):
    dest = LIB / folder / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        raise FileNotFoundError(target)
    if not dest.exists():
        dest.symlink_to(os.path.relpath(target, dest.parent), target_is_directory=target.is_dir())
    if not dest.samefile(target):
        raise ValueError(dest)


def publish():
    entries = {}
    for folder, key, card, src in faces():
        dest = LIB / '卡图' / folder / (key+'.png')
        if dest in entries or not src.is_file() or not dest.resolve().is_relative_to(LIB / '卡图'):
            raise ValueError((dest, src))
        obj = read(card)
        entries[dest] = (folder, key, obj['name'].replace('<独特>', ''), card, src)
    for dest, (_, _, _, _, src) in entries.items():
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Do not overwrite user files. Re-running on unchanged sources consumes no extra space.
        if not dest.exists():
            os.link(src, dest)
        elif not dest.samefile(src):
            raise FileExistsError(dest)
    for name, path in WORKSPACES.items():
        link('工作区', name, path)
    for name, path in {
        '翻译范本.md': ROOT / 'localizer/translation/agent.md',
        '制卡规范.md': ROOT / 'localizer/agent.md',
        '图标库': DATA / 'official-icons',
        '魔典核对清单.csv': TABOO / '核对清单.csv',
        '第二季水印测量.csv': DATA / 'hd-work/backs/geometry.csv',
        '高清重绘原稿': HD / '重绘原稿',
        '幻梦境之力中英校对.csv': DREAM / '幻梦境之力-简中试译/中英校对.csv',
        '狼人诅咒简中校订.csv': POD / '简中校订对照.csv',
    }.items():
        link('参考资料', name, path)
    index = []
    for dest, (folder, key, name, card, src) in sorted(entries.items()):
        index.append([folder, key, name, str(dest.relative_to(LIB)), os.path.relpath(card,LIB), os.path.relpath(src,LIB)])
    with (LIB / '卡图清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['分类','卡面编号','卡名','卡图','编辑源文件','生成位置'])
        writer.writerows(index)
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
    data = json.dumps([r[:5] for r in index],ensure_ascii=False).replace('<',r'\u003c')
    (LIB / 'index.html').write_text(template.replace('/*CARD_DATA*/',data),encoding='utf-8')
    print(len(index), 'faces')


if __name__ == '__main__':
    publish()
