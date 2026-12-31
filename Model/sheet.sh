#!/bin/bash
set -eu
cd "$(dirname "$0")"
ffmpeg -loglevel error -y -i Front.png -i ThreeQuarter.png -i Back.png -filter_complex "
[0:v]crop=1120:1192:196:0[a];[2:v]crop=1120:1192:196:0[b];
[a][1:v][b]hstack=inputs=3[fg];
nullsrc=s=3752x1192:d=0.05,format=gbrp,geq=r='255-65*exp(-pow((Y-1045)/25,2))*(exp(-pow((X-560)/362,4))+exp(-pow((X-1876)/488,4))+exp(-pow((X-3192)/362,4)))':g='248-67*exp(-pow((Y-1045)/25,2))*(exp(-pow((X-560)/362,4))+exp(-pow((X-1876)/488,4))+exp(-pow((X-3192)/362,4)))':b='236-65*exp(-pow((Y-1045)/25,2))*(exp(-pow((X-560)/362,4))+exp(-pow((X-1876)/488,4))+exp(-pow((X-3192)/362,4)))'[bg];
[bg][fg]overlay=shortest=1:format=rgb" -frames:v 1 ThreeViews.png
sips -Z 1350 ThreeViews.png --out ../Build/PepePreview.png >/dev/null
