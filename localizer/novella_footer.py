"""The seven novella packs share a single collection mark on their fronts."""
import json
from pathlib import Path

CODES = tuple(str(i) for i in range(98001, 98022))
FILENAME = 'official-footer-hoth.svg'
# Default controls allow the renderer to select the correct size per frame.
LAYOUT = dict(scale=100, x=0, y=0)


def apply_footer(card):
    """Attach the missing reference without changing custom artwork or backs."""
    if str(card.get('source_code')) not in CODES:
        return False
    if card.get('footer_icon_path') or card.get('footer_icon_font'):
        return False
    card['footer_icon_path'] = FILENAME
    return True


def svg_source():
    root = Path(__file__).resolve().parents[1]
    for folder in (root / 'arkham-app/public', root / 'static'):
        path = folder / 'official-icons/footer.json'
        if path.is_file():
            for icon in json.loads(path.read_text(encoding='utf-8')):
                if icon.get('glyph') == 'novella':
                    return icon['svg']
    raise FileNotFoundError('找不到小说卡扩展包图标')
