"""Audit every image used by the desktop player, including blends and braking."""
import json
from pathlib import Path
from PIL import Image, ImageChops
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
clips=json.loads((ROOT/'Model/actions.json').read_text())
orange={'Idle','Walk','Sit','Wave','Sleep','Stretch','Jump','Pet','Held','Typing','Call',
        'Read','Shades','Beg','Sniff','IdleListen','IdlePaws','IdleTail','IdleDoze','Reach','Climb','Mount'}

def sequences(mint):
    yield 'Pivot',13
    for item in clips:
        name=item['name']
        if not mint and name not in orange:continue
        if name in ('Sit','Sleep','Walk') or (mint and item['speed']):
            yield name+'In',item['entry'] if mint else 10
        yield name,20 if name=='Walk' and not mint else item['frames']
        if mint and item['speed']:
            for slot in range(8):yield f'{name}Stop{slot}_',item['exit']

def check(mint):
    folder=ROOT/'Frames'
    if mint:folder=folder/'Mint'
    clipped=defaultdict(list)
    changes=[];total=0
    for prefix,length in sequences(mint):
        prev=None
        for frame in range(length):
            file=folder/f'{prefix}{frame:03}.png'
            with Image.open(file) as im:
                assert im.size==(448,448) and im.mode=='RGBA',file
                alpha=im.getchannel('A')
            bounds=alpha.getbbox()
            assert bounds and bounds[2]-bounds[0]>100 and bounds[3]-bounds[1]>80,file
            if min(bounds[:2])<=0 or max(bounds[2:])>=448:clipped[prefix].append(frame)
            if prev is not None:
                area=sum(i*n for i,n in enumerate(prev.histogram()))/255
                delta=sum(i*n for i,n in enumerate(ImageChops.difference(alpha,prev).histogram()))/255
                changes.append((delta/area,file.name))
            prev=alpha
            total+=1
    print(folder.name, total,'frames. Largest silhouette changes',[(k,round(v,3)) for v,k in sorted(changes,reverse=True)[:6]])
    for key,frames in clipped.items():print('Clipped',key,len(frames),frames[:3],frames[-3:])
    return not clipped

if __name__=='__main__':
    assert all([check(False),check(True)]),'Check the camera margins above'
