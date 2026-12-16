"""Offline 2× proofs: keep the editor's layout but never shrink new art to 300 dpi."""
from copy import copy, deepcopy

from PIL import Image, ImageChops, ImageDraw

from Card import Card
from ExportHelper import ExportHelper, ExportSize


class _ProofExport(ExportHelper):
    # ExportHelper derives text offsets from a 739×1049 untrimmed base. A print
    # preset such as poker would shift glyphs and stretch the assembled proof.
    SPECIFICATIONS = {ExportSize.POKER_SIZE: (739 * 25.4 / 300, 1049 * 25.4 / 300)}

    def draw(self, image, glyphs):
        # Some frames are shorter (e.g. player events are 739×1046).
        self.pixel_width, self.pixel_height = sorted(image.size)
        return self._draw_text_layer(image, glyphs)


def _place(creator, data, size, source):
    """Apply the editor's placement at twice its canvas resolution, not twice its source size."""
    region = creator.illustration_regions(data, source.size, size)
    width, height = size
    dest = Card(0, 0, image=Image.new('RGBA', (2*width, 2*height)))
    layout = deepcopy(data.get('picture_layout') or {})
    if layout.get('mode') == 'custom' or creator.image_mode == 3:
        layout['scale'] = layout.get('scale', 1) * 2
        # Crop is measured in source pixels. Offsets are measured on the card.
        layout['offset'] = {k: 2*v for k, v in layout.get('offset', {}).items()}
        dest.paste_image_with_transform(source, tuple(2*v for v in region['custom']), layout)
    else:
        if region['rotate']:
            source = source.transpose(Image.Transpose.ROTATE_90)
        dest.paste_image(source, tuple(2*v for v in region['auto']), 'cover')
    return dest.image


def _render(wm, face, silent):
    # Keep footer data in both passes. WorkspaceManager's silence=True drops
    # it, which would also remove the dark strip behind enemy credits.
    wm.font_manager.silence = silent
    try:
        card = wm.generate_card_image(deepcopy(face))
    finally:
        wm.font_manager.silence = False
    if card is None:
        raise ValueError(f"Unable to render {face.get('type')} {face.get('name')}")
    return card


def _compose(wm, face, source):
    # The existing frames can include semi-transparent ornaments, custom badges,
    # masks and several overlays. Measure how much art shows through by drawing
    # the actual renderer over black and white. This avoids a hard-edged cutout.
    layer = None
    mask = None
    numbers = []

    def record_number(xy, text, *, font, fill, stroke_width, stroke_fill):
        # Card.set_number_value draws directly on PIL instead of registering
        # attack, shroud, etc. with the rich text renderer. Replay those too.
        if shade == 0:
            numbers.append((xy, text, font, fill, stroke_width, stroke_fill))

    def matte(card, picture_path, data, dp=None):
        nonlocal layer, mask
        card.draw.text = record_number
        if layer is None:
            layer = _place(wm.creator, data, card.image.size, source)
            mask = layer.getchannel('A').resize(card.image.size, Image.Resampling.BOX)
        card.image.paste((shade, shade, shade, 255), (0, 0), mask)

    wm.creator._paste_background_image = matte
    shade = 0
    black = _render(wm, face, True).image
    if layer is None:
        raise ValueError(f"No illustration window for {face.get('type')}")
    shade = 255
    white = _render(wm, face, True).image
    del wm.creator._paste_background_image
    dark = black.resize(layer.size, Image.Resampling.LANCZOS)
    light = white.resize(layer.size, Image.Resampling.LANCZOS)
    # Each output channel is black + (white - black) * art / 255.
    rgb = ImageChops.add(
        dark.convert('RGB'),
        ImageChops.multiply(ImageChops.subtract(light.convert('RGB'), dark.convert('RGB')),
                            layer.convert('RGB')))
    rgb.putalpha(dark.getchannel('A'))
    draw = ImageDraw.Draw(rgb)
    for (x, y), text, font, fill, stroke, border in numbers:
        draw.text((2*x, 2*y), text, font=font.font_variant(size=2*font.size),
                  fill=fill, stroke_width=2*stroke, stroke_fill=border)
    return rgb


def render_hd(wm, card_dict, art_path=None, back=False):
    """Return a 600 dpi PIL proof for one face. Explicit art overrides the card's art.

    Pass the whole .card dictionary and its WorkspaceManager. art_path accepts a
    filesystem path or PIL image. Save with dpi=(600, 600) when writing the PNG.
    """
    face = deepcopy(card_dict)
    if back:
        face = face.get('back')
        if not face:
            raise ValueError('Card has no reverse face')
        face['is_back'] = True
        face.setdefault('version', card_dict.get('version', '2.0'))
        face.setdefault('front_name', card_dict.get('name', ''))
        if face.get('share_front_picture') in (1, '1'):
            from bin.shared_picture import inherit_picture
            inherit_picture(card_dict, face)
    if face.get('use_external_image'):
        raise ValueError('External full-card images have no editable text layer')

    # Isolate the matte renderer and its silent font pass from the live editor.
    proof = copy(wm)
    proof.creator = copy(wm.creator)
    proof.font_manager = proof.creator.font_manager = copy(wm.font_manager)
    source_path = art_path if art_path is not None else wm.get_card_base64(face)
    face.pop('picture_base64', None)
    face.pop('picture_path', None)
    glyphs = _render(proof, face, False).get_text_layer_metadata()
    if source_path:
        source = proof.creator._open_picture(face, source_path)
        if source is None:
            raise ValueError('Cannot read the illustration')
        canvas = _compose(proof, face, source)
    else:
        frame = _render(proof, face, True).image
        canvas = frame.resize(tuple(2*v for v in frame.size), Image.Resampling.LANCZOS)
    result = _ProofExport({'dpi': 600, 'bleed': 0}, proof).draw(canvas, glyphs)
    result.info['dpi'] = (600, 600)
    return result
