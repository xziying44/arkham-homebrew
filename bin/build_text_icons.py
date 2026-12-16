"""Run python -m bin.build_text_icons after changing the card font or icon mapping.

The generated WOFF2 is checked in. Only regeneration requires fonttools and brotli.
"""
import json
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

from rich_text_render.RichTextRenderer import RichTextRenderer

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'arkham-app' / 'src'


def build():
    icons = json.loads((SRC / 'config/textIcons.json').read_text(encoding='utf-8'))
    font = TTFont(ROOT / 'fonts/arkham-icons.ttf', recalcTimestamp=False)
    # Text preprocessing is independent of layout, images and language fonts.
    renderer = RichTextRenderer.__new__(RichTextRenderer)
    cmap = {}
    for icon in icons:
        token = icon['token']
        char, family = renderer.IBLOCK_ICON_MAP[icon['zh']]
        if (renderer.IBLOCK_ICON_MAP[icon['en']] != (char, family)
                or family != 'arkham-icons'
                or renderer._preprocess_text(token) != f'<font name="{family}">{char}</font>'):
            raise ValueError(f"Inline and block icons disagree for {icon['key']}")
        code = ord(token.removesuffix('\ufe0f'))
        if code in cmap:
            raise ValueError(f'Duplicate token {token}')
        cmap[code] = font.getBestCmap()[ord(char)]

    subsetter = subset.Subsetter()
    subsetter.populate(glyphs=list(cmap.values()))
    subsetter.subset(font)
    # Do not expose the original Latin letter mappings to the textarea.
    symbols = CmapSubtable.newSubtable(12)
    symbols.platformID, symbols.platEncID, symbols.language = 3, 10, 0
    symbols.cmap = cmap
    # Explicit emoji presentation (VS16) must also use the card glyph.
    variants = CmapSubtable.newSubtable(14)
    variants.platformID, variants.platEncID, variants.language = 0, 5, 0
    variants.cmap = {}
    variants.uvsDict = {0xfe0f: [(code, None) for code in sorted(cmap)]}
    font['cmap'].tables = [symbols, variants]
    font.flavor = 'woff2'
    font.save(SRC / 'assets/arkham-text-icons.woff2')


if __name__ == '__main__':
    build()
