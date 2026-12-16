"""Mandatory Grimoire changes for player cards, applied before optional Taboo."""

# Original and amended phrases in the two imported languages. Keep changes
# attached to the printing code, not the title (other levels may share it).
_TEXT = {
    '12001': (
        ('。对你所在地点', '。你可以对你所在地点'),
        ('Deal 1 damage', 'You may deal 1 damage'),
    ),
    '12020': (
        ('如果被攻击的敌人', '如果你检定成功且被攻击的敌人'),
        ('If the attacked', 'If you succeed and the attacked'),
    ),
    '12082': (
        ('改为你本次技能检定成功。', '改为你本次技能检定成功且等于难度。'),
        ('skill test instead.', 'skill test by 0 instead.'),
    ),
    '60563': (
        ('。你本次调查得到', '。调查所附属的地点。你本次调查得到'),
        ('. You get +1 skill value', '. Investigate attached location. You get +1 skill value'),
    ),
    '60565': (
        ('<反应>在一轮结束时，每位本地点的调查员', '【强制】-一轮结束时：本地点的每位调查员'),
        ('<反应> When the round ends,', '【Forced】 - When the round ends:'),
    ),
    '60566': (
        ('你可以弃掉[守株待兔]', '如果你检定成功，你可以弃掉[守株待兔]'),
        ('You may discard Lie in Wait', 'If you succeed, you may discard Lie in Wait'),
    ),
    '60574': (
        ('使用(3补给)。', '使用(3补给)。如果[猎人直觉]上没有补给，将其弃掉。'),
        ('Uses (3 supplies).', "Uses (3 supplies). If there are no supplies on Hunter's Instinct, discard it."),
    ),
}
TEXT_CODES = frozenset(_TEXT)
BASE_CODES = tuple(sorted((*TEXT_CODES, '60178')))


def apply_base(code, card, lang):
    """Update one converted language in place, including already corrected imports."""
    if lang not in ('zh', 'en'):
        return
    if code == '60178':
        icons = card.setdefault('submit_icon', [])
        if '狂野' not in icons:
            card['submit_icon'] = [*icons, '狂野']
    elif code in TEXT_CODES:
        zh, en = _TEXT[code]
        before, after = zh if lang == 'zh' else en
        text = card.get('body') or ''
        if before in text and after not in text:
            card['body'] = text.replace(before, after, 1)
            card.pop('print_layout', None)
