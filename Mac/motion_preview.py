"""Render the green cat's contact, push-off, landing and braking at the desktop cadence."""
from pathlib import Path
import json, subprocess

root=Path(__file__).resolve().parents[1]
frames=root/'Frames/Mint'
clips={x['name']:x for x in json.loads((root/'Model/actions.json').read_text())}

def samples(key,repeats=1):
    c=clips[key]
    intro=sorted(frames.glob(key+'In*.png'))
    main=[frames/f'{key}{i:03}.png' for i in range(c['frames'])]*repeats
    end=sorted(frames.glob(key+'Stop0_*.png')) if c['speed'] else intro[::-1]
    if c['speed']:assert len(intro)==c['entry'] and len(end)==c['exit']
    if key=='Sleep':end=[]
    return intro+main+end

def displacement(k,repeats,size,var):
    c=clips[k]
    ramp=c['entry']
    steady=repeats*c['frames']
    stop=c['exit']
    def integral(u):
        return f'(({u})*({u})*({u})*(1-0.5*({u})))'
    up=f'clip(({var})/{ramp},0,1)'
    down=f'clip(1-(({var})-{ramp+steady})/{stop},0,1)'
    pos=f'{ramp}*{integral(up)}+clip(({var})-{ramp},0,{steady})+{stop}*(0.5-{integral(down)})'
    pixels=c['speed']*size
    distance=(steady+(ramp+stop)/2)*pixels
    return distance,f'{pixels}*({pos})'

def main():
    outputs=[]
    for key,repeats,px in [('Walk',4,634),('Run',2,634),('Sneak',3,634),('Idle',1,1030)]:
        clip=clips[key]
        seq=samples(key,repeats)
        fps=clip['fps']
        if clip['speed']:
            distance,pos=displacement(key,repeats,px,'n-1')
            x=f'{(1536-px+distance)*.5}-{pos}'
        else:x=str((1536-px)/2)
        y=round(716-px*.89)
        filters=f"""
        nullsrc=s=1536x864:d=0.05:r={fps},format=gbrp,geq=r='250-17*Y/H':g='249-16*Y/H':b='235-21*Y/H',loop=-1:1:0,setpts=N[bg];
        nullsrc=s={px}x90:d=0.05:r={fps},format=gbrap,geq=r='53':g='45':b='31':a='84*exp(-pow((X-W*.48)/(W*.255),2)-pow((Y-45)/17,2))',loop=-1:1:0,setpts=N[shadow];
        [bg][shadow]overlay=x='{x}':y=661:format=rgb[base];
        [0:v]scale={px}:{px}:flags=lanczos[pet];
        [base][pet]overlay=x='{x}':y={y}:shortest=1:format=rgb,fps=60,format=yuv420p"""
        part=root/'Build'/('preview'+key+'.mp4')
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(fps),'-vcodec','png','-i','-','-filter_complex',filters,'-c:v','libx264','-crf','16',str(part)],stdin=subprocess.PIPE)
        for path in seq:p.stdin.write(path.read_bytes())
        p.stdin.close()
        if p.wait():raise RuntimeError(key)
        outputs.append("file '"+part.name+"'")
    index=root/'Build/preview.txt'
    index.write_text('\n'.join(outputs)+'\n')
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(index),'-c','copy','-movflags','+faststart',str(root/'Model/Motion.mp4')],check=True)
if __name__=='__main__':main()
