"""Editable encounter minis. Coordinates follow the 353 × 558 mini-cards scans."""
import io
from functools import lru_cache

from PIL import Image

from Card import Card


SIZE = (353, 558)
INK = (31, 26, 30)
PAPER = (250, 237, 208)


def style(data):
    value = data.get('mini_style')
    if value in ('framed', 'concealed', 'decoy', 'full'):
        return value
    return 'concealed' if data.get('is_back') else 'framed'


def region(data):
    # The custom art editor and the final image share these bounds.
    return (0, 0, 353, {'framed': 354, 'concealed': 205}.get(style(data), 558))


# Editable vector ornaments, independent of any source scan or illustration.
_DEFS = """
<defs>
  <linearGradient id="brass" x2=".7" y2="1">
    <stop stop-color="#654324"/><stop offset=".29" stop-color="#dab77a"/>
    <stop offset=".55" stop-color="#85562c"/><stop offset=".85" stop-color="#bc9259"/>
    <stop offset="1" stop-color="#654324"/>
  </linearGradient>
  <radialGradient id="ivory"><stop stop-color="#fffef5"/><stop offset=".78" stop-color="#f5eddb"/>
    <stop offset="1" stop-color="#c7bda7"/></radialGradient>
  <linearGradient id="mist" x2="0" y2="1">
    <stop stop-color="#132035"/><stop offset=".5" stop-color="#597686"/><stop offset="1" stop-color="#1e2331"/>
  </linearGradient>
  <path id="star" d="M0 -16 3 -5 11 -11 5 -3 16 0 5 3 11 11 3 5 0 16 -3 5 -11 11 -5 3 -16 0 -5 -3 -11 -11 -3 -5Z"/>
  <g id="corner" fill="url(#brass)" stroke="#150f17" stroke-width="1">
    <path d="M3 4H159Q54 10 28 66Q18 86 21 108Q9 101 11 89Q13 60 37 41Q-2 55 3 86Z"/>
    <path d="M7 58C-4 4 57 -1 60 22S21 43 30 23Q33 17 39 23Q33 38 50 29C59 9 16 9 7 58Z"/>
    <path d="M15 122Q13 112 6 98Q14 108 22 108Z"/>
  </g>
</defs>"""
_EDGE = """
<g fill="none" stroke="url(#brass)">
  <rect x="5" y="5" width="343" height="548" rx="12" stroke-width="3"/>
  <rect x="12" y="11" width="329" height="536" rx="24"/>
</g>
<use href="#corner"/><use href="#corner" transform="translate(353 0) scale(-1 1)"/>
<use href="#corner" transform="translate(0 558) scale(1 -1)"/>
<use href="#corner" transform="translate(353 558) scale(-1 -1)"/>"""
_FRONT = """
<path fill="#18131b" fill-rule="evenodd" d="M0 0H353V558H0Z M21 96Q27 30 159 13L176 36 194 13Q326 30 332 96V327Q314 326 301 345H52Q39 326 21 327Z"/>
<path fill="none" stroke="url(#brass)" stroke-width="4" d="M18 330V95Q26 27 160 10L176 31 193 10Q327 27 335 95V330M13 329H340"/>
<path d="M52 349Q176 341 301 349C348 350 345 438 311 447Q277 451 261 499H92Q76 451 42 447C8 438 5 350 52 349Z"
    fill="url(#ivory)" stroke="url(#brass)" stroke-width="5"/>
<g fill="#d5ab61">
  <use href="#star" transform="translate(176 524)"/>
  <use href="#star" transform="translate(130 524) scale(.56)"/>
  <use href="#star" transform="translate(222 524) scale(.56)"/>
</g>"""
_BACK = """
<path fill="#12121f" d="M0 192H353V558H0Z"/>
<path fill="none" stroke="url(#brass)" stroke-width="3" d="M0 193Q176 206 353 193M0 272Q176 259 353 272"/>
<path fill="url(#ivory)" stroke="url(#brass)" stroke-width="4"
    d="M40 306Q36 261 176 280Q317 261 313 306L293 494Q176 456 60 494Z"/>
<path fill="none" stroke="url(#brass)" stroke-width="4" d="M91 558L176 482 262 558M116 558L176 493 237 558"/>
"""
_DECOY = """
<rect width="353" height="558" fill="url(#ivory)" opacity=".76"/>
<path d="M0 428L68 345V500H30V558H0M353 351L304 390V500L353 510M0 520H353V558H0Z" fill="#182032"/>
<path d="M41 500V297M30 270H52L47 298H35ZM320 509V364M310 337H330L326 365H314Z"
    fill="#fff7d7" stroke="#1f2435" stroke-width="6"/>
<path d="M0 511Q70 507 176 537Q264 510 353 511" fill="none" stroke="#b09165" stroke-width="5"/>"""


@lru_cache(maxsize=5)
def _layer(key):
    from resvg_py import svg_to_bytes
    content = {
        'sky': '<rect width="353" height="558" fill="url(#mist)"/>'
               '<circle cx="176" cy="86" r="65" fill="url(#ivory)"/>'
               '<circle cx="191" cy="70" r="56" fill="#25334a"/>'
               '<use href="#star" transform="translate(173 88)" fill="#e6c37a"/>',
        'framed': _FRONT + _EDGE,
        'concealed': _BACK + _EDGE,
        'decoy': _DECOY + _EDGE,
    }[key]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 353 558">{_DEFS}{content}</svg>'
    png = svg_to_bytes(svg_string=svg, width=706, height=1116, skip_system_fonts=True)
    with Image.open(io.BytesIO(png)) as source:
        return source.convert('RGBA').resize(SIZE, Image.Resampling.LANCZOS)


def draw_mini(creator, data, picture_path):
    mode = style(data)
    card = Card(*SIZE, creator.font_manager, creator.image_manager, '遭遇小卡',
                is_back=data.get('is_back', False), title_fonts=data.get('title_fonts'))
    if mode != 'full':
        card.image.alpha_composite(_layer('sky'))
    creator._paste_background_image(card, picture_path, data)
    if mode == 'full':
        return card
    card.image.alpha_composite(_layer(mode))

    title, sub, body = data['name'], data['subtitle'], data['body']
    y, size, color = 218, 49, INK
    top, bottom, margin = 291, 454, 76
    if mode == 'framed':
        y, size = (377, 26) if body else (400 if sub else 419, 34)
        top, bottom, margin = 420 if sub else 401, 469, 64
    elif mode == 'concealed':
        y, size, color = (218 if sub else 232), 30, PAPER
        top, bottom, margin = 313, 460, 72
        value = data.get('shroud', 'X')
        if value is not None and value != '':
            card.draw_centered_text((176, 527), str(value), '标题字体', 25, PAPER, max_length=39,
                                    is_card_title=False)
    if title:
        card.draw_centered_text((176, y), title, '标题字体', size, color, max_length=245)
    if sub:
        card.draw_centered_text((176, y + size), sub, '副标题字体', 20, color, max_length=230)
    if body:
        right = SIZE[0] - margin
        card.draw_text(body, [(margin, top), (right, top), (right, bottom), (margin, bottom)],
                       '正文字体', 22 if mode == 'concealed' else 19, INK, padding=1,
                       boundary_offset=creator._get_text_boundary_offset(data))
    return card
