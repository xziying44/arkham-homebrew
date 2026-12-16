"""Compile blank Key overlays from the supplied local English front/back frames.

Only the decorative perimeter and separator lines are kept. No source art,
type label, rules, name, illustration credit or encounter badge is retained.
Run once before packaging the renderer, not in the request path.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .missing_keys import ROOT, SIZE, _aperture

SOURCE = ROOT.parent / 'ArkhamHorror/frontend/public/img/arkham/cards'


def build_frame(back):
    with Image.open(SOURCE / ('09519b.avif' if back else '09519.avif')) as source:
        frame = source.convert('RGB').resize(SIZE, Image.Resampling.LANCZOS)
    # Use blank paper for all text fields to avoid imprinting scanned English
    # on a Chinese card. Fade into the original printed margins.
    y, x = np.mgrid[:SIZE[1], :SIZE[0]]
    shade = .84 * (abs(x-370)/365)**3 + .52 * (abs(y-753)/149)**3
    paper = np.array([252., 251., 246.]) - np.minimum(shade[..., None], 1) * (
        [46, 84, 105] if back else [27, 34, 53])
    grain = np.random.default_rng(519).normal(0, 3 if back else 4, y.shape)
    paper = Image.fromarray(np.clip(paper + grain[..., None], 0, 255).astype('uint8'))
    def cover(box, color, blur=3):
        area = Image.new('L', SIZE)
        ImageDraw.Draw(area).rectangle(box, fill=255)
        frame.paste(color, (0, 0, *SIZE), area.filter(ImageFilter.GaussianBlur(blur)))
    cover((15, 639, 722, 881), paper, 3)
    cover((300, 614, 436, 658), paper, 1)
    # Draw unbroken bands between the inner separator rules.
    for top, bottom, left, right, tone in ((911, 959, 186, 552, [254,253,251]),
                                           (974, 1007, 196, 542, [247,245,241])):
        # Blend into each side's original border color without touching the rules.
        border = np.asarray(frame)[:, np.where(x[0] < 370, left, right), :]
        fade = np.clip(abs(x-370)/(right-370), 0, 1)[..., None] ** 4
        inset = np.array(tone) * (1-fade) + border * fade
        field = Image.fromarray((inset + grain[...,None]*.14).clip(0,255).astype('uint8'))
        cover((left, top, right, bottom), field, 1)
    cover((0, 1018, 738, 1048), (24, 16, 21) if back else (12, 13, 19), 1)
    # The badge is slightly left on the unstable side.
    cx, cy = (673, 40) if back else (679, 43)
    region = Image.new('L', SIZE)
    ImageDraw.Draw(region).ellipse((cx-35,cy-35,cx+35,cy+35), fill=255)
    frame.paste((244, 241, 230), (0, 0, *SIZE), region.filter(ImageFilter.GaussianBlur(1)))
    cover((cx-23, cy+54, cx+23, cy+71), (245, 241, 231), 1)
    # Explicitly empty the RGB plane inside the hole as well as the alpha.
    hole = _aperture(back)
    frame.paste((0, 0, 0), (0, 0, *SIZE), hole)
    frame.putalpha(ImageOps.invert(hole))
    return frame


if __name__ == '__main__':
    folder = ROOT / 'localizer/key_templates'
    folder.mkdir(exist_ok=True)
    for back, label in enumerate(('stable', 'unstable')):
        build_frame(back).save(folder/(label+'.webp'), lossless=True)
