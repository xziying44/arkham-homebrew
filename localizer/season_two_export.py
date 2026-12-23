"""Export the reviewed Chapter Two PNGs as one flat, watermarked set."""
import argparse
import csv
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image

from .core_batch import DATA, ROOT
from .seasons import LAST


def sources(data):
    core, decks = data/'core-2026-full', data/'investigator-2026'
    core_codes = [r['code'] for r in json.loads((core/'manifest.json').read_text())]
    with (decks/'卡面清单.csv').open(encoding='utf-8-sig') as f:
        deck_codes = [r['卡面'] for r in csv.DictReader(f)]
    expected = {str(n) for n in range(12001,12196)}
    expected.update(f'{p}{n}' for p,last in LAST.items() for n in range(51,last+1))
    faces = {}
    for directory, codes, total in [(core,core_codes,245),(decks,deck_codes,168)]:
        if len(codes) != total:
            raise ValueError(f'Wrong face count in {directory}')
        for key in codes:
            if key.removesuffix('b') not in expected or key in faces:
                raise ValueError(f'Unexpected or duplicate face {key}')
            src = directory/'render'/(key+'.png')
            if not src.is_file():
                raise FileNotFoundError(src)
            faces[key] = src
    if missing := expected - faces.keys():
        raise ValueError(sorted(missing))
    return faces


def stamp_width(code, size):
    """Match the visible outer diamond, accounting for the PNG's clear margins."""
    short = min(size)
    if not code.endswith('b'):
        return int(short * 0.62)
    # The 45 marked arkham.build reverse faces span ~72% of the short
    # side, measured from the centerlines of the outer strokes. Apply
    # the same size to investigator backs. Source diamond spans 466/512.
    return round(short * 0.72 * 512 / 466)


def export(data, mark, dest):
    if dest.exists() or dest.with_suffix('.zip').exists():
        raise FileExistsError(dest)
    if not mark.is_file():
        raise FileNotFoundError(mark)
    files = sources(data)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent, prefix='ffg-') as tmp:
        stage = Path(tmp)
        outputs = stage/'cards'
        outputs.mkdir()
        sizes = {}
        for code, src in files.items():
            with Image.open(src) as image:
                sizes[code] = image.size
        stamps = {key: stage/f'{stamp_width(key, size)}.png' for key,size in sizes.items()}
        for stamp in set(stamps.values()):
            subprocess.run(['magick','-background','none',mark,'-resize',stamp.stem+'x',
                            '-channel','A','-evaluate','multiply','0.28','+channel',stamp],check=True)

        def write(code):
            src = files[code]
            out = outputs/src.name
            subprocess.run(['magick',src,stamps[code],'-gravity','center','-compose','over',
                            '-composite','-strip','-define','png:compression-level=3',out],
                           check=True,env={**os.environ,'MAGICK_THREAD_LIMIT':'1'})
            with Image.open(out) as result:
                if result.size != sizes[code]:
                    raise ValueError(code)
                result.verify()

        with ThreadPoolExecutor(5) as pool:
            list(pool.map(write,files))
        archive = stage/'cards.zip'
        with ZipFile(archive,'w') as z:
            for path in sorted(outputs.iterdir()):
                z.write(path, dest.name+'/'+path.name)
        with ZipFile(archive) as z:
            if len(z.namelist())!=len(files) or z.testzip() is not None:
                raise ValueError('ZIP check failed')
        outputs.rename(dest)
        archive.rename(dest.with_suffix('.zip'))
    print('Exported', len(files), dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watermark',type=Path,default=ROOT.parent/'ArkhamHorror/frontend/watermark/watermark.png')
    parser.add_argument('--output',type=Path,default=DATA/'第二季核心与调查员扩展-FFG水印')
    args = parser.parse_args()
    export(DATA,args.watermark,args.output.resolve())
