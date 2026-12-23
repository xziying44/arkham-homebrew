"""Map arkham.build's campaign records to editable faces without modifying the catalog."""
import re
from bin.arkhamdb2card import ArkhamDBConverter
from bin.novella_cards import _text
from .card_import import make_card
from .recognition import layout

# Transcribed from the local English prints. First letter is the upper-left
# marker; following letters are the exits from left to right. Empty is intentional.
MARKS = dict(zip('otgmbsfchaxqzp', (
    '黄圆', '蓝三角', '绿菱', '紫月', '深蓝T', '红方', '暗红漏斗',
    '青花', '橙心', '深紫星', '红十', '褐扭', '深绿斜二', '粉桃')))
MARKS['u'] = '浅褐水滴'
LINKS = {
    '52060': 'atghuf',
    '72008': 'omgt', '72009': 'mo', '72010': 'gou', '72010b': 'go',
    '72011': 'tohfcsz', '72011b': 'to', '72027': '', '72028': 'uq',
    '72029': 'qu', '72030': 'ba', '72031': 'ab', '72034': '',
    '72039': 'ugbx', '72040': 'buf', '72041': 'fbx', '72042': 'xufq',
    '72043': 'qx', '72050': 'hts', '72051': 'ftc', '72052': 'ctf',
    '72053': 'sth', '72054': 'zt',
    '83022a': 'zs', '83023a': 'sztgo', '83024a': 'ts', '83025a': 'gs', '83026a': 'os',
    '87007': 'af', '87025': 'xp',
    '88009': 'osg', '88010': 'sxo', '88011': 'tgbx', '88012': 'xqst',
    '88013': 'got', '88014': 'qbxf', '88015': 'btqf', '88016': 'fmzqb',
    '88017': 'mhfz', '88018': 'zfam', '88019': 'hamu', '88020': 'azhu',
    '88021': 'uahc', '88022': 'cu',
}
# Working translations only for fields still present exclusively in English.
WORKING_TRANSLATIONS = {
    '72037': {'back_flavor': '你紧握权杖，飞奔回山上，穿过最初抵达时的那片丛林，希望能找到返回C号片场的路。'},
    '72049': {'back_name': '撕裂的斗篷'},
}
ZH = re.compile(r'[一-龥]')
CAMPAIGN_TYPES = {'scenario', 'act', 'agenda', 'location', 'enemy_location', 'story'}
SCENARIO_RESOURCES = {
    '10502': ('废料', '道岔'),
    '11688a': ('克苏鲁之怒', '克苏鲁之怒'),
    '83001': ('深渊之力', '深渊之力'),
    '83016': ('深渊之力', '深渊之力'),
}


def _prepare(row, deck):
    data = row.copy()
    code = data['code']
    for field, value in WORKING_TRANSLATIONS.get(code, {}).items():
        if not ZH.search(data.get(field) or ''):
            data[field] = value
    # A translated flavour paragraph is stored as rules in the English source.
    if (code == '72002' and data.get('text') and data['text'] == data.get('real_text')
            and ZH.search(data.get('flavor') or '')):
        data.pop('text')
    if code == '88022' and not data.get('back_subname'):
        data['back_subname'] = data.get('subname')
    if code.endswith('b') and data.get('hidden'):
        # Preserve differing subtitles on two revealed faces. Only copy a field
        # if the original English field itself matches the linked side.
        front = deck.get(code[:-1]) or deck.get(code[:-1]+'a') or {}
        if front.get('back_link_id') == code:
            for field in ('name', 'subname', 'traits'):
                source = data.get('real_' + field)
                if (source and front.get('real_' + field) == source
                        and not ZH.search(data.get(field) or '') and ZH.search(front.get(field) or '')):
                    data[field] = front[field]
    for field in ('text', 'flavor', 'back_text', 'back_flavor'):
        s = data.get(field)
        if s:
            data[field] = (s.replace('</blockquote></i>', '</i></blockquote>')
                           .replace('。。', '。').replace('什座意思', '什么意思')
                           .replace('眼晴', '眼睛').replace('女爵 ', '女爵')
                           .replace('與安德烈回合', '与安德烈会合').replace('与安德烈回合', '与安德烈会合')
                           .replace('美林背景', '美丽背景'))
    return data


def _markup(value):
    value = _text(value or '', False).replace('［', '[').replace('］', ']')
    value = re.sub(r'\{([^{}]+)\}', r'<trait>\1</trait>', value)
    # SimFang lacks the poker suits used on Deck of Possibilities.
    return re.sub(r'[♣♠♥♦]', r'<font name="思源黑体">\g<0></font>', value)


def _location(side, code):
    key = code if code in LINKS else code.removesuffix('b')
    if key in LINKS:
        seq = LINKS[key]
        side.update(location_icon=MARKS[seq[0]] if seq else '',
                    location_link=[MARKS[c] for c in seq[1:]])
    if side.get('clues') == '0<调查员>':
        side['clues'] = '0'


def _front(data):
    kind = data['type_code']
    if kind not in CAMPAIGN_TYPES:
        info = layout(data)
        side = make_card(data, {}, 'zh', kind, info['faction'])
        side.pop('back')
        if kind == 'asset' and data.get('encounter_code'):
            side['class'] = '中立'
        return side
    if kind == 'enemy_location':
        converter = ArkhamDBConverter(dict(data, type_code='location'))
        side = converter.convert_front()
        enemy = ArkhamDBConverter(dict(data, type_code='enemy')).convert_front()
        for field in ('attack', 'enemy_health', 'evade', 'enemy_damage', 'enemy_damage_horror'):
            if field in enemy:
                side[field] = enemy[field]
    else:
        side = ArkhamDBConverter(data).convert_front()
    if kind == 'agenda' and data['code'] in {'10688', '11691b'}:
        side['type'] = '密谋卡-大画'
        if data['code'] == '11691b':
            # Match the printed group cost, keep the final instruction together.
            side['body'] = (side['body'].replace('花费1', '共同花费1', 1).replace('共同共同', '共同')
                            .replace('个线索并将', '个线索，并将')
                            .replace('在你的地点', '在你所在地点')
                            .replace('在敌军阶段结束时', '敌军阶段结束时')
                            .replace(' – ', ' - '))
            side['body'] = '\n'.join(line.strip() for line in side['body'].splitlines())
            side['text_boundary'] = {'body': {'top': 9, 'bottom': 4}}
    if kind == 'story' and data.get('traits'):
        # Story templates do not have a trait slot. Keep evidence visible.
        traits = data['traits'].strip('.。 ')
        side['flavor'] = f'{traits}。\n' + side.get('flavor', '')
    return side


def _story_back(data):
    # ArkhamDBConverter.convert_back does not implement double-sided stories.
    mirror = {'type_code': 'story', 'code': data['code'] + 'b', 'name': data['name'],
              'encounter_code': data.get('encounter_code'), 'position': data.get('position')}
    for field in ('name', 'traits', 'text', 'flavor', 'victory'):
        if data.get('back_' + field) is not None:
            mirror[field] = data['back_' + field]
    return _front(mirror)


def _finish(side, code):
    for field in ('name', 'subtitle', 'body', 'flavor'):
        side[field] = _markup(side.get(field))
    for field, value in side.get('scenario_card', {}).items():
        side['scenario_card'][field] = _markup(value)
    if side['type'] == '地点卡':
        _location(side, code)
    if side['type'] == '冒险参考卡':
        is_back = bool(side.get('is_back'))
        base_code = code.removesuffix('b') if is_back else code
        if base_code in SCENARIO_RESOURCES:
            side['scenario_type'] = 1
            side['scenario_card']['resource_name'] = SCENARIO_RESOURCES[base_code][int(is_back)]
        if base_code == '72001' and side['subtitle'] in ('普通', '困难'):
            side['subtitle'] = '困难/专家' if is_back else '简单/普通'
    side.update(language='zh', art_version='1.0', version='2.0')
    side.setdefault('class', '')


def make_campaign(row, deck):
    """Build a physical card, preserving explicit links before generic backs."""
    data = _prepare(row, deck)
    code = data['code']
    front = _front(data)
    _finish(front, code)
    linked = data.get('back_link_id')
    if linked:
        back = _front(_prepare(deck[linked], deck))
    elif data.get('double_sided'):
        if data['type_code'] == 'story':
            back = _story_back(data)
        else:
            back = ArkhamDBConverter(data).convert_back()
            if data['type_code'] == 'location' and not back.get('traits'):
                back['traits'] = list(front.get('traits', []))
    else:
        back = None
    if back:
        _finish(back, linked or code+'b')
        back.pop('translations', None)
    else:
        back = dict(type='遭遇卡背', language='zh', art_version='1.0', version='2.0')
    front.update(back=back, source_code=code, quantity=data.get('quantity') or 1)
    return front
