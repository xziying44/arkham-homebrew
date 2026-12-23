"""First-season illustration apertures from the workshop's production frames.

The source card stays untouched. Candidate masks use the native template
coordinate system, with True only on usable illustration pixels. The matcher
must still align and validate the candidate against the actual printing.
"""
from functools import lru_cache
import json
from pathlib import Path
import re

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

PORTRAIT = (739, 1049)
LANDSCAPE = (1049, 739)
FACTIONS = ('guardian', 'seeker', 'rogue', 'mystic', 'survivor', 'neutral')
COLORS = ('blue', 'green', 'red')
ICONS = ('willpower', 'intellect', 'combat', 'agility', 'wild')
KINDS = ('investigator', 'asset', 'event', 'skill', 'treachery', 'enemy',
         'enemy_location', 'location', 'act', 'agenda', 'key')
KIND_ALIASES = {
    '调查员': 'investigator', '敌人地点': 'enemy_location', '敌人': 'enemy',
    '剧情支援': 'asset', '支援': 'asset', '事件': 'event', '技能': 'skill',
    '诡计': 'treachery', '地点': 'location', '场景': 'act', '密谋': 'agenda',
    '密钥': 'key',
}
FACTION_ALIASES = dict(zip(('守护者', '探求者', '流浪者', '潜修者', '生存者', '中立'), FACTIONS))
FACTION_ALIASES.update({'守卫者': 'guardian', '多职阶': 'multiclass', '弱点': 'weakness'})
KIND_HINTS = {
    'enemy_location': 'enemy_location', 'enemy_inverted': 'enemy', 'enemy_landscape': 'enemy',
    'investigator_back': 'investigator', 'asset_story': 'asset', 'act_large': 'act',
    'agenda_large': 'agenda', 'campaign_side': 'act',
    'campaign_mirrored_right': 'agenda', 'campaign_mirrored_left': 'act',
}


@lru_cache(maxsize=4)
def _catalog(root):
    paths = [root / 'data' / 'cards.json']
    official = root.parent / 'ArkhamCore' / 'Mods' / 'official-content-pack' / 'collections'
    paths.extend(sorted(official.glob('*/cards.json')))
    records = {}
    for path in paths:
        if not path.is_file():
            continue
        with path.open(encoding='utf-8-sig') as source:
            for item in json.load(source):
                if isinstance(item, dict) and 'code' in item and item.get('type_code'):
                    records.setdefault(item['code'], item)
    return records


def _metadata(meta, root):
    card_id = str(meta.get('id') or meta.get('code') or '')
    catalog = _catalog(root)
    print_id = re.split(r'[-_]', card_id)[0]
    record = catalog.get(card_id) or catalog.get(print_id)
    if record is None:
        stable = catalog.get(print_id + 'a')
        if stable and stable.get('type_code') == 'key':
            record = stable
    inferred_back = False
    if record is None and print_id.endswith('b'):
        parent = catalog.get(print_id[:-1]) or catalog.get(print_id[:-1] + 'a')
        if parent and (parent.get('double_sided') or parent.get('back_link_id') == print_id):
            record = parent
            inferred_back = True
    info = dict(record or {})
    info.update((key, value) for key, value in meta.items() if value is not None)
    info['catalog_known'] = record is not None or any('skill_' + key in meta for key in ICONS)
    info['inferred_back'] = inferred_back
    return info


def _hint_kind(value):
    if value in KINDS:
        return value
    if value in KIND_HINTS:
        return KIND_HINTS[value]
    for label, key in KIND_ALIASES.items():
        if label in value:
            return key
    return None


def _kind(meta):
    hint = _hint_kind(str(meta.get('templateVariant', '')))
    explicit = _hint_kind(str(meta.get('type', '')))
    if hint == 'enemy_location' or explicit == 'enemy_location':
        return 'enemy_location'
    if explicit:
        return explicit
    if hint:
        return hint
    return _hint_kind(str(meta.get('type_code', '')))


def _factions(meta):
    faction = meta.get('faction_code') or FACTION_ALIASES.get(meta.get('class'))
    if faction in ('mythos', 'encounter'):
        faction = 'neutral'
    if faction in FACTIONS:
        return (faction,)
    return FACTIONS


def _weak(meta):
    return (meta.get('subtype_code') in ('weakness', 'basicweakness', 'basic_weakness')
            or meta.get('class') == '弱点'
            or '弱点' in str(meta.get('type', ''))
            or '弱点' in str(meta.get('templateVariant', '')))


def _suffixes(meta):
    if any(meta.get(key) for key in ('subname', 'real_subname', 'subtitle')):
        return ('-subtitle', '')
    return ('', '-subtitle')


def _player_specs(kind, meta):
    factions = _factions(meta)
    weak = _weak(meta)
    if weak:
        if kind == 'event':
            return [('weakness-event-card-1.0', kind)]
        return [(f'weakness-{kind}-card{suffix}', kind) for suffix in _suffixes(meta)]
    multi = meta.get('faction2_code') or meta.get('faction_code') == 'multiclass' or meta.get('class') == '多职阶'
    if multi and kind in ('asset', 'event'):
        factions = ('multiclass',)
    if kind == 'event':
        return [(f'event-card-{faction}' + ('' if faction == 'multiclass' else '-1.0'), kind)
                for faction in factions]
    if kind == 'skill':
        return [(f'skill-card-{faction}-1.0', kind) for faction in factions]
    if meta.get('s1_variant') == 'story_asset' or str(meta.get('templateVariant')) in ('asset_story', '剧情支援'):
        # The gala card has two separately painted badges behind the UI labels.
        factions = ('neutral', *[f for f in factions if f != 'neutral'])
    return [(f'asset-card-{faction}{suffix}', kind)
            for faction in factions for suffix in _suffixes(meta)]


def _investigator_specs(meta):
    hint = str(meta.get('templateVariant', ''))
    back = (meta.get('is_back') or meta.get('inferred_back') or meta.get('hidden') or
            'back' in hint or '背面' in hint or str(meta.get('id', '')).endswith('b'))
    preferred = ('back', 'parallel-back', 'ui', 'parallel') if back else ('ui', 'parallel')
    if meta.get('subtype') == '平行':
        preferred = tuple(sorted(preferred, key=lambda face: not face.startswith('parallel')))
    return [(f'investigator-card-{faction}-{face}', 'investigator_back' if face.endswith('back') else 'investigator')
            for face in preferred for faction in _factions(meta)]


def _location_specs(kind, meta):
    if kind == 'enemy_location':
        return [('location-card-revealed-enemy' + suffix, kind) for suffix in _suffixes(meta)]
    hint = str(meta.get('templateVariant', ''))
    unrevealed = (meta.get('location_type') == '未揭示' or '未揭示' in hint or
                  meta.get('inferred_back') or meta.get('hidden') or str(meta.get('id', '')).endswith('b'))
    states = ('unrevealed', 'revealed') if unrevealed else ('revealed', 'unrevealed')
    options = []
    for state in states:
        for suffix in _suffixes(meta):
            base = f'location-card-{state}{suffix}'
            no_encounter = '-no-encounter-set' if state == 'unrevealed' and not suffix else '-no-encounter'
            options.extend(((base, kind), (base + no_encounter, kind)))
    return options


def _enemy_specs(meta, wide):
    if wide:
        return [('@wide-enemy', 'enemy_wide')]
    if _weak(meta):
        encounter = bool(meta.get('encounter_code') or meta.get('subtype_code') == 'basicweakness')
        names = ('weakness-enemy-card-encounter-1.0', 'weakness-enemy-card-1.0')
        if not encounter:
            names = names[::-1]
        return [(name, 'enemy') for name in names]
    hint = str(meta.get('templateVariant', ''))
    inverted = meta.get('s1_variant') == 'inverted_enemy' or 'inverted' in hint or '倒置' in hint
    styles = [meta.get('s1_variant')] if meta.get('s1_variant') in COLORS else COLORS
    options = []
    for suffix in _suffixes(meta):
        base = 'enemy-card' + suffix
        options.extend(((base, 'enemy'), (base + '-no-encounter', 'enemy')))
        options.extend((f's1-combat-enemy-card{suffix}-{color}', 'enemy') for color in styles)
        options.append(('@invert:' + base, 'enemy_inverted'))
    if inverted:
        options.sort(key=lambda spec: spec[1] != 'enemy_inverted')
    return options


def _campaign_specs(kind, meta):
    hint = str(meta.get('templateVariant', ''))
    base = 'scenario' if kind == 'act' else 'agenda'
    other = 'agenda' if kind == 'act' else 'scenario'
    ordinary = [(f'{base}-card', 'campaign'), (f'{base}-card-mirror', 'campaign')]
    if 'mirror' in hint or meta.get('mirror'):
        ordinary = ordinary[::-1]
    wide = [(f'{base}-card-large', base + '_large'), (f'{other}-card-large', other + '_large')]
    if 'large' in hint or '大画' in hint:
        choices = wide + ordinary
    else:
        choices = ordinary + wide
    if meta.get('s1_variant') == 'blob' or '软泥' in hint or hint == 'story_painted':
        return [('@blob-back', 'blob_back')]
    if kind == 'agenda' and meta.get('pack_code') == 'blob':
        choices.insert(0, ('@blob-back', 'blob_back'))
    return choices


def _specs(kind, info, wide):
    if kind == 'investigator':
        return _investigator_specs(info) if wide else []
    if kind in ('asset', 'event', 'skill'):
        return _player_specs(kind, info) if not wide else []
    if kind in ('location', 'enemy_location'):
        return _location_specs(kind, info) if not wide else []
    if kind == 'enemy':
        return _enemy_specs(info, wide)
    if kind == 'treachery' and not wide:
        frame = 'weakness-treachery-card' if _weak(info) else 'treachery-card'
        choices = [(frame, kind)]
        if _weak(info):
            choices.append((frame + '-encounter', kind))
        else:
            choices.extend((f's1-combat-treachery-card-{color}', kind) for color in COLORS)
        return choices
    if kind in ('act', 'agenda'):
        return _campaign_specs(kind, info) if wide else []
    if kind == 'key' and not wide:
        return [('key:stable', kind), ('key:unstable', kind)]
    return []


class _FrameAssets:
    def __init__(self, root):
        self.root = root

    def get_image(self, name):
        if name == '敌人卡-副标题':
            name = 'enemy-card-subtitle'
        return Image.fromarray(_read_frame(self.root, name))


@lru_cache(maxsize=96)
def _read_frame(root, name):
    if name == '@wide-enemy':
        from bin.s1_wide import _enemy_frame
        image = _enemy_frame(_FrameAssets(root))
        return np.asarray(image.convert('RGBA'))
    if name == '@blob-back':
        from bin.s1_agenda import decorate
        donor = _read_frame(root, 's1-agenda-blob-back')
        base = _read_frame(root, 'agenda-card-back')
        if donor is None or base is None:
            return None
        frame = np.array(decorate(Image.fromarray(base), _FrameAssets(root), 'blob', back=True))
        # The production blob layer is the artwork painted over an opaque
        # backing, unlike the transparent apertures of the normal frames.
        frame[:, :, 3] = np.where(donor[:, :, 3] >= 248, 0, 255)
        return frame
    if name.startswith('@invert:'):
        frame = _read_frame(root, name.partition(':')[2])
        return frame[::-1, ::-1].copy() if frame is not None else None
    if name.startswith('key:'):
        path = root / 'localizer' / 'key_templates' / (name.partition(':')[2] + '.webp')
    else:
        path = root / 'images' / (name + '.png')
    try:
        with Image.open(path) as image:
            return np.asarray(image.convert('RGBA'))
    except (FileNotFoundError, OSError):
        return None


def _commit_count(info):
    n = sum(int(info.get('skill_' + name) or 0) for name in ICONS)
    if isinstance(info.get('submit_icon'), list):
        n = len(info['submit_icon'])
    if not info['catalog_known'] and not isinstance(info.get('submit_icon'), list):
        # An unknown print cannot prove that the left-hand slots are empty.
        n = max(n, 6)
    return min(n, 9)


@lru_cache(maxsize=64)
def _blocked_overlay(variant, size, commit_count):
    mask = Image.new('L', size)
    draw = ImageDraw.Draw(mask)
    w, h = size
    # Footer credits and trim lie over the illustration on several printings.
    draw.rectangle((0, h - (35 if w < h else 26), w, h), fill=255)
    if variant in ('asset', 'event', 'skill'):
        if commit_count:
            # Card.add_submit_icon uses y=167 with an 80-pixel pitch in Chapter One.
            draw.rectangle((0, 156, 105, 177 + 80 * commit_count), fill=255)
        draw.rectangle((0, 0, 115, 167), fill=255)
        if variant == 'asset':
            draw.rectangle((620, 0, w, 119), fill=255)
        elif variant == 'event':
            # The official central class/encounter crest can extend above the
            # workshop frame's anti-aliased lower boundary.
            draw.ellipse((309, 492, 430, 608), fill=255)
    elif variant in ('location', 'enemy_location'):
        draw.rectangle((0, 0, w, 122), fill=255)
        draw.ellipse((7, 3, 106, 108), fill=255)
        for x, y, radius in ((370, 518, 45), (62, 540, 50), (675, 540, 50)):
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=255)
    elif variant == 'treachery':
        draw.ellipse((300, 484, 440, 599), fill=255)
    elif variant == 'enemy':
        draw.ellipse((306, 526, 433, 644), fill=255)
    elif variant == 'enemy_inverted':
        draw.rectangle((0, 0, 48, h), fill=255)
        draw.ellipse((304, 414, 433, 516), fill=255)
    elif variant == 'enemy_wide':
        draw.rectangle((430, 88, 620, 202), fill=255)
    elif variant == 'blob_back':
        # Title, encounter seal and rule vertices from s1_agenda.back_text_area.
        draw.rectangle((0, 0, 159, h), fill=255)
        draw.polygon([(195, 50), (715, 50), (715, 155), (637, 216),
                      (637, 322), (195, 322)], fill=255)
        draw.rectangle((475, 654, 707, 710), fill=255)
    elif variant == 'investigator':
        draw.rectangle((0, 0, 588, 112), fill=255)
    elif variant == 'investigator_back':
        draw.rectangle((355, 0, w, h), fill=255)
        draw.rectangle((0, 413, w, h), fill=255)
    elif variant in ('scenario_large', 'agenda_large'):
        center_y = 503 if variant == 'scenario_large' else 448
        for x in (106, 953):
            draw.ellipse((x-59, center_y-59, x+59, center_y+59), fill=255)
    return np.asarray(mask) != 0


def _largest_window(transparent):
    binary = np.ascontiguousarray(transparent.astype(np.uint8))
    _, labels, stats, _ = cv.connectedComponentsWithStats(binary, connectivity=4)
    if len(stats) <= 1:
        return np.zeros_like(transparent)
    largest = 1 + int(np.argmax(stats[1:, cv.CC_STAT_AREA]))
    if stats[largest, cv.CC_STAT_AREA] < binary.size * .03:
        return np.zeros_like(transparent)
    return labels == largest


@lru_cache(maxsize=128)
def _net_window(root, name, variant, commit_count):
    frame = _read_frame(root, name)
    size = (frame.shape[1], frame.shape[0])
    clear = (frame[:, :, 3] <= 2) & ~_blocked_overlay(variant, size, commit_count)
    # Keep trim and anti-aliased boundaries out of open-edge illustrations.
    border = 29 if variant == 'location' and 'unrevealed' in name else 11
    eroded = cv.erode(clear.astype(np.uint8), np.ones((border, border), np.uint8),
                     borderType=cv.BORDER_CONSTANT, borderValue=0)
    window = _largest_window(eroded)
    window.setflags(write=False)
    return window


def _visual_campaign_kind(rgb):
    """Recognize a large printed parchment panel sitting next to a scene."""
    preview = cv.resize(rgb, (160, 112), interpolation=cv.INTER_AREA)
    smooth = cv.GaussianBlur(preview, (7, 7), 2.1).astype(np.int16)
    red, green, blue = smooth.transpose(2, 0, 1)
    paper = ((red > 145) & (green > 117) & (red >= green - 2) &
             (green > blue + 5) & (red - blue < 145))
    left = paper[15:93, 16:63].mean()
    right = paper[15:93, 98:145].mean()
    cross = np.abs(smooth[:, 3:] - smooth[:, :-3]).mean(axis=2)
    dividers = cross[16:97, np.r_[57:70, 89:101]]
    split = np.quantile(dividers, .35, axis=0).max()
    if split < 8 or max(left, right) < .70 or abs(left - right) < .35:
        return None
    return 'act' if left > right else 'agenda'


def _plain_campaign_back(rgb, info):
    # Standard rule backs cover both illustration columns with continuous paper.
    # Test both the upper and lower portions so a wide painted back is retained.
    hint = str(info.get('templateVariant', ''))
    if info.get('s1_variant') == 'blob' or '软泥' in hint or hint == 'story_painted':
        return False
    card_id = str(info.get('id') or info.get('code') or '')
    is_back = (info.get('is_back') or info.get('inferred_back') or info.get('hidden') or
               info.get('side') == 'back' or '背' in hint or card_id.endswith('b'))
    if not is_back:
        return False
    src = rgb if rgb.shape[1] > rgb.shape[0] else np.rot90(rgb)
    smooth = cv.GaussianBlur(cv.resize(src, (160, 112), interpolation=cv.INTER_AREA),
                            (7, 7), 1.7).astype(np.int16)
    red, green, blue = smooth.transpose(2, 0, 1)
    paper = ((red > 140) & (green > 107) & (red >= green - 3) &
             (green >= blue + 4) & (red - blue < 150))
    left = paper[16:66, 25:68].mean()
    right = paper[16:66, 91:146].mean()
    bottom = paper[61:94, 25:146].mean()
    center = paper[14:92, 31:148].mean()
    return min(left, right, bottom) > .92 and center > .96


def _unknown_campaign(rgb):
    rotations = (0,) if rgb.shape[1] > rgb.shape[0] else (270, 90)
    found = []
    for rotation in rotations:
        upright = np.rot90(rgb, rotation // 90) if rotation else rgb
        kind = _visual_campaign_kind(upright)
        if kind:
            found.append((kind, rotation, True))
    return found


def _orientations(kind, wide, hint):
    if kind == 'enemy':
        native = [(0, wide)]
        if wide:
            native.extend([(270, False), (90, False)])
        return native
    landscape = kind in ('investigator', 'act', 'agenda')
    if landscape == wide:
        return [(0, landscape)]
    if hint in (90, 270):
        return [(hint, landscape), (360 - hint, landscape)]
    return [(270, landscape), (90, landscape)]


def candidates(meta: dict, rgb: np.ndarray, root: Path) -> list[dict]:
    """Suggest alignable Chapter One frame and transparent-window pairs.

    rotation describes the counterclockwise rotation to apply to the supplied
    decoded RGB array, not to the template. The meta source path is optional.
    """
    if rgb.ndim != 3 or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 32:
        return []
    root = Path(root).resolve()
    info = _metadata(meta, root)
    kind = _kind(info)
    if info.get('status') == 'no_art':
        return []
    if kind in ('act', 'agenda') and _plain_campaign_back(rgb, info):
        return []
    if kind == 'treachery' and info.get('hidden') and info.get('position') == 1000:
        return []
    source_wide = rgb.shape[1] > rgb.shape[0]
    result = []
    options = ([(kind, rotation, landscape)
                for rotation, landscape in _orientations(kind, source_wide, meta.get('rotate'))]
               if kind else _unknown_campaign(rgb))
    commit_count = _commit_count(info) if kind in ('asset', 'event', 'skill') else 0
    for identified_kind, rotation, landscape in options:
        native_size = LANDSCAPE if landscape else PORTRAIT
        for name, variant in _specs(identified_kind, info, landscape):
            frame = _read_frame(root, name)
            if frame is None or frame.shape[:2] != native_size[::-1]:
                continue
            mask = _net_window(root, name, variant, commit_count)
            if not mask.any():
                continue
            result.append({'name': name, 'mask': mask, 'frame': frame,
                           'rotation': rotation, 'variant': variant, 'priority': len(result)})
    return result
