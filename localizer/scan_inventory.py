"""Compare card images using the text layer, including re-encoded English placeholders."""
import multiprocessing
from pathlib import Path
import json
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,AvifImagePlugin
import numpy as np
from .core_batch import SCANS, DATA

OUT=DATA/'zh-rebuild'
AvifImagePlugin.MAX_THREADS=1

def analyze(key):
    def read(path):
        with Image.open(path) as f:
            gray=f.convert('L')
            return f.size, np.asarray(gray.resize((200,280) if f.width<f.height else (280,200),Image.Resampling.LANCZOS),np.float32)
    a,zh=read(SCANS/'zh/cards'/(key+'.avif'))
    src=SCANS/'cards'/(key+'.avif')
    if not src.exists() and key.endswith('a'):src=SCANS/'cards'/(key[:-1]+'.avif')
    if not src.exists() and key.endswith('ab'):src=SCANS/'cards'/(key[:-2]+'b.avif')
    if not src.exists():return key,a,None
    b,en=read(src)
    if zh.shape!=en.shape:return key,a,None
    # Normalized correlation of edges in a regular tile grid, plus absolute error.
    def edge(img):
        v=(img[2:,1:-1]+img[:-2,1:-1]+img[1:-1,:-2]+img[1:-1,2:]-4*img[1:-1,1:-1])
        return v[9:-9,9:-9].reshape((v.shape[0]-18)//20,20,(v.shape[1]-18)//20,20).transpose(0,2,1,3).reshape(-1,400)
    x,y=edge(zh),edge(en)
    corr=(x*y).sum(axis=1)/np.maximum(1,np.sqrt((x*x).sum(axis=1)*(y*y).sum(axis=1)))
    ink=(x*x).mean(axis=1)>90
    c=corr[ink] if ink.any() else corr
    return key,a,[round(float(k),4) for k in (abs(zh-en).mean(),c.mean(),np.percentile(c,15),np.median(c))]

if __name__=='__main__':
    import random
    OUT.mkdir(exist_ok=True)
    keys=sorted(p.stem for p in (SCANS/'zh/cards').glob('*.avif'))
    random.Random(42).shuffle(keys)
    f=OUT/'scores.jsonl'
    known={json.loads(r)[0] for r in f.read_text().splitlines()} if f.exists() else set()
    with ProcessPoolExecutor(8,mp_context=multiprocessing.get_context("spawn")) as pool,f.open('a') as stream:
        for n,info in enumerate(pool.map(analyze,[k for k in keys if k not in known],chunksize=4)):
            print(json.dumps(info),file=stream,flush=True)
            if n%500==0:print(n,flush=True)


def ocr_text(task):
    """Look for English rules in the Chinese directory, independently of the artwork."""
    from tesserocr import PyTessBaseAPI, PSM
    global engine
    if 'engine' not in globals():
        engine = PyTessBaseAPI(path=str(DATA/'localizer/tessdata'),lang='eng',psm=PSM.SINGLE_BLOCK)
    key,kind=task
    with Image.open(SCANS/'zh/cards'/(key+'.avif')) as f:
        img=f.convert('L')
    if img.width>img.height:
        img=img.resize((770,540))
        box=(405,53,744,458) if kind=='investigator' else (17,86,752,493)
    else:
        img=img.resize((540,755))
        top,base={'enemy':(112,377),'treachery':(453,696),'location':(415,660),
                  'asset':(432,706),'skill':(465,702),'event':(446,705)}.get(kind,(58,688))
        box=(31,top,508,base)
    engine.SetImage(img.crop(box))
    return key,' '.join(engine.GetUTF8Text().split())


def ocr_all():
    import random
    d={r['code']:r['type_code'] for r in json.loads((DATA/'cards.json').read_text())}
    keys=sorted(p.stem for p in (SCANS/'zh/cards').glob('*.avif') if p.stem.isalnum())
    random.Random(5).shuffle(keys)
    log=OUT/'ocr.jsonl'
    done={json.loads(r)[0] for r in log.read_text().splitlines()} if log.exists() else set()
    tasks=[(k,d.get(k,d.get(k[:-1],''))) for k in keys if k not in done]
    with ProcessPoolExecutor(7,mp_context=multiprocessing.get_context('spawn')) as pool,log.open('a') as stream:
        for n,info in enumerate(pool.map(ocr_text,tasks,chunksize=4)):
            print(json.dumps(info),file=stream,flush=True)
            if n%500==0:print(n,flush=True)
