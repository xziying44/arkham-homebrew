"""First-season agenda styles. Ink and corner ornaments sit under the editable text."""
from PIL import Image, ImageDraw, ImageFilter, ImageOps

# black, middle tone and paper highlight
_PALETTES = {
    'blue': ((9, 8, 36), (84, 88, 136), (246, 239, 234)),
    'green': ((4, 18, 22), (54, 112, 98), (255, 253, 210)),
    'red': ((39, 5, 11), (164, 64, 41), (255, 242, 214)),
    'blob': ((34, 5, 41), (133, 54, 83), (255, 249, 229)),
}


def variant(data, back=False):
    style = data.get('s1_variant')
    if (data.get('type') == '密谋卡' and data.get('art_version', '1.0') == '1.0'
            and style in _PALETTES and (back or style != 'blob')):
        return style
    return None


def decorate(frame, manager, style, *, back=False, mirror=False):
    if not style:
        return frame
    ink, accent, paper = _PALETTES[style]
    overlay = manager.get_image('s1-agenda-' + style + ('-back' if back else ''))
    if mirror:
        overlay = ImageOps.mirror(overlay)
    gray = frame.convert('L')
    colored = ImageOps.colorize(gray, ink, paper, accent, midpoint=100)
    # Limit full saturation to the binding. Keep the parchment and doom dial warm.
    mask = Image.new('L', frame.size, 223)
    draw = ImageDraw.Draw(mask)
    if back:
        draw.rectangle((195, 37, 988, 701), fill=63)
        draw.rectangle((52, 45, 145, 689), fill=51)
    else:
        draw.rectangle((454, 25, 1049, 680), fill=55)
        if mirror:
            mask = ImageOps.mirror(mask)
    surface = Image.composite(colored, frame.convert('RGB'), mask.filter(ImageFilter.GaussianBlur(7)))
    surface.paste(overlay, mask=overlay.getchannel('A'))
    surface.putalpha(frame.getchannel('A'))
    return surface


def back_text_area(style):
    if style == 'blob':
        return [(206, 61), (705, 61), (705, 144), (626, 205), (626, 311), (206, 311)]
    if style:
        return [(205, 57), (972, 57), (972, 270), (929, 270), (929, 470), (972, 470),
                (972, 682), (205, 682), (205, 470), (249, 470), (249, 270), (205, 270)]
    return [(202, 67), (969, 67), (969, 672), (202, 672)]
