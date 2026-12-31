# Export the same pinned ONNX files used by the macOS build.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8 = '1'
python -m venv Build\win-export
if ($LASTEXITCODE -ne 0) {throw 'Use Python 3.12 x64'}
$python = Join-Path $PWD 'Build\win-export\Scripts\python.exe'
& $python -m pip install --only-binary=:all: torch==2.9.1 torchvision==0.24.1 transformers==5.27.1 onnx==1.19.1 onnxruntime==1.20.1 numpy==2.2.4
if ($LASTEXITCODE -ne 0) {throw 'Failed to install conversion tools'}
foreach ($name in 'models','export','context') {
    & $python "Vision\$name.py"
    if ($LASTEXITCODE -ne 0) {throw "Failed in Vision/$name.py"}
}
Copy-Item Vision\objects.json Build\vision
$helper = 'Build\WinHost\Vision\PepepetVision\PepepetVision.exe'
if (Test-Path $helper) {
    & $helper 'Build\vision' 'Vision\sample.jpg' 'Build\win-example' 212
    if ($LASTEXITCODE -ne 0) {throw 'Windows vision inference failed'}
    $map = Get-Content 'Build\win-example\world.json' -Raw -Encoding UTF8 | ConvertFrom-Json
    $kinds = $map.spots | ForEach-Object { $map.objects[$_.index].kind }
    if (63 -notin $kinds -or 67 -notin $kinds) {throw 'Missing sofa or table'}
}
