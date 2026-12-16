"""Rebuild the bundled glossary offline with python3 bin/build_glossary.py.

Input: a sibling arkhamdb-json-data checkout (initial revision 3cf5f50e)
and optionally the editor's data/cards.json as a Simplified Chinese fallback.
Only names and paired trait fields are used. No card rules or artwork are copied.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'arkham-app/src/config/glossary.json'
LANGUAGES = {'en': '.', 'zh': 'translations/zh-cn', 'zh-CHT': 'translations/zh', 'pl': 'translations/pl'}

# Some zh-cn packs currently contain Traditional Chinese placeholders (see
# translations/zh-cn/TODO-繁转简.md). Only normalize reviewed whole terms.
SIMPLIFIED = {
    '深淵': '深渊', '攻擊': '攻击', '船隻': '船只', '橋樑': '桥梁',
    '兄弟會': '兄弟会', '開羅': '开罗', '狂歡節': '狂欢节', '賭場': '赌场',
    '團隊': '团队', '犯罪現場': '犯罪现场', '蠕蟲': '蠕虫', '證據': '证据',
    '探險': '探险', '異星': '异星', '未來': '未来', '遊戲': '游戏',
    '廳堂': '厅堂', '未同謀': '未同谋', '無辜': '无辜', '跡象': '迹象',
    '騙局': '骗局', '蒙特利爾': '蒙特利尔', '紐約城': '纽约城', '軟泥': '软泥',
    '軟泥汙染': '软泥污染', '過去': '过去', '情節': '情节', '次元門': '次元门',
    '現在': '现在', '普羅維登斯': '普罗维登斯', '開放區域': '开放区域', '管制區域': '管制区域',
    '科學家': '科学家', '夏塔克鳥': '夏塔克鸟', '職工': '职工', '觸手': '触手',
    '廷達洛斯': '廷达洛斯', '城鎮': '城镇', '不潔': '不洁', '不熟練': '不熟练',
    '賓客': '宾客', '複體': '复体', '障礙': '障碍', '鑰匙': '钥匙',
}

# Taboo labels are distinct from identically spelled traits.
TABOO_KEYWORDS = {
    'Chained': '束缚', 'Unchained': '解缚', 'Mutated': '突变', 'Forbidden': '禁止',
}

# Additional labels from arkham.build frontend/src/locales, kept here so
# regenerating the glossary does not require another checkout.
EXTRA_KEYWORDS = {
    'Fast': ('快速', '快速', 'Szybka'),
    'Permanent': ('永久', '永久', 'Trwała'),
    'Exceptional': ('卓越', '卓越', 'Wyjątkowa'),
    'Myriad': ('无数', '無數', 'Niezliczone'),
    'Exile': ('放逐', '放逐', 'Wygnanie'),
    'Seal': ('封印', '封印', 'Pieczęć'),
    'Unique': ('独特', '獨特', 'Unikatowa'),
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def split_traits(value):
    return [part.strip() for part in re.split(r'[.。]', value or '') if part.strip()]


def collect_votes(votes, english, translated, language):
    original, localized = split_traits(english), split_traits(translated)
    if len(original) != len(localized):
        return  # A missing or extra trait would shift the following translations.
    for term, text in zip(original, localized):
        if language.startswith('zh') and not re.search('[一-鿿]', text):
            continue  # Some untranslated rows contain the English original.
        if language == 'zh':
            text = SIMPLIFIED.get(text, text)
        votes[term][text] += 1


def preferred(counter):
    choices = counter.most_common(2)
    if not choices or (len(choices) == 2 and choices[0][1] == choices[1][1]):
        return None
    return choices[0][0]


def trait_rows(paths, cards):
    def packs(folder):
        for file in sorted((folder / 'pack').rglob('*.json')):
            yield from read(file)

    english = {row['code']: row for row in packs(paths['en'])}
    if not english:
        raise ValueError(f"No English cards under {paths['en'] / 'pack'}")
    fields = ('traits', 'back_traits')
    terms = {term for row in english.values() for key in fields for term in split_traits(row.get(key))}
    votes = {lang: defaultdict(Counter) for lang in paths if lang != 'en'}
    for lang, candidates in votes.items():
        for row in packs(paths[lang]):
            original = english.get(row['code'], {})
            for key in fields:
                collect_votes(candidates, original.get(key), row.get(key), lang)

    fallback = defaultdict(Counter)
    if cards.is_file():
        for row in read(cards):
            collect_votes(fallback, row.get('real_traits'), row.get('traits'), 'zh')

    for term in sorted(terms):
        ascii_name = unicodedata.normalize('NFKD', term).encode('ascii', 'ignore').decode()
        code = re.sub('[^a-z0-9]+', '-', ascii_name.lower()).strip('-')
        if not code:  # e.g. the placeholder trait "???"
            continue
        texts = {'en': term}
        for lang, candidates in votes.items():
            text = preferred(candidates[term])
            if not text and lang == 'zh':
                text = preferred(fallback[term])
            if text:
                texts[lang] = text
        yield 'trait', code, texts


def label_rows(paths):
    for file, category in (('factions', 'class'), ('subtypes', 'class'), ('types', 'type')):
        labels = defaultdict(dict)
        for lang, folder in paths.items():
            for row in read(folder / (file + '.json')):
                code, name = row['code'], row['name']
                if file == 'subtypes' and code != 'weakness':
                    continue
                if lang != 'en' and name == labels[code].get('en'):
                    continue
                labels[code][lang] = name
        if file == 'factions':
            labels['guardian']['zh'] = '守卫者'  # Match the editor's classSelector.
            labels['multiclass'] = {'en': 'Multiclass', 'zh': '多职阶', 'zh-CHT': '多職階', 'pl': 'Wieloklasowa'}
        for code, texts in labels.items():
            yield category, code, texts

    config = read(ROOT / 'fonts/language_config.json')
    for key in ('prey', 'spawn', 'forced', 'haunted', 'objective', 'patrol', 'revelation'):
        texts = {item['code']: re.sub(r'<[^>]+>', '', item['texts'][key]).strip(' –-')
                 for item in config if item['code'] in paths}
        yield 'keyword', key, texts
    for name, zh in TABOO_KEYWORDS.items():
        yield 'keyword', name.lower(), {'en': name, 'zh': zh}
    for name, (zh, traditional, pl) in EXTRA_KEYWORDS.items():
        yield 'keyword', name.lower(), {'en': name, 'zh': zh, 'zh-CHT': traditional, 'pl': pl}


def build(source, cards):
    paths = {lang: source / folder for lang, folder in LANGUAGES.items()}
    entries = {}
    for category, code, texts in (*label_rows(paths), *trait_rows(paths, cards)):
        key = f'{category}:{code}'
        if key in entries or not re.fullmatch('[a-z0-9][a-z0-9_-]*', code):
            raise ValueError(f'Duplicate or invalid glossary key: {key}')
        entries[key] = {'id': key, 'category': category, 'texts': texts}
    return [entries[key] for key in sorted(entries)]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT.parent / 'arkhamdb-json-data')
    parser.add_argument('--cards', type=Path, default=ROOT / 'data/cards.json')
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    entries = build(args.source, args.cards)
    lines = (json.dumps(row, ensure_ascii=False) for row in entries)
    args.output.write_text('[\n  ' + ',\n  '.join(lines) + '\n]\n', encoding='utf-8')
    print(len(entries), 'entries', dict(Counter(row['category'] for row in entries)))
    print('Coverage', dict(Counter(lang for row in entries for lang in row['texts'])))
