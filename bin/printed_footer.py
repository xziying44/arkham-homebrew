"""Collection mark geometry measured from English printings in native card units."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path


@lru_cache(maxsize=1)
def _symbols():
    root = Path(__file__).resolve().parents[1]
    for folder in ('arkham-app/public', 'static'):
        path = root / folder / 'official-icons/footer.json'
        if path.is_file():
            return {sha256(i['svg'].strip().encode()).digest(): i['code']
                    for i in json.loads(path.read_text(encoding='utf-8'))}
    return {}


def identify(svg):
    """Filenames are user-editable. Only match the actual catalog artwork."""
    return _symbols().get(sha256(svg.strip()).digest())


# dx, dy, side of the square SVG canvas, number dx, number dy. Offsets are
# relative to the printed template, not the raw scan's bleed/crop. Leave at
# least 5 px between the visible artwork and the number, including on acts.
_STANDARD = {
    'core_2026': (0, -3, 25, 1, -2),
    'tom': (0, -4, 22, 1, -3),
    'car': (0, -3, 25, 1, -2),
    'and': (0, -3, 24, 1, -2),
    'mar': (0, -3, 22, 1, -2),
    'mig': (0, -3, 25, 1, -2),
    'potd': (0, -7, 26, 3, -3),
    'cotr': (7, -2, 27, 37, -1),
    'hoth': (2, 1, 27, 5, 1),
    'tskc': (12, 1, 23, 13, 1),
    'fhvc': (12, 2, 25, 13, 2),
    'tdcc': (10, -2, 28, 13, -1),
    'rtptc': (10, 1, 28, 13, 1),
    'film_fatale': (7, -5, 28, 10, -2),
    'coh': (10, 1, 20, 10, 1),
    'guardians': (7, -1, 27, 9, 0),
    'blob': (5, 3, 24, 6, 3),
    'mtt': (10, 1, 24, 11, 1),
    'fof': (7, 1, 24, 9, 1),
    'cob': (1, -4, 24, 3, -2),
    'tmg': (7, -1, 25, 10, 0),
}
_VARIANTS = {
    ('core_2026', '冒险参考卡'): (16, -1, 25, 17, 0),
    ('core_2026', '密谋卡'): (7, 0, 26, 10, 1),
    ('core_2026', '场景卡'): (3, 0, 28, 7, 1),
    ('core_2026', '密谋卡-大画'): (5, -1, 24, 7, 0),
    ('core_2026', '调查员卡'): (-10, 1, 24, -8, 1),
    ('hoth', '调查员卡'): (-14, 0, 31, -10, 1),
    ('cotr', '密谋卡'): (11, 0, 27, 37, 0),
    ('cotr', '场景卡'): (5, 0, 28, 32, 0),
    ('film_fatale', '冒险参考卡'): (10, -4, 28, 14, -1),
    ('film_fatale', '密谋卡'): (8, 0, 29, 12, 1),
    ('film_fatale', '场景卡'): (-1, -1, 31, 3, 1),
    ('tdcc', '冒险参考卡'): (15, 0, 26, 17, 1),
    ('guardians', '冒险参考卡'): (7, -4, 28, 10, -2),
    ('mtt', '故事卡'): (6, 3, 24, 7, 3),
    ('fof', '故事卡'): (4, 0, 24, 6, 1),
    ('fof', '密谋卡'): (-3, 1, 25, 0, 1),
    ('fof', '场景卡'): (-6, 1, 25, -3, 1),
}
for _pack, _size in [('tom', 25), ('car', 28), ('and', 26), ('mar', 24), ('mig', 28)]:
    _VARIANTS[_pack, '调查员卡'] = (-13, 3, _size, -10, 2)


def geometry(pack, kind, core_print, number=''):
    spec = _VARIANTS.get((pack, kind), _STANDARD.get(pack))
    # The second printing position occurs on five FFG preview faces.
    if pack == 'potd' and str(number) in {'13', '26', '40', '54', '55'}:
        spec = (2, -8, 25, 5, -4)
    if not spec:
        return 0, 0, 24, 0, 0
    # The template shift is already included in Card for Core print profiles.
    if not core_print and pack in {'core_2026', 'tom', 'car', 'and', 'mar', 'mig', 'potd'} and (
            kind in ('调查员卡', '支援卡', '事件卡', '技能卡', '诡计卡', '敌人卡', '地点卡')):
        x, y, size, tx, ty = spec
        dx = -9 if kind == '调查员卡' else 5
        return x + dx, y - 3, size, tx + dx, ty - 3
    return spec
