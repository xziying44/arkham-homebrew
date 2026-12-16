"""Infer text lines from Chinese print scans; store geometry, never the scanned glyphs."""
import numpy as np
from PIL import Image, ImageFilter


def ink_mask(path, kind, back=False):
    w,h = (1049,739) if kind=='investigator' else (739,1049)
    with Image.open(path) as ref:
        g = ref.convert('L').resize((w,h), Image.Resampling.LANCZOS)
    a = np.array(g, np.int16)
    # Local contrast removes paper gradients, including shadows near the edges.
    low = np.asarray(g.filter(ImageFilter.GaussianBlur(5)), np.int16)
    dark = (low-a > 26) & (a < 169)
    if kind=='investigator' and back:
        dark[:142] = dark[681:] = dark[:, :56] = dark[:, 992:] = False
        for y in range(449):
            dark[y,:max(354, 396-y//14)] = False
        dark[449:483,:227] = False
    elif kind=='investigator':
        dark[:174] = dark[590:] = dark[:,:618] = dark[:,1007:] = False
    else:
        left, top, bottom = {'asset':(34,660,930),'event':(69,691,917),'skill':(65,726,939),
                            'treachery':(56,733,958),'enemy':(31,226,501)}[kind]
        dark[:top] = dark[bottom:] = dark[:,:left] = dark[:,w-left:] = False
        if kind == 'asset':
            dark[890:,595:] = False
            dark[900:,250:486] = False
        if kind == 'event':
            dark[861:,:108] = dark[861:,631:] = False
    return dark


def bands(ink, kind, back, weak):
    """Separate neighboring lines at projection minima, including tightly set italics."""
    if kind=='event' and weak:
        ink[:729]=False
    if kind=='enemy':
        ink[:235]=ink[478:]=False
        ink[:270,:77]=ink[:270,662:]=False
    if kind=='investigator' and back:
        ink[:,982:]=False
    rows = ink.sum(axis=1)
    density = np.convolve(rows,[.25,.5,.25],mode='same')
    active = np.flatnonzero(density > 4)
    lines=[]
    for band in np.split(active,np.flatnonzero(np.diff(active)>3)+1):
        if len(band)<10:continue
        top, end = int(band[0]),int(band[-1])+1
        n = max(1,round((end-top+4)/(33 if back or (end-top>53 and end-top<65) else 36)))
        cuts=[top]
        for i in range(1,n):
            mid=round(top+(end-top)*i/n)
            cuts.append(mid-7+int(np.argmin(density[mid-7:mid+8])))
        cuts.append(end)
        for start,stop in zip(cuts,cuts[1:]):
            hits=np.flatnonzero(density[start:stop]>4)+start
            if len(hits)<13:continue
            a,b=int(hits[0]),int(hits[-1]+1)
            # Trim isolated noise from borders and deck decoration.
            cols=np.flatnonzero(ink[a:b].sum(axis=0)>1)
            runs=[r for r in np.split(cols,np.flatnonzero(np.diff(cols)>33)+1) if len(r)>=9]
            if not runs:continue
            left,right=int(runs[0][0]),int(runs[-1][-1])+1
            if right-left < 18 or b-a<17:continue
            lines.append([left,a,right,b])
    return lines


# Short end-of-line landmarks disambiguate equal-width CJK glyphs near the
# photo and the stamp. Ignore landmarks that do not occur in the current text.
LANDMARKS = {
    '60572': {1: ']获', 2: '得d。'},
    '60364': {1:'如果你发', 3:'连接地点。', 4:'亲爱的。”'},
    '60376': {3:'地点。', 4:'亲爱的。”'},
    '12001b': {10:'继续', 11:'滨水', 12:'说黑', 13:'偶然。'},
    '12007b': {9:'自己会'},
    '12010': {6:'将你所', 7:'支援返回', 9:'真正的'},
    '12010b': {8:'神秘的', 9:'内容。', 10:'法的诱', 11:'渎的文', 12:'勇气，', 13:'能否掌'},
    '12013b': {9:'把她', 10:'身上有', 11:'拉自由', 12:'她要'},
}


def match_lines(items, boxes, code=None):
    """Dynamic programming over measured ink spans and shaped glyph advances."""
    widths=[0]
    stops=set()
    for j,i in enumerate(items):
        widths.append(widths[-1]+i.obj.width)
        if j and (i.y-items[j-1].y)>i.obj.font_size*1.315:
            stops.add(j)
    if not boxes or not widths[-1]:return []
    ratio=sum(r-l+5 for l,_,r,_ in boxes)/widths[-1]
    if not .75<ratio<1.27:return []
    anchors = {}
    for n, suffix in LANDMARKS.get(code, {}).items():
        ends = [j for j in range(1, len(items)+1)
                if ''.join(i.obj.text for i in items[max(0,j-len(suffix)):j]).endswith(suffix)]
        if len(ends) == 1:
            anchors[n] = ends[0]
    states={0:(0,[])}
    for line,(x,y,right,bottom) in enumerate(boxes):
        candidates={}
        target=right-x+5
        for start,(cost,path) in states.items():
            for end in range(start+1,min(len(items)+1,start+52)):
                width=widths[end]-widths[start]
                if width>target*1.52+25:break
                if not width or width<target*.7-25:continue
                if (end==len(items)) != (line==len(boxes)-1):continue
                score=cost+((width*ratio-target)/19)**2
                if line+1 in anchors and end != anchors[line+1]:
                    score += 100
                if end<len(items):
                    if items[end].obj.text in '，。！？；：、)）]”､:.' or items[end-1].obj.text in '([（“+':
                        score+=20
                    if end in stops:score-=7
                    if items[end].obj.text in ('【','j','k','l') and items[end].obj.font_name=='arkham-icons':
                        score-=2
                if any(start<s<end for s in stops):continue
                if end in candidates and score>=candidates[end][0]:continue
                w=round(max(.845*width,min(1.11*width,target)))
                left=x-2
                if left+w>1023: left=1023-w
                # Keep the baseline aligned with the scan's visible glyphs.
                height=items[start].obj.font_size
                new_y=round((y+bottom)/2-height*.54)
                candidates[end]=(score,path+[[end,int(left),new_y,w]])
        states=dict(sorted(candidates.items(),key=lambda a:a[1][0])[:16])
    return states.get(len(items),(None,[]))[1]


def checked_bands(code, boxes):
    """Measured exceptions for this print run, in the renderer's coordinate space.

    Scan grain, ornate corners and the investigator photo can touch an ink line.
    These measurements describe the printed whitespace, not the translated text.
    """
    if not boxes:
        return boxes
    boxes = [box.copy() for box in boxes]
    # The lower cut-off hides the last credit or flavour line on these scans.
    if code in ('60364','60376') and len(boxes)==4:
        boxes.append([315,909,427,937])
    if code == '60572' and len(boxes) == 4:
        # The skill mask skips 65 px of border, but this printing starts at 37.
        # Include the trailing white space of the final punctuation as well.
        boxes[0][0:3:2] = [39, 620]
        boxes[1][0:3:2] = [39, 119]
        boxes[2][0:3:2] = [236, 501]
        boxes[3][0:3:2] = [146, 590]
    if code=='60355' and len(boxes)==5:
        boxes.append([213,947,519,976])
    if code=='60451b' and len(boxes)==15:
        boxes=boxes[:13]
        boxes[0][2]=645
        boxes[8][0]=85
        for line in boxes[9:]:line[0]=75
    if code in ('60459','60461','60474','60481','60482'):
        boxes[0][2]=224
    if code=='12005':
        boxes[-1:]=[[88,888,642,917],[154,920,576,948]]
    if code=='12011':
        boxes[0][2]=441
    if code in ('12059','12062','12068','12071'):
        boxes[0][2]=232
    if code=='12064' and len(boxes)>=5:
        boxes[0][2]=587
        boxes[-1:]=[[78,898,662,927],[141,931,507,958]]
        boxes[4][0:3:2]=[74,652]
    if code=='12068' and len(boxes)>1:
        boxes.pop()
        boxes[-1][2]=212
    if code=='12010' and len(boxes)==10:
        boxes[8][0:3:2]=[670,959]
        boxes[9][0:3:2]=[750,865]
    if code=='12010b' and len(boxes)==15:
        boxes[0]=[389,150,642,181]
        boxes.pop()
        for line in boxes[8:]:line[0]=72
    if code=='12004b' and len(boxes)>7:
        boxes[7][0]=367
    if code=='12013b' and len(boxes)>8:
        boxes[7][0]=355
        boxes[8][0]=119
    if code in ('12001','12004','12007','12010','12013'):
        # Allow clearance under the maker's fixed trait baseline. Taper the
        # adjustment away before the elder sign line, leaving flavour in place.
        delta=max(0,186-boxes[0][1]+2)
        for index, box in enumerate(boxes[:5]):
            shift=round(delta*(5-index)/5)
            box[1]+=shift
            box[3]+=shift
    if code.endswith('b'):
        for box in boxes:
            if 420 < box[1] < 470:
                box[0]=max(box[0],351)
    if code=='12010b' and len(boxes)==14:
        boxes[8][0]=86
    if code=='12007b' and len(boxes)==14:
        boxes[8][0]=311
    return boxes
