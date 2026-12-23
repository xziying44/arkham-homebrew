"""《狼人诅咒》POD 81001–81036 的本地校订与双面映射。

对照本地英文印刷面复核，中文以 arkham.build 记录为底稿。以下校订均为
工作译文，不声明官方译名。保留 real_* 以便复查，原卡库及扫描件不变。
运行 python -m localizer.rougarou 可复核编号、连接、卡背、场景条件。
"""
import re



# 首字符为左上角标记，其余为印刷顺序。河畔为褐扭，不是浅褐水滴。
# 每区两张未揭示面使用同一幅画，署名与已揭示面不同。
LOCATIONS = {
    7: 'sxtgf', 8: 'xsx', 9: 'xsx',
    10: 'tqsgf', 11: 'qtq', 12: 'qtq',
    13: 'gmstf', 14: 'mgm', 15: 'mgm',
    16: 'fzstg', 17: 'zfz', 18: 'zfz',
}
BACK_ARTISTS = {
    'x': 'Antonio José Manzanedo', 'q': 'James Ives',
    'm': 'Preston Stone', 'z': 'Anthony Devine',
}
SIZES = {'bayou': 39, 'rougarou': 18}
PLAYER_BACKS = {19, 20, 21, 29, 30}

# 第二张密谋背面仅洗回 On the Prowl，中文库误抄了第一张的效果。
MOVE = '找出线索最少的一个非[[河口]]地点。移动狼人(每次一个地点)，直到它进入该地点。'


def _agenda(stage):
    shuffle = '将遭遇弃牌堆洗入遭遇牌库。' if stage == 2 else '将遭遇弃牌堆中所有的“觅食”洗入遭遇牌库。'
    return (f'{shuffle}\n如果狼人在场，{MOVE}\n'
            f'如果狼人不在场，推进到密谋{stage}a后，在该密谋上放置1个毁灭标记。')


# 81004b、81005b 原库的 back_text 又收录了一份 back_flavor。
# 只保留一次引文。81005b 的狼人直接放置入场，非生成。
WORKING_TRANSLATIONS = {
    2: dict(back_name='乌云蔽日', back_text=_agenda(2)),
    3: dict(name='狼人饱餐', back_text=_agenda(3),
            flavor='河口正在大快朵颐。树林那头传来皮肉撕裂声和利齿咬合声，细雨在水面激起涟漪。你分辨不出声音究竟来自何处。也许这就是河口本身发出的骇人声响。'),
    4: dict(back_name='诅咒缠身', back_flavor='一声尖叫响彻河口，随即传来受诅咒的狼人阴森的嚎叫。你确信那头野兽又尝到了鲜血的滋味。',
            back_text='<hr><b>持有“狼人诅咒”弱点的调查员大声读出以下内容：</b>\n'
                      '<blockquote><i>你感到有什么正从手上滴落，低头一看，指关节竟已皮开肉绽。身旁一棵树的树皮被砸得粉碎，正往下滴血。你意识到那是自己的血，因失败而生的怒火渐渐消退。</i></blockquote>\n'
                      '<b>(→结局1)</b>\n<hr><b>如果没有调查员获得“狼人诅咒”：</b>\n<b>(→结局1)</b>'),
    5: dict(name='寻找埃斯普利女士',
            flavor='据联络人所说，埃斯普利女士是一位隐居河口深处的巫毒女祭司。大多数人都避开她那间孤零零的小屋。毕竟，早在近来这一连串残杀案发生之前，河口就已危机四伏。',
            text='<b>目标</b> - 只有位于[[河口]]地点的调查员才能共同花费所需数量的线索来推进。',
            back_flavor='你费尽周折，终于透过迷雾看见了埃斯普利女士破败的小屋。她向你问好，对你的闯入毫不意外。她说，狼人本是人类，受名为“莎布·尼古拉丝”的存在诅咒，化为巨狼。她相信自己能解除河口的诅咒，前提是先消灭这头怪物。',
            back_text='将放在一旁的埃斯普利女士放置入场，位于一个[[河口]]地点。将放在一旁的所有地点放置入场。将放在一旁的敌人“狼人”放置入场，位于任意一个非[[河口]]地点。将遭遇弃牌堆和“狼人诅咒”遭遇组中的所有遭遇卡洗入遭遇牌库。\n'
                      '<hr><b>调查员队长大声读出以下内容：</b>\n'
                      '<blockquote><i>离开埃斯普利女士的小屋时，一阵剧烈的恶心袭来，你双膝跪地。</i></blockquote>\n'
                      '调查员队长将放在一旁的“狼人诅咒”弱点放置入场，置于其威胁区域。'),
    6: dict(text='<b>强制</b> - 狼人离开一个地点后：从供应堆拿取1个线索放在该地点。\n'
                 '<b>目标</b> - <i>“我们必须消灭这头野兽！”</i>如果狼人被击败：<b>(→结局2)</b>\n'
                 '<b>目标</b> - <i>“也许还有别的办法……”</i>与狼人交战的调查员可以选择推进。(每阶段限一次。)',
            back_text='如果满足以下全部条件，前往<b>(→结局3)</b>。否则，将本场景翻回a面。\n'
                      '- <i>“我们必须更了解诅咒！”</i>调查员必须合计拥有4[per_investigator]个线索。\n'
                      '- <i>“我们必须困住它！”</i>必须有一张[[陷阱]]卡牌附属到狼人。\n'
                      '- <i>“我们必须保护自己！”</i>狼人上必须有至少1[per_investigator]点伤害。\n'
                      '- <i>“我们必须让它平静下来！”</i>调查员必须“找到一块古代的约束之石”或“找到一个奇怪的玩偶”。'),
    7: dict(text='[action]：受到1点伤害。你在本回合进行的下一次技能检定中得到+2技能值。\n<b>强制</b> - 当你离开诅咒河岸时：选择并弃掉手中1张技能卡。'),
    8: dict(text='[action]：检定[agility](7)，尝试闯入附近的温室一探究竟。如果你检定成功，记住调查员“找到一个奇怪的玩偶”。'),
    10: dict(text='你位于盐水滩时，不能打出支援卡。\n[action]从手牌或场上弃掉2张支援卡：检定[agility](3)，涉过漆黑的水域，捡回一张废弃的渔网。如果你检定成功，获得放在一旁的渔网支援卡的控制权。'),
    11: dict(illustrator='Preston Stone', text='<b>强制</b> - 当你在奥杜邦公园躲避一个敌人时：随机弃掉1张手牌。'),
    13: dict(text='<b>强制</b> - 当你离开遗忘湿地时：失去2资源。'),
    14: dict(text='你位于猎手居所时，不能获得资源。\n[action]花费5资源：检定[intellect](3)，说服老猎人把最后一个捕熊陷阱卖给你。如果你检定成功，获得放在一旁的捕熊陷阱支援卡的控制权。'),
    16: dict(text='你位于邪秽沼泽时，不能治愈或取消恐惧。\n[action]受到至多3点恐惧：检定[willpower](7)，搜查这片埋骨地。作为本能力的费用，你每受到1点恐惧，本次检定就得到+1[willpower]。如果你检定成功，记住调查员“找到一块古代的约束之石”。'),
    17: dict(text='<b>强制</b> - 你在仪式场地结束自己的回合后：抽取1张卡牌并受到1点恐惧。'),
    18: dict(text='[action]花费2资源：治愈2点恐惧。(每场游戏仅限一次)'),
    19: dict(subname='危险的巫毒法师', text='[action]横置埃斯普利女士并对她造成1点恐惧：治愈2点伤害或获得2资源。与埃斯普利女士位于同一地点的任意一位调查员都可以触发本能力。'),
    20: dict(text='[fast]：将捕熊陷阱附属到你所在地点。\n<b>强制</b> - 狼人进入所附属的地点后：将捕熊陷阱附属到狼人。\n所附属的敌人得到-1攻击和-1躲避。'),
    21: dict(text='[fast]如果狼人处于横置状态且位于你所在地点：将渔网附属到狼人。\n所附属的敌人失去反击。'),
    22: dict(text='<b>猎物</b> - [agility]最低。\n沼泽短吻鳄位于[[河口]]地点时，得到+2攻击和+2躲避。'),
    23: dict(text='<b>生成</b> - 任意一个[[河口]]地点。\n沼泽魔蛭不能被躲避。\n<b>强制</b> - 当沼泽魔蛭进入一个非[[河口]]地点时：将其弃掉。'),
    24: dict(text='<b>显现</b> - 检定[willpower](3)。如果你检定失败，每低于难度1点，受到1点伤害。如果你位于[[河口]]地点，你不能向本次技能检定投入卡牌。'),
    25: dict(text='<b>显现</b> - 附属到一个[[河口]]地点。每个地点仅限1张。\n在所附属的地点进行的每次技能检定难度+1。\n[action]：检定[intellect](2)，阻断迷雾的源头。如果你检定成功，弃掉鬼灵迷雾。'),
    26: dict(text='<b>显现</b> - 检定[agility](3)。如果你检定失败，将拖入水底放到你的威胁区域。\n<b>强制</b> - 当你离开当前地点时：受到2点伤害并弃掉拖入水底。\n<b>强制</b> - 在你的回合结束时：检定[agility](3)。如果你检定成功，弃掉拖入水底。'),
    27: dict(text='<b>显现</b> - 检定[willpower](3)。如果你检定失败，每低于难度1点，受到1点恐惧。如果你位于[[河口]]地点，你不能向本次技能检定投入卡牌。'),
    28: dict(text='冷漠。反击。\n作为一位调查员与狼人交战的额外费用，调查员必须共同花费1个线索(如果有3或4位调查员，改为2个线索)。\n<b>强制</b> - 狼人在同一阶段内受到1[per_investigator]点伤害后：找出距离所有调查员最远的地点。移动狼人(每次一个地点)，直到它进入该地点。'),
    29: dict(text='<b>显现</b> - 将狼人诅咒放置入场，位于你的威胁区域。\n<b>强制</b> - 在你的回合结束时，如果你本回合没有造成过伤害：受到1点恐惧。'),
    30: dict(text='快速。\n将你的基础[willpower]和[intellect]设为2。\n将你的基础[combat]和[agility]设为5。\n[action]横置兽性变化：<b>攻击</b>。你本次攻击造成+1伤害。'),
    31: dict(text='<b>生成</b> - 任意一个非[[河口]]地点。\n<b>猎物</b> - 剩余生命值最低。\n猎手。\n<b>强制</b> - 当粘液蠕虫进入一个地点时：该地点的每位调查员受到1点恐惧。'),
    32: dict(text='<b>生成</b> - 任意一个[[河口]]地点。\n猎手。'),
    33: dict(text='<b>生成</b> - 任意一个[[河口]]地点。\n<b>强制</b> - 当1个或更多线索被放到黑山羊幼崽宿主所在地点时：将这些线索改为放到黑山羊幼崽宿主上。\n<b>强制</b> - 当黑山羊幼崽宿主被击败时：将其上的所有线索移动到其所在地点。'),
    34: dict(text='涌动。\n<b>显现</b> - ' + MOVE),
    35: dict(text='<b>显现</b> - 狼人立即对其所在地点和每个连接地点的每位调查员各发动一次攻击。如果狼人没有因本效果发动攻击，在当前密谋上放置1个毁灭标记。'),
    36: dict(text='<b>显现</b> - 附属到狼人。\n狼人得到+1攻击、+1伤害和+1恐惧，且不能被躲避。\n<b>强制</b> - 狼人受到伤害后：弃掉无尽嗜血。'),
}

FLAVOR = {
    2: '次日抵达新奥尔良，你便向当地人打听近日发生的几桩命案。果然，大多数人都知之甚少。好在几名目击者的描述颇为一致：那怪物身形矫健，肌肉发达，双臂细长，长着一张狼脸。总算有了点眉目。可要弄清那“诅咒”的传闻究竟有几分可信，你还得亲自去见见埃斯普利女士。',
    4: '一缕缕黏液从泥沼中探出，爬过树根，朝路过的你伸来。空气湿热，几乎令人窒息。你觉得自己正在下沉，沉入河口深处，沉入黑压压的天幕和腥臭的浓雾之下……',
    6: '狼人就藏在这片辽阔的河口。你必须追踪它，消灭它，免得自己也被野兽的诅咒吞噬。',
    8: '你循着一路的血迹和碎肉来到这里。恐怕这座花园没那么简单。',
    9: '这片荒芜的沼泽才刚有人定居。可有些邪恶早已根深蒂固，难以拔除。',
    11: '寒风吹得树叶沙沙作响，打破了公园的寂静。这里空无一人，静得出奇，仿佛连你也不该出现在这里。',
    15: '扭曲的枝条上结满了形状古怪的浆果。看上去真是美味……',
    17: '越往河口深处走，眼前的景象就越发阴森可怖。这里正是施展黑魔法、举行邪教仪式的地方。',
    18: '几百年前就有人在这里垒起了这些石堆。至于用意何在，谁也说不清。',
    22: '早在诅咒降临之前，它们就已是顶尖的掠食者。',
    27: '泥潭深处潜藏的危险，远超你的想象。',
    29: '你的胃一阵痉挛，第一次尝到了那种可怕的饥饿滋味。',
    32: '一阵剧烈的扑腾声伴着回荡不绝的咆哮，令你遍体生寒。',
    34: '一声凄厉的长嚎刺痛了你的耳膜。狼人出动了……',
    35: '饥饿驱使着它。它只在乎下一顿吃什么。',
}
BACK_FLAVOR = {
    2: '搜寻途中，暴风雨骤然袭来。乌云密布，空气又湿又闷。你想起最近的命案无一例外都发生在深夜，都借着乌云的掩护。你不禁打了个寒战。万一下一个就是你呢？',
    3: '一声惊雷划破长空，震得你痛苦地打了个趔趄。你眼前发花，胃里一阵翻腾。一匹孤狼仰天长啸，仿佛在回应雷鸣，啸声在河口久久回荡。你从泥地里挣扎着爬起来，辨明方向，却始终无法摆脱一个念头：时间不多了。',
    6: '想和这头怪物交谈可不容易。每次被逼到绝境，它就像野兽一样怒吼着扑上来。即使它尚存一丝人性，也早已深埋在诅咒带来的狂怒与嗜血欲望之下。',
    7: '你在河口跋涉，头顶的乌云仿佛一直在静静地注视着你。云团在夜空中翻涌，遮住了星光。',
    8: '夜已深，城里却正热闹。爵士乐俱乐部和地下酒吧里人声鼎沸。可你的心思在别处……',
    10: '死鱼的腥臭味扑鼻而来。你不由得屏住呼吸，蹚过这片令人作呕的浅滩。',
    11: '夜已经很深了，码头工人还在忙碌。钟声和吆喝声在栈桥间回荡。',
    13: '望着眼前交织成网的藤蔓和漆黑的沼水，你的心沉了下去。你多想回到舒适的家里，却只能硬着头皮继续往前走。',
    14: '你在浓雾和密不透风的杂草间穿行了几个小时，衣服早已紧贴着皮肤。你又拍死了一只蚊子。这恐怕已经是第一千只了。',
    16: '你艰难地跋涉在恶臭的沼泽里，腐烂的气味扑面而来。真难想象，在这满是腐物的污水中，竟还有生物能活下来。',
    17: '咿呀！咿呀！莎布·尼古拉丝！\n愿群魔自此飞出，\n世界是你的猎物，你对鲜血的渴望永无止境……',
}


# Single-card import also works in Docker, without OpenCC or the review dataset.
SINGLE_FACES = {
    19: ('埃斯普利女士', '盟友. 法师'),
    20: ('捕熊陷阱', '陷阱'),
    21: ('渔网', '陷阱'),
    22: ('沼泽短吻鳄', '生物'),
    23: ('沼泽魔蛭', '生物'),
    24: ('诅咒沼泽', '危险'),
    25: ('鬼灵迷雾', '危险'),
    26: ('拖入水底', '危险'),
    27: ('水面涟漪', '恐怖'),
    28: ('狼人', '怪物. 生物. 精英'),
    29: ('狼人诅咒', '诅咒'),
    30: ('兽性变化', '才能'),
    31: ('粘液蠕虫', '怪物. 蠕虫'),
    32: ('沼泽古革巨人', '怪物. 古革巨人'),
    33: ('黑山羊幼崽宿主', '怪物. 黑山羊幼崽'),
    34: ('觅食', ''),
    35: ('河口野兽', ''),
    36: ('无尽嗜血', ''),
}


def single_face(row):
    """Apply the same zh wording when opening a supported single face."""
    number = int(row['code']) - 81000
    if number not in SINGLE_FACES:
        return row
    name, traits = SINGLE_FACES[number]
    result = dict(row, name=name, traits=traits, **WORKING_TRANSLATIONS[number])
    if number == 28:
        result['subname'] = '受诅咒者'
    if number in FLAVOR:
        result['flavor'] = FLAVOR[number]
    return result


def prepare_deck():
    """Return this pack only, keyed by stable arkham.build code."""
    from .rebuild_catalog import read_catalog, simplified
    deck = simplified({k: r for k, r in read_catalog().items() if r.get('pack_code') == 'cotr'})
    if set(deck) != {str(81000 + n) for n in range(1, 37)}:
        raise ValueError('狼人诅咒卡库编号不完整，预期 81001–81036')
    for code, row in deck.items():
        number = row['position']
        if int(code) != 81000 + number:
            raise ValueError(f'{code} 编号和印刷位置不符')
        row.update(WORKING_TRANSLATIONS.get(number, {}))
        if number == 1:
            for key in ('text', 'back_text'):
                row[key] = (row[key].replace('。（如果你位于', '(如果你位于')
                            .replace('。）', ')。').replace('再揭示一个混乱标记，如果你失败', '再揭示一个混乱标记。如果你检定失败'))
        if number in (9, 12):
            row['text'] = ('你位于马里尼近郊时，你打出的每张支援卡费用-1。\n' if number == 12 else '') + (
                '[action]：<b>撤退</b>。<i>“我们抓不住那头野兽！”</i>你逃到了安全的地方，任由野兽四处游荡。')
        if number in FLAVOR:
            row['flavor'] = FLAVOR[number]
        shared = number - 1 if number in (9, 12, 15, 18) else number
        if shared in BACK_FLAVOR:
            row['back_flavor'] = BACK_FLAVOR[shared]
        for field in ('text', 'flavor', 'back_text', 'back_flavor'):
            if not row.get(field):
                continue
            text = row[field].replace(' – ', ' - ')
            row[field] = re.sub(r'\n\s*', '\n', text.strip())
    return deck


def make_rougarou(row, deck):
    """Return editable front and back. Art and collection SVG are bound at export."""
    from .missing_campaign import MARKS, make_campaign
    card = make_campaign(row, deck)
    number = row['position']
    group = row['encounter_code']
    if number in PLAYER_BACKS:
        card['back']['type'] = '玩家卡背'
    for reverse, side in enumerate((card, card['back'])):
        if reverse and not row.get('double_sided'):
            continue
        side.update(encounter_group='official-encounter-' + group,
                    footer_copyright='© 2016 FFG',
                    card_number=str(number),
                    encounter_group_number=f"{row['encounter_position']}/{SIZES[group]}")
        if number == 1:
            side['card_number'] += 'b' if reverse else 'a'
        elif reverse:
            side['card_number'] = side['encounter_group_number'] = ''
        if number in LOCATIONS:
            seq = LOCATIONS[number]
            side['location_icon'] = MARKS[seq[0]]
            side['location_link'] = [MARKS[c] for c in seq[1:]]
            if reverse and seq[0] in BACK_ARTISTS:
                side['illustrator'] = BACK_ARTISTS[seq[0]]
    return card


def verify():
    """Check physical copies, printed fronts/backs and cross-card requirements."""
    deck = prepare_deck()
    cards = {r['position']: make_rougarou(r, deck) for r in deck.values()}
    count = dict.fromkeys(SIZES, 0)
    for n, card in sorted(cards.items()):
        back = card['back']
        group = 'bayou' if n < 28 else 'rougarou'
        assert card['encounter_group_number'] == f'{count[group]+1}/{SIZES[group]}', n
        assert card['card_number'] == ('1a' if n == 1 else str(n)), n
        count[group] += card['quantity']
        if n > 18:
            assert back['type'] == ('玩家卡背' if n in (19, 20, 21, 29, 30) else '遭遇卡背'), n
        else:
            assert back['type'] == card['type'] and back['name'], n
            assert back['card_number'] == ('1b' if n == 1 else ''), n
            assert back['encounter_group_number'] == ('1/39' if n == 1 else ''), n
        for side in (card, back) if n <= 18 else (card,):
            assert side['encounter_group'] == 'official-encounter-' + group, n
            assert side['footer_copyright'] == '© 2016 FFG', n
            assert n == 1 or side['illustrator'], n
            assert not re.search(r'叠加|丢弃|消耗|回和|猎人小屋|失落沼泽|隊長', side['body']), n
        if n in LOCATIONS:
            assert card['location_type'] == '已揭示' and back['location_type'] == '未揭示', n
            assert back['location_icon'] == card['location_icon'], n
            assert back['location_link'] == card['location_link'], n
            assert card['clues'] == ('1<调查员>' if n in (9, 11, 15, 17) else '0'), n
            for link in card['location_link']:
                assert any(cards[i]['location_icon'] == link and
                           card['location_icon'] in cards[i]['location_link']
                           for i in LOCATIONS if i != n), (n, link)
    assert count == SIZES
    for side in (cards[1], cards[1]['back']):
        assert side['scenario_type'] == 0
        assert set(side['scenario_card']) == {'skull', 'cultist', 'tablet', 'elder_thing'}
    for n in (8, 11, 14, 17):
        assert cards[n]['back'] == cards[n + 1]['back'], n
    assert '受到1点伤害。' in cards[7]['body']
    assert cards[34]['name'] in cards[3]['back']['body']
    assert cards[34]['name'] not in cards[2]['back']['body']
    assert cards[5]['back']['body'].count('<flavor ') == 1
    assert cards[6]['back']['body'].count('<bul>') == 4
    assert cards[6]['back']['body'].count('<调查员人数>') == 2
    for n, phrase in ((8, '找到一个奇怪的玩偶'), (16, '找到一块古代的约束之石')):
        assert phrase in cards[n]['body'] and phrase in cards[6]['back']['body']
    assert cards[28]['enemy_health'] == '5<调查员>'
    assert cards[29]['weakness_type'] == '弱点'
    print('狼人诅咒 36 个编号，54 个印刷面，57 张实体牌，校验通过。')


if __name__ == '__main__':
    verify()
