# Pepepet

[**English guide**](Docs/Guide.md) · [Руководство на русском](Docs/Guide.ru.md) · [Latest release](https://github.com/mrdevilson/Pepepet/releases/latest)

Mint and Pirog are animated cats that live on your desktop. Pick one up, drop it on a window and watch it catch the edge with its claws. Move the window and the cat rides along. Minimize it and the cat drops to the next surface.

## Download

| Platform | Ready-to-run app | How to start |
| --- | --- | --- |
| macOS 14+ · Apple Silicon | [**Download for Mac**](https://github.com/mrdevilson/Pepepet/releases/latest/download/Pepepet-macOS-arm64.zip) | Unzip, drag `Pepepet.app` into Applications and open it. |
| Windows 10/11 · x64 preview | [**Download for Windows**](https://github.com/mrdevilson/Pepepet/releases/latest/download/Pepepet-Windows-x64.zip) | Extract the whole ZIP. Open the `Pepepet` folder and double-click `Pepepet.exe`. |

Both downloads include the cats and offline vision models. No Unity or Python installation is needed. The Mac app is ad hoc signed and unnotarized. The Windows app is unsigned. See the [release notes and checksums](https://github.com/mrdevilson/Pepepet/releases/latest) for first-launch details.

English is the default. Right-click the cat and choose **Settings → Language** for Russian, Spanish, Simplified Chinese or German.

<p align="center">
  <img src="Docs/Reading.gif" width="328" alt="Mint and Pirog turn the pages of their books and ask for a treat.">
</p>

## What to try

- **Give the cat a route.** Draw a path across a desk in your wallpaper or outline an area where the cat can wander.
- **Watch it react.** A book prompts a page turn, flowers get a sniff and a sunny beach brings out sunglasses. Both cats have their own [reactions to 160 objects](Docs/Reactions.en.md).
- **Pick a pace.** Let the cat play on its own, or turn off **Autonomous actions** to keep walks and object reactions. You can still choose a specific animation at any time.
- **Make room for work.** Keep the cat on top or behind your windows. Right-click the cat or use its menu bar or tray icon to bring up the controls.

Wallpaper analysis runs locally. The cat uses window positions and sizes without reading the contents of other apps.

## Build from source

Follow the [macOS build guide](Docs/Build.md) or [Windows build guide](Docs/Windows.md) to export the shared animation frames and vision models. To preview Mint’s 41 clips in Unity 6000.0.80f1, open `Assets/PepeCat.unity`, press Play and use ← and →. Open `Assets/Studio.unity` for Pirog.

## Licenses

- Original source code and tools use the [MIT License](LICENSE).
- Original 3D models and animations use [CC BY-NC 4.0](LICENSE-ASSETS.md). Noncommercial use requires attribution.
- [Third-party materials](Vision/Notices.txt) retain their own terms.
