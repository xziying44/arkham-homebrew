"""Rebuild the optional local icon bank from sibling checkouts, without network access.

Run from the repository root with python -m bin.build_official_icons.
Pack and encounter identifiers are distinct even when a silhouette is shared.
"""
import json
import re
import zipfile
from collections import defaultdict
from html import escape
from pathlib import Path

from bin.card_icons import svg_png

BUILD = Path('../arkham.build/frontend/src')
DB = Path('../arkhamdb-json-data')
LABELS = Path('../ArkhamHorror/frontend/src/locales/zh-cn/brethrenOfAsh/scenarios')
OUT = Path('arkham-app/public/official-icons')
ARCHIVE = Path('data/official-icons')
# The pack helper uses the scenario artwork for these two standalones.
# English footers 82017–82021 have a striped Venetian mooring post and
# 87007 a wristwatch. Both are present in the same IcoMoon project.
PRINTED_FOOTERS = {'coh': 'venice1', 'mtt': 'mtt'}
# Scale visible ink to fit the printed box in the native 24px footer slot.
# The car glyph is offset 32 units above the middle of its source viewBox.
FOOTER_TRANSFORMS = {
    'mig': 'translate(514.5 512) scale(0.84 0.68) translate(-514.5 -512)',
    'car': 'translate(512 512) scale(0.60 0.85) translate(-512 -480)',
}

NOTICE = """Arkham Horror LCG • 作品及标志权利归各自权利人所有。
这些图标按官方卡包和遭遇组编号整理，图形为社区整理的矢量素材，非 FFG 发布的原始文件。
potd 为本地描摹，依据 FFG 的 Power of the Dreamlands 英文卡面预览，非官方源矢量。
https://www.fantasyflightgames.com/power-of-the-dreamlands/
Vectors and code mappings: arkham.build (AGPL-3.0, see LICENSE.txt)
frontend/src/assets/icomoon/arkham.build_ encounters.json
frontend/src/components/icons/{pack,encounter}-icon.helpers.*
Data: ArkhamDB arkhamdb-json-data, ArkhamHorror zh-cn scenario translations.
Changes: exported as individual monochrome SVG and transparent PNG files.
Footer-only overrides verified against printed cards and the BlastMaster 3.1 collection:
coh (82017–82021) → venice1, Venetian mooring post. mtt (87007) → mtt, wristwatch.
Printed bounds at a 24 px slot: mig ~18×14 px, car ~14×19 px.
Separate encounter use: carnevale mask (82017–82021), single_group (87036),
epic_multiplayer (87037). The venice bridge is retained for other uses.
Run python -m bin.build_official_icons in arkham-homebrew with these sibling repositories.
"""


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def aliases(source):
    mapping = {}
    pending = []
    for case, result in re.findall(r'case "([^"]+)":|return "([^"]+)";', source.read_text()):
        if case:
            pending.append(case)
        else:
            mapping.update(dict.fromkeys(pending, result))
            pending.clear()
    return mapping


def shapes():
    project = load(BUILD / 'assets/icomoon/arkham.build_ encounters.json')
    result = {}
    for group in project['iconSets']:
        by_id = {i['id']: i for i in group['icons']}
        for item in group['selection']:
            icon = by_id[item['id']]
            h = group['height']
            w = icon.get('width', h)
            paths = ''.join(f'<path d="{escape(d)}"/>' for d in icon['paths'])
            result[item['name']] = f'viewBox="0 0 {w} {h}">{paths}</svg>'
    return result


def labels():
    names = {'core_2026': '第二季基础游戏'}
    for source in sorted(LABELS.glob('*.json')):
        setup = load(source)['setup']['gatherSets']
        files = re.findall(r'setImgPath}/([\w-]+)\.png', setup)
        titles = re.findall(r'<span>(.*?)</span>', setup) or re.findall(r'\*(.*?)\*', setup)
        for code, name in zip(files, titles, strict=True):
            names[code.replace('-', '_')] = name
    return names


def catalog():
    paths = shapes()
    names = labels()
    helpers = BUILD / 'components/icons'
    encounters = aliases(helpers / 'encounter-icon.helpers.tsx')
    packs = aliases(helpers / 'pack-icon.helpers.ts')
    for code, glyph in PRINTED_FOOTERS.items():
        if glyph not in paths:
            raise ValueError(f'Missing printed footer glyph for {code}: {glyph}')
        packs[code] = glyph
    core = {c['encounter_code'] for c in load(Path('data/cards.json'))
            if c.get('pack_code') == 'core_2026' and c.get('encounter_code')}
    for kind, table, color in [('footer', 'packs.json', '#fff'), ('encounter', 'encounters.json', '#000')]:
        zh = {r['code']: r['name'] for r in load(DB / 'translations/zh-cn' / table)}
        grouped = defaultdict(list)
        for row in load(DB / table):
            code = row['code']
            key = encounters.get(code, code)
            if kind == 'footer':
                key = packs.get(code, key)
            if key not in paths:
                print('unmatched', kind, code, key)
                continue
            grouped[key].append(code)
        records = {r['code']: r['name'] for r in load(DB / table)}
        if kind == 'encounter':
            # ArkhamDB groups these cards under venice, but the card faces use a mask.
            records['carnevale'] = 'Carnevale of Horrors (Mask)'
            zh['carnevale'] = '恐怖狂欢节（面具）'
            grouped['carnevale'].append('carnevale')
        icons = []
        for key, codes in grouped.items():
            code = codes[0]
            icon = dict(code=code, glyph=key, name=names.get(key) or zh.get(code) or records[code],
                        aliases=list(dict.fromkeys(codes + [records[c] for c in codes] + [zh[c] for c in codes if c in zh])),
                        core=code == 'core_2026' if kind == 'footer' else bool(core.intersection(codes)))
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" fill="{color}" ' + paths[key]
            if kind == 'footer' and code in FOOTER_TRANSFORMS:
                start, paths_svg = svg.split('>', 1)
                svg = (f'{start}><g transform="{FOOTER_TRANSFORMS[code]}">'
                       f'{paths_svg.removesuffix("</svg>")}</g></svg>')
            icons.append(dict(**icon, svg=svg))
        if kind == 'footer':
            # Keep this local trace until a primary vector is available.
            icons = [i for i in icons if i['code'] != 'potd']
            icons.append(dict(code='potd', glyph='potd', name='幻梦境之力', core=False,
                              aliases=['potd', 'Power of the Dreamlands', '幻梦境之力', 'AHC108'],
                              svg=(Path(__file__).resolve().parents[1] / 'localizer/potd.svg').read_text(encoding='utf-8')))
        icons.sort(key=lambda i: not i['core'])
        if sum(i['core'] for i in icons) != (1 if kind == 'footer' else len(core)):
            raise ValueError(f'Incomplete Core 2026 mapping for {kind}')
        yield kind, icons


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    (OUT / 'NOTICE.txt').write_text(NOTICE)
    (OUT / 'LICENSE.txt').write_bytes((BUILD.parents[1] / 'LICENSE').read_bytes())
    with zipfile.ZipFile(ARCHIVE / 'official-icons.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for file in ('NOTICE.txt', 'LICENSE.txt'):
            archive.write(OUT / file, file)
        archive.write(__file__, 'build_official_icons.py')
        for kind, icons in catalog():
            print(kind, len(icons), 'symbols,', sum(i['core'] for i in icons), 'Core 2026')
            (OUT / (kind + '.json')).write_text(json.dumps(icons, ensure_ascii=False, separators=(',', ':')))
            for icon in icons:
                base = ('collection' if kind == 'footer' else kind) + '/' + icon['code']
                svg = icon.pop('svg').encode()
                archive.writestr(base + '.svg', svg)
                archive.writestr(base + '.png', svg_png(svg))
            archive.writestr(kind + '.json', json.dumps(icons, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
