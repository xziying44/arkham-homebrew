"""Import the Tencent BB08J2 CSV and compare both local catalogs, without editing cards."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from .card_library import DATA, LIB, ROOT, read

URL = 'https://docs.qq.com/sheet/DQm9kd0ZUZ05vcEJB?tab=BB08J2'
CODE = re.compile(r'(?<!\d)(\d{4,5})([ab]|-t)?(?:[-–](\d{4,5}))?(?!\d)')
FIELDS = ('name', 'subname', 'text', 'flavor', 'traits', 'back_name', 'back_subname',
          'back_text', 'back_flavor', 'back_traits', 'customization_text', 'customization_change')
PAIR = re.compile(r'[“"]([^”"\n]+)[”"]\s*(?:应为|改为|已更正为|应改为)\s*[“"]([^”"\n]+)[”"]')


def codes(label):
    result = []
    for match in CODE.finditer(label.lower()):
        start, face, stop = match.groups()
        if stop:
            if face or not 0 <= int(stop) - int(start) <= 999:
                raise ValueError(label)
            result.extend(f'{value:05}' for value in range(int(start), int(stop)+1))
        else:
            result.append(start.zfill(5) + (face or ''))
    return list(dict.fromkeys(result))


def load_sheet(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        rows = csv.reader(source)
        if next(rows)[:3] != ['卡牌编号', '勘误类型', '勘误内容']:
            raise ValueError('请使用卡牌录入勘误工作表导出的 CSV')
        for index, row in enumerate(rows, 2):
            if not any(cell.strip() for cell in row[:5]):
                continue
            label, kind, issue, entered, complete = (row + ['']*5)[:5]
            yield dict(row=index, label=label, codes=codes(label), category=kind, issue=issue,
                       entered=entered, complete=complete, extra=row[5].strip() if len(row)>5 else '')


def rules(issue):
    pairs = PAIR.findall(issue)
    for old, new in [('没有', '每有'), ('3中', '3种'), ('受到1个行动', '失去1个行动'),
                     ('谈判。。', '谈判。'), ('使用(6资源)', '使用(6秘密)'),
                     ('被击败时，不', '被击败时：不'), ('[intellent]', '[intellect]')]:
        if ((old in issue and new in issue) or
                (old == '谈判。。' and '谈判。</b>。' in issue) or
                (old == '受到1个行动' and '受到一个行动' in issue) or
                (old == '[intellent]' and 'intellect拼写错误' in issue)):
            pairs.append((old, new))
    if '旧印效果修正值后应为句号' in issue:
        pairs.append(('[elder_sign]效果：+1，', '[elder_sign]效果：+1。'))
    return list(dict.fromkeys(pairs))


def check(card, issue):
    if not card:
        return '编号未匹配', ''
    fields = {key: re.sub(r'<[^>]+>', '', str(card.get(key) or '')) for key in FIELDS}
    if not re.search('[一-龥]', ''.join(fields.values())):
        return '缺简中', ''
    observations = []
    for old, new in rules(issue):
        for key, text in fields.items():
            if old in (text.replace(new, '') if old in new else text):
                pos = text.find(old)
                observations.append(f'{key} · {text[max(0, pos-14):pos+len(old)+13]} → {new}')
    if observations:
        return '命中旧词', ' | '.join(observations)
    if '背面特性缺漏' in issue and not fields['back_traits']:
        return '未见背面特性字段', '正面特性：' + fields['traits']
    pairs = rules(issue)
    if pairs and all(any(new in s for s in fields.values()) for _, new in pairs):
        return '见建议用语', ' / '.join(new for _, new in pairs)
    return '待判读', ''


def audit(source, destination, maker, reference):
    rows = list(load_sheet(source))
    destination.mkdir(exist_ok=True, parents=True)
    catalogs = [{r['code']: r for r in read(p)} for p in (maker, reference)]
    meta = dict(url=URL, sheet='卡牌录入勘误', sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    counts = [Counter(), Counter()]
    with (destination / '逐条勘误.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['表格行号', '原卡号', '标准编号', '勘误类型', '原表说明', '录入标记', '完成标记',
                         '制卡器卡名', '制卡器筛查', '制卡器证据', '简中库卡名', '简中库筛查', '简中库证据'])
        for row in rows:
            row['checks'] = {}
            for code in row['codes'] or ['']:
                values = [row['row'], row['label'], code, row['category'], row['issue'],
                          row['entered'], row['complete']]
                row['checks'][code] = {}
                for tag, catalog, count in zip(['maker', 'zh-cn'], catalogs, counts):
                    card = catalog.get(code)
                    state, evidence = check(card, row['issue']) if code else ('通用规则', '')
                    name = card.get('name', '') if card else ''
                    count[state] += 1
                    values.extend([name, state, evidence])
                    row['checks'][code][tag] = dict(name=name, state=state, evidence=evidence)
                writer.writerow(values)
    meta.update(rows=rows, counts=counts)
    (destination / 'BB08J2.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    print(len(rows), len({k for r in rows for k in r['codes']}), counts)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', nargs='?', type=Path, default=DATA / 'errata/BB08J2.csv')
    cli.add_argument('--output', type=Path, default=LIB / '勘误核对')
    cli.add_argument('--maker', type=Path, default=DATA / 'cards.json')
    cli.add_argument('--zh-cn', type=Path, default=ROOT.parent / 'ArkhamHorror/frontend/public/cards_zh-cn.json')
    args = cli.parse_args()
    audit(args.input, args.output, args.maker, args.zh_cn)
