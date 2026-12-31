#!/bin/bash
set -eu
v=Build/vision
out="$1/Vision"
mkdir -p "$out/Licenses"
cp "$v"/{scene.onnx,nano.onnx,depth.onnx,scenes.json} Vision/sample.jpg Vision/objects.json "$out/"
cp Vision/*.txt "$out/Licenses/"
python_license=$("$v/runtime/bin/python" -c 'from pathlib import Path; import sysconfig; print(Path(sysconfig.get_path("stdlib")) / "LICENSE.txt")')
cp "$python_license" "$out/Licenses/Python.txt"
cp "$v/runtime/lib/python3.12/site-packages/onnxruntime/ThirdPartyNotices.txt" "$out/Licenses/ONNX-ThirdPartyNotices.txt"
cp "$v/runtime/lib/python3.12/site-packages/cv2/LICENSE-3RD-PARTY.txt" "$out/Licenses/OpenCV-ThirdPartyNotices.txt"
cp "$v/runtime/lib/python3.12/site-packages/numpy-2.2.4.dist-info/LICENSE.txt" "$out/Licenses/NumPy-LICENSE.txt"
cp "$v/runtime/lib/python3.12/site-packages/cv2/LICENSE.txt" "$out/Licenses/OpenCV-Python.txt"
ditto "$v/dist/PepepetVision" "$out/PepepetVision"
