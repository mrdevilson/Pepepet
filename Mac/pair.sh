#!/bin/bash
# Side-by-side preview of the exported Unity poses. 25 fps, matching the app.
set -eu
cd "$(dirname "$0")/.."
sequence() {
 local src="$1"
 cat "$src"/Wave[0-9]*.png "$src"/Idle[0-9]*.png "$src"/Held[0-9]*.png
 cat "$src"/Jump02[3-9].png "$src"/Stretch[0-9]*.png "$src"/SleepIn*.png "$src"/Sleep[0-9]*.png
}
ffmpeg -loglevel error -y -framerate 25 -f image2pipe -vcodec png -i <(sequence Frames) \
 -framerate 25 -f image2pipe -vcodec png -i <(sequence Frames/Mint) \
 -filter_complex "
 nullsrc=s=896x448:r=25:d=0.04,format=gbrp,geq=r='182+58*Y/H':g='219+22*Y/H':b='211+20*Y/H',loop=-1:1:0,setpts=N/25/TB[bg];
 [0:v][1:v]hstack=shortest=1[cats];
 [bg][cats]overlay=shortest=1:y=-14:format=rgb,format=yuv420p" \
 -an -c:v libx264 -crf 16 -movflags +faststart Pets.mp4
