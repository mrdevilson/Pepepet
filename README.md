# Pepepet

[**English guide**](Docs/Guide.md) · [Руководство на русском](Docs/Guide.ru.md) · [Build for macOS](Docs/Build.md) · [Build for Windows](Docs/Windows.md)

Mint and Pirog are animated cats that live on your desktop. Pick one up, drop it on a window and watch it catch the edge with its claws. Move the window and the cat rides along. Minimize it and the cat drops to the next surface.

<p align="center">
  <img src="Docs/Reading.gif" width="328" alt="Mint and Pirog turn the pages of their books and ask for a treat.">
</p>

## What to try

- **Give the cat a route.** Draw a path across a desk in your wallpaper or outline an area where the cat can wander.
- **Watch it react.** A book prompts a page turn, flowers get a sniff and a sunny beach brings out sunglasses. Both cats have their own [reactions to 160 objects](Docs/Reactions.en.md).
- **Pick a pace.** Let the cat play on its own, or turn off **Autonomous actions** to keep walks and object reactions. You can still choose a specific animation at any time.
- **Make room for work.** Keep the cat on top or behind your windows. Right-click the cat or use its menu bar or tray icon to bring up the controls.

## Getting started

| Platform | How to start |
| --- | --- |
| macOS on Apple Silicon | [Build the app](Docs/Build.md) and open `Build/Pepepet.app`. |
| Windows x64 · preview | [Build the Windows folder](Docs/Windows.md) and run `Pepepet.exe` alongside its data files. |
| Unity Editor | Open `Assets/PepeCat.unity` in Unity 6000.0.80f1, press Play and use ← and → to preview Mint’s 41 clips. Open `Assets/Studio.unity` for Pirog. |

The two desktop apps share the animation frames rendered in Unity. The repository contains source and models. Building a desktop app also generates the frames and downloads the vision weights. Wallpaper analysis runs locally. The cat uses window positions and sizes without reading the contents of other apps.

English is the default. **Settings → Language** also offers Russian, Spanish, Simplified Chinese and German.

## Licenses

- Original source code and tools use the [MIT License](LICENSE).
- Original 3D models and animations use [CC BY-NC 4.0](LICENSE-ASSETS.md). Noncommercial use requires attribution.
- [Third-party materials](Vision/Notices.txt) retain their own terms.
