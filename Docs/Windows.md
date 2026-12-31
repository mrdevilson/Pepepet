# Pepepet for Windows

[**English guide**](Guide.md) · [Русский](Guide.ru.md) · [macOS build](Build.md) · [Home](../README.md)

The Windows preview runs a native WinForms desktop window. It uses the same Unity frames, animation timings, five languages, object catalog and ONNX models as the Mac app. Development targets **Windows 10/11 x64 with .NET Framework 4.8**. The [Windows checks](https://github.com/mrdevilson/Pepepet/actions/workflows/windows.yml) use Windows Server 2022. Testing on a hosted Windows desktop does not cover every Windows 10/11 graphics driver, display arrangement or wallpaper mode.

## Run a packaged copy

1. [Download Pepepet for Windows x64](https://github.com/mrdevilson/Pepepet/releases/latest/download/Pepepet-Windows-x64.zip). Extract the **entire** Windows ZIP to a writable folder. Keep `Frames`, `Vision`, `Strings.txt` and `actions.json` beside `Pepepet.exe`.
2. Double-click `Pepepet.exe`. The preview is unsigned. A complete package includes the vision runtime, so you do not need Unity or Python to use it.
3. Right-click the cat or click its notification area icon. Try **Animations → Props → Read a book**, then drag the cat above an open window and let go. Choose **Windows → Climb a window** for the climbing sequence. Leave at least two thirds of the cat’s height above the window.
4. Choose **Settings → Language** for English, Russian, Spanish, Simplified Chinese or German. Use **Quit Pepepet** to exit.

## Wallpaper and window behavior

**Settings → Wallpaper map…** opens the primary monitor’s static wallpaper. Analysis runs in a separate process and can take a few seconds. A blank background still supports a manual route.

- Click the picture for one spot. Drag to trace a path, or select **Area** and draw an outline. **Place on desktop** applies the selection. **Screen edge** clears the route and drops the cat.
- Right-click the map to mark a missing object or remove your marker. Apply the map, then choose a reaction under **Wallpaper objects**. An object needs a reachable support. Draw a point near it if the automatic surface is missing.
- **Settings → Analyze again** repeats detection. The app uses a temporary folder for the image and analysis files and removes it after the helper exits. It saves preferences, drawn routes and markers in `%LOCALAPPDATA%\Pepepet`.
- **Always on Top** allows app windows to support the cat. **On Desktop** puts the cat behind regular windows and turns off ledges. You can still reach the menu from the tray.
- Switching off **Autonomous actions** keeps walks and reactions to nearby objects. Manual animation commands remain available.

The preview handles the main monitor’s static wallpaper. Per-monitor wallpapers, spanning, tiling, live backgrounds and mixed display scaling can affect placement. The Windows map has simpler controls than the Mac inspector. File previews, the depth and mask toggles, and the green landing ring are currently Mac features.

## Build from a checkout

Use PowerShell in the project root with Python 3.12 x64 available as `python` and Unity 6000.0.80f1. The first build downloads libraries and vision model checkpoints. The Python tools use virtual environments inside `Build`.

### 1. Generate the animation frames

```powershell
$env:PYTHONUTF8 = '1'
python -m venv Build\rig-env
$rig = '.\Build\rig-env\Scripts\python.exe'
& $rig -m pip install numpy scipy pillow
& $rig Model\animate.py
& $rig Model\check_gestures.py
```

Open the project in Unity. In the **Pepepet** menu, run these commands in order. The menu names mention macOS because both desktop clients use the same output.

1. **Export macOS frames**
2. **Import animated Pepe and export Mac frames**
3. **Render carrying loops**
4. **Render window climbing for Pirog**
5. **Render Pirog desk reactions**

Run `& $rig Mac\check_frames.py`. There should be 1,715 Pirog and 3,418 Mint frames, including transitions. If you already have matching `Frames` from the macOS build, you can reuse them.

### 2. Build the host and analyzer

```powershell
.\Windows\host.ps1
.\Windows\helper.ps1
.\Windows\models.ps1
```

The host script compiles C# with the Windows .NET Framework compiler and runs a desktop smoke test. The helper script builds a portable Python runtime and tests its native dependencies. The models script downloads pinned checkpoints, verifies them, exports ONNX and checks the bundled sample. You can reuse `depth.onnx`, `nano.onnx`, `scene.onnx` and `scenes.json` from a matching macOS `Build/vision` directory in place of the last step. See [model sources and notices](../Vision/Notices.txt).

### 3. Assemble and test

```powershell
& $rig Windows\package.py --zip
$exe = '.\Build\Windows\Pepepet\Pepepet.exe'
Start-Process $exe -ArgumentList '--test' -Wait
Get-Content .\Build\Windows\Pepepet\test-result.txt
Start-Process $exe
```

The archive is `Build\Pepepet-Windows-x64.zip`. For a smaller manual-only package, run just `host.ps1` after exporting frames, then `& $rig Windows\package.py --without-vision --zip`. This variant skips automatic object detection and still supports manual markers and routes.

### CI scope

The manually dispatched **Windows desktop checks** workflow builds the host and helper and exercises the layered window, menus, mapped actions, movement and saved paths. It uses two real idle frames for its display checks. Its temporary **Windows-host** artifact contains the runtime components. Supply the full frame and model exports before running the packaging script. The optional vision step tests model conversion and inference separately. A normal checkout does not include generated frames or weights.
