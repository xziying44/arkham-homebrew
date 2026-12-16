"""Printed Simplified Chinese wording for the five 2026 investigator decks."""

# The cached build catalog and the cards.json fallback have different typos.
# Apply literal substitutions only to the relevant printing and field.
_BACK = {
    '60151': (('与此同时还是抵御', '与此同时还要抵御'),),
    '60251': (('?', '？'),),
    '60351': (('买一张区巴黎', '买一张去巴黎'),),
    '60551': (
        ('自己会理一片牧场', '自己会管理一片牧场'),
        ('只是他的工作', '只是现在他的工作'),
        ('案入当地树林', '深入当地树林'),
        ('一劳永逸也将其捕获', '一劳永逸地将其捕获'),
    ),
}

_RULES = {
    '60173': (('只能在你的回合期间打出', '在你的回合开始时打出'),),
    '60271': (('你本次攻击', '你本次躲避'),),
    '60273': (('你本次攻击得到+2[intellect]。', '你本次攻击得到+2[intellect]并且造成伤害+1。'),),
    '60366': (('你本次攻击', '你本次躲避'),),
    '60372': (
        ('<b>调查([intellect])。</b>', '<b>调查</b>([intellect])。'),
        ('本次检定将', '本次调查将'),
    ),
    '60378': (('本次攻击将', '本次检定将'),),
    '60461': (('受到1个行动', '失去1个行动'),),
    '60474': (('[elder_thing]标记。移除', '[elder_thing]标记，移除'),),
    '60475': (('<b>攻击</b>([willpower])', '<b>攻击</b>([combat])'),),
    '60482': (('使用(4充能)', '使用(5充能)'), ('受到1个行动', '失去1个行动')),
    '60558': (('如果你这么做，本次调查你所在地点改为得到隐藏值-2。', ''),),
    '60563': (
        ('躲避该敌人。', ''),
        ('调查附属的地点。', '调查所附属的地点。'),
        ('如果本次检定成功', '如果你检定成功'),
    ),
    '60565': (('在议论结束时', '在一轮结束时'),),
    '60566': (('你本次调查', '你本次攻击'), ('如果你成功，你可以弃掉[守株待兔]', '如果你检定成功，你可以弃掉[守株待兔]')),
    '60567': (('超期所在地点', '朝其所在地点'),),
    '60569': (('返回其所有者的手牌并抽取一张卡牌。', '返回其所有者的手牌。'),),
    '60580': (('[aagility]', '[agility]'), ('伤害+2.本次', '伤害+2。本次')),
}


def correct(row):
    """Return a copy matching the print scan, leaving source data intact."""
    result = dict(row)
    code = row['code']
    for field, edits in (('text', _RULES), ('back_flavor', _BACK)):
        if code in edits and result.get(field):
            for old, new in edits[code]:
                result[field] = result[field].replace(old, new)
    if code == '60555' and result.get('subname') == 'Seasoned Hunter':
        result['subname'] = '老练猎手'
    # These three scans predate the versioned Grimoire amendments above.
    if code in ('60563', '60566', '60574') and result.get('text'):
        result['text'] = result['text'].removesuffix('<i>(Grimoire v1.1)</i>')
    return result
