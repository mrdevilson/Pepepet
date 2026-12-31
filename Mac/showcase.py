"""Render the same PNG sequences as the desktop app, with clip titles and chapter markers."""
import json,subprocess
from motion_preview import samples,displacement
from pathlib import Path
root=Path(__file__).resolve().parents[1]
items={r['name']:r for r in json.loads((root/'Model/actions.json').read_text())}
frames=root/'Frames/Mint'
sections=[
 ('Подхват и падение','Lift Held Squirm Fall Land'),
 ('Движение','Run Walk Sneak Jump Pounce Roll'),
 ('Подъём на окно','Reach Climb Mount'),
 ('Предметы','Typing Call Read Shades'),
 ('Игры','Ball Butterfly Mouse ChaseTail Dance'),
 ('Реакции','Wave Pet Beg Sniff Startle Sneeze Shake'),
 ('В простое','Idle IdleListen IdleDoze IdleTail IdlePaws'),
 ('Отдых и уход','Sit Knead Wash Scratch Stretch Sleep')]
sequence=[]
filters=[]
chapters=[';FFMETADATA1']
def label(text,x,y,size,color,first,last,bold=False):
    font='/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf'
    filters.append(f"drawtext=fontfile='{font}':text='{text}':fontsize={size}:fontcolor={color}:x={x}:y={y}:enable='between(n,{first},{last})'")
num=0
travel=[]
for title,listing in sections:
    for key in listing.split():
        first=len(sequence)
        num+=1
        entry=items[key]
        repeat={'Run':1,'Walk':3,'Sneak':4,'Climb':3}.get(key,1)
        files=samples(key,repeat)
        factor=60/entry['fps']*(2 if key in ['Lift','Fall','Land'] else 1)
        sequence.extend(files[int(i/factor)] for i in range(round(len(files)*factor)))
        end=len(sequence)-1
        chapters.extend(['[CHAPTER]','TIMEBASE=1/60',f'START={first}',f'END={end+1}',"title="+entry['title']])
        label(f'{num:02} / {len(items)}',55,43,25,'39674f',first,end,True)
        label(title,186,43,25,'627369',first,end)
        label(entry['title'],55,612,39,'17382d',first,end,True)
        filters.append(f"drawbox=x=55:y=679:w={int(num*1170/len(items))}:h=5:color=5ea967:t=fill:enable='between(n,{first},{end})'")
        if entry['speed']:
            distance,pos=displacement(key,repeat,660,f'n-{first+1}')
            travel.append(f"between(n,{first+1},{end+1})*({distance/2}-{pos})")
        if key=='Fall':fall=first
        if key=='Land':land=first
assert num == len(items) and set(" ".join(row[1] for row in sections).split())==set(items)
out=root/'Model/PepeCat.mp4'
meta=root/'Build/chapters.txt'
meta.write_text('\n'.join(chapters)+'\n')
# Use the same projected foot travel as the macOS player.
x='310+'+'+'.join(travel)
drop=f'clip(n/54,0,1)*(1-pow(clip((n-{fall})/{land-fall},0,1),2))'
chain=f"""
nullsrc=s=1280x720:r=60:d=0.04,format=gbrp,geq=r='251-18*Y/H':g='249-14*Y/H':b='235-22*Y/H',loop=-1:1:0,setpts=N[bg];
nullsrc=s=660x100:r=60:d=0.04,format=gbrap,geq=r='43':g='61':b='21':a='78*exp(-pow((X-325)/193,2)-pow((Y-50)/17,2))',loop=-1:1:0,setpts=N[shade];
[bg][shade]overlay=x='{x}':y=523:format=rgb[base];
[0:v]scale=660:660:flags=lanczos[cat];
[base][cat]overlay=x='{x}':y='-18-43*{drop}':shortest=1:format=rgb,
drawbox=x=55:y=679:w=1170:h=5:color=c9d5c2:t=fill,"""+','.join(filters)+',format=yuv420p'
proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','60','-vcodec','png','-i','-','-i',str(meta),'-map_metadata','1','-map_chapters','1','-filter_complex',chain,'-c:v','libx264','-crf','16','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
for file in sequence:proc.stdin.write(file.read_bytes())
proc.stdin.close()
raise SystemExit(proc.wait())
