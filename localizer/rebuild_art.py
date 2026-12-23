"""Restore a clean illustration from each real art window. Never paint labels or rules."""
import hashlib
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from .rebuild_catalog import DATA,OUT,ENDIR,wanted,read_catalog
from .core_batch import art,ROOT,mask_large_agenda
from .missing_keys import key_window

LARGE={'10688','11691b','12171'}
REVEALED={'72008b','88009b','88014b','88015b'}
# Film Fatale uses identical underlying art on these locations and enemies.
# 72008 and 72036 intentionally change the scene or card type on the reverse.
FILM_SHARED = frozenset(
    str(72000+n) for n in (*range(9,12), *range(27,33), *range(39,45), *range(50,56))
)


def art_code(k,entry):
    if entry['kind'] in ('scenario','story'):return None
    if entry['back']:
        if entry['kind'] in ('agenda','act'):return None
        if k in FILM_SHARED:return k
        if entry['kind'] in ('key','investigator') or k in ('88028','88029','88030','88031','88032'):return k
    return entry['face']

def materials(row,key,back,im):
    kind=row['type_code']
    if kind=='key':return key_window(row, im)
    if kind in art.FRAMES:
        meta=dict(row,art_version='2.0' if key=='60382' else '1.0')
        image,mask,_,_=art.materials(meta,im,imported=True)
        draw=ImageDraw.Draw(mask)
        if kind=='enemy':
            draw.rectangle((0,0,738,184),fill=255)
            draw.ellipse((300,65,440,206),fill=255)
        if kind=='treachery':
            draw.ellipse((305,462,433,590),fill=255)
            if row['pack_code']=='fof':draw.rectangle((0,0,157,202),fill=255)
        if kind=='asset' and row.get('encounter_code'):
            draw.rectangle((630,0,738,53),fill=255)
        return image,mask
    if kind=='location':
        revealed=not back or key in REVEALED
        name='location-card-'+('revealed' if revealed else 'unrevealed')+('-subtitle' if row.get('subname') else '')
        x,y,w,h=0,80,739,562
    elif key in LARGE:
        name='agenda-card-large'
        x,y,w,h=0,0,1049,739
    elif kind in ('act','agenda'):
        name='scenario-card' if kind=='act' else 'agenda-card'
        x,y,w,h=(423 if kind=='act' else 0),0,626,739
    else:raise ValueError((kind,key))
    with Image.open(ROOT/'images'/(name+'.png')) as frame:
        box=(x,y,x+w,y+h)
        image=im.resize(frame.size,Image.Resampling.LANCZOS).crop(box)
        mask=frame.getchannel('A').crop(box).point(lambda a:255 if a>16 else 0)
    draw=ImageDraw.Draw(mask)
    if kind=='location':
        draw.rectangle((0,0,w,60 if row.get('subname') else 42),fill=255)
        draw.rectangle((0,461,w,h),fill=255)
        draw.ellipse((302,386,436,531),fill=255)
        draw.rectangle((0,407,126,h),fill=255)
        draw.rectangle((612,407,w,h),fill=255)
    elif key in LARGE:
        mask_large_agenda(draw,key,w,h)
    else:
        draw.rectangle((0,h-45,w,h),fill=255)
        draw.rectangle((0,0,217,h) if kind=='act' else (409,0,w,h),fill=255)
    return image,mask.filter(ImageFilter.MaxFilter(15))

def restore_one(task, *, output=OUT, scans=ENDIR):
    k,r,i=task
    key=i['face']
    source=scans/(i['en']+'.avif')
    override=output/'sources'/(key+'.webp')
    if override.is_file():source=override
    with Image.open(source) as f:
        im=f.convert('RGB')
    raw,mask=materials(r,key,i['back'],im)
    manual=output/'masks'/(key+'.png')
    if manual.is_file():
        from PIL import ImageChops
        with Image.open(manual) as f:
            if f.size!=mask.size:raise ValueError(key+' mask mismatch')
            mask=ImageChops.lighter(mask,f.convert('L'))
    dest=output/'art'/(key+'.png')
    digest=hashlib.sha256(raw.tobytes()+mask.tobytes()).hexdigest()
    stamp=output/'cache'/(key+'.sha256')
    if dest.exists() and stamp.exists() and stamp.read_text()==digest:return key,'cached'
    if not mask.getbbox() or np.mean(np.array(mask)<8)<.1:raise ValueError('bad mask '+key)
    patch=art.inpaint(DATA/'localizer',raw,mask)
    clean=Image.composite(patch,raw,mask.filter(ImageFilter.GaussianBlur(1.3)))
    result=art.finish_print(clean,mask,prediction=art._upscale(DATA/'localizer',clean) if min(im.size)<600 else None)
    tmp=dest.with_suffix('.tmp')
    result.save(tmp,format='PNG',compress_level=2)
    tmp.replace(dest)
    stamp.write_text(digest)
    return key,source.name

def run(workers=3,only=()):
    for folder in ('art','cache','sources','masks'):(OUT/folder).mkdir(parents=True,exist_ok=True)
    d=read_catalog()
    jobs={}
    for k,entries in wanted(d).items():
        if entries[0]['pack']=='core_2026':continue
        for i in entries:
            key=i['face']
            if only and key not in only:continue
            if art_code(k,i)==key:
                jobs[key]=(k,d.get(key,d[k]),i)
    print('JOBS',len(jobs),flush=True)
    with ProcessPoolExecutor(workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        tasks=[pool.submit(restore_one,t) for t in jobs.values()]
        for n,task in enumerate(tasks):
            try:print(n,*task.result(),flush=True)
            except Exception as exc:print('ERROR',list(jobs)[n],repr(exc),flush=True)
    if any(t.exception() for t in tasks):raise SystemExit('Review failed artwork jobs')

if __name__=='__main__':
    import sys
    run(only=sys.argv[1:])
