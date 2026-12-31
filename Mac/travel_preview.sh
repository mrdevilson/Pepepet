#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
Build/Pepepet.app/Contents/MacOS/Pepepet --travel-demo "$@" | ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s 1280x800 -r 60 -i - -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart Model/Window.mp4
