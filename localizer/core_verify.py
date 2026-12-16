"""Replay saved files through the editor and compare line breaks against the baseline."""
import json
from collections import Counter

from PIL import Image, ImageChops

from bin.workspace_manager import WorkspaceManager
from .core_batch import FOLDER, OUTPUT
from .core_render import inspect_lines


def body_lines(img):
    rows = {y: [] for y in inspect_lines(img)}
    for glyph in img.get_text_layer_metadata():
        if round(glyph['y']) in rows and glyph.get('text'):
            rows[round(glyph['y'])].append((glyph['x'], glyph['text']))
    return [''.join(t for _, t in sorted(line)) for line in rows.values()]


def verify(output=OUTPUT):
    work = output / 'workspace'
    wm = WorkspaceManager(str(work))
    manifest = json.loads((output / 'manifest.json').read_text())
    faces = {item['code']: item for item in manifest}
    seen = set()
    for path in sorted((work / FOLDER).glob('*/*.card')):
        code = path.name[:5]
        card = json.loads(path.read_text())
        pair = wm.generate_double_sided_card_image(card)
        for back in (False, True):
            key = code + ('b' if back else '')
            if back and key not in faces:
                continue
            if key in seen:
                raise ValueError('Duplicate ' + key)
            seen.add(key)
            img = pair['back' if back else 'front']
            with Image.open(output / 'render' / (key+'.png')) as expected:
                actual = img.image.convert('RGB')
                if actual.size != expected.size or ImageChops.difference(actual, expected.convert('RGB')).getbbox():
                    raise ValueError('Replay mismatch ' + key)
            info = faces[key]
            if info['reference'] != 'zh':
                continue
            data = dict(card['back'] if back else card, is_back=back)
            for field in ('back', 'print_profile', 'print_layout'):
                data.pop(field, None)
            if back:
                data.pop('picture_layout', None)
            normal = wm.generate_card_image(data)
            before, after = body_lines(normal), body_lines(img)
            if len(before) != info['defaultLines'] or len(after) != info['lines']:
                raise ValueError('Line count mismatch ' + key)
            info['defaultBreaks'] = before
            info['layoutChange'] = ('行数变化' if len(before) != len(after) else
                                    '分行内容变化' if before != after else '分行相同')
            info['startDiff'] = inspect_lines(img)[0] - inspect_lines(normal)[0]
    if seen != faces.keys() or len(seen) != 245 or len(manifest) != len(seen):
        raise ValueError('Incomplete replay')
    (output/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print('Replayed', len(seen), Counter(i['layoutChange'] for i in manifest if 'layoutChange' in i))


if __name__ == '__main__':
    verify()
