"""Physical cards and per-face local image availability, before any rendering."""
from pathlib import Path
from hashlib import sha256
import re,json,subprocess,collections
from .missing_sources import supplement, api_rows, chinese, FIELDS
from .core_batch import DATA,SCANS
from .scan_inventory import OUT

# Verified by comparing the face title with the alternate filename in the local game.
ALIASES = {'52060':'52060b','52060b':'52060','11537':'11537a','11537b':'11537ab',
           '10016a':'10015-b1','10016ab':'10015-b1b','10016b':'10015-b2','10016bb':'10015-b2b',
           '11688a':'11688c','11688ab':'11688cb','11691b':'11691c','11691bb':'11691cb'}
ENGLISH_ZH = {'52060b','09768','09769','09770','12031'}
REVISIT = {'11691c','11691cb','11688c','11688cb'}
NO_PRINT = {'01000'}
FOLDER='扩展包-简中重制'
ZHDIR=SCANS/'zh/cards'
ENDIR=SCANS/'cards'

def read_catalog():
    live=OUT/'arkham-build-cn.json'
    local={r['code']:r for r in json.loads((DATA/'cards.json').read_text())}
    # Preserve real_* fields, artwork credits and pack metadata.
    for key,r in api_rows(live).items():
        local.setdefault(key,r)
    return supplement(local,live=live)

def simplified(deck):
    # OpenCC converts Traditional Chinese text, keeping code, IDs and markup intact.
    raw=json.dumps(deck,ensure_ascii=False)
    return json.loads(subprocess.run(['opencc','-c','t2s.json'],input=raw,text=True,capture_output=True,check=True).stdout)

def has_zh(r):
    return any(chinese(r.get(pre+field)) for field in FIELDS for pre in ('','back_'))

def images(row,deck):
    key=row['code']
    yield key,row
    if row.get('back_link_id'):
        linked=deck[row['back_link_id']]
        yield linked['code'],linked
    elif row.get('double_sided') or key in ('10016a','10016b'):
        yield key+'b',row

def published_images():
    """Local exports are usable in the game but cannot serve as original scans."""
    index = OUT / 'published-zh.json'
    return json.loads(index.read_text(encoding='utf-8')) if index.is_file() else {}


def image_key(key,row,folder):
    # Legacy scans used alternate filenames. After publication 52060 and
    # 52060b have also been corrected in place, so prefer the actual number.
    if folder == ZHDIR and key in ALIASES and not (OUT / 'published-zh.json').exists():
        return ALIASES[key]
    options=[key]
    if folder == ZHDIR and key in ALIASES and key not in ('52060', '52060b'):
        options.append(ALIASES[key])
    if key.endswith('a'):options.append(key[:-1])
    if key.endswith('b'):
        options.append(key[:-1]+'ab')
        if key.endswith('ab') and key[:-2] not in ('11688',):options.append(key[:-2]+'b')
    return next((k for k in options if (folder/(k+'.avif')).is_file()),None)

def inventory(deck):
    published = published_images()
    parents={r['back_link_id'] for r in deck.values() if r.get('back_link_id')}
    for k,row in sorted(deck.items()):
        if k in parents:continue
        faces=list(images(row,deck))
        if not any(has_zh(r) for key,r in faces):continue
        for i,(key,r) in enumerate(faces):
            zh=image_key(key,r,ZHDIR)
            en=image_key(key,r,ENDIR)
            reason='本地有图'
            if k in NO_PRINT:reason='非印刷占位'
            elif not zh:reason='缺图'
            elif zh in published:
                # A newly supplied scan should supersede our generated copy.
                if sha256((ZHDIR / (zh + '.avif')).read_bytes()).hexdigest() == published[zh]:
                    reason='本地重制'
            elif key=='82021':reason='误用背面'
            elif published and key=='52060b':reason='本地有图'
            elif zh in ENGLISH_ZH or (row['pack_code']=='core_2026' and k>='12105'):reason='英文占位'
            elif zh in REVISIT:reason='繁体或粗排'
            yield dict(card=k,face=key,back=bool(i),pack=row['pack_code'],group=row.get('encounter_code') or '',
                       name=r.get('name',''),kind=r['type_code'],zh=zh,en=en,reason=reason)

def wanted(deck):
    entries=list(inventory(deck))
    main={i['card'] for i in entries if i['reason'] not in ('本地有图','非印刷占位')}
    return {k:[i for i in entries if i['card']==k] for k in sorted(main)}

if __name__=='__main__':
    d=read_catalog()
    items=wanted(d)
    print('deck',len(d),sum(map(has_zh,d.values())),'wanted',len(items))
    for p in sorted({v[0]['pack'] for v in items.values()}):
        group=[k for k,v in items.items() if v[0]['pack']==p]
        print(p,len(group),' '.join(group[:14]))
    print('no sources',[(k,i['face']) for k,faces in items.items() for i in faces if not i['en']])
