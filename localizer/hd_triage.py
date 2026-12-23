"""Rank soft areas for visual review only. Never authorizes or performs redraws."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

DATA = Path(__file__).resolve().parents[1] / 'data'


def score(path):
    # All previous art was exported at twice the card-window resolution.
    # Assess local edge spread on the subject, excluding inpainted outer margins.
    with Image.open(path) as src:
        w,h = src.size
        img = np.asarray(src.convert('L').resize((w//2,h//2), Image.Resampling.BOX), np.float32)
    h,w = img.shape
    values = []
    for y in range(h//4, 3*h//4, 48):
        for x in range(w//5, 4*w//5, 48):
            p = img[y:y+48, x:x+48]
            if np.std(p) < 7:
                continue
            a = p[2:-2, 2:-2]
            near = (a-p[2:-2, 3:-1])**2 + (a-p[3:-1, 2:-2])**2
            far = (p[2:-2, :-4]-p[2:-2, 4:])**2 + (p[:-4, 2:-2]-p[4:, 2:-2])**2
            values.append(float(np.sqrt(near.mean() / (far.mean()+1))))
    return round(float(np.quantile(values, .65)), 4) if values else None


def rank():
    old = DATA/'zh-rebuild'
    links = {}
    for row in json.loads((old/'manifest.json').read_text()):
        if row['art']:
            links.setdefault(row['art'], []).append(row['face'])
    with ThreadPoolExecutor(3) as pool:
        scores = pool.map(score, (old/'workspace'/key for key in links))
        rows = [dict(path=key, faces=links[key], score=value) for key,value in zip(links,scores)]
    return sorted(rows, key=lambda item: item['score'] or 0)


if __name__=='__main__':
    result=rank()
    (DATA/'hd-work').mkdir(exist_ok=True)
    (DATA/'hd-work'/'rank.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(len(result),[(row['faces'][0],row['score']) for row in result[:20]])
