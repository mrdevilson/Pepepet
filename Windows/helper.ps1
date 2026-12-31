# Bundle the on-device analyzer. The model files are added by package.py.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8 = '1'
$base = Join-Path $PWD 'Build\WinHost\Vision'
New-Item -ItemType Directory -Force -Path $base | Out-Null
python -m venv Build\win-runtime
if ($LASTEXITCODE -ne 0) {throw 'Use Python 3.12 x64'}
$python = Join-Path $PWD 'Build\win-runtime\Scripts\python.exe'
& $python -m pip install --only-binary=:all: numpy==2.2.4 opencv-python-headless==4.12.0.88 onnxruntime==1.20.1 pyinstaller==6.16.0
if ($LASTEXITCODE -ne 0) {throw 'Could not install the analysis runtime'}
& $python -m PyInstaller --clean --noconfirm --onedir --console --name PepepetVision --distpath $base --workpath Build\win-work --specpath Build --collect-binaries onnxruntime --exclude-module tkinter --exclude-module sympy Vision\analyze.py
if ($LASTEXITCODE -ne 0) {throw 'Could not package the analysis runtime'}
& "$base\PepepetVision\PepepetVision.exe" --self-test
if ($LASTEXITCODE -ne 0) {throw 'Bundled vision runtime check failed'}
& $python Windows\notices.py
if ($LASTEXITCODE -ne 0) {throw 'Could not collect third-party notices'}
