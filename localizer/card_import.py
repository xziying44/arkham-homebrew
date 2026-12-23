"""Turn a matched arkham.build record or OCR fields into an editable card."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import re

from .errata import TEXT_CODES, apply_base
from .seasons import chapter_two_deck
from .novella_footer import CODES as NOVELLA_CODES, apply_footer

from bin.arkhamdb2card import ArkhamDBConverter
from bin.novella_cards import _sides, convert_novella

_KINDS = {'investigator', 'asset', 'event', 'skill', 'enemy', 'treachery'}
_ENCOUNTERS = {'enemy', 'treachery'}
_CJK = re.compile(r'[\u3400-\u9fff]')
_FIELDS = {'name': 'name', 'text': 'body', 'subname': 'subtitle', 'traits': 'traits'}


def _catalog_text(record, key, target):
    # arkham.build often copies the English text into untranslated zh fields.
    local = (record.get(key) or '').strip()
    original = (record.get('real_' + key) or '').strip()
    if target == 'en':
        return original or (local if not _CJK.search(local) else '')
    if target == 'zh' and local and (_CJK.search(local) or not re.search(r'[a-zA-Z]', local)):
        return local
    return ''


def _has_field(record, key):
    # A card with no rules (e.g. Ghoul Minion) must not duplicate its flavor text.
    return bool(record.get(key) or record.get('real_' + key))


def text_source(record, ocr, target):
    """Source of the main printed fields. Optional traits are handled independently."""
    if not record:
        return 'ocr'
    fields = ['name']
    if _has_field(record, 'text') or (ocr.get('body') and not _has_field(record, 'flavor')):
        fields.append('text')
    found = sum(bool(_catalog_text(record, key, target)) for key in fields)
    return 'catalog' if found == len(fields) else 'mixed' if found else 'ocr'


def _printed_text(data):
    # Corrections checked against the Chinese Core 2026 printings.
    if data.get('pack_code') == 'core_2026':
        fixes = {
            '12001': ('back_text', '生存者卡牌', '求生者卡牌'),
            '12002': ('text', '攻击</b> ([combat])', '攻击</b>([combat])'),
            '12010': ('text', '返回其所有者的手牌', '返回其所有者的手牌。'),
            '12014': ('text', '花费1子弹<b>攻击', '花费1子弹：<b>攻击'),
            '12018': ('text', '[reaction]在你击败', '[reaction]你击败'),
            '12022': ('text', '打出。发现', '打出。\n发现'),
            '12024': ('text', '。本行动不会触发', '。\n本行动不会引起'),
            '12025': ('text', '造成+1伤害', '造成伤害+1'),
            '12032': ('flavor', '多拿点学分', '多拿点学分。'),
            '12042': ('flavor', '亮堂堂的书法里', '亮堂堂的书房里'),
            '12044': ('text', '你在一次技能检定中成功且超过难度2点或更多后，横置幸运烟盒',
                      '你技能检定成功且超过难度至少2点后，横置[幸运烟盒]'),
            '12045': ('text', '处于横置状态：', '处于横置状态，'),
            '12055': ('text', '+1.如果', '+1。如果'),
            '12061': ('text', '：将点伤害', '：将1点伤害'),
            '12063': ('text', '+1 [', '+1['),
            '12064': ('name', '危险预感.', '危险预感'),
            '12071': ('text', '([willpower])你本次攻击', '([willpower])。你本次攻击'),
            '12084': ('text', '抽取一张卡牌', '抽取1张卡牌'),
            '12091': ('flavor', '易如反掌。', '只需要表现出很轻松的样子就行了。'),
            '12093': ('flavor', '只需要<i>表现出</i>很轻松的样子就行了。', '终于，我找到了！'),
        }
        if data.get('code') in fixes:
            field, old, new = fixes[data['code']]
            if data.get(field):
                data[field] = data[field].replace(old, new).replace('。。', '。')

        if data.get('code') == '12042' and data.get('text'):
            data['text'] = data['text'].replace('每场游戏开始时，你的起始手牌中额外有一张卡牌。', '你每场游戏开始时额外有1张起始手牌。')
        if data.get('code') in ('12042', '12058', '12088') and data.get('flavor'):
            data['flavor'] = re.sub(r'<cite>(.*?)</cite>', r'<br>——\1', data['flavor'])
    # Single brackets name a card in the Chinese edition. Protect them from
    # ArkhamDBConverter's legacy [italics] syntax, including nested <i> tags.
    for key in ('text', 'back_text'):
        if data.get(key):
            data[key] = re.sub(r'(?<!\[)\[([^\[\]]*[\u3400-\u9fff][^\[\]]*)\](?!\])',
                               r'［\1］', data[key])


def _prepare(record, kind, faction):
    if faction == 'multiclass' and kind not in ('asset', 'event'):
        raise ValueError('多职阶仅支持支援卡和事件卡')
    if kind not in _KINDS or faction not in {*ArkhamDBConverter.FACTION_MAP, 'weakness', 'multiclass'}:
        raise ValueError('不支持的卡型或职阶')
    if kind == 'investigator' and faction in ('mythos', 'weakness'):
        raise ValueError('请选择调查员职阶')
    data = dict(record or {}, type_code=kind)
    if data.get('pack_code') == 'cotr' and re.fullmatch(r'810[0-9]{2}', str(data.get('code'))):
        from .rougarou import single_face
        data = single_face(data)
    if (data.get('pack_code') == 'core_2026' and isinstance(data.get('position'), int)
            and (data.get('encounter_code') or kind in _ENCOUNTERS)):
        # Single-card imports do not pass through the batch prepare() step.
        from .core_cards import corrected_record
        data = corrected_record(data)
    if chapter_two_deck(data):
        from .deck_text import correct
        data = correct(data)
    _printed_text(data)
    if data.get('subtype_code') == 'basic_weakness':
        data['subtype_code'] = 'basicweakness'
    if faction == 'multiclass':
        faction = data.get('faction_code') or 'neutral'
    if faction != data.get('faction_code'):
        data.pop('faction2_code', None)
        data.pop('faction3_code', None)
    if faction == 'weakness':
        if data.get('subtype_code') != 'basicweakness':
            data['subtype_code'] = 'weakness'
        faction = 'neutral'
    elif data.get('subtype_code') in ('weakness', 'basicweakness'):
        data.pop('subtype_code')
    # The renderer uses a neutral player frame for story assets.
    data['faction_code'] = 'neutral' if faction == 'mythos' and kind != 'investigator' else faction
    if data.get('real_slot'):
        data['slot'] = data['real_slot']
    return data


@lru_cache(maxsize=1)
def print_profiles():
    path = Path(__file__).with_name('core_2026_profiles.json')
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def _card(data, lang):
    code = str(data.get('code') or '')
    novella = code in NOVELLA_CODES
    if novella and lang == 'zh':
        card = convert_novella(data)
        card.pop('translations', None)
    else:
        card, back = _sides(data, lang == 'en')
        card.update(back=back, version='2.0', art_version='1.0', quantity=data.get('quantity') or 1)
        if code:
            card['source_code'] = code
        if novella:
            original = convert_novella(data)
            for side, source in ((card, original), (back, original['back'])):
                for field in ('footer_copyright', 'signature_variant', 'illustrator'):
                    if field in source:
                        side[field] = source[field]
    if novella:
        apply_footer(card)
    card['language'] = card['back']['language'] = lang
    if data.get('pack_code') in ('core_2026', 'potd') or chapter_two_deck(data):
        card['art_version'] = card['back']['art_version'] = '2.0'
        card['footer_copyright'] = '© 2026 FFG'
        card['print_profile'] = 'core_2026'
        if data['type_code'] == 'investigator':
            card['back']['print_profile'] = 'core_2026'
        if lang == 'zh':
            if code in ('60364', '60376') and card.get('flavor'):
                card['flavor'] = card['flavor'].replace('<i>-——R.S.</i>', '<i>——R.S.</i>')
            for key, side in ((code, card), (code+'b', card['back'])):
                plan = print_profiles().get(key, {}).get('layout')
                if plan and key not in TEXT_CODES:
                    side['print_layout'] = deepcopy(plan)
    if card['class'] == '弱点':
        card.setdefault('weakness_type', '弱点')
    elif data['type_code'] in _ENCOUNTERS:
        card['class'] = ''  # The class selector uses '' for an ordinary encounter card.
        card['back']['type'] = '遭遇卡背'
    elif data['type_code'] == 'investigator':
        card['deck_options'] = deepcopy(data.get('deck_options') or [])
    for key in ('permanent', 'myriad', 'exceptional', 'exile'):
        if data.get(key):
            card[key] = True
    for side in (card, card['back'].get('card_back', {})):
        for key in ('body', 'flavor', 'requirement', 'option', 'other', 'story'):
            if isinstance(side.get(key), str):
                text = side[key].replace('［', '[').replace('］', ']')
                side[key] = re.sub(r'\{([^{}]+)\}', r'<trait>\1</trait>', text)
    if chapter_two_deck(data) or data.get('pack_code') == 'core_2026':
        apply_base(code, card, lang)
    return card


def _translation(card, other):
    front = {k: other[k] for k in ('name', 'subtitle', 'body', 'flavor') if other.get(k)}
    if len(card['traits']) == len(other['traits']):
        front.update({'trait:' + src: dst for src, dst in zip(card['traits'], other['traits'])})
    overlay = {'front': front}
    back = other['back']
    if 'card_back' in back:
        overlay['back'] = {k: back[k] for k in ('name', 'subtitle') if back.get(k)}
        overlay['back'].update({'card_back.' + k: v for k, v in back['card_back'].items()
                                if isinstance(v, str) and v})
    return overlay


def bind_signatures(cards, paths):
    """Link only signature cards with known workspace-relative filenames."""
    for code, card in cards.items():
        if card.get('type') != '调查员':
            continue
        links = [{'path': paths[key], 'count': signature.get('quantity') or 1}
                 for key, signature in sorted(cards.items())
                 if key in paths and signature.get('bound_investigator') == code]
        if links:
            card.setdefault('tts_config', {}).update(version='v2', signatures=links)


def make_card(record, ocr, target, kind, faction, *, signature_paths=None):
    """Prefer the requested catalog language, falling back field by field to OCR."""
    data = _prepare(record, kind, faction)
    lang = target if text_source(record, ocr, target) != 'ocr' else ocr.get('language') or 'en'
    card = _card(data, lang)
    if faction == 'multiclass':
        card['class'] = '多职阶'
        card.setdefault('subclass', [])
    if data.get('bound_investigator'):
        card['bound_investigator'] = data['bound_investigator']
    if kind == 'investigator' and record:
        keys = ('willpowerIcons', 'intellectIcons', 'combatIcons', 'agilityIcons')
        card['tts_config'] = {'version': 'v2', 'investigator': dict(zip(keys, card['attribute']))}
    if signature_paths and kind == 'investigator':
        codes = re.findall(r'card:([\w-]+)', data.get('deck_requirements') or '')
        links = [{'path': signature_paths[c], 'count': 1} for c in codes if c in signature_paths]
        if links:
            card['tts_config']['signatures'] = links
    for key, field in _FIELDS.items():
        value = ocr.get(field)
        if not value or _catalog_text(data, key, target):
            continue
        if record and key in ('subname', 'traits') and not _has_field(data, key):
            continue
        if key == 'text' and not _has_field(data, key) and _has_field(data, 'flavor'):
            continue
        if key == 'traits' and any(_CJK.search(t) for t in card['traits']) and lang == 'zh':
            continue  # Keep corrected novella translations.
        if key == 'name' and data.get('is_unique') and not value.startswith('<独特>'):
            value = '<独特>' + value
        card[field] = value
        if kind == 'investigator' and field in ('name', 'subtitle'):
            card['back'][field] = value
    for other in ('en', 'zh'):
        if other != lang and _catalog_text(data, 'name', other):
            card.setdefault('translations', {})[other] = _translation(card, _card(data, other))
    return card
