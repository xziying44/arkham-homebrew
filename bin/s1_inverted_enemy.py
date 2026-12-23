"""First-season enemies whose illustrations join across the upper card edges."""

from PIL import Image

from Card import Card


ILLUSTRATION_AREA = (0, 0, 739, 550)
ENCOUNTER_SLOT = {'center': (369, 478), 'default_size': (60, 60)}


class InvertedEnemyCard(Card):
    def set_footer_information(self, *args, **kwargs):
        # Draw native collector information on a transparent strip, then place
        # it down the left edge so the center artwork remains a continuous tile.
        strip = Card(510, 42, self.font_manager, self.image_manager, '诡计卡')
        strip.set_footer_information(*args, **kwargs)
        if strip.image.getbbox():
            rotated = strip.image.transpose(Image.Transpose.ROTATE_270)
            fade = Image.linear_gradient('L').rotate(90).resize(rotated.size)
            self.image.paste((10, 7, 8, 255), (0, 0, rotated.width, rotated.height),
                             fade.point(lambda x: x * 2 // 3))
            self.image.alpha_composite(rotated, (0, 0))


def create_inverted_enemy(creator, data, picture_path=None):
    card = InvertedEnemyCard(739, 1049, creator.font_manager, creator.image_manager,
                             '敌人卡', art_version='1.0', title_fonts=data.get('title_fonts'))
    card.enemy_slot = ENCOUNTER_SLOT

    picture = creator._open_picture(data, picture_path)
    if not creator.transparent_background:
        creator._paste_background_image(card, picture_path, data, picture)
        name = '敌人卡-副标题' if data.get('subtitle') else '敌人卡'
        if not data.get('encounter_group'):
            name += '-无遭遇'
        frame = creator.image_manager.get_image(name).transpose(Image.Transpose.ROTATE_180)
        card.paste_image(frame, (0, 0))
    if creator.transparent_encounter and picture:
        socket = (*ENCOUNTER_SLOT['center'], 30)
        card.copy_circle_to_image(picture, socket, socket)

    ink = (35, 31, 32)
    card.draw_centered_text((369, 425), creator.font_manager.get_font_text('敌人'),
                            '卡牌类型字体', 24, ink)
    card.draw_centered_text((369, 1011), data['name'], '标题字体', 48, ink, max_length=500)
    if data.get('subtitle'):
        card.draw_centered_text((369, 960), data['subtitle'], '副标题字体', 32, ink, max_length=500)

    traits = creator._integrate_traits_text(data.get('traits', []))
    card.draw_centered_text((369, 541), traits, '特性字体', 32, ink)
    body = creator._tidy_body_flavor(data.get('body', ''), data.get('flavor', ''),
                                    flavor_padding=creator._get_flavor_padding(data))
    score = data.get('victory_text') or data.get('victory')
    bottom = 815 if score is not None else 859
    card.draw_text(body, [(72, 560), (665, 560), (719, 596), (714, 752),
                          (667, bottom), (73, bottom), (25, 752), (20, 596)],
                   '正文字体', 32, padding=12,
                   boundary_offset=creator._get_text_boundary_offset(data, 'body'))
    if score is not None:
        card.draw_victory_points((369, 834), score, font_size=28)

    for field, x, size in (('evade', 232, 44), ('enemy_health', 369, 52), ('attack', 507, 44)):
        card.set_number_value((x, 907), str(data.get(field, '')), size)
    for field, glyph, sign in (('enemy_damage', 'UI-伤害', -1), ('enemy_damage_horror', 'UI-恐惧', 1)):
        count = data.get(field, 0)
        if not isinstance(count, int) or count <= 0:
            continue
        img = creator.image_manager.get_image(glyph)
        for index in range(min(count, 5)):
            card._paste_by_center(img, (369 + sign * (94 + 45 * index), 459 + 16 * index), img.size)
    return card
