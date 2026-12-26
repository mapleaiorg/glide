#!/bin/sh
# Reuse the native practice view without replacing the signed automation app.
set -eu
cd "$(dirname "$0")/.."
swift build -c release --product GlideApp
bin="$(swift build -c release --show-bin-path)"
app="build/Glide Practice.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp "$bin/GlideApp" "$app/Contents/MacOS/GlidePractice"
cp Resources/AppIcon.icns "$app/Contents/Resources/"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0">
<dict>
    <key>CFBundleIdentifier</key><string>org.mapleai.glide.practice</string>
    <key>CFBundleName</key><string>Glide Practice</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleExecutable</key><string>GlidePractice</string>
    <key>CFBundleIconFile</key><string>AppIcon.icns</string>
    <key>CFBundleVersion</key><string>1</string>
    <key>LSMinimumSystemVersion</key><string>14.0</string>
    <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST
plutil -lint "$app/Contents/Info.plist"
codesign --force --options runtime --sign - "$app"
codesign --verify --strict "$app"
