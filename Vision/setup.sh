#!/bin/bash
# Build on Apple Silicon with Python 3.12. Only setup requires network access.
set -eu
cd "$(dirname "$0")/.."
v=Build/vision
python3.12 -m venv "$v/runtime"
python3.12 -m venv "$v/env"
"$v/runtime/bin/python" -m pip install numpy==2.2.4 opencv-python-headless==4.12.0.88 onnxruntime==1.20.1 pyinstaller==6.22.3
"$v/env/bin/python" -m pip install torch==2.9.1 torchvision==0.24.1 transformers==5.27.1 onnx==1.19.1 onnxruntime==1.20.1 numpy==2.2.4
"$v/env/bin/python" Vision/models.py
"$v/env/bin/python" Vision/export.py
"$v/runtime/bin/python" Vision/catalog.py
"$v/runtime/bin/python" Vision/reactions.py
cp Vision/objects.json "$v/"
"$v/env/bin/python" Vision/context.py
"$v/runtime/bin/python" Vision/test.py
bash Vision/bundle.sh
