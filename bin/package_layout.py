"""Resolve publication fields on a disposable copy, never on the source .card."""
import re

PRINT_FIELDS = ('card_number', 'encounter_group', 'encounter_group_number',
                'footer_copyright', 'footer_icon_path')
LAYOUT_FIELDS = (*PRINT_FIELDS, 'quantity', 'build_code')


def resolve_layout(card, entry, meta, position):
    """Entry override > package default > legacy .card > workspace renderer."""
    layout = entry.get('layout') or {}
    defaults = meta.get('layout') or {}
    fields = {k: defaults[k] for k in ('footer_copyright', 'footer_icon_path') if defaults.get(k)}
    fields.update({k: layout[k] for k in PRINT_FIELDS if layout.get(k) is not None})
    if 'encounter_group' in fields and fields['encounter_group'] != card.get('encounter_group'):
        fields.setdefault('encounter_group_number', '')
    if fields.get('footer_icon_path'):
        fields['footer_icon_font'] = ''
    result = {**card, **fields}
    if isinstance(card.get('back'), dict) and card['back']:
        result['back'] = {**card['back'], **fields}
    if 'quantity' in layout:
        result['quantity'] = int(layout['quantity'])
        if not 1 <= result['quantity'] <= 999:
            raise ValueError('卡牌数量应为 1–999')
    slug = meta.get('slug') or meta.get('code')
    if slug:
        code = str(layout.get('build_code') or '').strip()
        if not code and 'card_number' not in layout:
            code = str(entry.get('build_code') or '').strip()
        if not code and 'card_number' not in layout:
            legacy = str(card.get('build_code') or '').strip()
            if legacy.startswith(f':{slug}:'):
                code = legacy
        if code:
            # 包更名时只替换命名空间，保留包内手动指定的编号。
            suffix = code.rsplit(':', 1)[-1]
            if not re.fullmatch(r'[\w.-]+', suffix) or suffix in ('.', '..'):
                raise ValueError(f'无效的卡牌编号 {code}')
        else:
            number = re.search(r'\d+', str(result.get('card_number') or ''))
            suffix = f"{(int(number[0]) if number else 0) or position:03d}"
            if card.get('type') == '调查员小卡':
                suffix += 'm'
        result['build_code'] = f':{slug}:{suffix}'
        if result.get('back') and 'build_code' in result['back']:
            result['back']['build_code'] = result['build_code'] + 'b'
    return result
