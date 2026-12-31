#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
v="$PWD/Build/vision"
export PYINSTALLER_CONFIG_DIR="$v/pyinstaller"
"$v/runtime/bin/pyinstaller" -y --clean --onedir --name PepepetVision --distpath "$v/dist" --workpath "$v/work" --specpath "$v" --exclude-module sympy --exclude-module tkinter "$PWD/Vision/analyze.py" > "$v/pack.log" 2>&1 || { tail -20 "$v/pack.log"; exit 1; }
"$v/dist/PepepetVision/PepepetVision" "$v" "$PWD/Vision/sample.jpg" "$v/test" 212
