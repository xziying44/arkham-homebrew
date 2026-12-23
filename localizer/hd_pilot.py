"""Build separate editable 600 dpi proofs from approved full-bleed redraws."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image
from bin.workspace_manager import WorkspaceManager
from .hd_print import render_hd

DATA = Path(__file__).resolve().parents[1] / 'data'
FOLDER = '插画重绘-高清校样'
# Both sides of the studio show the same scene through different frames.
SHARED = {'72009b': '72009'}
SAMPLE = ('82017', '82019', '88032', '88038d', '60382', '72009', '09768a', '88045')


def copy_once(src, dest):
    dest.parent.mkdir(exist_ok=True, parents=True)
    if not dest.exists():
        shutil.copyfile(src, dest)
    elif src.read_bytes() != dest.read_bytes():
        raise ValueError(f'Conflicting source for {dest}')


def export_master(raw, dest):
    """Retain native originals separately. Only scale for print delivery."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(raw) as img:
        size = img.size
    if max(size) >= 2048:
        shutil.copyfile(raw, dest)
    else:
        subprocess.run(['magick', str(raw), '-filter', 'Lanczos', '-resize', '2048x2048',
                        '-units', 'PixelsPerInch', '-density', '600', str(dest)], check=True)
    with Image.open(dest) as img:
        assert max(img.size) >= 2048
        return size, img.size


def build(keys=SAMPLE, root=DATA/'hd-pilot', previous=DATA/'zh-rebuild'):
    work = root/'workspace'
    gallery = work/FOLDER
    gallery.mkdir(exist_ok=True, parents=True)
    wm = WorkspaceManager(str(work))
    base = previous/'workspace'
    rows = json.loads((previous/'manifest.json').read_text())
    files = []
    processed = {}
    for key in keys:
        entries = [r for r in rows if r['card'] == key]
        if not entries:
            raise ValueError(key)
        card = json.loads((base/entries[0]['cardPath']).read_text())
        dest = gallery / Path(entries[0]['cardPath']).name
        for row in entries:
            side = card['back'] if row['back'] else card
            icon = Path(side['footer_icon_path'])
            copy_once(base/icon, gallery/'图标'/icon.name)
            side['footer_icon_path'] = (gallery/'图标'/icon.name).relative_to(work).as_posix()
            if side.get('encounter_group'):
                icon = Path('encounter_groups') / (side['encounter_group']+'.svg')
                copy_once(base/icon, work/icon)
            art = Path(row['art'])
            code = SHARED.get(art.stem, art.stem)
            raw = root/'重绘原稿'/(code+'.png')
            master = gallery/'插画'/raw.name
            if code not in processed:
                processed[code] = export_master(raw, master)
            native, target = processed[code]
            side['picture_path'] = master.relative_to(work).as_posix()
            if row['back'] and key=='72009':
                side.update(share_front_picture=1, image_filter='normal')
            old_art = root/'上一版'/'插画'/art.name
            old_card = root/'上一版'/'卡面'/Path(row['render']).name
            copy_once(base/art, old_art)
            copy_once(base/row['render'], old_card)
            frame = gallery/'卡面'/old_card.name
            frame.parent.mkdir(exist_ok=True)
            image = render_hd(wm, card, master, back=row['back'])
            if image.size != tuple(2*x for x in row['size']):
                raise ValueError(f'Frame size mismatch {key}')
            image.save(frame, dpi=(600,600))
            paths = dict(card=dest, raw=raw, art=master, oldArt=old_art, oldCard=old_card, image=frame)
            files.append(dict(code=key, face=row['face'], title=row['title'].replace('<独特>',''),
                              back=row['back'], kind=row['type'].replace('密钥卡','钥匙卡'),
                              native=native, target=target, size=image.size, illustrator=side.get('illustrator'),
                              **{n:p.relative_to(root).as_posix() for n,p in paths.items()}))
            print('PRINT',row['face'],native,target,image.size,flush=True)
        dest.write_text(json.dumps(card,ensure_ascii=False,indent=2))
    for item in files:
        for field in ('card','art','image','oldArt','oldCard','raw'):
            path = root/item[field]
            if field != 'card':
                with Image.open(path) as img:
                    img.verify()
            elif not path.is_file():
                raise FileNotFoundError(path)
    (root/'manifest.json').write_text(json.dumps(files,ensure_ascii=False,indent=2))
    html = Path(__file__).with_suffix('.html')
    if html.is_file():
        payload = json.dumps(files,ensure_ascii=False).replace('<', r'\u003c')
        (root/'index.html').write_text(html.read_text().replace('__DATA__',payload))
    return files


if __name__ == '__main__':
    build(sys.argv[1:] or SAMPLE)
