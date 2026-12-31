"""One uncut traversal using actual gait, pivot and stopping samples from the app."""
from motion_preview import root,frames,clips,samples,displacement
import subprocess

files=[]
def gait(name,repeats):
    start=len(files)
    files.extend(samples(name,repeats))
    return displacement(name,repeats,width,f'n-{start+1}')
def turn():
    start=len(files)
    files.extend(frames/f'Pivot{min(i,24-i):03}.png' for i in range(24))
    return start+12

width=700
distance,walk=gait("Walk",4)
left=turn()
sprint,run=gait("Run",2)
right=turn()
_,slow=gait("Sneak",2)
for i in range(120):
    files.append(frames/f'Idle{int(i*25/60):03}.png')
x=f'{(1728-width-sprint)/2+distance}-({walk})+({run})-({slow})'
chain=f"""
nullsrc=s=1728x870:d=0.05:r=60,format=gbrp,geq=r='249-17*Y/H':g='248-16*Y/H':b='235-21*Y/H',loop=-1:1:0,setpts=N[wall];
nullsrc=s={width}x86:d=0.05:r=60,format=gbrap,geq=r='56':g='54':b='24':a='80*exp(-pow((X-W*.5)/(W*.25),2)-pow((Y-43)/18,2))',loop=-1:1:0,setpts=N[shade];
[wall][shade]overlay=x='{x}':y=657:format=rgb[base];
[0:v]hflip=enable='between(n,{left},{right-1})',scale={width}:{width}:flags=lanczos[pet];
[base][pet]overlay=x='{x}':y=88:shortest=1:format=rgb,format=yuv420p"""
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','60','-vcodec','png','-i','-',
                    '-filter_complex',chain,'-c:v','libx264','-crf','16','-movflags','+faststart',str(root/'Model/Stride.mp4')],stdin=subprocess.PIPE)
for path in files:p.stdin.write(path.read_bytes())
p.stdin.close()
raise SystemExit(p.wait())
