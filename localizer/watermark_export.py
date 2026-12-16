"""Export all reviewed render variants to one code-keyed PNG folder."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from PIL import Image
from bin.watermark import Watermark
from .card_library import LIB, faces


def collect(day):
    result = {}
    for folder, key, card, src in faces():
        if folder.startswith('09-'):  # already marked
            continue
        if day and datetime.fromtimestamp(src.stat().st_mtime, ZoneInfo('Asia/Shanghai')).date().isoformat() != day:
            continue
        suffix = '_Taboo' if folder == '07-魔典1.2/Taboo' else ''
        if key in result and not suffix:
            if sha256(src.read_bytes()).digest() == sha256(result[key][0].read_bytes()).digest():
                continue
            if folder.startswith('08-'):
                suffix = '_高清'
            else:
                raise ValueError(f'Unexpected duplicate: {folder} {key}')
        name = key + suffix
        if name in result:
            raise ValueError(name)
        back = key.endswith('b') and not card.name.startswith(key+'-')
        result[name] = src, back
    return result


def export(dest, options, day=None):
    if dest.exists():
        raise FileExistsError(dest)
    files = collect(day)
    if not files:
        raise ValueError('没有符合日期的卡面')
    mark = Watermark(options)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent, prefix='.mark-') as temp:
        stage = Path(temp) / 'cards'
        stage.mkdir()
        def write(name):
            path, back = files[name]
            with Image.open(path) as im:
                out = mark.apply(im, back)
                if im.mode == 'RGB':
                    out = out.convert('RGB')
                out.save(stage/(name+'.png'), compress_level=3)
            with Image.open(stage/(name+'.png')) as check:
                if check.size != out.size:
                    raise ValueError(name)
                check.verify()
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(write, files))
        if len(list(stage.glob('*.png'))) != len(files):
            raise ValueError('输出数量不符')
        stage.rename(dest)
    print(dest, len(files), Counter(key.partition('_')[2] or '编号' for key in files))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--day', help='Shanghai calendar date, YYYY-MM-DD')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--svg', type=Path)
    parser.add_argument('--opacity', type=int, default=28)
    parser.add_argument('--scale', type=int)
    args = parser.parse_args()
    settings = dict(kind='ffg', opacity=args.opacity, scale=args.scale)
    if args.svg:
        settings.update(kind='svg', svg=args.svg.read_text(encoding='utf-8-sig'))
    export(args.output or LIB/('水印导出-'+(args.day or '全部')), settings, args.day)
