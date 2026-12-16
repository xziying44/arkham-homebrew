"""Printed footer exceptions for the expansion rebuild, keyed by physical card.

An ArkhamDB back link does not imply an a/b suffix, and one scan (82017b)
serves five physical cards. Use the parent code and the actual side instead.
"""

_BLANK_STORY_BACK = {
    '52060', '88043',
    *(f'830{n}a' for n in (*range(22, 28), *range(31, 37))),
}
_SHARED_BACK = {f'820{n}' for n in range(17, 22)}
_LETTERED_STORY = {'85021', '85022', '85023', '85024', '88023', '88024'}
_UNNUMBERED_FRONT = {'88025', '88026', '88027'}


def printed_footer(code: str, back: bool) -> dict:
    """Return only the fields differing from the catalog-based footer."""
    if code in _BLANK_STORY_BACK and back:
        # A blank value alone would inherit the workspace's default mark/copyright.
        return dict(card_number='', encounter_group_number='', hide_footer=True)
    if (code in _SHARED_BACK and back) or (code in _UNNUMBERED_FRONT and not back):
        return dict(card_number='', encounter_group_number='')
    # The English scan shows the third copy (21–23) of Innocent Reveler.
    if code == '82021':
        return dict(card_number='21', encounter_group_number='23/55')
    if code in _BLANK_STORY_BACK or code in _SHARED_BACK or code == '09544a':
        return dict(card_number=code[3:5])
    if code in _LETTERED_STORY:
        return dict(card_number=code[3:5] + ('b' if back else 'a'))
    if code == '11688a' and back:
        return dict(encounter_group_number='2/44')
    if code == '87054' and not back:
        return dict(encounter_group_number='67/75')
    return {}
