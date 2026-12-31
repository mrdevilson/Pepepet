# Pepepet user guide

**English** · [Русский](Guide.ru.md) · [Home](../README.md)

Pepepet shows one cat at a time. **Mint** is the green frog cat. **Pirog** is the orange tabby. Both can walk, fall, climb and use props. The desktop apps use transparent frames rendered from the Unity models.

<p align="center"><img src="Pepepet.png" width="360" alt="Mint and Pirog wearing sunglasses"></p>

## Start and control the cat

- **macOS 14 or later on Apple Silicon** — [download the Mac ZIP](https://github.com/mrdevilson/Pepepet/releases/latest/download/Pepepet-macOS-arm64.zip), unzip it, move `Pepepet.app` to Applications and open it. The Mac build has an ad hoc signature and is not notarized. See [Apple’s first-launch guidance](https://support.apple.com/en-us/102445) if you get a warning. The cat appears near the lower right of the screen.
- **Windows x64 preview** — [download the Windows ZIP](https://github.com/mrdevilson/Pepepet/releases/latest/download/Pepepet-Windows-x64.zip). Extract the entire folder before running `Pepepet.exe`. Keep the executable with its assets and helper. See the [Windows guide](Windows.md) for differences in wallpaper and window handling.

Both packages include the offline models. See the [latest release](https://github.com/mrdevilson/Pepepet/releases/latest) for SHA-256 checksums.

Right-click the cat to open its menu. If another app covers the cat, click the paw in the macOS menu bar or the Pepepet icon in the Windows notification area. Use **Quit Pepepet** to exit.

| Control | What it does |
| --- | --- |
| Pet | Switch between Pirog and Mint. |
| Size | Choose 150, 220 or 310. The anchor is at the paws, so changing size on a window keeps the cat on the edge. |
| Animations | Play a specific action even when autonomous actions are off. |
| Settings → Language | Switch between English, Russian, Spanish, Simplified Chinese and German. The choice is saved. |
| Settings → Always on Top | Keep the cat above ordinary windows and enable window ledges. |
| Settings → On Desktop | Keep the cat behind ordinary apps. Window ledges are disabled. |
| Settings → Perspective | Adjust the cat’s apparent size and stride based on depth and the height of its paws on the wallpaper. |

With **Autonomous actions** on, a click cycles through reactions. The cat normally rests for 20–40 seconds between activities and can climb windows on its own. With it off, the cat still walks and reacts to visible objects. Random games, varied idle poses and automatic climbs stop. A single spot without a path keeps the cat in place. Click a sleeping cat to wake it in either mode.

## Pick up and drop

Drag the cat. Mint also responds to a press of about a quarter of a second. The cat returns to its full size while held. Mint dangles by the scruff, moves its paws and sometimes squirms. Release to fall onto the nearest available support below the paws.

On macOS a green ring marks a nearby landing spot. A white ring means the bottom edge of the usable desktop. When the first wallpaper analysis is still running, the cat waits up to four seconds. If the wallpaper file is unavailable or analysis times out, the lower edge is the fallback. With perspective on, the apparent size on a mapped surface ranges from 48% to 100% of the selected size.

## Climb a window

1. Choose **Settings → Always on Top** and turn on **Windows → Walk on windows**.
2. Leave about two thirds of the cat’s size between the window and the top of the usable screen. Full-screen and maximized windows usually leave too little room.
3. Choose **Windows → Climb a window** or drag the cat above the top edge and release.

The cat approaches the side, reaches up with its claws, transfers its weight between the hind paws and pulls itself over the rim. Lower targets use a jump. The paw anchor sits four units below the frame to keep the rear paws in contact.

The cat follows the visible part of the ledge as you move or resize the window. If the window closes, minimizes or loses its usable edge, the cat falls. Use **Jump down** to leave manually. Moving a window to another monitor may break the attachment. The app uses window geometry and identifiers, without capturing window contents.

## Explore the wallpaper

### Map on macOS

1. Choose **Settings → Wallpaper map…** to open the living-room example. To work on your actual desktop, use **Wallpaper objects → Open wallpaper and mark objects…**. The command `open Build/Pepepet.app --args --vision` opens the example directly.
2. **Open…** previews any still photo without changing your wallpaper. **My Wallpaper** loads the background of the current monitor. Only that mode can place the cat on the desktop.
3. Click a numbered marker or choose a spot from the list. **Masks** shows detected contours, **Spots** displays walking limits, **Depth** shows relative depth and **Cat** toggles the preview. If no surface fits, the screen edge is available.
4. Select **Point / Path** and click once to set a stationary point. Drag to trace a path in any direction. Click a point on the path to change where the cat starts.
5. For free movement, select **Area** and outline a region. Closing a path also creates an area. The center of the paws stays inside it, while the body and tail may extend beyond it. Leave clearance around the edges and above the cat.
6. Use **Sit up** or **Put to sleep**, then **Place on desktop** or **Sleep on desktop**. Start a walk immediately with **Animations → Movement → Walk**.
7. An applied manual route is saved with that wallpaper and cat size. Applying an automatic spot or choosing **Analyze again** clears the manual route. After changing wallpaper, reload **My Wallpaper**.

### Object reactions

Click the name of a detected object in the map or choose it from **Wallpaper objects**. The cat walks to a reachable object or jumps between supports. If no safe landing exists, mark a nearby spot. On a manually drawn route, unattended reactions are limited to nearby objects.

Right-click the picture to mark an object the detector missed. Right-click an existing marker to remove it. A marker describes an object. Draw a path separately to define where the cat can stand. On macOS manual markers live in `tags.json` next to the cached map.

Both cats can type on a miniature laptop, make a pretend phone call, sniff flowers, turn the pages of a book, wear sunglasses or point to their mouths for a treat. These props are visual. The app sends no keystrokes or phone calls. Sleep always requires a command.

See the [English reaction table](Reactions.en.md) for all 160 objects and the corresponding action for each cat. The word *window* in the table means a window pictured in the wallpaper.

### What the analyzer sees

The local helper analyzes the wallpaper file or a selected image. RF-DETR supplies masks for 80 categories. TinyCLIP compares image regions with descriptions for another 80 categories. The ≈ symbol marks estimates. Those regions alone never create landing surfaces. TinyCLIP also compares 17 scene descriptions. Recognized objects help distinguish rooms. A bedroom or gym can influence the choice of activities on macOS.

Depth Anything estimates relative depth. A second pass can check a weak table detection using a mirrored image, nearby objects and depth changes. Several horizontal bands can support a landing even when the list shows one table. For chairs the analyzer checks occupancy, depth and clearance below the seat. It can miss usable seats, especially when their legs are hidden.

Still images with clear horizontal surfaces work best. Dynamic wallpapers, unusual crops, illustrations, perspective and partially obscured objects can produce errors. The cat does not disappear behind objects in a photograph. Use manual paths for sloping surfaces.

On macOS a reduced copy goes to a temporary directory and is removed after analysis. Up to 12 maps, including contours, scores and depth images, are cached in `~/Library/Caches/local.cat.pirog/worlds`. The cache key accounts for the cropped pixels, cat size and analyzer version. **Analyze again** bypasses the cache. For Windows storage and controls see [Windows](Windows.md).

## Animations

Mint has 41 clips. The menu offers 38 actions in seven groups. Reaching, climbing and pulling up play as part of a window climb. Pirog has 18 menu actions in the desktop app.

| Group | Examples |
| --- | --- |
| Props | Laptop, phone, book and sunglasses |
| Idle | Look around, listen, nod off, look at the tail and tap a paw |
| Movement | Walk, run, sneak, jump, pounce and roll |
| Play | Ball, mouse, butterfly, tail chase and dance |
| Rest & grooming | Sit, sleep, stretch, knead, groom and scratch an ear |
| Reactions | Pet, wave, ask for a treat, sniff, startle, sneeze and shake off |
| Pickup & fall | Lift by the scruff, dangle, squirm, fall and land |

Mint’s walking, running, sneaking, turning and braking use 60 frames per second. Climbing also uses 60 Hz. Most gestures run at 25 Hz. `Model/anatomy.py` uses fixed-length limb segments, rigid paws, recessed ears and eye movement. The stance paw compensates for screen movement. The side view stays the same on slopes. `Model/transitions.py` generates separate starts, pivots and eight braking phases per gait. On macOS, `Mac/Stride.swift` selects a braking phase based on the supporting paw and the remaining route.

## Preview in Unity

Open the project in Unity Hub with Unity 6000.0.80f1 and the Built-in Render Pipeline. Press Play in `Assets/PepeCat.unity` for Mint or `Assets/Studio.unity` for Pirog. Drag with the right mouse button to rotate, click to trigger a reaction or use the top number row. For Mint, ← and → cycle through all clips.

| Key | Clip | Action |
| --- | --- | --- |
| 1 | Idle | Breathe, blink and look around |
| 2 | Walk | Walk in place for game-object movement |
| 3 | Sit | Sit with tail curled |
| 4 | Wave | Raise a paw |
| 5 | Sleep | Lie down and close eyes |
| 6 | Stretch | Reach forward |
| 7 | Jump | Crouch, jump and land |
| 8 | Pet | Close eyes and lean into a touch |

`Assets/Pirog/PepeCat.prefab` contains Mint. `Assets/Pirog/Pirog.prefab` contains three deforming meshes, facial details, a collar and eight editable Legacy clips. Call `Pirog.Play` with indices 0–7. The preview uses the classic Input Manager. Window tracking and wallpaper interaction run in the desktop apps.

## Edit, export and test

Follow the [build guide](Build.md) for the exact export order and the [Windows instructions](Windows.md) for packaging on Windows. All paths below are relative to the repository root.

- **Pirog.** `Assets/Editor/Sculpt.cs` builds the head and body from smoothly blended distance fields. Rest coordinates in UV0 keep the markings in place. See `Kitten.cs`, `Motion.cs` and `Assets/Velvet.shader` for details, motion curves and shading. Back up hand edits before **Pepepet → Rebuild model and studio**. It overwrites the generated assets and Studio scene.
- **Mint.** `python3 Model/animate.py` reads `Model/PepeCat-Lite.glb` and builds a short coat, guard hairs, 111 bones, weights and 41 clips. `Model/moves.py` supplies the shared names and timings in `Model/actions.json`. Importing Mint updates the prefab, scene and 3,418 desktop frames. The older `Mint.prefab` exports separately to `Frames/MintLegacy`.
- **Blender.** Run `blender -b --factory-startup --python Model/open_rig.py` with Blender 5.1 after generating `Model/PepeCat-Animated.glb`. The resulting `Model/PepeCat-Animated.blend` has named timeline markers at 60 fps.
- **Motion checks.** `python3 Model/check_gestures.py` includes the joint, eye, loop and contact checks in `Model/check_motion.py`. Run `python3 Mac/check_frames.py` after rendering. For Unity batch playback, use `-batchmode -projectPath "$PWD" -executeMethod PlayCheck.Run` and add `-pepe` for Mint.
- **Vision.** `Vision/analyze.py` analyzes the image. `Vision/models.py`, `export.py` and `context.py` pin and convert the models. The macOS UI and geometry live in `Mac/Vision.swift`, `Walk.swift`, `Landing.swift` and `Windows.swift`. After changing mappings, run `Build/vision/runtime/bin/python Vision/catalog.py` and `python3 Vision/reactions.py`. A vocabulary or model change also requires `bash Vision/setup.sh` and a cache version update. After changing only the analyzer on Mac, run `bash Vision/bundle.sh` and `bash Mac/build.sh`. See [third-party notices](../Vision/Notices.txt) and [model notes in Russian](VisionLicenses.md).

### macOS test commands

Use `Build/Pepepet.app/Contents/MacOS/Pepepet` with one of the following flags. Run `Build/vision/runtime/bin/python Vision/test.py` separately for the model and surface tests.

| Flag | Checks |
| --- | --- |
| `--test`, `--window-test` | Frame availability, alpha and transitions |
| `--motion-test`, `--clock-test` | Pickup, release, movement and display timing |
| `--idle-test`, `--layer-test` | Languages, idle behavior and desktop layers |
| `--ledge-test` | Move, resize, cover, minimize and close a test window |
| `--interaction-test` | Device reactions and approaching flowers. Add `--orange` for Pirog. |
| `--vision-test --refresh` | Example analysis, paths, areas and a screenshot in `Build/Lab.png` |
| `--desktop-test` | Current wallpaper. Add `--table-test` only for an image with a visible table. |

### Local videos

With FFmpeg available, use `python3 Mac/showcase.py` for `Model/PepeCat.mp4` with 41 chapters, `python3 Mac/stride_preview.py` for `Model/Stride.mp4` and `python3 Mac/motion_preview.py` for `Model/Motion.mp4`. Run `bash Mac/preview.sh`, `bash Mac/pair.sh` or `bash Mac/devices.sh` for the original cat, paired poses or props. For the window demo, run `bash Mac/travel_preview.sh --orange`, rename `Model/Window.mp4` to `Model/OrangeWindow.mp4`, then run `bash Mac/travel_preview.sh && bash Mac/highlights.sh` to generate `Model/Pepepet.mp4`.
