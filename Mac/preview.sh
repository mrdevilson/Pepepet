#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
# At 25 fps. The cat crosses the floor during frames 160 to 199.
{
 cat Frames/Wave[0-9]*.png Frames/Idle[0-9]*.png
 cat Frames/WalkIn*.png Frames/Walk[0-9]*.png Frames/Walk[0-9]*.png
 cat $(ls -r Frames/WalkIn*.png)
 cat Frames/Jump[0-9]*.png Frames/Pet[0-9]*.png
 cat Frames/SitIn*.png Frames/Sit[0-9]*.png
 cat $(ls -r Frames/SitIn*.png)
 cat Frames/Stretch[0-9]*.png Frames/SleepIn*.png Frames/Sleep[0-9]*.png
 cat $(ls -r Frames/SleepIn*.png)
} | ffmpeg -loglevel error -y -f image2pipe -framerate 25 -vcodec png -i - -filter_complex "
 nullsrc=s=960x600:r=25:d=0.04,format=gbrp,geq=r='180+57*Y/H':g='217+25*Y/H':b='209+17*Y/H',loop=-1:1:0,setpts=N/25/TB[bg];
 nullsrc=s=448x448:r=25:d=0.04,format=gbrap,geq=r='49':g='80':b='74':a='80*exp(-pow((X-212)/110,2)-pow((Y-381)/19,2))',loop=-1:1:0,setpts=N/25/TB[shade];
 [shade][0:v]overlay=shortest=1:format=rgb,scale=560:560:flags=lanczos[cat];
 [bg][cat]overlay=x='411-5.1*clip(n-161,0,40)':y=12:shortest=1:format=rgb,format=yuv420p[out]
 " -map '[out]' -c:v libx264 -crf 16 -movflags +faststart Pirog.mp4
