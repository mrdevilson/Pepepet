# Compile the desktop host with the .NET Framework compiler included on Windows.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$out = Join-Path $PWD 'Build\WinHost'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$files = (Get-ChildItem 'Windows\*.cs').FullName
& $compiler /nologo /target:winexe /platform:x64 /codepage:65001 /optimize+ /reference:System.Drawing.dll /reference:System.Windows.Forms.dll /reference:System.Runtime.Serialization.dll /reference:System.Core.dll "/out:$out\Pepepet.exe" $files
if ($LASTEXITCODE -ne 0) {throw 'C# compilation failed'}
$test = Join-Path $PWD 'Build\WinSmoke'
New-Item -ItemType Directory -Force -Path "$test\Frames\Mint","$test\Vision" | Out-Null
Copy-Item "$out\Pepepet.exe",'Mac\Strings.txt','Model\actions.json' -Destination $test
Copy-Item 'Vision\objects.json' "$test\Vision"
Copy-Item 'Windows\Tests\Mint.png' "$test\Frames\Mint\Idle000.png"
Copy-Item 'Windows\Tests\Pirog.png' "$test\Frames\Idle000.png"
$proc = Start-Process "$test\Pepepet.exe" -WorkingDirectory $test -ArgumentList '--smoke-test' -Wait -PassThru
Get-Content "$test\test-result.txt"
if ($proc.ExitCode -ne 0) {throw 'Windows desktop smoke test failed'}
