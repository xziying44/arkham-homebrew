"""First-season landscape frames. All ornaments come from blank workshop templates."""
from PIL import Image, ImageDraw, ImageOps

from Card import Card

# Title, rules parchment and doom medallion, in that order.
_PALETTES = {
    'blue': ('#fff1bd', '#eae2e2', '#313957'),
    'green': ('#f7efde', '#f2efc4', '#275937'),
    'red': ('#fff8ed', '#ffe4c3', '#972321'),
}


def illustration_area(data):
    if str(data.get('art_version', '1.0')) != '1.0':
        return None
    variant = data.get('s1_variant')
    if data.get('type') == '敌人卡' and variant == 'wide_enemy':
        return 0, 100, 1049, 639
    if data.get('type') == '密谋卡-大画' and (variant == 'hotel' or variant in _PALETTES):
        return 0, 0, 1049, 450
    return None


def _ink(layer, white, whitepoint=240):
    tinted = ImageOps.colorize(layer.convert('L'), '#130e0d', white, whitepoint=whitepoint)
    tinted.putalpha(layer.getchannel('A'))
    return tinted


def _shade(layer, box, color, whitepoint=240):
    layer.paste(_ink(layer.crop(box), color, whitepoint), box[:2])


def _agenda_frame(manager, variant):
    frame = manager.get_image('密谋卡-大画').convert('RGBA')
    if variant in _PALETTES:
        title, rules, doom = _PALETTES[variant]
        _shade(frame, (0, 505, 1049, 739), rules, 245)
        _shade(frame, (159, 418, 889, 505), title, 224)
        _shade(frame, (46, 395, 159, 505), '#e7bc72', 195)
        _shade(frame, (889, 390, 1049, 505), doom, 150)
        _ornaments(frame, variant, doom)
    return frame


def _ornaments(frame, variant, color):
    """Pair the title's end caps with the appropriate faction ornament."""
    cap = Image.new('RGBA', (256, 256))
    pen = ImageDraw.Draw(cap)
    if variant == 'blue':
        pen.polygon([(22, 8), (246, 47), (155, 106), (233, 129), (158, 155),
                     (239, 213), (22, 244), (73, 136)], fill='#191522', outline='#786541', width=6)
    elif variant == 'green':
        pen.arc((-230, -66, 214, 340), 310, 420, fill='#191721', width=82)
        pen.arc((-230, -66, 214, 340), 311, 419, fill=color, width=74)
        pen.arc((-227, -62, 211, 336), 310, 420, fill='#b4b46d', width=4)
    else:
        for y in (16, 125):
            pen.ellipse((65, y, 210, y+116), fill='#bd8663', outline='#291214', width=6)
            for x in range(90, 177, 20):
                pen.line((x, y+22, 142, y+92), fill='#673d29', width=4)
    cap = cap.resize((64, 64), Image.Resampling.LANCZOS)
    frame.alpha_composite(cap, (135, 431))
    frame.alpha_composite(ImageOps.mirror(cap), (850, 431))


def _enemy_frame(manager):
    """Keep the title corners and health triangle unscaled on a landscape canvas."""
    src = manager.get_image('敌人卡-副标题').convert('RGBA')
    frame = Image.new('RGBA', (1049, 739))
    frame.paste(src.crop((0, 0, 177, 102)), (0, 0))
    frame.paste(src.crop((177, 0, 562, 102)).resize((695, 102)), (177, 0))
    frame.paste(src.crop((562, 0, 739, 102)), (872, 0))

    triangle = src.crop((256, 99, 483, 205))
    mask = Image.new('L', (227, 106))
    ImageDraw.Draw(mask).polygon([(1, 0), (226, 0), (113, 105)], fill=255)
    frame.paste(triangle, (411, 99), mask)

    badge = src.crop((296, 530, 439, 640))
    mask = Image.new('L', badge.size)
    pen = ImageDraw.Draw(mask)
    pen.ellipse((31, 2, 113, 85), fill=255)
    pen.polygon([(31, 47), (114, 47), (136, 71), (142, 71), (135, 108),
                 (8, 108), (1, 71), (8, 71)], fill=255)
    frame.paste(badge, (870, 25), mask)

    # Shallow domed rules box. Use blank paper under curved double keylines.
    paper = src.crop((71, 247, 668, 508)).resize((640, 300))
    mask = Image.new('L', (1280, 600))
    pen = ImageDraw.Draw(mask)
    pen.ellipse((0, 0, 1279, 1199), fill=255)
    mask = mask.resize((640, 300), Image.Resampling.LANCZOS)
    pen = ImageDraw.Draw(paper)
    pen.ellipse((0, 0, 639, 599), outline='#372010', width=3)
    pen.ellipse((12, 12, 627, 587), outline='#7f663c', width=1)
    frame.paste(paper, (204, 444), mask)
    return frame


def _render_enemy(creator, card, data):
    card.enemy_slot = dict(center=(942, 68), default_size=(64, 64))
    card.draw_centered_text((524, 29), data['name'], '标题字体', 47, (0, 0, 0), max_length=630)
    card.draw_centered_text((524, 78), data.get('subtitle') or '', '副标题字体', 31,
                            (0, 0, 0), max_length=630)
    card.draw_centered_text((942, 114), creator.font_manager.get_font_text('敌人'),
                            '卡牌类型字体', 24, (0, 0, 0), max_length=120)
    card.set_number_value((524, 131), str(data.get('enemy_health', '')), 52)
    card.draw_centered_text((524, 492), creator._integrate_traits_text(data.get('traits')),
                            '特性字体', 30, (0, 0, 0), max_length=302)
    return [(371, 512), (677, 512), (750, 588), (791, 686), (257, 686), (298, 588)]


def create_wide(creator, data, picture_path=None):
    enemy = data['type'] == '敌人卡'
    card = Card(1049, 739, creator.font_manager, creator.image_manager, data['type'],
                art_version='1.0', title_fonts=data.get('title_fonts'))
    if not creator.transparent_background:
        card.image.paste('#201b1a', (0, 0, 1049, 739))
        creator._paste_background_image(card, picture_path, data)
        if enemy:
            frame = _enemy_frame(creator.image_manager)
        else:
            frame = _agenda_frame(creator.image_manager, data['s1_variant'])
            # Mirror a narrow margin behind the title and rules, not the footer.
            if creator.image_mode != 1:
                card.image.paste(ImageOps.flip(card.image.crop((0, 193, 1049, 450))), (0, 450))
        card.paste_image(frame, (0, 0))
        gradient = Image.linear_gradient('L').resize((1049, 65)).point(lambda a: min(240, a))
        card.image.paste((12, 7, 6, 255), (0, 674, 1049, 739), gradient)
    if enemy:
        vertices = _render_enemy(creator, card, data)
    else:
        card.draw_centered_text((524, 460), data['name'], '标题字体', 47, (0, 0, 0), max_length=670)
        card.set_number_value((953, 441), str(data.get('threshold', '')), 58)
        vertices = [(30, 508), (1018, 508), (1018, 677), (30, 677)]
    body = creator._tidy_body_flavor(data.get('body', ''), data.get('flavor', ''),
                                     flavor_type=0 if enemy else 1,
                                     flavor_padding=creator._get_flavor_padding(data))
    card.draw_text(body, vertices=vertices, default_font_name='正文字体',
                   default_size=30 if enemy else 32, padding=10, draw_virtual_box=False,
                   boundary_offset=creator._get_text_boundary_offset(data, 'body'))
    return card
