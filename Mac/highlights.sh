#!/bin/bash
# Both cats use identical action timing on macOS. Use the last four seconds
# of each travel demo to show the actual 60 Hz window path.
set -euo pipefail
cd "$(dirname "$0")/.."
poses() {
    local clip
    for clip in Read Beg Shades IdleListen IdleDoze IdleTail IdlePaws; do
        cat "$1/$clip"[0-9]*.png
    done
}
ffmpeg -loglevel error -y -framerate 25 -f image2pipe -vcodec png -i <(poses Frames/Mint) \
 -framerate 25 -f image2pipe -vcodec png -i <(poses Frames) \
 -sseof -4 -i Model/Window.mp4 -sseof -4 -i Model/OrangeWindow.mp4 \
 -filter_complex "
 nullsrc=s=896x448:r=25:d=0.04,format=gbrp,geq=r='250-48*Y/H':g='248-17*Y/H':b='228-4*Y/H',loop=-1:1:0,setpts=N[bg];
 nullsrc=s=448x90:r=25:d=0.04,format=gbrap,geq=r='36':g='61':b='26':a='62*exp(-pow((X-206)/118,2)-pow((Y-45)/10,2))',loop=-1:1:0,setpts=N,split=2[s1][s2];
 [bg][s1]overlay=0:310:format=rgb[left];
 [left][s2]overlay=448:310:format=rgb[base];
 [0:v][1:v]hstack=shortest=1[cats];
 [base][cats]overlay=shortest=1:y=-32:format=rgb,format=yuv420p,fps=60,setsar=1[studio];
 [2:v]crop=800:800:328:0,scale=448:448,setpts=PTS-STARTPTS[leftcat];
 [3:v]crop=800:800:328:0,scale=448:448,setpts=PTS-STARTPTS[rightcat];
 [leftcat][rightcat]hstack=shortest=1,setsar=1[windows];
 [studio][windows]concat=n=2:v=1:a=0,format=yuv420p" \
 -an -c:v libx264 -crf 16 -movflags +faststart Model/Pepepet.mp4
# The two opening actions loop at the native frame rate in the README.
ffmpeg -v error -y -t 8.4 -i Model/Pepepet.mp4 -filter_complex \
 "fps=25,scale=592:-2:flags=lanczos,split[full][colors];[colors]palettegen=reserve_transparent=1[palette];[full][palette]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle" \
 -loop 0 Docs/Reading.gif
