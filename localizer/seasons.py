"""Chapter 2 investigator decks share prefixes with first-season starter decks."""

PACKS = ('tom', 'car', 'and', 'mar', 'mig')
LAST = {601: 82, 602: 82, 603: 84, 604: 83, 605: 82}


def chapter_two_deck(record):
    if pack := record.get('pack_code'):
        return pack in PACKS
    code = str(record.get('code') or '').removesuffix('b')
    if len(code) != 5 or not code.isdecimal():
        return False
    prefix, number = divmod(int(code), 100)
    return 51 <= number <= LAST.get(prefix, 0)
