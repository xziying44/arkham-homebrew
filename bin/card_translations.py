"""Resolve text overlays without changing the source .card or duplicating artwork."""


def _text(fields, key, original):
    value = fields.get(key)
    if not (isinstance(original, str) and original.strip()
            and isinstance(value, str) and value.strip()):
        return original
    if key == 'name' and original.startswith('<独特>') and not value.startswith('<独特>'):
        return '<独特>' + value
    return value


def _translate_side(source, language, fields):
    result = {**source, 'language': language}
    if not isinstance(fields, dict):
        return result
    for key in ('name', 'subtitle', 'body', 'flavor', 'victory_text', 'requirements'):
        if key in source:
            result[key] = _text(fields, key, source[key])
    if isinstance(source.get('traits'), list):
        result['traits'] = [_text(fields, f'trait:{trait}', trait) for trait in source['traits']]

    for section, keys in (
        ('card_back', ('option', 'requirement', 'other', 'story')),
        ('scenario_card', ('resource_name', 'skull', 'cultist', 'tablet', 'elder_thing')),
    ):
        if not isinstance(source.get(section), dict):
            continue
        nested = result[section] = source[section].copy()
        for key in keys:
            if key in nested:
                nested[key] = _text(fields, f'{section}.{key}', nested[key])
        if section == 'card_back' and isinstance(nested.get('option'), list):
            nested['option'] = [_text(fields, f'option:{item}', item) for item in nested['option']]
        if section == 'scenario_card' and isinstance(nested.get('groups'), list):
            groups = nested['groups'] = nested['groups'].copy()
            for index, group in enumerate(groups):
                if isinstance(group, dict) and isinstance(group.get('tokens'), list) and 'text' in group:
                    key = 'group:' + '+'.join(sorted(map(str, group['tokens'])))
                    groups[index] = {**group, 'text': _text(fields, key, group['text'])}
    return result


def localized_card(card, language=None, *, force=False):
    """Pack exports keep legacy cards intact. Explicit previews also support empty translations."""
    source = card.copy()
    translations = source.pop('translations', None)
    if not isinstance(language, str) or not language or language == (card.get('language') or 'zh'):
        return source
    overlay = translations.get(language) if isinstance(translations, dict) else None
    if not isinstance(overlay, dict):
        if not force:
            return source
        overlay = {}
    result = _translate_side(source, language, overlay.get('front', {}))
    back = source.get('back')
    if isinstance(back, dict):
        fields = overlay.get('back', {})
        if back.get('name') and back['name'] == source.get('name') and isinstance(fields, dict):
            fields = {'name': result['name'], **fields}
        result['back'] = _translate_side(back, language, fields)
    return result
