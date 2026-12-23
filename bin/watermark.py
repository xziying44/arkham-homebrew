"""Centered export overlays. Source cards and the renderer's cached images stay clean."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image

from bin.card_icons import MAX_SVG, svg_png

FFG = Path(__file__).resolve().parents[1] / 'images/ffg-watermark.png'


def export_size(short, back, scale=None):
    if scale is not None:
        return max(1, round(short * scale / 100))
    # The diamond's outer stroke spans 466 pixels of the 512-pixel master.
    return max(1, round(short * .72 * 512 / 466) if back else int(short * .62))


@lru_cache(maxsize=8)
def _master(svg):
    with Image.open(BytesIO(svg_png(svg)) if svg else FFG) as image:
        rgba = image.convert('RGBA')
    if svg:
        # Trim asymmetric artboard padding, keeping the visible mark centered.
        rgba = rgba.crop(rgba.getchannel('A').getbbox())
    return rgba


class Watermark:
    def __init__(self, options):
        if not isinstance(options, dict) or options.get('kind') not in ('ffg', 'svg'):
            raise ValueError('请选择 FFG 或自定义 SVG 水印')
        self.opacity = options.get('opacity', 28)
        self.scale = options.get('scale')
        if type(self.opacity) is not int or not 1 <= self.opacity <= 100:
            raise ValueError('水印不透明度应为 1–100%')
        if self.scale is not None and (type(self.scale) is not int or not 5 <= self.scale <= 100):
            raise ValueError('水印大小应为 5–100%')
        svg = None
        if options['kind'] == 'svg':
            text = options.get('svg')
            if not isinstance(text, str) or not text.strip() or len(text) > MAX_SVG:
                raise ValueError('请选择不超过 2 MB 的 SVG 文件')
            svg = text.encode('utf-8')
        self.master = _master(svg)

    def overlay(self, short, back=False):
        size = export_size(short, back, self.scale)
        ratio = size / max(self.master.size)
        dims = tuple(max(1, round(d * ratio)) for d in self.master.size)
        mark = self.master.resize(dims, Image.Resampling.LANCZOS)
        mark.putalpha(mark.getchannel('A').point(lambda a: round(a * self.opacity / 100)))
        return mark

    def apply(self, image, back=False):
        result = image.convert('RGBA')
        mark = self.overlay(min(image.size), back)
        result.alpha_composite(mark, ((image.width-mark.width)//2, (image.height-mark.height)//2))
        return result
