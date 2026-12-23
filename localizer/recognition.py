"""Offline full-card recognition. Reference images are indexed locally, never sent to a provider."""
import argparse
import io
import json
import re
import shutil
import subprocess
from contextlib import nullcontext
import unicodedata
from functools import lru_cache
from pathlib import Path
from .seasons import chapter_two_deck

import numpy as np
from PIL import Image, ImageOps

KINDS = ('investigator', 'asset', 'event', 'skill', 'enemy', 'treachery')
FACTIONS = ('guardian', 'seeker', 'rogue', 'mystic', 'survivor', 'neutral', 'mythos', 'weakness', 'multiclass')
LANGUAGES = {'en': 'eng', 'zh': 'chi_sim', 'zh-CHT': 'chi_tra', 'de': 'deu',
             'fr': 'fra', 'it': 'ita', 'pl': 'pol', 'es': 'spa', 'ja': 'jpn', 'ru': 'rus'}
MAX_FILE = 16 * 1024 * 1024


def read_image(data):
    if not data or len(data) > MAX_FILE:
        raise ValueError('请上传 16 MB 以内的整张卡牌正面')
    try:
        with Image.open(io.BytesIO(data), formats=['JPEG', 'WEBP', 'PNG', 'AVIF']) as src:
            w, h = src.size
            if min(w, h) < 230 or w*h > 24000000 or not 1.25 <= max(w, h)/min(w, h) <= 1.62:
                raise ValueError('请裁去背景，仅保留完整正面，短边至少 230 像素，最多 2400 万像素')
            return ImageOps.exif_transpose(src).convert('RGB')
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError('无法读取卡图，请使用 PNG、JPEG、WebP 或 AVIF') from exc


@lru_cache(maxsize=2)
def _records(path, stamp):
    records = json.loads(path.read_text(encoding='utf-8-sig'))
    return {r['code']: r for r in records if isinstance(r, dict) and r.get('type_code') in KINDS
            and isinstance(r.get('code'), str) and re.fullmatch('[a-zA-Z0-9_-]{1,48}', r['code'])}


def catalog(root, workspace=None):
    records = {}
    for base in (root, workspace):
        if base:
            path = Path(base) / 'cards.json'
            if path.is_file() and not path.is_symlink():
                records.update(_records(path, path.stat().st_mtime_ns))
    return records


def layout(record):
    kind = record['type_code']
    faction = record.get('faction_code') or 'neutral'
    if record.get('subtype_code') in ('weakness', 'basicweakness', 'basic_weakness'):
        faction = 'weakness'
    elif record.get('faction2_code') and kind in ('asset', 'event'):
        faction = 'multiclass'
    second = record.get('pack_code') in ('core_2026', 'potd') or record['code'].startswith(('12', '13')) or chapter_two_deck(record)
    season = '2.0' if second else '1.0'
    return dict(kind=kind, faction=faction, season=season)


def fingerprint(image):
    # Compare coarse colour and composition so small changes in text and image size are tolerated.
    return np.asarray(image.convert('RGB').resize((12, 16), Image.Resampling.BOX), dtype=np.uint8)


def build_index(root, folders):
    records = catalog(root)
    index = {}
    for folder in folders:
        for path in sorted(folder.iterdir()):
            if path.stem not in records or path.suffix.lower() not in ('.webp', '.avif', '.jpg', '.png'):
                continue
            try:
                with Image.open(path) as image:
                    if (image.width > image.height) == (records[path.stem]['type_code'] == 'investigator'):
                        index[path.stem] = fingerprint(image)
            except OSError:
                continue
    if not index:
        raise ValueError('未找到可匹配 cards.json 的图片')
    (root / 'localizer').mkdir(exist_ok=True, parents=True)
    np.savez_compressed(root / 'localizer' / 'card-index.npz', codes=list(index), features=list(index.values()))
    print(len(index), 'reference cards indexed')


@lru_cache(maxsize=1)
def _index(path, stamp):
    with np.load(path, allow_pickle=False) as data:
        return data['codes'].tolist(), data['features'].astype(np.int16)


def nearest(root, image, records):
    path = root / 'localizer' / 'card-index.npz'
    if not path.is_file():
        return None, None
    codes, features = _index(path, path.stat().st_mtime_ns)
    distances = np.abs(features - fingerprint(image)).mean(axis=(1, 2, 3))
    order = [i for i in distances.argsort() if codes[i] in records and
             (records[codes[i]]['type_code'] == 'investigator') == (image.width > image.height)]
    if not order:
        return None, None
    best = distances[order[0]]
    # Reject ambiguous reprints unless the image is effectively identical.
    sure = best < 2 or best < 19 and (len(order) == 1 or best < distances[order[1]] * .8)
    return codes[order[0]] if sure else None, codes[order[0]]


def normalized(text):
    return ''.join(x for x in unicodedata.normalize('NFKD', text or '').casefold() if x.isalnum())


def by_title(title, records):
    key = normalized(title)
    if len(key) < 2:
        return None
    matches = [code for code, record in records.items()
               if key in (normalized(record.get('name')), normalized(record.get('real_name')))]
    return matches[0] if len(matches) == 1 else None


# Fractions of the untrimmed card face. Isolate the title and rules from the illustration.
REGIONS = {
    'investigator': ((.10, .008, .51, .101), (.577, .196, .973, .80)),
    'asset': ((.19, .012, .83, .083), (.052, .59, .948, .91)),
    'skill': ((.17, .01, .84, .083), (.06, .59, .94, .92)),
    'event': ((.115, .56, .885, .635), (.065, .63, .935, .927)),
    'treachery': ((.09, .56, .91, .63), (.066, .642, .934, .93)),
    'enemy': ((.105, .002, .895, .067), (.063, .19, .937, .505)),
}


def recognize(root, image, kind, lang, season=None):
    if lang not in LANGUAGES or kind not in KINDS:
        raise ValueError('不支持的识别语言或卡型')
    try:
        import tesserocr
    except ImportError:
        tesserocr = None
        if not shutil.which('tesseract'):
            raise ValueError('请安装 tesserocr 或 Tesseract 后再进行文字识别')
    folder = root / 'localizer' / 'tessdata'
    if not (folder / (LANGUAGES[lang] + '.traineddata')).is_file():
        raise ValueError('缺少对应语言的 OCR 模型，请运行 python -m localizer.setup_models')
    engine = tesserocr.PyTessBaseAPI(path=str(folder), lang=LANGUAGES[lang]) if tesserocr else nullcontext()
    with engine as api:
        def read(box, mode):
            part = image.crop(tuple(round(a*b) for a,b in zip(box, image.size*2)))
            scale = min(2400 / part.width, max(1, 1300 / part.width))
            part = ImageOps.autocontrast(part.convert('L'), cutoff=2)
            part = part.resize((int(part.width*scale), int(part.height*scale)), Image.Resampling.LANCZOS)
            if api is None:
                buf = io.BytesIO()
                part.save(buf, format='PNG')
                try:
                    result = subprocess.run(
                        ['tesseract', 'stdin', 'stdout', '--tessdata-dir', str(folder),
                         '-l', LANGUAGES[lang], '--psm', str(mode)],
                        input=buf.getvalue(), capture_output=True, check=True, timeout=30)
                except (OSError, subprocess.SubprocessError) as exc:
                    raise ValueError('Tesseract 识别失败，请检查语言模型或卡图') from exc
                return result.stdout.decode('utf-8').strip()
            api.SetPageSegMode(mode)
            api.SetImage(part)
            return api.GetUTF8Text().strip()
        # Tesseract page segmentation modes shared by the Python and CLI backends.
        single_line, sparse_text, single_block = 7, 11, 6
        title, rules = REGIONS[kind]
        if kind == 'event' and lang in ('zh', 'zh-CHT'):
            # Exclude the upper and lower borders around the printed title.
            # Older 739×1046 exports lost three bottom rows, not title height.
            scale = 1049 / 1046 if image.size == (739, 1046) else 1
            title = (.115, .568 * scale, .885, .620 * scale)
        trait_line = ''
        if kind == 'skill' and lang in ('ja', 'ru'):
            # Read the centered trait line separately so the frame and artwork do
            # not become traits. Keep the wide second-edition rules area.
            title = (.18, .026, .86, .074)
            trait_line = read((.10, .66, .90, .701), single_line)
            rules = (.035 if season == '2.0' else .10, .701, .915, .934)
        name = read(title, single_line).strip('☆★*◆· _«»<>:|')
        if not normalized(name):
            name = read(title, sparse_text).strip('☆★*◆· _«»<>:|')
        if lang in ('zh', 'zh-CHT'):
            name = re.sub(r'(?<=[一-鿿]) +(?=[一-鿿])', '', name)
        lines = [s.strip() for s in read(rules, single_block).splitlines() if s.strip()]
    traits = []
    if trait_line:
        lines.insert(0, trait_line.strip(' |'))
    if lang == 'ja' and trait_line and re.fullmatch(r'[\w・ ]{1,18}(?:、[\w・ ]{1,18})*', lines[0]):
        traits = [s.strip() for s in lines.pop(0).split('、')]
    elif lang != 'ja' and lines and len(lines[0]) < 55 and re.fullmatch(r'[\w .。·’\-]+[.。]', lines[0]):
        parts = [s.strip() for s in re.split('[.。]', lines[0]) if s.strip()]
        if parts and all(len(x.split()) <= 2 for x in parts):
            traits = parts
            lines.pop(0)
    return dict(name=name, body='\n'.join(lines), traits=traits, language=lang, subtitle='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, default=Path('data'))
    parser.add_argument('folders', type=Path, nargs='+')
    args = parser.parse_args()
    build_index(args.config, args.folders)
