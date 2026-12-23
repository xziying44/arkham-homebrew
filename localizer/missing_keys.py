"""Two-sided Scarlet Keys. Stable and unstable faces share one illustration."""
from functools import lru_cache
import io
import json
from pathlib import Path
import re

from PIL import Image, ImageFilter

from .playing_badge import inline_suits

ROOT = Path(__file__).resolve().parents[1]
SIZE = (739, 1049)
WINDOW = (0, 0, 739, 590)
# Paths trace just inside the printed oval, avoiding the type plaque and curls.
_APERTURES = (
    'M 190 60 Q 218 84 280 79 Q 375 111 469 79 Q 516 85 556 60 '
    'Q 596 80 621 107 L 620 123 L 635 132 '
    'C 736 254 723 382 633 486 Q 588 484 552 521 L 516 558 L 500 564 '
    'C 513 540 458 535 447 537 Q 414 536 413 583 Q 372 588 331 583 '
    'C 325 519 275 537 244 548 L 242 565 L 223 558 L 171 509 '
    'Q 131 481 104 486 C -16 347 21 155 190 60 Z',
    'M 181 59 Q 205 110 240 79 L 267 74 Q 373 113 478 74 Q 534 100 549 58 '
    'Q 599 83 616 104 L 612 120 L 630 129 '
    'C 725 242 721 378 627 487 Q 606 493 598 504 C 577 484 545 493 546 526 '
    'C 503 506 479 553 472 550 C 467 516 443 525 442 539 Q 405 539 408 583 '
    'Q 374 586 325 582 Q 325 544 291 539 C 275 513 262 528 262 549 '
    'Q 230 515 187 531 C 187 498 158 484 130 502 L 102 487 '
    'C -13 341 15 157 181 59 Z',
)


@lru_cache(maxsize=2)
def _aperture(back):
    from resvg_py import svg_to_bytes
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="739" height="1049">'
           f'<path d="{_APERTURES[back]}"/></svg>')
    with Image.open(io.BytesIO(svg_to_bytes(svg_string=svg, skip_system_fonts=True))) as img:
        return img.getchannel('A')


def key_window(row, image):
    """Return an RGB drawing and white repair mask for the batch LaMa stage."""
    art = image.convert('RGB').resize(SIZE, Image.Resampling.LANCZOS).crop(WINDOW)
    alpha = _aperture(bool(row.get('hidden'))).crop(WINDOW)
    mask = alpha.point(lambda a: 255 if a < 254 else 0).filter(ImageFilter.MaxFilter(19))
    if row.get('pack_code') == 'fof':
        # 88045 uses a wider top-right token and a deeper upper frame.
        from PIL import ImageDraw
        d = ImageDraw.Draw(mask)
        d.rectangle((0, 0, 738, 119), fill=255)
        d.rectangle((589, 0, 738, 155), fill=255)
        d.rectangle((0, 548, 738, 589), fill=255)
    return art, mask


@lru_cache(maxsize=1)
def _key_catalog():
    return {r['code']: r for r in json.loads((ROOT/'data/cards.json').read_text(encoding='utf-8'))
            if r.get('type_code') == 'key'}


def _face(row, back):
    body = re.sub(r'\[\[([^\]]+)\]\]', r'<trait>\1</trait>', row.get('text') or '')
    return {
        'version': '2.0', 'art_version': '1.0', 'language': 'zh', 'type': '密钥卡',
        'source_code': row['code'], 'class': '', 'is_back': back,
        'name': ('<独特>' if row.get('is_unique') else '') + row['name'],
        'subtitle': row.get('subname') or '', 'traits': [row['traits']] if row.get('traits') else [],
        'body': body, 'flavor': row.get('flavor') or '', 'illustrator': row.get('illustrator') or '',
        'footer_copyright': '© 2023 FFG' if row.get('pack_code') == 'fof' else '© 2022 FFG',
        'card_number': str(row['position']) + ('b' if back else 'a'),
    }


def make_key(row, back_row=None):
    """Build an editable .card without losing the linked hidden record."""
    if back_row is None:
        back_row = _key_catalog()[row['back_link_id']]
    if row.get('type_code') != 'key' or row.get('back_link_id') != back_row['code']:
        raise ValueError('密钥卡对应的背面编号不一致')
    front = _face(row, False)
    front['quantity'] = row.get('quantity') or 1
    front['back'] = _face(back_row, True)
    front['back']['share_front_picture'] = 1
    front['back']['image_filter'] = 'normal'
    return front


@lru_cache(maxsize=2)
def _frame(back):
    path = ROOT / 'localizer/key_templates' / ('unstable.webp' if back else 'stable.webp')
    with Image.open(path) as source:
        return source.convert('RGBA')


def render_key(creator, data, picture_path):
    from Card import Card
    from bin.card_icons import adjust_box

    class KeyCard(Card):
        def set_encounter_icon(self, icon_name, size=None, layout=None):
            if icon_name is None:
                return
            image = icon_name if isinstance(icon_name, Image.Image) else self.image_manager.get_image(icon_name)
            if isinstance(size, (int, float)):
                size = size, size
            w, h = size or (54, 54)
            x, y = (673, 40) if self.is_back else (679, 43)
            self.paste_image(image, adjust_box((x-w//2,y-h//2,w,h), layout), 'contain')

    back = bool(data.get('is_back'))
    card = KeyCard(width=SIZE[0], height=SIZE[1], font_manager=creator.font_manager,
                   image_manager=creator.image_manager, card_type='密钥卡', is_back=back,
                   title_fonts=data.get('title_fonts'))
    if not creator.transparent_background:
        creator._paste_background_image(card, picture_path, data)
        card.paste_image(_frame(back), (0, 0))
    ink = (35, 31, 32)
    label = 'Key' if creator.font_manager.lang == 'en' else '钥匙'
    card.draw_centered_text((673, 97) if back else (679, 100), label, '卡牌类型字体', 19, ink, max_length=66)
    card.draw_centered_text((370, 627), creator._integrate_traits_text(data.get('traits', [])),
                            '特性字体', 30, ink, max_length=420)
    body = creator._tidy_body_flavor(inline_suits(data['body']), inline_suits(data['flavor']),
                                     flavor_padding=creator._get_flavor_padding(data))
    card.draw_text(body, vertices=[(17,642),(722,642),(722,867),(665,895),(74,895),(17,867)],
                   default_font_name='正文字体', default_size=32, padding=10, draw_virtual_box=False,
                   boundary_offset=creator._get_text_boundary_offset(data,'body'))
    card.draw_centered_text((370, 929), data['name'], '标题字体', 44, ink, max_length=380)
    card.draw_centered_text((370, 986), data['subtitle'], '副标题字体', 27, ink, max_length=355)
    return card
