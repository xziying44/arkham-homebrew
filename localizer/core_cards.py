"""Map Core 2026 records, including linked, flipped and scenario cards."""
import json
import re
from collections import Counter

from bin.arkhamdb2card import ArkhamDBConverter
from bin.novella_cards import _text
from bin.core_print import PORTRAITS, portrait_layout
from .card_import import _printed_text, make_card, bind_signatures
from .recognition import layout
from .core_batch import FOLDER, ROOT

# Symbols transcribed from the front and back scans, in printed order.
MARKERS = dict(zip('ptxfohsgmbcazd', ['粉桃','蓝三角','红十','暗红漏斗','黄圆','橙心','红方','绿菱',
                                      '紫月','深蓝T','青花','深紫星','深绿斜二','蓝菱']))
LINKS = {
    113:'pt',116:'xtfohsg',117:'tpx',118:'fx',119:'sx',120:'gx',
    145:'tmb',146:'tmb',147:'xgs',148:'xgs',149:'bgt',150:'motp',151:'omgsp',
    152:'pom',153:'sxfo',154:'fs',155:'gbxo',156:'gbxo',174:'otxpaz',175:'xo',
    182:'ft',183:'pfo',184:'sf',185:'afo',186:'cf',187:'zfo',
}
# Working translations when the local database only contains real_back_name.
TITLES = {
    106:'风中烟尘',107:'失控的火势',108:'烈焰吞噬',109:'……必有火',110:'开阔地带',
    111:'仆从脱困',112:'扑灭烈焰',134:'火势蔓延',135:'时间耗尽',136:'返回维尔玛餐厅',
    169:'黑暗中的火焰',170:'母亲降临',171:'灯火熄灭',172:'仪式地点',173:'危机解除',
}


# The simplified Chinese database contains some transcription errors. Keep the
# corrections local to this pack, without editing the imported records.
CORRECTIONS = {
    '灰烬同炮会': '灰烬同袍会',
    '掏出了燃烧的校园': '逃出了燃烧的校园',
    '并于你交战': '并与你交战',
    '已已有': '已有',
    '如冲冲迷宫': '如重重迷宫',
    '一到锁着门': '一道锁着的门',
    '历史作为有就': '历史最为悠久',
    '声说到': '声说道',
    '并横直': '并横置',
    '[reaction]把你在': '[reaction]你在',
    '[codex]Ф': '[codex]Φ',
    '\n<br>\n': '\n\n',
}


def corrected_record(record):
    data = dict(record)
    pos = data['position']
    # These six rules are erroneously stored as flavor in the Chinese rows.
    if 139 <= pos <= 144 and '[codex]' in (data.get('flavor') or ''):
        ability = data.pop('flavor')
        if pos in (142, 143):
            ability = ability.replace('[action]<b>谈判</b>。', '[action]：<b>谈判</b>。检定')
        data['text'] = data['text'].rstrip() + '\n' + ability
    if pos == 175 and data.get('back_text'):
        data['back_text'] = data['back_text'].replace('[地下水库]', '[水闸控制台]')
    for key in ('name', 'text', 'flavor', 'back_text', 'back_flavor'):
        if data.get(key):
            for old, new in CORRECTIONS.items():
                data[key] = data[key].replace(old, new)
    return data


def campaign(row):
    data = dict(row)
    pos = row['position']
    if pos in TITLES:
        data['back_name'] = data.get('back_name') or TITLES[pos]
    if pos == 109:
        data['back_flavor'] = ('你找到了朋友的挎包，包上烙着一枚张开手掌的图案。不论朋友身在何处，恐怕都并非自愿前往。'
                               '你转身要走，却与一个浑身燃着烈火的蒙面人迎面相遇。房间瞬间陷入火海，那人发出一声令人胆寒的哀号。')
    _printed_text(data)
    converter = ArkhamDBConverter(data)
    front, back = converter.convert_front(), converter.convert_back()
    for side in (front, back):
        for key in ('name','subtitle','body','flavor'):
            value = _text(side.get(key) or '', False).replace('［','[').replace('］',']')
            side[key] = re.sub(r'\{([^{}]+)\}', r'<trait>\1</trait>', value)
        for key, val in side.get('scenario_card', {}).items():
            value = _text(val, False).replace('［','[').replace('］',']')
            side['scenario_card'][key] = re.sub(r'\{([^{}]+)\}', r'<trait>\1</trait>', value)
        side.update(language='zh', art_version='2.0', version='2.0')
        side.setdefault('class', '')
    if pos in LINKS:
        for side, seq in ((front,LINKS[pos]), (back,'tfo' if 183 <= pos <= 187 else LINKS[pos])):
            side.update(location_icon=MARKERS[seq[0]], location_link=[MARKERS[c] for c in seq[1:]])
        if not back.get('traits'):
            back['traits'] = front['traits']
    front.update(back=back, source_code=row['code'], quantity=row['quantity'])
    return front


def prepare(deck):
    cards, paths = {}, {}
    sizes = Counter()
    for code, r in deck.items():
        if r.get('encounter_code') and not r.get('hidden'):
            sizes[r['encounter_code']] += r['quantity']
    for code, r in deck.items():
        if r.get('hidden'):
            continue
        if r.get('encounter_code'):
            r = corrected_record(r)
        info = layout(r)
        if info['kind'] in ('agenda','act','location','scenario'):
            card = campaign(r)
        else:
            card = make_card(r, {}, 'zh', info['kind'], info['faction'])
        if code == '12115':
            card['flavor'] = '“我见过的怪事已经够多了。”'
        if r.get('back_link_id'):
            link = deck[r['back_link_id']]
            back = make_card(link, {}, 'zh', link['type_code'], layout(link)['faction'])
            back.pop('back')
            back.pop('translations', None)
            card['back'] = back
        back = card['back']
        if code in PORTRAITS:
            back['picture_layout'] = portrait_layout(code, 1158, 1328)
        if r.get('encounter_code') and not r.get('double_sided') and not r.get('back_link_id'):
            # Story assets, campaign weaknesses and rewards have player backs.
            back['type'] = '玩家卡背' if r['type_code'] == 'asset' or r.get('subtype_code') == 'weakness' else '遭遇卡背'
        for side in [card, back] if r.get('double_sided') or r.get('back_link_id') else [card]:
            side['name'] = side['name'].replace('<独特>*', '<独特>')
            side.update(footer_copyright='© 2026 FFG', footer_icon_path=FOLDER + '/core_2026.svg')
            suffix = ''
            # Only Your Friend's Room prints a/b on its location faces.
            if code == '12113' or info['kind'] == 'scenario' or r.get('back_link_id'):
                suffix = 'b' if (side is back) != (info['kind']=='location') else 'a'
            side['card_number'] = str(r['position']) + suffix
            if group := r.get('encounter_code'):
                side['encounter_group'] = 'official-encounter-' + group
                n = r['encounter_position']
                # This file represents the first printed copy. Quantity is
                # preserved separately, not typeset as a range in the footer.
                side['encounter_group_number'] = f'{n}/{sizes[group]}'
                hide_location = info['kind'] == 'location' and code not in {'12113', '12174', '12175'}
                if side is back and (info['kind'] in ('agenda', 'act') or hide_location):
                    side['card_number'] = side['encounter_group_number'] = ''
        cards[code] = card
        title = re.sub(r'<[^>]*>|[*/\\?:"<>|]', '', card['name'])
        sub = '玩家卡' if not r.get('encounter_code') else '遭遇卡'
        paths[code] = f'{FOLDER}/{sub}/{code}-{title}.card'
    bind_signatures(cards, paths)
    return cards, paths


def install_icons(work):
    icons = ROOT / 'arkham-app/public/official-icons'
    for kind in ('footer','encounter'):
        for i in json.loads((icons / (kind+'.json')).read_text()):
            if not i['core']:
                continue
            path = work / FOLDER / 'core_2026.svg' if kind == 'footer' else (
                work / 'encounter_groups' / ('official-encounter-' + i['code'] + '.svg'))
            path.parent.mkdir(exist_ok=True, parents=True)
            if path.exists() and path.read_text() != i['svg']:
                raise FileExistsError(path)
            path.write_text(i['svg'])
