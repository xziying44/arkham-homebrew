"""Chapter Two illustration apertures derived from the owning print layers."""

from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter



KINDS = {
    '调查员': 'investigator', '调查员卡': 'investigator',
    '调查员正面': 'investigator', '调查员背面': 'investigator_back',
    '调查员卡背': 'investigator_back',
    '支援': 'asset', '事件': 'event', '技能': 'skill', '诡计': 'treachery',
    '敌人': 'enemy', '地点': 'location', '密谋': 'agenda', '场景': 'act',
    '冒险参考': 'scenario', '故事': 'story',
    '密谋卡-大画': 'agenda_large', '场景卡-大画': 'act_large',
    '大画密谋': 'agenda_large', '大画场景': 'act_large',
}
FACTIONS = {
    '守护者': 'guardian', '守卫者': 'guardian', '探求者': 'seeker',
    '流浪者': 'rogue', '潜修者': 'mystic', '生存者': 'survivor',
    '中立': 'neutral', '神话': 'neutral', '多职阶': 'multiclass', '弱点': 'weakness',
}
ICONS = {
    '意志': 'willpower', '智力': 'intellect', '战力': 'combat',
    '战斗': 'combat', '敏捷': 'agility', '狂野': 'wild',
}
PROJECTS = (
    ('data/core-2026-full/workspace', 'core'),
    ('data/investigator-2026/workspace', 'investigator'),
    ('data/potd/workspace', 'dreamlands'),
    ('output/鲜血之子-全套重制/制版/stage', 'blood'),
    ('output/迷踪无迹-工坊实拍版/校验/staged', 'traces'),
)
IMAGE_ID = re.compile(r'(\d{5}[a-z]*)(?:[._-]|$)')


def _kind(value):
    if not isinstance(value, str):
        return None
    if value in KINDS:
        return KINDS[value]
    if value in KINDS.values():
        return value
    cleaned = value.split('·', 1)[0]
    cleaned = cleaned.removeprefix('基础弱点').removeprefix('弱点')
    cleaned = cleaned.removeprefix('奖励').removeprefix('遭遇').removeprefix('双面')
    cleaned = cleaned.removesuffix('卡')
    for prefix in ('调查员正面', '调查员背面', '场景正面', '密谋正面', '地点', '敌人背面'):
        if cleaned.startswith(prefix):
            cleaned = {'场景正面': '场景', '密谋正面': '密谋', '敌人背面': '敌人'}.get(prefix, prefix)
            break
    return KINDS.get(cleaned)


@lru_cache(maxsize=8)
def _print_helper(root, name):
    # The direct CLI should not initialize unrelated workspace/PDF packages.
    spec = spec_from_file_location('_illustration_crop_' + name, root / 'bin' / (name + '.py'))
    helper = module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper


@lru_cache(maxsize=4)
def _catalog(root):
    catalog = {}
    for directory, collection in PROJECTS:
        for path in sorted((root / directory).rglob('*.card')):
            if 'Taboo' in str(path.relative_to(root / directory)):
                continue
            match = IMAGE_ID.match(path.stem)
            if not match:
                continue
            try:
                card = json.loads(path.read_text(encoding='utf-8-sig'))
            except (OSError, ValueError):
                continue
            if str(card.get('art_version')) != '2.0':
                continue
            code = match[1]
            catalog[code] = collection, card, False
            back = card.get('back')
            if not isinstance(back, dict) or not back.get('type'):
                continue
            fallback = code.removesuffix('a')+'b' if code.endswith('a') else code+'b'
            face = str(back.get('source_code') or fallback)
            if face == code:
                face = fallback
            data = {**card, **back, 'picture_path': back.get('picture_path')}
            data['location_night'] = back.get('location_night', card.get('location_night'))
            data['agenda_night'] = back.get('agenda_night', card.get('agenda_night'))
            catalog[face] = collection, data, True
            catalog.setdefault(fallback, (collection, data, True))
    return catalog


def has_card(code: str, root: Path) -> bool:
    """Whether the exact face is present in an editable Chapter Two set."""
    return str(code) in _catalog(Path(root).resolve())


@lru_cache(maxsize=48)
def _image(path):
    if path.is_file():
        with Image.open(path) as picture:
            return picture.convert('RGBA')
    return None


def _layer(root, stem):
    return _image(root / 'images' / (stem + '.png'))


def _overlay(frame, layer, position):
    if layer is not None:
        frame.alpha_composite(layer, position)


def _player(root, group, data, kind):
    class_name = data.get('class')
    faction = FACTIONS.get(class_name, class_name)
    if faction not in FACTIONS.values():
        return None, ''
    suffix = '-subtitle' if data.get('subtitle') and kind in ('asset', 'skill') else ''
    if faction == 'weakness':
        name = f'weakness-{kind}-card{suffix}'
    else:
        name = f'{kind}-card-{faction}{suffix if kind == "asset" else ""}'
    original = _layer(root, name)
    if original is None:
        return None, ''
    core_print = _print_helper(root, 'core_print')
    if kind == 'asset':
        frame = core_print.support_frame(original).copy()
    else:
        frame = core_print.player_frame(original, data['type'], class_name).copy()
    origin = 160 if group in ('core', 'investigator', 'dreamlands') or data.get('print_profile') == 'core_2026' else 167
    for i, icon in enumerate(data.get('submit_icon') or ()):
        slug = ICONS.get(icon, icon)
        _overlay(frame, _layer(root, f'commit-{faction}-{slug}'), (0, origin + 80 * i))
    keyword = str(data.get('body') or '').partition('\n')[0].strip()
    reward = data.get('reward_card', keyword in ('奖励。', '獎勵。', 'Reward.'))
    if kind == 'asset' and reward is True and data.get('cost') != -5 and data.get('level') != -2:
        _overlay(frame, _layer(root, 'asset-card-reward'), (19, 15))
        strip = _layer(root, 'asset-card-reward-pips')
        level = data.get('level')
        if strip is not None and isinstance(level, int) and 1 <= level <= 5:
            for i, pos in enumerate(((24, 77), (42, 94), (64, 101), (86, 94), (104, 77))[:level]):
                _overlay(frame, strip.crop((17*i, 0, 17*(i+1), 15)), pos)
        name += '-reward'
    # Printed cost, skill label, or dreaming token can extend through
    # otherwise transparent pixels of the top-left frame layer.
    draw = ImageDraw.Draw(frame)
    draw.ellipse((20, 15, 125, 108), fill=(0, 0, 0, 255))
    draw.polygon(((20, 107), (125, 107), (149, 148), (9, 148)), fill=(0, 0, 0, 255))
    return frame, name


def _enemy(root, data):
    encounter = bool(data.get('encounter_group') or data.get('is_encounter'))
    weak = data.get('class') == '弱点' or data.get('subtype_code') in ('weakness', 'basicweakness')
    if weak:
        basic = encounter or '基础' in str(data.get('weakness_type', ''))
        name = 'weakness-enemy-card' + ('-encounter' if basic else '')
        return _layer(root, name), name
    suffix = '-subtitle' if data.get('subtitle') else ''
    name = 'enemy-card' + suffix + ('' if encounter else '-no-encounter')
    original = _layer(root, name)
    if original is None:
        return None, ''
    if data.get('encounter_group'):
        straight = _layer(root, 'weakness-enemy-card-encounter')
        chapter_two_enemy = _print_helper(root, 'chapter_two_enemy')
        original = chapter_two_enemy.frame(original, straight, victory=data.get('victory') is not None,
                                           label_offset=6 if data.get('language', 'zh') == 'zh' else 0)
        return original, name+'-chapter-two'
    return original, name


def _location(root, data):
    reveal_state = data.get('location_type')
    if reveal_state not in ('已揭示', '未揭示'):
        return None, ''
    revealed = reveal_state == '已揭示'
    side = 'revealed' if revealed else 'unrevealed'
    prefix = 'location-card-'+side
    suffix = '-enemy' if data.get('enemy_health') and revealed else ''
    if data.get('subtitle'):
        suffix += '-subtitle'
    virtual = data.get('virtual')
    if virtual and not data.get('enemy_health'):
        suffix += '-half-virtual' if virtual == '半' and revealed else '-virtual'
    no_encounter = '-no-encounter' if revealed or data.get('subtitle') else '-no-encounter-set'
    terminal = '' if data.get('encounter_group') else no_encounter
    name = prefix+suffix+terminal
    original = _layer(root, name)
    if original is None:
        original = _layer(root, prefix+suffix)
        name = prefix+suffix
    if original is None:
        return None, ''
    core_print = _print_helper(root, 'core_print')
    frame = core_print.location_frame(original, data).copy()
    variant = '-enemy' if data.get('enemy_health') and revealed else ''
    if virtual and not variant:
        variant = '-half-virtual' if virtual == '半' and revealed else '-virtual'
    victory = revealed and not variant and data.get('victory') is not None and data.get('victory_panel', True)
    strip_name = 'location-card-victory-links-2.0' if victory else prefix+variant+'-links-2.0'
    strip = _layer(root, strip_name)
    if strip is not None:
        _overlay(frame, core_print.location_frame(strip, data, strip=True), (0, frame.height-strip.height))
    if data.get('location_night'):
        name += '-night'
    return frame, name


def _frame(root, group, data, kind):
    if kind in ('asset', 'skill', 'event'):
        return _player(root, group, data, kind)
    if kind == 'enemy':
        return _enemy(root, data)
    if kind == 'location':
        return _location(root, data)
    if kind == 'treachery':
        weak = data.get('class') == '弱点' or data.get('subtype_code') in ('weakness', 'basicweakness')
        basic = data.get('is_encounter') or '基础' in str(data.get('weakness_type', ''))
        name = ('weakness-treachery-card' + ('-encounter' if basic else '')) if weak else 'treachery-card'
        return _layer(root, name), name
    if kind in ('investigator', 'investigator_back'):
        faction = FACTIONS.get(data.get('class'), data.get('class'))
        name = f'investigator-card-{faction}-' + ('back' if kind.endswith('_back') else 'ui')
        return _layer(root, name), name
    if kind in ('act', 'agenda', 'act_large', 'agenda_large'):
        name = ('agenda-card' if kind.startswith('agenda') else 'scenario-card')
        name += '-large' if kind.endswith('_large') else '-mirror' if data.get('mirror') else ''
        original = _layer(root, name)
        if original is not None and data.get('agenda_night') and kind == 'agenda':
            core_print = _print_helper(root, 'core_print')
            return core_print.agenda_frame(original, data, mirror=bool(data.get('mirror'))), name+'-night'
        return original, name
    return None, ''


def _aperture(frame, kind, clean_alpha=None):
    alpha = np.asarray(frame.getchannel('A'))
    # The unrendered location PNG carries very faint airbrush grain across
    # its transparent center. Only waive it where a real no-art calibration
    # of the same print geometry also proves the aperture to be alpha zero.
    if clean_alpha is None:
        clear = alpha == 0
    else:
        clear = (alpha <= 12) & (np.asarray(clean_alpha) == 0)
    mask = Image.fromarray(clear.astype(np.uint8) * 255)
    draw = ImageDraw.Draw(mask)
    width, height = mask.size
    draw.rectangle((0, 0, width-1, 3), fill=0)
    draw.rectangle((0, height-4, width-1, height-1), fill=0)
    if kind == 'investigator':
        # The longitudinal UI window starts below the independently rendered
        # name and subtitle. The insertion layer is 579 px wide.
        draw.rectangle((0, 0, width-1, 110), fill=0)
        draw.rectangle((579, 0, width-1, height-1), fill=0)
        draw.rectangle((0, height-13, width-1, height-1), fill=0)
    if kind == 'enemy':
        # Footer credit and card number are separate from the enemy base PNG.
        draw.rectangle((0, 1001, width-1, height-1), fill=0)
    if kind in ('act_large', 'agenda_large'):
        # Encounter/doom stamps sit in their own overlay on the lower bar.
        # Keep their upper pixels out even if the frame has a transparent socket.
        top = 453 if kind == 'act_large' else 397
        draw.rectangle((0, top, width-1, height-1), fill=0)
    mask = mask.filter(ImageFilter.MinFilter(7))
    result = _largest_region(np.asarray(mask) != 0)
    return result if np.count_nonzero(result) >= width*height*.035 else None


def _largest_region(bits):
    """Label horizontal runs, joining rows without filling holes."""
    parents = []
    runs = []
    prior = []

    def label(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for y, row in enumerate(bits):
        edges = np.flatnonzero(np.diff(row, prepend=False, append=False))
        active = []
        j = 0
        for left, right in edges.reshape((-1, 2)):
            index = len(parents)
            parents.append(index)
            runs.append((y, int(left), int(right)))
            active.append((int(left), int(right), index))
            while j < len(prior) and prior[j][1] <= left:
                j += 1
            k = j
            while k < len(prior) and prior[k][0] < right:
                parents[label(index)] = label(prior[k][2])
                k += 1
        prior = active

    areas = {}
    for i, (_, left, right) in enumerate(runs):
        region = label(i)
        areas[region] = areas.get(region, 0) + right-left
    output = np.zeros(bits.shape, dtype=bool)
    if areas:
        best = max(areas, key=areas.get)
        for i, (y, left, right) in enumerate(runs):
            if label(i) == best:
                output[y, left:right] = True
    return output


def candidates(meta: dict, rgb: np.ndarray, root: Path):
    """Return supported Chapter Two RGBA print layers and conservative apertures.

    Source dimensions are only used to reject the wrong page orientation.
    Template-to-source registration remains with the caller.
    """
    root = Path(root).resolve()
    if str(meta.get('season', meta.get('art_version', ''))) not in ('2', '2.0', '第二季'):
        return []
    code = str(meta.get('id') or '')
    try:
        aspect = rgb.shape[1] / rgb.shape[0]
    except (AttributeError, IndexError, ZeroDivisionError):
        return []
    source_name = Path(str(meta.get('source') or '')).name
    source_match = IMAGE_ID.match(source_name)
    if source_match and code and source_match[1] != code:
        return []
    group, data, back = _catalog(root).get(code, ('', None, False))
    explicit = _kind(meta.get('templateVariant')) or _kind(meta.get('type'))
    if source_match is None and explicit is None:
        return []
    if data is None:
        # Unknown cards without the structured fields do not borrow a generic
        # rectangle or the wrong set's art.
        if not explicit or str(meta.get('art_version')) != '2.0':
            return []
        data = dict(meta)
        back = bool(data.get('is_back'))
    kind = _kind(data.get('type')) or explicit
    if explicit and kind and explicit != kind:
        if {explicit, kind} != {'investigator','investigator_back'}:
            return []
    if kind == 'investigator' and back:
        kind = 'investigator_back'
    if kind in ('act', 'agenda') and back:
        return []
    if not kind or kind in ('story', 'scenario'):
        return []
    expected_landscape = kind in ('investigator', 'investigator_back', 'act', 'agenda', 'act_large', 'agenda_large')
    if not .63 <= aspect <= 1.55 or (aspect > 1.0) != expected_landscape:
        return []
    cached = None
    if group == 'core' and kind not in ('investigator', 'act_large', 'agenda_large'):
        cached = _image(root / 'data/core-2026-full/cache' / f'{code}.png')
    if cached is not None:
        mask = _aperture(cached, kind)
        if mask is not None:
            return [{'name': 'chapter-two-core:'+code, 'mask': mask,
                     'frame': np.asarray(cached).copy(), 'rotation': 0}]
    frame, name = _frame(root, group, data, kind)
    if frame is None:
        return []
    clean_alpha = None
    if (kind == 'location' and data.get('location_type') == '未揭示'
            and not data.get('enemy_health') and not data.get('virtual')):
        ref_face = '12145b' if data.get('subtitle') else '12113b'
        calibration = _image(root / 'data/core-2026-full/cache' / f'{ref_face}.png')
        if calibration is not None and calibration.size == frame.size:
            clean_alpha = calibration.getchannel('A')
    mask = _aperture(frame, kind, clean_alpha)
    if mask is None:
        return []
    return [{'name': name, 'mask': mask, 'frame': np.asarray(frame).copy(), 'rotation': 0}]
