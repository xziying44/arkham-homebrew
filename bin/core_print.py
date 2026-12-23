"""Print geometry for imported Core 2026 cards in the renderer's native units."""
import re

from PIL import Image, ImageDraw, ImageFilter


def enabled(data):
    return data.get('print_profile') == 'core_2026' and data.get('art_version') == '2.0'


# The reverse uses a separately framed photograph of the same portrait. Bounds
# are in 1049 x 739 card coordinates, independent of the uploaded resolution.
PORTRAITS = {
    '12001': (420, -30, 0),
    '12004': (425, -48, 0),
    '12007': (520, -90, -35),
    '12010': (450, -10, -5),
    '12013': (460, -85, -15),
    '60151': (440, -69, -8),
    '60251': (418, -50, 0),
    '60351': (514, -28, -10),
    '60451': (382, 0, 4),
    '60551': (472, -102, -8),
    '98001': (374, 8, -17),
    '98004': (412, -8, 8),
    '98007': (378, 0, 2),
    '98010': (370, 18, -13),
    '98013': (510, -12, 8),
    '98016': (366, 30, -6),
    '98019': (380, -2, 0),
}


def portrait_layout(code, image_width, image_height):
    width, left, top = PORTRAITS[code]
    scale = width / image_width
    # Custom offsets are relative to the centre of the 373 x 405 photo window.
    return {'mode': 'custom', 'scale': scale,
            'offset': {'x': round(left + (width - 373) / 2),
                       'y': round(top + (image_height * scale - 405) / 2)}}


def support_frame(frame):
    """Lower the crest of the old support template from y=905 to y=958.

    Only remap the blank band below the illustration. Translate the gold
    rule with its original thickness, leaving the two ends in place.
    """
    w, h = frame.size
    if (w, h) != (739, 1049):
        return frame
    # A mesh avoids stepping on the 1px decorative rule at column boundaries.
    mesh = []
    for x in range(0, w, 8):
        right = min(w, x + 8)
        def shift(px):
            return 53 * (1 - (2 * px / w - 1) ** 2)
        l, r = shift(x), shift(right)
        # Translate the ornament through the bleed edge. Tapering back at
        # the last 29 pixels compresses the original pattern below the rule.
        for y, bottom, a, b in ((790, 945, 0, 1), (945, h, 1, 1)):
            mesh.append(((x, y, right, bottom),
                         (x, y-a*l, x, bottom-b*l, right, bottom-b*r, right, y-a*r)))
    adjusted = frame.copy()
    band = frame.transform(frame.size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC)
    adjusted.paste(band.crop((0, 790, w, h)), (0, 790))
    return adjusted


def support_text_box(data):
    """Keep the bottom lines clear of occupied slots."""
    slots = bool(data.get('slots')) + bool(data.get('slots2'))
    # Health/sanity artwork starts at y=925, above the lowered rule.
    stats = any(isinstance(data.get(k), int) and data[k] != -1 for k in ('health', 'horror'))
    floor = 925 if stats else 956
    if not slots:
        return [(23, 652), (715, 652), (715, floor), (23, floor)]
    edge = 599 if slots == 1 else 493
    return [(23, 652), (715, 652), (715, 900), (edge, 900), (edge, floor), (23, floor)]


# Positive values move the existing printed crest up. The logo is part of
# the frame bitmap. Translate a masked patch without moving the diagonal rule,
# card artwork, or top edge of the paper. Never modify ImageManager's cache.
_EVENT_RISE = {'守护者': 6, '探求者': 5, '流浪者': 5, '潜修者': 5, '生存者': 3}
# Each crest is baked into the frame. Follow its silhouette where it crosses
# the rule, including its shadow, and stop before the trim at the right.
_SKILL_CRESTS = {
    '守护者': (2, [(642, 22), (659, 23), (674, 17), (681, 12), (690, 17),
                (705, 23), (721, 22), (718, 68), (706, 84), (684, 102),
                (678, 102), (656, 85), (643, 67)]),
    '探求者': (2, [(653, 20), (678, 7), (702, 19), (718, 40), (716, 73),
                (705, 91), (694, 102), (685, 109), (670, 109), (653, 99),
                (640, 73), (638, 40)]),
    '流浪者': (2, [(632, 45), (681, 9), (728, 45), (683, 113), (678, 113)]),
    '生存者': (3, [(625, 26), (731, 26), (682, 101), (678, 101)]),
}
_SKILL_Y = {'守护者': 23, '探求者': 24, '流浪者': 27, '潜修者': 23, '生存者': 23, '中立': 22}
_EVENT_TITLE_RISE = {'守护者': 3, '探求者': 3, '流浪者': 4, '潜修者': 1, '生存者': 2}


def player_frame(frame, kind, faction):
    if frame is None or frame.width != 739 or frame.height not in (1046, 1049):
        return frame
    if kind == '事件卡' and faction in _EVENT_RISE:
        rise = _EVENT_RISE[faction]
        polygon = [(606, 3), (738, 3), (738, 136), (696, 136), (606, 46)]
    elif kind == '技能卡' and faction in _SKILL_CRESTS:
        rise, polygon = _SKILL_CRESTS[faction]
    else:
        return frame
    left, top, right, bottom = 600, 0, 739, 145
    mask = Image.new('L', (right-left, bottom-top))
    ImageDraw.Draw(mask).polygon([(x-left, y-top) for x, y in polygon], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    result = frame.copy()
    result.paste(frame.crop((left, top+rise, right, bottom+rise)), (left, top), mask)
    return result


def title_geometry(kind, faction):
    """Return the title anchor and em size for Chapter Two Chinese player frames."""
    if kind == '技能卡':
        return _SKILL_Y.get(faction, 24), 46
    if kind == '事件卡':
        return -_EVENT_TITLE_RISE.get(faction, 0), 46
    return (41 if faction == '中立' else 43), 46


def mixed_title(text, size):
    """Typeset a plain Chinese name without changing stored text or tagged runs."""
    plain = text.removeprefix('<独特>')
    if '<' in plain or not re.search('[一-鿿]', plain) or not re.search('[a-zA-Z0-9]', plain):
        return text, size
    # The scan's M1903 measures 94px across versus 133px in the CJK font.
    if size < 40:
        size = round(size * .92)
    rise = round(size * .135)
    tagged = re.sub(r'\.?[a-zA-Z0-9]+(?:[.\-][a-zA-Z0-9]+)*',
                    lambda m: f'<font name="Arkhamic" offset="{rise}" addsize="-1">{m[0]}</font>', plain)
    return text[:-len(plain)] + tagged, size


def zh_punctuation(text):
    """Tight colons next to bold labels and action symbols in the Chinese second edition."""
    text = re.sub(r'(【[^】\n]+】|</b>|➡️?|<启动>|<行动触发>|<箭头>|<act>)：', r'\1:', text)
    return text.replace('：】', ':】').replace('：</b>', ':</b>')


# Last row of the binding, rule or coloured frame behind the central traits,
# followed by the clear paper above the ink. Native 1049 x 739 investigator UI.
_INVESTIGATOR_HEADER = {
    '守护者': (145, 9), '潜修者': (145, 9),
    '探求者': (135, 13), '流浪者': (135, 15),
    '生存者': (129, 16),
}


def _investigator_trait_floor(card_class):
    edge, gap = _INVESTIGATOR_HEADER.get(card_class, (137, 11))
    # With the 32 px Chinese trait face ink begins up to 5 px above the pen.
    return edge + 1 + gap + 5


def body_floor(kind, weakness=False, *, card_class=None):
    """First allowed line origin, measured from the native frame's top edge."""
    if kind == '调查员卡':
        # Ink ends near pen + 21. Allow 10 px before the next line's origin.
        return _investigator_trait_floor(card_class) + 31
    return {
        '技能卡': 729, '事件卡': 734 if weakness else 699,
        '支援卡': 668 if weakness else 665, '敌人卡': 236,
        '诡计卡': 743 if weakness else 0,
    }.get(kind, 0)


def trait_y(kind, y, weakness, first_y=None, *, card_class=None):
    """Native 739 px frame anchors. Trait ink extends about 5 px above
    and 21 px below the pen position. Keep both sides of the line clear.
    """
    if kind == '调查员卡':
        floor = _investigator_trait_floor(card_class)
        return max(floor, min(y, first_y - 33)) if first_y is not None else floor
    if kind == '技能卡' and not weakness:
        return max(701, min(707, first_y - 31)) if first_y is not None else y
    if kind == '事件卡':
        return y if weakness else y - 4
    if kind == '支援卡':
        return y - 2 if weakness else y - 5
    if kind == '诡计卡':
        return y - 1 if weakness else y - 3
    return y - 5 if kind == '敌人卡' else y


def _tracking(row, width):
    """Use punctuation bearings before reducing the type on a tight scan line."""
    advances = [i.obj.width for i in row]
    total = sum(advances)
    if total > width:
        slack = [w * .42 if getattr(i.obj, 'text', None) in ('。', '，', '、', '：', '；', '！', '？') else 0
                 for w, i in zip(advances, row)]
        # Keep the final glyph inside the measured right edge, including italic overhang.
        slack[-1] = 0
        available = sum(slack)
        if available:
            fraction = min(1, (total - width) / available)
            advances = [w - fraction * s for w, s in zip(advances, slack)]
    scale = width / sum(advances)
    return [w * scale for w in advances], scale


def fit_lines(plan, text, vertices, padding, items, size, *, min_y=0):
    """Reflow a matching text layer only. A user edit restores normal wrapping."""
    import hashlib
    if not items:
        return
    key = hashlib.sha256(repr((text, vertices, padding, size)).encode()).hexdigest()
    if callable(plan):  # Local offline calibration only.
        plan = plan(key, items)
    if not isinstance(plan, dict) or plan.get('key') != key:
        return
    lines = plan.get('lines')
    if not isinstance(lines, list) or len(lines)>40:
        return
    positions = []
    # Consume excess leading gradually, without changing wrapping or moving
    # the bottom of a full text box outside the card.
    floor = min_y
    for line in lines:
        if not isinstance(line, list) or len(line)!=4 or not all(type(v) is int for v in line):
            return
        end, x, y, width = line
        if not (len(positions)<end<=len(items) and 0<=x<x+width<=size[0] and 0<=y<size[1]):
            return
        row = items[len(positions):end]
        total = sum(i.obj.width for i in row)
        if total <= 0 or not .81 <= width / total <= 1.2:
            return
        if y < floor:
            if floor - y > 12 or floor >= size[1]:
                return
            y = floor
            floor = y + min(33, max(i.obj.font_size for i in row) + 1)
        else:
            floor = 0
        advances, ratio = _tracking(row, width)
        for advance in advances:
            positions.append((round(x), y, ratio, round(advance)))
            x += advance
    if len(positions) != len(items):
        return
    for i, (x, y, ratio, advance) in zip(items, positions):
        i.x, i.y = x, y
        obj = i.obj
        obj.width = advance
        # Preserve the paragraph's type size on short lines. Most full-width
        # Chinese glyphs have room for roughly two pixels of tighter tracking.
        if ratio < .94:
            obj.font = obj.font.font_variant(size=round(obj.font.size * (ratio + .055)))
            obj.font_size = obj.font.size
    return positions[0][1]


def support_lines(data):
    """Only reuse proofed soft breaks while the editable text still matches."""
    lines = data.get('support_print_lines')
    if (not isinstance(lines, str) or not lines or data.get('type') != '支援卡'
            or data.get('art_version') != '2.0' or data.get('language') != 'zh'
            or data.get('class') == '弱点' or data.get('flavor') or data.get('text_boundary')):
        return None
    plain = lines.replace('|', '').replace('</trait><trait>', '').replace('</i><i>', '')
    return lines if plain == data.get('body') else None


def draw_support_lines(card, lines):
    """Typeset proofed rows with the same fonts as the editable card."""
    compact = lines.startswith('奖励。')
    y = 661 if compact else 674
    rows = []
    for paragraph in lines.splitlines():
        parts = paragraph.split('|')
        for j, line in enumerate(parts):
            layer = type(card)(1150, 85, card.font_manager, card.image_manager,
                               card.card_type, art_version='2.0')
            layer.draw_text(line.replace('·', '﹒'), [(5, 5), (1145, 5), (1145, 82), (5, 82)],
                            default_font_name='正文字体', default_size=30 if compact else 32, padding=0)
            bounds = layer.image.getbbox()
            if not bounds:
                return False
            ink = layer.image.crop(bounds)
            x = 70 if j and paragraph.startswith('<bul>') else 34
            width = 705 - x if j < len(parts) - 1 else min(ink.width, 705 - x)
            top = y + (30 - ink.height) // 2
            if top + ink.height >= 925 or (top + ink.height >= 895 and x + width >= 612):
                return False
            if width != ink.width:
                ink = ink.resize((width, ink.height), Image.Resampling.LANCZOS)
            rows.append((ink, (x, top)))
            y += 33 if compact else 36
        y += 4 if compact else 8
    for ink, position in rows:
        card.image.alpha_composite(ink, position)
    return True


def agenda_frame(frame, data, *, back=False, mirror=False):
    """Tint only the printed layer. Keep the shared frame and its alpha intact."""
    if (data.get('type') != '密谋卡' or data.get('art_version') != '2.0'
            or data.get('agenda_night') is not True):
        return frame

    from PIL import ImageOps
    gray = frame.convert('L')
    if back:
        result = ImageOps.colorize(gray, (6, 6, 14), (255, 255, 247), (99, 102, 97))
    else:
        result = ImageOps.colorize(gray, (6, 5, 14), (255, 254, 255), (109, 109, 119))
        # The English night printing retains an olive doom dial.
        dial = Image.new('L', frame.size)
        ImageDraw.Draw(dial).ellipse((426, 582, 556, 710), fill=255)
        if mirror:
            dial = ImageOps.mirror(dial)
        olive = ImageOps.colorize(gray, (9, 8, 7), (255, 255, 234), (127, 121, 94))
        result.paste(olive, mask=dial.filter(ImageFilter.GaussianBlur(6)))
    result.putalpha(frame.convert('RGBA').getchannel('A'))
    return result


def location_frame(frame, data, *, strip=False):
    """Night warehouse printing, applied before art symbols and text are drawn."""
    if (data.get('type') != '地点卡' or data.get('art_version') != '2.0'
            or data.get('location_night') is not True):
        return frame
    from PIL import ImageOps
    gray = frame.convert('L')
    result = ImageOps.colorize(gray, (5, 6, 11), (248, 248, 251), (100, 106, 114))
    if strip:
        # Match the paper at the join and shift only the sockets towards green.
        olive = ImageOps.colorize(gray, (5, 6, 11), (241, 246, 233), (99, 110, 104))
        fade = Image.new('L', (1, frame.height))
        fade.putdata([min(255, max(0, (y - 40) * 12)) for y in range(frame.height)])
        result.paste(olive, mask=fade.resize(frame.size))
    result.putalpha(frame.convert('RGBA').getchannel('A'))
    return result
