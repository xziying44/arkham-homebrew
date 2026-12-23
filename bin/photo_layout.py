"""Proofed line breaks for editable Simplified Chinese, second-season cards."""
from PIL import Image


def _plain(text):
    return (text.replace('|', '').replace('</trait><trait>', '')
            .replace('</i><i>', '').replace('】【', ''))


def match(data):
    plan = data.get('photo_layout')
    if (not isinstance(plan, dict) or plan.get('kind') != data.get('type')
            or data.get('language') != 'zh' or data.get('art_version') != '2.0'
            or data.get('text_boundary') or plan.get('style') not in ('standard', 'early', 'encounter')):
        return None
    # An edit must never silently render stale proof text.
    for key in ('body', 'flavor'):
        if not isinstance(plan.get(key), str) or _plain(plan[key]) != data.get(key):
            return None
    return plan


def _span(kind, back, style, y, inset):
    if kind == '地点卡':
        if style == 'early':
            return (76, 662) if y == 646 else (32, 707)
        return (75, 663) if y == 645 else (34, 705)
    if kind == '敌人卡':
        x = (94 if y == 246 else 34) if style == 'encounter' else (92 if y == 245 else 72 if y >= 455 else 34)
        # Leave space for the side ornaments on long rules above the socket.
        return x, 739 - x - (20 if style == 'standard' and 380 <= y < 465 else 0)
    if kind == '诡计卡':
        return 58, 681
    if kind == '故事卡':
        return (101 if inset else 65), 677
    if back:
        return (257 if inset else 221), 947
    if kind == '密谋卡':
        # The lower lines must clear the doom circle, including the glyph descent.
        if style == "early" and y >= 560:
            return 566, 1001
        return (566 if y >= 596 else 535 if y >= 560 else 485), 1001
    return 27, (468 if y > 550 else 534)


def draw(card, plan, back):
    kind, style = plan['kind'], plan['style']
    story = kind == '故事卡'
    location = kind == '地点卡'
    early = style == 'early'
    if location:
        y = 744 - 16 * plan['flavor'].count('|') if back else 646 if early else 645
    elif kind == '敌人卡':
        y = 246 if style == 'encounter' else 245
    elif kind == '诡计卡':
        y = 716
    else:
        y = 221 if story else 69 if back else 195
    for field in ('flavor', 'body'):
        text = plan[field]
        if not text:
            continue
        quote = field == 'flavor'
        start = y
        step = (31 if story else 33) if quote else (37 if early or kind == '诡计卡' else 35 if story else 36)
        if not quote and plan.get('step') in (34, 36):
            step = plan['step']
        if kind == '敌人卡' and style == 'standard' and step == 36:
            step = 35
        size = (31 if early else 30) if quote else 32
        for para in text.replace('<trait>阿|卡姆</trait>', '<trait>阿</trait>|<trait>卡姆</trait>').splitlines():
            lines = para.split('|')
            for j, line in enumerate(lines):
                indent = j and para.startswith('<bul>') and (early or story)
                x, end = _span(kind, back, style, y, quote or indent)
                if style == 'encounter' and indent:
                    x += 36
                layer = type(card)(1300, 85, card.font_manager, card.image_manager, kind,
                                   art_version='2.0', is_back=early and back)
                line = line.replace('·', '﹒')
                layer.draw_text('<i>' + line + '</i>' if quote else line,
                                [(4, 4), (1296, 4), (1296, 82), (4, 82)],
                                default_font_name='正文字体', default_size=size, padding=0)
                bounds = layer.image.getbbox()
                if not bounds:
                    return False
                ink = layer.image.crop(bounds)
                width = end - x
                if j == len(lines) - 1 or (style == 'standard' and ink.width < .88 * width):
                    width = min(width, ink.width)
                if location and back:
                    x = (739 - width) // 2
                top = y + (30 - ink.height) // 2
                if top < 0 or top + ink.height > card.height or ink.height > 44:
                    return False
                if width != ink.width:
                    ink = ink.resize((width, ink.height), Image.Resampling.LANCZOS)
                card.image.alpha_composite(ink, (x, top))
                y += step
            if quote:
                y += 15 if early else 13
            elif style == 'encounter':
                y += 5 if kind == '敌人卡' else 3
            else:
                y += 9 if early else 11 if story else 8 if location else 4
        if quote and (story or (back and not location)):
            card._draw_double_vertical_line(66 if story else 223, start + 2, y - start - (27 if early else 25))
            y += 3 if early else 6
    return True
