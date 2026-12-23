"""Composite the second-season encounter enemy frame from native 739 px layers."""
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


def _paper(base):
    # Keep the occult seal in the middle. Extend clear parchment at the sides
    # over the sloping edges and old badge, feathering entirely inside the paper.
    band = base.crop((0, 380, 739, 596))
    strip = base.crop((0, 272, 739, 380))
    paper = Image.new('RGBA', band.size)
    paper.paste(ImageOps.flip(strip))
    paper.paste(strip, (0, 108))
    shade = Image.linear_gradient('L').resize(band.size).point(lambda x: round(x*.14))
    paper = Image.composite(Image.new('RGBA', band.size, (101, 65, 12)), paper, shade)
    keep = Image.new('L', band.size)
    ImageDraw.Draw(keep).polygon([(0, 0), (739, 0), (739, 2), (674, 4), (643, 104),
                                 (528, 135), (207, 135), (96, 104), (65, 4), (0, 2)], fill=255)
    return Image.composite(band, paper, keep.filter(ImageFilter.GaussianBlur(3)))


def _victory_label(result, base, offset):
    # The printed tag runs off the right edge. Supersample just its outline.
    patch = base.crop((132, 486, 321, 544))
    def mask(inset):
        alpha = Image.new('L', (189*4, 58*4))
        ImageDraw.Draw(alpha).rounded_rectangle(
            (inset*4, inset*4, 220*4, (58-inset)*4), radius=(29-inset)*4, fill=255)
        return alpha.resize(patch.size, Image.Resampling.LANCZOS)
    ink = (45, 31, 12, 255)
    for inset, layer in [(0, patch), (2, ink), (6, patch), (9, ink), (10, patch)]:
        result.paste(layer, (550, 553 + offset, 739, 611 + offset), mask(inset))


def frame(base, straight, victory=False, *, label_offset=0):
    """Return an independent frame. Both source images stay untouched."""
    if base.size != (739, 1049) or straight.size != base.size:
        raise ValueError('Chapter Two enemies require native 739 × 1049 frames')
    result = base.copy()
    paper = _paper(base)
    # Translate the purple ornament into ink density on the original paper.
    # Leave the triangular weakness badge out of the strip altogether.
    details = straight.crop((0, 380, 739, 596))
    ink = details.getchannel('R').point(lambda x: min(250, 34 + 6*x, 154 + .42*x))
    # Remove the weakness diamond, but keep continuous rules behind the new socket.
    ImageDraw.Draw(ink).rectangle((282, 120, 454, 216), fill=250)
    for start, end, source in [(282, 370, 281), (370, 455, 455)]:
        column = ink.crop((source, 190, source + 1, ink.height))
        ink.paste(column.resize((end - start, column.height)), (start, 190))
    ribbon = ImageChops.multiply(paper.convert('RGB'), ImageOps.colorize(ink, '#130800', '#ffffff'))
    result.paste(ribbon, (0, 380))
    result.paste((0, 0, 0, 0), (0, 596, 739, 664))

    # Move the intact roundel and its two tapered supports. The label has a
    # separate baseline so its upper rule meets the straight ornament.
    mask = Image.new('L', (146, 76))
    draw = ImageDraw.Draw(mask)
    draw.ellipse((31, 1, 119, 89), fill=255)
    draw.polygon([(9, 73), (37, 45), (108, 45), (139, 73)], fill=255)
    result.paste(base.crop((294, 529, 440, 605)), (294, 498), mask)
    tag = base.crop((294, 600, 442, 642))
    mask = Image.new('L', tag.size)
    ImageDraw.Draw(mask).polygon([(0, 0), (146, 0), (136, 41), (12, 41)], fill=255)
    result.paste(tag, (294, 573), mask)
    if victory:
        _victory_label(result, base, label_offset)
    return result
