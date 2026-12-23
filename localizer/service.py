"""Novella-only tools. No arbitrary URLs, filenames or workspace writes."""
import base64
from functools import lru_cache
from importlib.util import find_spec
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile

from PIL import Image
import requests

from bin.novella_cards import convert_novella
from bin.core_print import PORTRAITS, portrait_layout
from localizer.art import MODELS, materials, restore
from .novella_footer import CODES, FILENAME, LAYOUT, apply_footer, svg_source


@lru_cache(maxsize=2)
def _records(path, stamp):
    with path.open(encoding='utf-8-sig') as file:
        records = json.load(file)
    return {r['code']: r for r in records if isinstance(r, dict) and r.get('code') in CODES}


def catalog(root, workspace):
    result = {}
    for folder in (root, workspace):
        if not folder:
            continue
        path = Path(folder) / 'cards.json'
        if path.is_file() and not path.is_symlink():
            result.update(_records(path, path.stat().st_mtime_ns))
    return result


def _encode(image, fmt='PNG'):
    stream = io.BytesIO()
    image.save(stream, format=fmt, quality=96)
    return stream.getvalue()


def _url(data, fmt='png'):
    return 'data:image/' + fmt + ';base64,' + base64.b64encode(data).decode('ascii')


def _source(root, code):
    if code not in CODES:
        raise ValueError('卡号不在小说卡范围内')
    folder = root / 'build-images'
    file = folder / (code + '.webp')
    if file.is_file():
        raw = file.read_bytes()
    else:
        url = f'https://assets.arkham.build/optimized/{code}.webp'
        response = requests.get(url, timeout=(6, 25))
        response.raise_for_status()
        raw = response.content
    with Image.open(io.BytesIO(raw), formats=['WEBP']) as image:
        if not (700 <= min(image.size) and max(image.size) <= 3000):
            raise ValueError('英文原图尺寸异常')
        source = image.convert('RGB')
    if not file.exists():
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            tmp.write(raw)
        os.replace(tmp.name, file)
    return raw, source


def available(folder):
    return bool(find_spec('onnxruntime')) and all((folder / (key + '.onnx')).is_file() for key in MODELS)


def prepare_reverse(root, code, back, art_size):
    """Use a verified dossier scan only for the corresponding print run."""
    back['picture_layout'] = portrait_layout(code, *art_size)
    if code not in ('98001', '98007', '98010', '98016'):
        return
    path = root / 'build-images' / (code + 'b-zh.avif')
    if not path.is_file() or path.is_symlink():
        return
    try:
        with Image.open(path, formats=['AVIF']) as scan:
            if scan.size != (1811, 1280):
                return
            # Only the photo is used. Text, footer and frame stay editable.
            rect = (0, 0, round(scan.width * 390 / 1049), round(scan.height * 428 / 739))
            portrait = scan.crop(rect).convert('RGB')
            # Overscan the tilted edge to keep the original border out of the window.
            zoom, x = (1.068, -3) if code in ('98001', '98007') else (1.055, 7)
            layout = dict(mode='custom', scale=zoom * 1049 / scan.width, offset=dict(x=x, y=10))
    except (OSError, KeyError):
        return
    back.update(share_front_picture=0, image_filter='normal', picture_layout=layout,
                picture_base64=_url(_encode(portrait, 'WEBP'), 'webp'))


def process(root, record, action):
    code = record['code']
    raw, image = _source(root, code)
    card = convert_novella(record)
    apply_footer(card)
    art, mask, frame, prompt = materials({**record, 'illustrator': card['illustrator']}, image)
    if code in PORTRAITS and card['type'] == '调查员':
        prepare_reverse(root, code, card['back'], art.size)
    if action == 'restore':
        if not available(root / 'localizer'):
            raise ValueError('请安装本地模型，或下载 Agent 素材包后导入修复插画')
        restored = restore(root / 'localizer', art, mask)
        return {'picture_base64': _url(_encode(restored, 'WEBP'), 'webp'), 'model': 'LaMa + Real-ESRGAN · 2×'}
    if action == 'kit':
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('agent.md', prompt)
            archive.writestr('source.webp', raw)
            archive.writestr('art.png', _encode(art))
            archive.writestr('mask.png', _encode(mask))
            archive.write(frame, 'frame.png')
            archive.writestr(FILENAME, svg_source())
            archive.writestr('.icon-layouts.json', json.dumps({FILENAME: LAYOUT}))
            archive.writestr('card.json', json.dumps(card, indent=2, ensure_ascii=False))
        stream.seek(0)
        return stream
    card['picture_base64'] = _url(_encode(art, 'WEBP'), 'webp')
    return {'card': card, 'source': _url(raw, 'webp'), 'mask': _url(_encode(mask)), 'prompt': prompt}
