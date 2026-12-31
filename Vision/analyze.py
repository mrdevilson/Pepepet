"""Single-shot offline wallpaper analysis. Coordinates are pixels relative to the top left."""
import time
START = time.perf_counter()
import json
from pathlib import Path
import sys
import cv2 as cv
import numpy as np
import onnxruntime as ort

NAMES = """—|Человек|Велосипед|Машина|Мотоцикл|Самолёт|Автобус|Поезд|Грузовик|Лодка|Светофор|Гидрант|—|Стоп|Паркомат|Скамейка|Птица|Кошка|Собака|Лошадь|Овца|Корова|Слон|Медведь|Зебра|Жираф|—|Рюкзак|Зонт|—|—|Сумка|Галстук|Чемодан|Фрисби|Лыжи|Сноуборд|Мяч|Воздушный змей|Бита|Перчатка|Скейтборд|Сёрф|Ракетка|Бутылка|—|Бокал|Чашка|Вилка|Нож|Ложка|Миска|Банан|Яблоко|Бутерброд|Апельсин|Брокколи|Морковь|Хот-дог|Пицца|Пончик|Торт|Стул|Диван|Растение|Кровать|—|Стол|—|—|Унитаз|—|Телевизор|Ноутбук|Мышь|Пульт|Клавиатура|Телефон|Микроволновка|Духовка|Тостер|Раковина|Холодильник|—|Книга|Часы|Ваза|Ножницы|Медвежонок|Фен|Зубная щётка""".split("|")
SUPPORT = {15,62,63,65,67}
MEAN = [.485,.456,.406]
STD = [.229,.224,.225]

def open_session(root,name):
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = 4
    return ort.InferenceSession(str(root/(name+'.onnx')),settings,providers=['CPUExecutionProvider'])

def run(root, name, rgb, size, mean=MEAN, std=STD, session=None):
    if session is None: session=open_session(root,name)
    arr = (cv.resize(rgb,(size,size),interpolation=cv.INTER_AREA)/255.0 - mean)/std
    arr = np.ascontiguousarray(arr.transpose(2,0,1)[None],dtype=np.float32)
    return session.run(None,{'image':arr})

def scene_scores(root,rgb,session):
    return run(root,'scene',rgb,224,[.48145466,.4578275,.40821073],
               [.26862954,.2613026,.2757771],session=session)[0][0]

def softmax(scores):
    values=np.exp(scores-scores.max())
    return values/values.sum()

def surroundings(root,rgb,items):
    # Local proposals only. A scene-classification crop is not a segmentation mask
    # and must never become a collision surface or an exclusion in platforms().
    names=json.loads((root/'scenes.json').read_text(encoding='utf-8'))
    entries=json.loads((root/'objects.json').read_text(encoding='utf-8'))
    h,w=rgb.shape[:2]
    n=min(w,h)
    crop=rgb[(h-n)//2:(h+n)//2,(w-n)//2:(w+n)//2]
    session=open_session(root,'scene')
    scores=scene_scores(root,crop,session)
    count=len(names)
    weights=softmax(scores[:count])
    winner=int(weights.argmax())
    share=float(weights[winner])
    scene_name=names[winner] if share>.31 else 'Не определена'
    if len(scores)<count+len(entries):raise ValueError('Rebuild TinyCLIP with the object vocabulary')
    def classify(piece):
        out=scene_scores(root,piece,session)[count:]
        index=int(out.argmax())
        if index>=len(entries):return None,0
        return entries[index],float(softmax(out)[index])
    # A small phone on a drawn desk can be mistaken for a closed book.
    for obj,mask in items:
        if obj['kind'] not in (84,75,77,64,86):continue
        x,y,b,c=cv.boundingRect(mask)
        if min(b,c)<25:continue
        pad=int(max(b,c)*.13)
        crop=rgb[max(y-pad,0):y+c+pad,max(x-pad,0):x+b+pad]
        label,p=classify(crop)
        if not label:continue
        device=obj['kind'] in (84,75) and label['kind']==77 and p>=.42
        bloom=obj['kind'] in (64,86) and label['action']=='Sniff' and label['kind']>100 and p>.47
        if device or bloom:
            obj.update(label=label['label'],kind=label['kind'],confidence=round(p,3),source='crop')
    guesses=[]
    proposals=[]
    for rows in (2,3):
        cols=max(2,min(6,round(rows*w/h)))
        side=int(min(w/cols,h/rows)*1.18)
        if side<52:continue
        for y in np.linspace(0,h-side,rows,dtype=int):
            for x in np.linspace(0,w-side,cols,dtype=int):
                region=rgb[y:y+side,x:x+side]
                if cv.cvtColor(region,cv.COLOR_RGB2GRAY).std()<15:continue
                item,p=classify(region)
                if item is None or p<.53:continue
                kind=item['kind']
                if kind<100 and kind not in (73,77,64):continue
                if any(o['kind']==kind for o,_ in items):continue
                # Require local agreement across two different crop scales.
                pad=int(side*.09)
                other,p2=classify(region[pad:-pad,pad:-pad])
                if other is None or kind!=other['kind'] or p2<.40:continue
                x0,y0,x1,y1=map(int,(x+pad,y+pad,x+side-pad,y+side-pad))
                proposals.append(dict(label=item['label'],kind=kind,confidence=round(min(p,p2),3),
                   source='region',paths=[[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]]))
    for obj in sorted(proposals,key=lambda v:-v['confidence']):
        if any(o['kind']==obj['kind'] for o in guesses):continue
        guesses.append(obj)
        if len(guesses)==4:break
    return scene_name,round(share,3),guesses

def depth_map(root,rgb):
    h,w=rgb.shape[:2]
    a,b=(max(1,round(v*392/max(h,w))) for v in (h,w))
    image=cv.resize(rgb,(b,a),interpolation=cv.INTER_AREA)
    x,y=(392-b)//2,(392-a)//2
    padded=cv.copyMakeBorder(image,y,392-y-a,x,392-x-b,cv.BORDER_REPLICATE)
    raw=run(root,'depth',padded,392)[0][0,y:y+a,x:x+b]
    lo,hi=np.percentile(raw,[2,98])
    normalized=np.clip((raw-lo)/max(hi-lo,1e-5),0,1)
    return cv.resize(normalized,(w,h))

def restore_table(root,rgb,items,depth,probs,masks,session):
    # COCO "dining table" is frequently weak on illustrations of work desks.
    # Require the same large region after mirroring, several desk objects and
    # a nearward depth ramp. Never lower the threshold for chairs.
    if any(obj['kind']==67 and obj['confidence']>=.45 for obj,_ in items):
        return
    h,w=depth.shape
    i=int(probs[:,67].argmax())
    confidence=float(probs[i,67])
    if confidence<.20 or probs[i].argmax()!=67:return
    raw=masks[i]>0
    x,y,bw,bh=cv.boundingRect(raw.astype(np.uint8))
    if bw<raw.shape[1]*.35 or y+bh<raw.shape[0]*.55:return
    types=set()
    for obj,m in items:
        if obj['kind'] not in (44,46,47,51,73,74,76,77,84,86):continue
        a,b,c,d=cv.boundingRect(m)
        if raw[max(0,int((b+d)/h*raw.shape[0])-4):int((b+d)/h*raw.shape[0])+5,
               int(a/w*raw.shape[1]):int((a+c)/w*raw.shape[1])+1].any():
            types.add(obj['kind'])
    if len(types)<2:return
    flipped,other=run(root,'nano',rgb[:,::-1],312,session=session)
    j=flipped[0,:,67].argmax()
    if flipped[0,j,67]<.16:return
    mirror=other[0,j,:,::-1]>0
    if np.count_nonzero(raw & mirror)<.58*np.count_nonzero(raw | mirror):return
    mask=(cv.resize((masks[i]+other[0,j,:,::-1])*.5,(w,h))>0).astype('uint8')
    ys,xs=np.nonzero(mask)
    if len(xs)<.05*w*h:return
    low,high=np.percentile(ys,[30,70])
    if np.median(depth[ys[ys>=high],xs[ys>=high]])-np.median(depth[ys[ys<=low],xs[ys<=low]])<.035:return
    contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    paths=[cv.approxPolyDP(c,max(1,w/850),True).reshape(-1,2).tolist() for c in contours if cv.contourArea(c)>.003*h*w]
    if paths:
        items[:]=[(o,m) for o,m in items if o['kind']!=67]
        items.append((dict(label='Стол',kind=67,confidence=round(confidence,3),paths=paths,verified=True),mask))

def refine_devices(rgb,found,session):
    """Recheck ambiguous flat objects at a larger scale, requiring spatial agreement."""
    for obj,mask in found:
        if obj['kind'] not in (75,84) or obj['confidence']>.8:continue
        x,y,w,h=cv.boundingRect(mask)
        if min(w,h)<22 or max(w,h)/min(w,h)>2.95:continue
        d=round(max(w,h)*.10)
        sl=np.s_[max(y-d,0):y+h+d,max(x-d,0):x+w+d]
        scores,masks=run(None,'nano',rgb[sl],312,session=session)
        i=int(scores[0,:,77].argmax())
        score=scores[0,i,77]
        if score<.68 or scores[0,i].argmax()!=77:continue
        part=mask[sl]
        predicted=cv.resize(masks[0,i],part.shape[::-1])>0
        if np.count_nonzero(predicted & part)<.54*np.count_nonzero(predicted | part):continue
        obj.update(kind=77,label=NAMES[77],confidence=round(float(score),3),source='detail')

def instances(root,rgb,depth):
    h,w=rgb.shape[:2]
    session=open_session(root,'nano')
    probs,masks=run(root,'nano',rgb,312,session=session)
    scores=probs[0].max(axis=1)
    found=[]
    for i in np.argsort(-scores)[:24]:
        if scores[i]<.40: break
        key=int(probs[0,i].argmax())
        if NAMES[key]=='—':continue
        mask=(cv.resize(masks[0,i],(w,h))>0).astype('uint8')
        if cv.countNonZero(mask)<w*h*.00016:continue
        contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
        paths=[cv.approxPolyDP(c,max(1,w/850),True).reshape(-1,2).tolist()
               for c in contours if cv.contourArea(c)>w*h*.0001]
        if not paths:continue
        found.append((dict(label=NAMES[key],kind=key,confidence=round(float(scores[i]),3),paths=paths),mask))
    refine_devices(rgb,found,session)
    restore_table(root,rgb,found,depth,probs[0],masks[0],session)
    return found

def spans(row):
    change=np.where(np.diff(np.pad(row.astype(np.int8),(1,1))))[0]
    return change.reshape(-1,2)

def chair_available(mask, items, bounds):
    """Prefer a missed perch over placing the cat on a backrest or a seated subject."""
    x,y,bw,bh=bounds
    top=max(0,y-bh//5)
    bottom=y+int(.79*bh)
    margin=bw//6
    for other,block in items:
        if other['kind'] in (1,16,17,18):
            # Occupants often carve a hole in the chair mask. Check the seat box
            # and the space above it, not just the intersection of both masks.
            area=block[top:bottom,x+margin:x+bw-margin]
            if cv.countNonZero(area)>.035*area.size:
                return False
    return True


def seat_span(mask, depth, line, bounds, foot):
    """Require an exposed shelf with depth increasing toward the camera.

    Compare the inner and outer seat bands and the back above them. A flat
    backrest has little gradient, or a gradient that continues up the back.
    Also require a visible front edge with a break in the silhouette below.
    """
    x,y,bw,bh=bounds
    radius=max(3,round(.064*bh))
    band=max(1,radius//3)
    if line-3*radius<y or line+3*radius>=y+bh:
        return None
    def mean_at(offset):
        row=line+offset*radius
        return depth[row-band:row+band+1,x:x+bw].mean(axis=0)
    back,near,far=mean_at(-3),mean_at(-1),mean_at(1)
    delta=far-near
    seated=(delta>.024) & (delta>1.5*np.abs(near-back)+.009)
    seated &= mask[line-radius-band:line+radius+band+1,x:x+bw].all(axis=0)
    # An uninterrupted vertical slab continuing below the candidate is unsafe.
    below=mask[line+2*radius:y+bh,x:x+bw].mean(axis=0)
    valid=seated & (below<.62)
    spans_ok=[(a,b) for a,b in spans(valid) if b-a>=max(foot,bw*.35)]
    if not spans_ok:return None
    a,b=max(spans_ok,key=lambda pair:pair[1]-pair[0])
    return x+int(a),x+int(b)


def platforms(items, gray, depth, size, bands=None):
    """Scan safe spans inside the furniture silhouette. Never use an entire detection box."""
    h,w=gray.shape
    foot=max(10,int(size*.42))
    head=int(.72*size)
    edges=cv.Canny(cv.GaussianBlur(gray,(5,5),0),40,120)
    lines=cv.HoughLinesP(edges,1,np.pi/180,threshold=max(14,foot//3),
                         minLineLength=foot*.66,maxLineGap=max(3,foot//8))
    levels=[]
    for x,y,u,v in [] if lines is None else lines[:,0]:
        if abs(v-y)<max(2,abs(u-x)*.13):
            levels.append((min(x,u),max(x,u),(v+y)/2))
    texture=cv.integral((edges>0).astype(np.uint8))
    output=[]
    for idx,(obj,mask) in enumerate(items):
        if obj['kind'] not in SUPPORT:continue
        bounds=cv.boundingRect(mask)
        x,y,bw,bh=bounds
        chair=obj['kind']==62
        if chair and not chair_available(mask,items,bounds):
            obj['reason']='Сиденье занято'
            continue
        if (obj['confidence']<.45 and not obj.get('verified')) or bw<foot or bh<max(6,.085*size):
            obj['reason']='Мало места или низкая уверенность'
            continue
        obj['reason']='Сиденье не видно' if chair else 'Нет свободного места' 
        table=obj['kind']==67
        start,end,target=(.02,.53,.22) if table else (.26,.80,.54)
        if obj.get('verified') and cv.countNonZero(mask)>bw*bh*.35:start,end,target=.24,.71,.42
        if chair:start,end,target=.42,.72,.56
        if obj['kind']==65:start,end,target=.10,.74,.39
        occupied=np.zeros_like(mask)
        for j,(other,block) in enumerate(items):
            if j!=idx and other['kind'] not in SUPPORT:
                occupied |= block
        # Keep feet and head clear of other detected objects, including cups.
        # Reserve clearance on both sides beyond the paws for head, tail and sleeping poses.
        margin=max(1,round(.15*size))
        blocks=cv.integral(cv.dilate(occupied,np.ones((1,2*margin+1),np.uint8)))
        thickness=max(2,int(.04*size))
        support=cv.erode(mask,np.ones((2*thickness+1,3),np.uint8),borderValue=0)
        # Extra collision strips on the tabletop. Objects behind the cat may be
        # occluded by its head, but no foreground object may intersect its paws.
        if table and bands is not None:
            top=max(head,y+int(start*bh))
            base=min(h-thickness,y+int(end*bh))
            for level in range(top,base,max(3,h//105)):
                clear=~occupied[level-thickness:level+thickness+1].any(axis=0)
                for u,v in spans(support[level].astype(bool) & clear):
                    if v-u<foot or np.ptp(depth[level,u:v])>.27:continue
                    bands.append(dict(index=idx,left=int(u),right=int(v),y=level,landing=int((u+v)//2)))
        best=None
        for line in range(max(head,y+int(start*bh)),min(h-thickness,y+int(end*bh)),max(2,h//210)):
            above=blocks[line+thickness]-blocks[line-head]
            free=above[1:]==above[:-1]
            row=support[line].astype(bool) & free
            if chair:
                seat=seat_span(mask,depth,line,bounds,foot)
                if seat is None:continue
                row[:seat[0]]=False
                row[seat[1]:]=False
            for left,right in spans(row):
                left,right=int(left),int(right)
                if right-left<foot:continue
                anchor=(left+right)//2
                if anchor<.4*size or anchor>w-.4*size:continue
                # Prefer continuous surfaces and reject abrupt foreground/background changes.
                strip=depth[line,anchor-foot//2:anchor+foot//2]
                if np.ptp(strip)>.33: continue
                edge=max((min(right,u)-max(left,l) for l,u,v in levels
                          if -size*.06 < line-v < size*.145), default=0)
                r=foot//2
                top=line-max(2,foot//4)
                bottom=line+thickness
                detail=(texture[bottom,anchor+r]-texture[top,anchor+r]
                        -texture[bottom,anchor-r]+texture[top,anchor-r])
                clutter=min(.26,detail/((bottom-top)*2*r)*3)
                score=(.36*min(1,(right-left)/(size*.92))+.24*max(0,min(1,edge/foot))
                       +.28*(1-abs((line-y)/bh-target))+.12*obj['confidence']-np.ptp(strip)*.5-clutter)
                if best is None or score>best[0]:
                    best=(score,dict(index=idx,left=left,right=right,y=line,landing=anchor))
        if best is not None:
            obj.pop('reason',None)
            output.append(best)
    return [v for _,v in sorted(output,key=lambda pair:-pair[0])]

def peak_memory_mib():
    if sys.platform=='win32':
        import ctypes as c
        from ctypes import wintypes as w
        class Counters(c.Structure):
            _fields_=[('size',w.DWORD),('faults',w.DWORD),('peak',c.c_size_t),
                      ('other',c.c_size_t*7)]
        stats=Counters()
        stats.size=c.sizeof(stats)
        process=c.windll.kernel32.GetCurrentProcess
        process.restype=w.HANDLE
        query=c.windll.psapi.GetProcessMemoryInfo
        query.argtypes=[w.HANDLE,c.POINTER(Counters),w.DWORD]
        return round(stats.peak/1048576) if query(process(),c.byref(stats),stats.size) else 0
    import resource
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(rss/(1048576 if sys.platform=='darwin' else 1024))

def analyze(root,image,size,folder):
    cv.setNumThreads(2)
    rgb=cv.cvtColor(image,cv.COLOR_BGR2RGB)
    depth=depth_map(root,rgb)
    items=instances(root,rgb,depth)
    label,share,guesses=surroundings(root,rgb,items)
    kinds={obj['kind'] for obj,_ in items if obj['confidence']>=.70}
    inferred=label
    if label in ('Спальня','Не определена','Гостиная'):
        if 65 in kinds and 63 not in kinds: inferred='Спальня'
        elif {63,72}<=kinds and 65 not in kinds: inferred='Гостиная'
    bands=[]
    spots=platforms(items,cv.cvtColor(image,cv.COLOR_BGR2GRAY),depth,size,bands)
    heat=cv.applyColorMap((depth*255).astype(np.uint8),cv.COLORMAP_MAGMA)
    ok,encoded=cv.imencode('.png',heat)
    if not ok:raise OSError('depth')
    (folder/'depth.png').write_bytes(encoded.tobytes())
    proximity=np.rint(cv.resize(depth,(64,40),interpolation=cv.INTER_AREA)*255).astype(np.uint8).tolist()
    return dict(bands=bands,proximity=proximity,width=image.shape[1],height=image.shape[0],size=size,scene=inferred,rawScene=label,share=share,
                objects=[v for v,_ in items]+guesses,spots=spots,ms=round((time.perf_counter()-START)*1000),
                peak=peak_memory_mib())

if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:
        assert 'CPUExecutionProvider' in ort.get_available_providers()
        assert peak_memory_mib()>0
        assert cv.imencode('.png',np.zeros((16,16,3),np.uint8))[0]
        print('Vision runtime OK')
        sys.exit(0)
    model_dir,source,out,size=sys.argv[1:]
    image=cv.imdecode(np.frombuffer(Path(source).read_bytes(),np.uint8),cv.IMREAD_COLOR)
    if image is None:raise ValueError('Image unreadable')
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    result=analyze(Path(model_dir),image,max(24,int(size)),out)
    (out/'world.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    print(result['scene'],result['share'],result['ms'],result['peak'],result['spots'])
