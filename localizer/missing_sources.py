"""Read-only enrichment of the arkham.build snapshot with local translations."""
import json
import re
from pathlib import Path


TRANSLATIONS = Path(__file__).resolve().parents[2] / 'arkhamdb-json-data' / 'translations'
FIELDS = ('name', 'subname', 'text', 'traits', 'flavor')
TEXT_FIELDS = FIELDS + tuple('back_' + key for key in FIELDS) + (
    'slot', 'customization_text', 'customization_change', 'bonded_to',
)


def chinese(value):
    return isinstance(value, str) and bool(re.search(r'[\u3400-\u9fff]', value))


def _merge(row, record):
    for key in TEXT_FIELDS:
        if not chinese(row.get(key)) and chinese(record.get(key)):
            row[key] = record[key]


def api_rows(path):
    """Keep printed cards only. Later same-code taboo rows must never win."""
    records = json.loads(Path(path).read_text(encoding='utf-8'))['data']['all_card']
    return {r['code']: r for r in records if not r.get('taboo_set_id') and r.get('id') == r['code']}


def supplement(deck, root=TRANSLATIONS, *, live=None):
    """Enrich a copy. An explicit live snapshot takes precedence for Chinese fields."""
    result = {code: dict(row) for code, row in deck.items()}
    if live is not None:
        for code, record in api_rows(live).items():
            if code in result:
                for key in TEXT_FIELDS:
                    if chinese(record.get(key)):
                        result[code][key] = record[key]
    for locale in ('zh-cn', 'zh'):
        directory = root / locale
        for path in sorted((directory / 'pack').rglob('*.json')):
            for record in json.loads(path.read_text(encoding='utf-8')):
                code = record.get('code')
                if code not in result:
                    continue
                row = result[code]
                _merge(row, record)
        packs = directory / 'packs.json'
        if packs.is_file():
            names = {p['code']: p['name'] for p in json.loads(packs.read_text(encoding='utf-8'))}
            for row in result.values():
                name = names.get(row.get('pack_code'))
                if not chinese(row.get('pack_name')) and chinese(name):
                    row['pack_name'] = name
    # Some translated records use back_* for a separately indexed reverse.
    # Prefer an explicit translation for that face if one is present.
    for row in result.values():
        linked = row.get('back_link_id')
        if linked in result:
            _merge(result[linked], {key: row.get('back_' + key) for key in FIELDS})
    # Revised Core links directly to earlier printings. Do not generalize
    # to promo variants whose deckbuilding or text may differ.
    for row in result.values():
        if row.get('pack_code') == 'rcore':
            original = result.get(row.get('duplicate_of_code'))
            if original and original.get('real_name') == row.get('real_name'):
                _merge(row, original)
    return result
