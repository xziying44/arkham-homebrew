"""Offline Core 2026 batch reconstruction, keyed by printed number and side."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import art

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
OUTPUT = DATA / 'core-2026-full'
SCANS = ROOT.parent / 'ArkhamHorror/frontend/public/img/arkham'
FOLDER = '第二季基础-全卡重制'


def records():
    return {r['code']: r for r in json.loads((DATA / 'cards.json').read_text())
            if r.get('pack_code') == 'core_2026' and re.fullmatch(r'12\d{3}b?', r['code'])}


def illustrations(deck):
    for code, row in sorted(deck.items()):
        if row['type_code'] != 'scenario':
            yield code, row
        if row['type_code'] == 'location':
            yield code + 'b', row


def source(code, scans):
    png = scans / 'cards' / (code + '.png')
    if png.is_file():
        return png
    local = DATA / 'build-images' / (code + '.webp')
    return local if local.exists() else scans / 'cards' / (code + '.avif')


def mask_large_agenda(draw, code, w, h):
    # Original threshold and group emblems extend above the name strip.
    draw.rectangle((0, 391, w, h), fill=255)
    if code == '12171':
        draw.ellipse((886, 369, 1021, 516), fill=255)


def window(code, row, scans):
    path = source(code, scans)
    with Image.open(path) as f:
        image = f.convert('RGB')
    kind = row['type_code']
    if kind in art.FRAMES:
        canvas, mask, frame, _ = art.materials(row, image, imported=True)
        draw = ImageDraw.Draw(mask)
        if kind == 'treachery':
            if row.get('encounter_code') or row.get('subtype_code') == 'basicweakness':
                draw.ellipse((305, 462, 433, 590), fill=255)
        if kind == 'enemy' and not row.get('subtype_code'):
            draw.rectangle((0, 0, 738, 175), fill=255)
            draw.ellipse((305, 75, 435, 203), fill=255)
        if kind == 'asset' and row.get('encounter_code'):
            draw.rectangle((636, 0, 738, 40), fill=255)
        return canvas, mask, frame.stem, min(image.size)
    if kind == 'location':
        end = 'unrevealed' if code.endswith('b') else 'revealed'
        name = 'location-card-' + end + ('-subtitle' if row.get('subname') else '')
        x, y, w, h = 0, 80, 739, 562
    elif code == '12171':
        name = 'agenda-card-large'
        x, y, w, h = 0, 0, 1049, 739
    else:
        name = 'scenario-card' if kind == 'act' else 'agenda-card'
        x, y, w, h = (423 if kind == 'act' else 0), 0, 626, 739
    with Image.open(ROOT / 'images' / (name + '.png')) as f:
        image_small = image.resize(f.size, Image.Resampling.LANCZOS)
        box = x, y, x+w, y+h
        mask = f.getchannel('A').crop(box).point(lambda a: 255 if a > 16 else 0)
        canvas = image_small.crop(box)
    draw = ImageDraw.Draw(mask)
    if kind == 'location':
        draw.rectangle((0, 0, w, 60 if row.get('subname') else 43), fill=255)
        draw.rectangle((0, 465, w, h), fill=255)
        draw.ellipse((302, 390, 436, 531), fill=255)
        draw.rectangle((0, 410, 126, h), fill=255)
        draw.rectangle((612, 410, w, h), fill=255)
    elif name == 'agenda-card-large':
        mask_large_agenda(draw, code, w, h)
    else:
        draw.rectangle((0, h-42, w, h), fill=255)
        draw.rectangle((0, 0, 215, h) if kind == 'act' else (409, 0, w, h), fill=255)
    return canvas, mask.filter(ImageFilter.MaxFilter(15)), name, min(image.size)


def predict(item):
    code, row, scans, folder = item
    canvas, mask, frame, width = window(code, row, scans)
    digest = hashlib.sha256(canvas.tobytes() + mask.tobytes()).hexdigest()
    dest = folder / (code + '.npz')
    if dest.exists():
        with np.load(dest) as data:
            if data['digest'].item() == digest:
                return code, 'cached'
    patch = art.inpaint(DATA / 'localizer', canvas, mask)
    tmp = dest.with_suffix('.tmp.npz')
    np.savez(tmp, patch=np.asarray(patch), digest=digest, mask=np.asarray(mask),
             image=np.asarray(canvas), frame=frame, width=width)
    tmp.replace(dest)
    return code, frame


def predict_all(deck, scans, work, workers):
    from multiprocessing import get_context
    work.mkdir(exist_ok=True, parents=True)
    tasks = [(c,r,scans,work) for c,r in illustrations(deck)]
    with get_context('spawn').Pool(workers) as pool:
        for n, result in enumerate(pool.imap_unordered(predict, tasks)):
            print(n+1, *result, flush=True)


def chinese_scan(code, scans=SCANS):
    # 12031 and the campaign images shipped in zh/cards are English fallbacks.
    return (code < '12105' and code != '12031' and
            (scans / 'zh/cards' / (code + '.avif')).is_file())


def finish(item):
    code, row, scans, output = item
    dst = output / 'art' / (code+'.png')
    cache = output / 'cache' / (code+'.npz')
    if not cache.exists():
        raise FileNotFoundError(cache)
    dependencies = [cache, Path(__file__), Path(art.__file__)]
    if chinese_scan(code, scans):
        dependencies.append(scans / 'zh/cards' / (code + '.avif'))
    if dst.is_file() and dst.stat().st_mtime > max(p.stat().st_mtime for p in dependencies):
        return 'cached', code
    with np.load(cache) as data:
        source_art, patch, mask = [Image.fromarray(data[key]) for key in ('image','patch','mask')]
        small = int(data['width']) < 600
    ref = None
    if chinese_scan(code, scans):
        with Image.open(scans / 'zh/cards' / (code + '.avif')) as f:
            ref = art.materials(row, f, imported=True)[0]
    clean = Image.composite(patch, source_art, mask.filter(ImageFilter.GaussianBlur(1.3)))
    prediction = art._upscale(DATA / 'localizer', clean) if small else None
    final = art.finish_print(clean, mask, ref, prediction)
    tmp = dst.with_suffix('.tmp')
    final.save(tmp, format='PNG', compress_level=2)
    tmp.replace(dst)
    return 'sr' if small else 'detail', code


def finish_all(deck, scans, output, workers):
    from multiprocessing import get_context
    (output / 'art').mkdir(exist_ok=True, parents=True)
    args = [(c,r,scans,output) for c,r in illustrations(deck)]
    with get_context('spawn').Pool(workers) as pool:
        for n, info in enumerate(pool.imap_unordered(finish, args)):
            print(n+1, *info, flush=True)


def export_profiles(output=OUTPUT, scans=SCANS):
    """Package measured geometry and colour targets for the single-card importer."""
    deck = records()
    profiles = {}
    for path in sorted((output/'workspace'/FOLDER/'玩家卡').glob('*.card')):
        card = json.loads(path.read_text(encoding='utf-8'))
        for suffix, face in (('', card), ('b', card['back'])):
            code = card['source_code'] + suffix
            if not chinese_scan(code, scans) or not face.get('print_layout'):
                continue
            profile = {'layout': face['print_layout']}
            if not suffix:
                with Image.open(scans/'zh/cards'/(code+'.avif')) as f:
                    reference = art.materials(deck[code], f, imported=True)[0]
                with np.load(output/'cache'/(code+'.npz')) as data:
                    profile['colour'] = art.colour_stats(reference, Image.fromarray(data['mask']))
            profiles[code] = profile
    if len(profiles) != 108:
        raise ValueError(f'Incomplete Core 2026 reference set ({len(profiles)}/108)')
    dest = Path(__file__).with_name('core_2026_profiles.json')
    dest.write_text('{\n' + ',\n'.join(f'  "{k}": {json.dumps(v)}' for k,v in profiles.items()) + '\n}\n')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stage', choices=['all', 'predict', 'art', 'render', 'profiles', 'review'], default='all')
    cli.add_argument('--workers', type=int, default=3)
    args = cli.parse_args()
    if args.workers < 1:
        cli.error('--workers must be positive')
    deck = records()
    if args.stage in ('all', 'predict'):
        predict_all(deck, SCANS, OUTPUT/'cache', args.workers)
    if args.stage in ('all', 'art'):
        finish_all(deck, SCANS, OUTPUT, args.workers)
    if args.stage in ('all', 'render'):
        from .core_render import render
        render()
    if args.stage == 'profiles':
        export_profiles()
    if args.stage in ('all', 'review'):
        from .core_review import build
        print(f'已生成 {build()} 个卡面的复核页')


if __name__ == '__main__':
    main()
