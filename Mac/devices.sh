#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
actions() {
    cat "$1"/Read[0-9]*.png "$1"/Beg[0-9]*.png "$1"/Shades[0-9]*.png "$1"/Typing[0-9]*.png "$1"/Call[0-9]*.png "$1"/Sniff[0-9]*.png
}
ffmpeg -loglevel error -y -framerate 25 -f image2pipe -vcodec png -i <(actions Frames) \
 -framerate 25 -f image2pipe -vcodec png -i <(actions Frames/Mint) \
 -filter_complex "
 nullsrc=s=896x448:r=25:d=0.04,format=gbrp,geq=r='201+45*Y/H':g='229+12*Y/H':b='219-4*Y/H',loop=-1:1:0,setpts=N[bg];
 [0:v][1:v]hstack=shortest=1[cats];
 [bg][cats]overlay=shortest=1:y=-30:format=rgb,format=yuv420p" \
 -an -c:v libx264 -crf 16 -movflags +faststart Model/Devices.mp4
