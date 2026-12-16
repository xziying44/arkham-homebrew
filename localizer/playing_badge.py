"""Fortune and Folly game icons. A standalone final suit/rank is a corner
marker. Suits in prose, the fortune deck and the Key case number are text.
"""
from functools import lru_cache
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFilter

_SUITS = {'♠': 'Spades', '♥': 'Hearts', '♦': 'Diamonds', '♣': 'Clubs'}
_RANKS = {'A': 'Ace', 'K': 'King', 'Q': 'Queen', 'J': 'Jack', '10': 'Ten', '9': 'Nine',
          '8': 'Eight', '7': 'Seven', '6': 'Six', '5': 'Five', '4': 'Four'}
_TAIL = re.compile(r'(?:^|\n)[ \t]*(?:<font name="思源黑体">)?([♠♥♦♣])(?:</font>)?(10|[AKQJ4-9])\s*\Z')
_BOXES = {'敌人卡': (29, 24, 115, 157), '诡计卡': (21, 29, 115, 157)}


def apply_badge(side, row):
    """Preserve the card's editable game icon even on duplicate and linked rows."""
    if row.get('pack_code') != 'fof' or row.get('type_code') not in ('enemy', 'treachery'):
        return side
    match = _TAIL.search(row.get('text') or '') or _TAIL.search(row.get('real_text') or '')
    if not match:
        return side
    side['playing_badge'] = match[1] + match[2]
    side['body'] = _TAIL.sub('', side.get('body') or '').rstrip()
    return side


def inline_suits(text):
    """Use a font with all four suits. Chinese running text fonts lack these."""
    return re.sub(r'([♠♥♦♣])', r'<font name="思源黑体">\1</font>', text)


@lru_cache(maxsize=44)
def _symbol(value):
    suit, rank = _SUITS.get(value[:1]), _RANKS.get(value[1:])
    if not suit or not rank:
        raise ValueError('游戏图标应为一个花色和点数，例如 ♣10')
    path = Path(__file__).with_name('playing_cards') / f'{rank}-{suit}.png'
    with Image.open(path) as symbol:
        badge = symbol.convert('RGBA')
    # The shared 115 × 157 scans include a few pixels of the previous
    # illustration in the corners. Recreate the rounded edge and soft shadow.
    mask = Image.new('L', badge.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 114, 156), radius=14, fill=255)
    badge.putalpha(mask.filter(ImageFilter.GaussianBlur(.6)))
    return badge


@lru_cache(maxsize=1)
def _shadow():
    image = Image.new('RGBA', (135, 177))
    ImageDraw.Draw(image).rounded_rectangle((12, 13, 126, 169), radius=14, fill=(0, 0, 0, 150))
    return image.filter(ImageFilter.GaussianBlur(3))


def draw_badge(card, value):
    x, y, _, _ = _BOXES[card.card_type]
    symbol = _symbol(value)
    card.image.alpha_composite(_shadow(), dest=(x-10, y-10))
    card.image.alpha_composite(symbol, dest=(x, y))
