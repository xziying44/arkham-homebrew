import hashlib
import threading
from functools import lru_cache
from pathlib import Path
from .seasons import chapter_two_deck

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
# Canonical first-season frame, followed by the paste rectangle in create_card.py.
FRAMES = {
    'investigator': ('investigator-card-rogue-ui', (0, 75, 579, 664)),
    'asset': ('asset-card-neutral-subtitle', (0, 80, 739, 540)),
    'enemy': ('weakness-enemy-card-1.0', (0, 456, 739, 593)),
    'treachery': ('weakness-treachery-card', (0, 0, 739, 605)),
    'event': ('event-card-neutral-1.0', (0, 0, 739, 589)),
    'skill': ('skill-card-neutral-1.0', (0, 84, 739, 608)),
}
MODELS = {
    'sr': '09b757accd747d7e423c1d352b3e8f23e77cc5742d04bae958d4eb8082b76fa4',
    'lama': '1faef5301d78db7dda502fe59966957ec4b79dd64e16f03ed96913c7a4eb68d6',
}
LOCK = threading.Lock()


FACTIONS = ('rogue', 'guardian', 'seeker', 'mystic', 'survivor', 'neutral')


def imported_frame(record, season):
    """Mirror the frame variants selected by create_card.py, never raw file names."""
    kind = record['type_code']
    faction = record.get('faction_code')
    subtype = record.get('subtype_code')
    basic = subtype in ('basicweakness', 'basic_weakness')
    weakness = faction == 'weakness' or subtype == 'weakness' or basic
    subtitle = '-subtitle' if any(record.get(k) for k in ('real_subname', 'subname', 'subtitle')) else ''
    version = '' if season == '2.0' else '-1.0'
    if weakness:
        if kind in ('asset', 'skill'):
            return f'weakness-{kind}-card{subtitle}'
        if kind == 'enemy':
            encounter = '-encounter' if basic or record.get('is_encounter') else ''
            return f'weakness-enemy-card{encounter}{version}'
        if kind == 'event':
            return f'weakness-event-card{version}'
        if kind == 'treachery':
            return 'weakness-treachery-card'
        raise ValueError('不支持该弱点卡类型')
    if kind == 'enemy':
        return 'enemy-card' + subtitle
    if kind == 'treachery':
        return 'treachery-card'
    if kind in ('asset', 'event') and (faction == 'multiclass' or record.get('faction2_code')):
        return f'{kind}-card-multiclass' + (subtitle if kind == 'asset' else '')
    if faction == 'mythos' and kind in ('asset', 'event', 'skill'):
        faction = 'neutral'
    if faction not in FACTIONS:
        raise ValueError('未知的卡牌职阶')
    if kind == 'investigator':
        return f'investigator-card-{faction}-ui'
    if kind == 'asset':
        return f'asset-card-{faction}{subtitle}'
    if kind in ('skill', 'event'):
        return f'{kind}-card-{faction}{version}'
    raise ValueError('不支持该卡牌类型')


def materials(record, source, imported=False):
    kind = record['type_code']
    if kind not in FRAMES:
        raise ValueError('不支持该卡牌类型')
    frame_name, (x, y, w, h) = FRAMES[kind]
    season = '1.0'
    if imported:
        version = record.get('art_version')
        if str(version) == '2.0' or (not version and (record.get('pack_code') in ('core_2026', 'potd') or chapter_two_deck(record))):
            season = '2.0'
        frame_name = imported_frame(record, season)
    elif kind == 'investigator':
        faction = record.get('faction_code')
        if faction not in FACTIONS:
            raise ValueError('未知的调查员职阶')
        frame_name = frame_name.replace('rogue', faction)
    elif kind == 'skill' and record.get('subtype_code') == 'weakness':
        frame_name = 'weakness-skill-card-subtitle'
    frame_path = ROOT.parent / 'images' / (frame_name + '.png')
    with Image.open(frame_path) as frame:
        frame_size = frame.size
        canvas = source.convert('RGB').resize(frame_size, Image.Resampling.LANCZOS)
        # Elliptical and arc-shaped windows are derived from the actual frame alpha.
        mask = frame.getchannel('A').point(lambda a: 255 if a > 16 else 0)
    draw = ImageDraw.Draw(mask)
    if kind == 'investigator':
        mask = Image.new('L', canvas.size, 255)
        draw = ImageDraw.Draw(mask)
        # New core scans show the portrait up to x=570 and have a white
        # registration mark in the lower left, just outside the printed card.
        right = 562 if season == '2.0' else 548
        draw.rectangle((0, 110, right, 738), fill=0)
        if imported:
            draw.rectangle((0, 735, 18, 738), fill=255)
    elif kind == 'enemy':
        draw.rectangle((0, 1005, 738, 1048), fill=255)
    elif kind == 'treachery':
        draw.rectangle((244, 549, 498, 604), fill=255)
        draw.rectangle((0, 564 if imported else 580, 738, 604), fill=255)
    elif kind in ('event', 'skill', 'asset'):
        bottom = 163 + 80 * sum(record.get('skill_' + s) or 0 for s in
                                 ('willpower', 'intellect', 'combat', 'agility', 'wild'))
        draw.rectangle((0, 0, 91, bottom), fill=255)
        if kind != 'event':
            draw.rectangle((0, 0, 738, 122 if frame_name.endswith('subtitle') else 86), fill=255)
    box = (x, y, x+w, y+h)
    # Allow for scan registration drift and visible anti-aliased edges.
    mask = mask.crop(box)
    if imported:
        # Avoid enlarging isolated specks in anti-aliased frame transparency.
        mask = mask.filter(ImageFilter.MedianFilter(3))
    mask = mask.filter(ImageFilter.MaxFilter(3))
    for _ in range(3):
        mask = mask.filter(ImageFilter.MaxFilter(5))
    art = canvas.crop(box)
    instructions, details = (ROOT / 'agent.md').read_text(encoding='utf8').split('## 卡型')
    hint = details.split('### ' + kind + '\n')[1].split('### ')[0]
    prompt = (f"卡号 {record['code']} · {record['real_name']} · {record.get('illustrator', '')}\n"
              f"卡图版本 {season} · 模板 {frame_path.name} · 画窗左上 ({x}, {y}) · {w} × {h} px · 输出 {2*w} × {2*h} px\n\n"
              + instructions + '## 本次画窗\n' + hint)
    return art, mask, frame_path, prompt


@lru_cache(maxsize=2)
def session(path, stamp):
    import onnxruntime as ort
    with path.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    if digest != MODELS[path.stem]:
        raise ValueError('模型文件校验失败')
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    return ort.InferenceSession(str(path), options, providers=['CPUExecutionProvider'])


def infer(folder, name, *values):
    path = folder / (name + '.onnx')
    model = session(path, path.stat().st_mtime_ns)
    inputs = {i.name: v for i, v in zip(model.get_inputs(), values, strict=True)}
    return model.run(None, inputs)[0][0].transpose(1, 2, 0)


def tensor(image):
    return np.asarray(image, dtype=np.float32).transpose(2, 0, 1)[None] / 255


def native_detail(source, frame_path, kind):
    """Sample the original at output resolution before any template downsampling."""
    with Image.open(frame_path) as frame:
        sx, sy = source.width / frame.width, source.height / frame.height
    if min(sx, sy) < 1.15:
        return None
    x, y, w, h = FRAMES[kind][1]
    return source.resize((2*w, 2*h), Image.Resampling.LANCZOS,
                         box=(x*sx, y*sy, min((x+w)*sx, source.width), min((y+h)*sy, source.height)))


def _upscale(folder, clean, step=240, overlap=16):
    """Blend adjacent predictions over their overlap, discarding outer tile context."""
    w, h = clean.size
    total = np.zeros((h*2, w*2, 3), np.float32)
    weight = np.zeros((h*2, w*2, 1), np.float32)

    def window(start, end, extent):
        ramp = np.ones((end-start)*2, np.float32)
        fade = min(overlap*4, len(ramp))
        if start:
            ramp[:fade] *= np.linspace(0, 1, fade)
        if end < extent:
            ramp[-fade:] *= np.linspace(1, 0, fade)
        return ramp

    for y in range(0, h, step):
        for x in range(0, w, step):
            left, top = max(0, x-overlap), max(0, y-overlap)
            right, bottom = min(x+step+overlap, w), min(y+step+overlap, h)
            # Additional context keeps convolutions away from the feathered edge.
            bx, by = max(0, left-8), max(0, top-8)
            tile = clean.crop((bx, by, min(right+8, w), min(bottom+8, h)))
            rgb = infer(folder, 'sr', tensor(tile))
            high = Image.fromarray(np.clip(rgb * 255, 0, 255).astype('uint8'))
            high = high.resize((tile.width*2, tile.height*2), Image.Resampling.LANCZOS)
            crop = high.crop(((left-bx)*2, (top-by)*2, (right-bx)*2, (bottom-by)*2))
            alpha = window(top, bottom, h)[:, None] * window(left, right, w)
            roi = np.s_[2*top:2*bottom, 2*left:2*right]
            total[roi] += np.asarray(crop) * alpha[:, :, None]
            weight[roi] += alpha[:, :, None]
    return total / weight


def _merge_detail(clean, prediction, mask, detail, print_tone):
    size = (clean.width*2, clean.height*2)
    base = clean.resize(size, Image.Resampling.LANCZOS)
    if detail is not None:
        # No source text or frame pixels may return through the high-resolution layer.
        protected = mask.filter(ImageFilter.MaxFilter(5)).resize(size, Image.Resampling.NEAREST)
        base = Image.composite(base, detail, protected.filter(ImageFilter.GaussianBlur(1)))
    pixels = np.asarray(base, dtype=np.float32)
    # Limit invented texture and colour changes on faces and flat shadows.
    diff = np.clip(prediction - pixels, -28, 28)
    amount = .28 if detail is not None else .56
    mixed = pixels + diff * amount
    luma = np.asarray(base.convert('L'), dtype=np.float32)
    smooth = np.asarray(base.convert('L').filter(ImageFilter.GaussianBlur(2.1)), dtype=np.float32)
    edge = np.clip(luma-smooth, -14, 14)
    mixed += (.30 * edge * np.minimum(1, np.abs(edge)/5))[:, :, None]
    if print_tone:
        # Core 2026 digital scans are cooler than the Chinese print. Keep paper
        # white and deep black fixed, and limit correction to the midtones.
        mid = np.clip((255 - mixed) * mixed / 13000, 0, 1)
        mixed -= mid * np.array((10, 1, 17), dtype=np.float32)
    return Image.fromarray(np.rint(np.clip(mixed, 0, 255)).astype('uint8'))


def inpaint(folder, art, mask):
    size = (512, 512)
    image = tensor(art.resize(size, Image.Resampling.LANCZOS))
    missing = np.asarray(mask.resize(size, Image.Resampling.NEAREST), dtype=np.float32)[None, None] / 255
    filled = infer(folder, 'lama', image, missing)
    patch = Image.fromarray(np.clip(filled, 0, 255).astype('uint8')).resize(art.size, Image.Resampling.LANCZOS)
    return patch


def restore(folder, art, mask, *, detail=None, print_tone=False, target_stats=None, small=False):
    with LOCK:
        patch = inpaint(folder, art, mask)
        clean = Image.composite(patch, art, mask.filter(ImageFilter.GaussianBlur(1.3)))
        if print_tone:
            sr = _upscale(folder, clean) if small else None
            return finish_print(clean, mask, prediction=sr, target_stats=target_stats, detail=detail)
        return _merge_detail(clean, _upscale(folder, clean), mask, detail, False)


def colour_stats(image, mask):
    valid = np.asarray(mask.filter(ImageFilter.MaxFilter(9))) < 8
    if valid.sum() < 1024:
        return None
    pixels = np.array(image.filter(ImageFilter.GaussianBlur(2)), np.float32)[valid]
    return [pixels.mean(axis=0).tolist(), float(np.ptp(pixels, axis=1).mean())]


def finish_print(clean, mask, reference=None, prediction=None, *, target_stats=None, detail=None):
    """Keep high-frequency source texture, limiting neural detail to low resolution inputs.

    Reference registration differs from the digital original. Only use pooled
    colour statistics over the visible aperture, never mix in scanned pixels.
    """
    base = clean.resize((clean.width*2, clean.height*2), Image.Resampling.LANCZOS)
    if detail is not None:
        protected = mask.filter(ImageFilter.MaxFilter(5)).resize(base.size, Image.Resampling.NEAREST)
        base = Image.composite(base, detail, protected.filter(ImageFilter.GaussianBlur(1)))
    rgb = np.array(base, np.float32)
    if prediction is not None:
        rgb += np.clip(prediction-rgb, -24, 24) * .30
    gray = base.convert('L')
    fine = np.asarray(gray, np.float32) - np.asarray(gray.filter(ImageFilter.GaussianBlur(2)))
    # Enhance real edges but don't magnify very low contrast compression noise.
    rgb += (.52 * np.clip(fine, -10, 10) * np.clip((np.abs(fine)-1)/4, 0, 1))[..., None]
    offset, saturation = np.zeros(3, np.float32), .94
    if reference is not None:
        target_stats = colour_stats(reference, mask)
    if target_stats and (original := colour_stats(clean, mask)):
        old, before = original
        target, after = target_stats
        offset = np.clip(np.array(target, np.float32) - old, -22, 22)
        saturation = np.clip(after / max(before, 1), .75, .99)
    rgb += offset
    luma = rgb[:,:,0]*.299 + rgb[:,:,1]*.587 + rgb[:,:,2]*.114
    rgb *= saturation
    rgb += luma[..., None] * (1-saturation)
    return Image.fromarray(np.rint(np.clip(rgb, 0, 255)).astype('uint8'))
