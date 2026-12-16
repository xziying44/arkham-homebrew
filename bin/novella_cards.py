"""Convert arkham.build bilingual novella records to editable first-season cards."""
from copy import deepcopy
import re

from bin.arkhamdb2card import ArkhamDBConverter


_TAGS = {
    '🏅': '独特', '➡️': '启动', '⭕': '反应', '⚡': '免费', '⭐': '旧印', '📖': '抄本',
    '🧠': '意志', '📚': '智慧', '👊': '战斗', '🦶': '敏捷', '❓': '百搭',
    '🛡️': '守护者', '🔍': '探求者', '🚶': '流浪者', '🧘': '潜修者', '🏕️': '生存者',
    '💀': '骷髅', '👤': '异教徒', '📜': '石板', '👹': '古神', '🐙': '触手',
    '🌟': '祝福', '🌑': '诅咒', '❄️': '雪花', '🕵️': '调查员人数',
}
_TRAITS = {'Task': '任务', 'Dreamlands': '幻梦境', 'Curse': '诅咒',
           'Ally': '盟友', 'Artist': '艺术家', 'Extradimensional': '异次元'}


def _text(text, english):
    for glyph, tag in _TAGS.items():
        text = text.replace(glyph, '<' + tag + '>')
    return text.replace('？', '?') if english else text


def _split_deck(data, english):
    deck = {'story': _text(data.get('story', ''), english)}
    extra = []
    for line in _text(data.get('other', ''), english).splitlines():
        heading = re.match(r'^【([^】]+)】\s*', line)
        if not heading:
            extra.append(line)
            continue
        label = heading[1].rstrip(':：')
        text = line[heading.end():].lstrip(':： ')
        if label.endswith('张数') or label == 'Deck Size':
            size = re.match(r'\d+', text)
            if size:
                deck['size'] = int(size[0])
                continue
        elif label.endswith('选项') or label == 'Deckbuilding Options':
            deck['option'] = text
            continue
        elif label.endswith('需求') or label == 'Deckbuilding Requirements':
            deck['requirement'] = re.sub(r'^\([^)]*\)\s*[:：]\s*', '', text)
            continue
        extra.append(line)
    deck['other'] = '\n'.join(extra)
    return deck


def _sides(record, english):
    localized = dict(record)
    if localized.get('type_code') == 'investigator':
        localized['double_sided'] = True
    if english:
        for key in ('name', 'subname', 'text', 'flavor', 'traits', 'back_text', 'back_flavor'):
            localized[key] = record.get('real_' + key) or record.get(key)
    converter = ArkhamDBConverter(localized)
    front = converter.convert_front()
    if not front:
        raise ValueError('无法转换该卡型')
    # ArkhamDB separates traits with periods, including multi-word names like Dark Young.
    if localized.get('traits'):
        front['traits'] = [part.strip() for part in re.split(r'[.。]', localized['traits']) if part.strip()]
    for field in ('name', 'subtitle', 'body', 'flavor'):
        if field in front:
            front[field] = _text(front[field], english)
    if front['type'] != '调查员':
        return front, {'type': '玩家卡背', 'language': 'zh'}
    back = converter.convert_back()
    back.update(name=front['name'], subtitle=front.get('subtitle', ''), language='zh',
                art_version='1.0', share_front_picture=1, image_filter='normal',
                card_back=_split_deck(back['card_back'], english))
    return front, back


def convert_novella(record):
    """Use the Chinese fields as source and keep English in text-only overlays."""
    code = str(record.get('code', ''))
    if not re.fullmatch(r'980(?:0[1-9]|1[0-9]|2[01])', code):
        raise ValueError('仅支持小说卡 98001–98021')
    card, back = _sides(record, False)
    en, en_back = _sides(record, True)
    card.update(language='zh', art_version='1.0', version='2.0', back=back,
                quantity=record.get('quantity', 1), source_code=code)
    # The alternate Jenny artwork is credited differently on the printed novella card.
    if code == '98001':
        card['illustrator'] = back['illustrator'] = 'Shane Pierce'
    card['footer_copyright'] = '© 2017 FFG' if code <= '98015' else '© 2020 FFG'
    if card['type'] == '调查员':
        back['footer_copyright'] = card['footer_copyright']
    if card['class'] == '弱点':
        card['weakness_type'] = '弱点'
    if card['type'] == '调查员':
        card['deck_options'] = deepcopy(record.get('deck_options', []))
    else:
        card['signature_variant'] = '替换'
    traits = [_TRAITS.get(t, t) for t in card.get('traits', [])]
    # Vengeful Hound's local translation omits the middle trait.
    if code == '98009' and len(traits) == 2 and len(en.get('traits', [])) == 3:
        traits.insert(1, _TRAITS['Extradimensional'])
    card['traits'] = traits
    texts = {k: en[k] for k in ('name', 'subtitle', 'body', 'flavor') if en.get(k)}
    texts.update({'trait:' + t: v for t, v in zip(traits, en.get('traits', []))})
    overlay = {'front': texts}
    if 'card_back' in en_back:
        overlay['back'] = {k: en_back[k] for k in ('name', 'subtitle') if en_back.get(k)}
        overlay['back'].update({'card_back.' + k: v for k, v in en_back['card_back'].items()
                                if v and isinstance(v, str)})
    card['translations'] = {'en': overlay}
    return card
