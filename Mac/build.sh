#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
dir="Build/Pepepet.app/Contents"
for path in Frames Frames/Mint; do
    for clip in IdlePaws099 Read144 Beg064 Shades106 Held039 Mount029; do
        test -f "$path/$clip.png" || { echo "Missing $path/$clip.png. Export the Unity frames first." >&2; exit 1; }
    done
done
mkdir -p "$dir/MacOS" "$dir/Resources"
# The bundled arm64 NumPy wheel requires macOS 14. Keep this target
# independent of the SDK installed on the machine doing the packaging.
swiftc -target arm64-apple-macosx14.0 -O -module-cache-path "$PWD/Build/Modules" Mac/main.swift Mac/Language.swift Mac/Vision.swift Mac/Walk.swift Mac/Landing.swift Mac/Stride.swift Mac/Layer.swift Mac/Windows.swift Mac/Objects.swift Mac/Integration.swift Mac/Journey.swift Mac/TravelPreview.swift -o "$dir/MacOS/Pepepet"
bash Vision/package.sh "$dir/Resources"
mkdir -p "$dir/Resources/LICENSES"
cp LICENSE LICENSE-ASSETS.md "$dir/Resources/"
cp LICENSES/CC-BY-NC-4.0.txt "$dir/Resources/LICENSES/"
cp Frames/*.png "$dir/Resources/"
cp Model/actions.json Mac/Strings.txt "$dir/Resources/"
mkdir -p "$dir/Resources/Mint"
cp Frames/Mint/*.png "$dir/Resources/Mint/"
cat > "$dir/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleDevelopmentRegion</key><string>en</string>
<key>CFBundleDisplayName</key><string>Pepepet</string>
<key>CFBundleIdentifier</key><string>local.cat.pepepet</string>
<key>CFBundleExecutable</key><string>Pepepet</string>
<key>CFBundleName</key><string>Pepepet</string>
<key>CFBundleVersion</key><string>6</string>
<key>CFBundleShortVersionString</key><string>0.5.1</string>
<key>LSMinimumSystemVersion</key><string>14.0</string>
<key>LSUIElement</key><true/>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
codesign --force -s - Build/Pepepet.app
