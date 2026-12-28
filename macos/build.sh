#!/bin/bash
set -euo pipefail
test "$(uname -m)" = arm64
BASE="$PWD/history-beta/LocalCutout-History"
OUT="$PWD/build-mac"
APP="$OUT/LocalCutout.app"
R="$APP/Contents/Resources"
mkdir -p "$R/service" "$APP/Contents/MacOS"
python3 package_panel.py
cp -R "$BASE/app" "$BASE/run.py" "$BASE/portable_bootstrap.py" "$BASE/THIRD_PARTY_NOTICES.md" LocalCutout-PS-2.0.ccx "$R/service/"
cp macos/mac_peer.py "$R/service/app/mac_peer.py"
python3 macos/labels.py "$R/service"
cp macos/Info.plist "$APP/Contents/"
cp plugin/brand.png "$R/"
icons="$OUT/Product.iconset"
mkdir -p "$icons"
for size in 16 32 128 256 512; do
 sips -z "$size" "$size" plugin/brand.png --out "$icons/icon_${size}x${size}.png" >/dev/null
 sips -z "$((size*2))" "$((size*2))" plugin/brand.png --out "$icons/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$icons" -o "$R/Product.icns"
export MACOSX_DEPLOYMENT_TARGET=15.0
swiftc -swift-version 5 -O macos/Menu.swift -o "$APP/Contents/MacOS/LocalCutout"
export UV_PYTHON_INSTALL_DIR="$OUT/tools"
uv python install --no-bin 3.12
python_root="$(dirname "$(dirname "$(uv python find --managed-python 3.12)")")"
cp -R "$python_root" "$R/python"
py="$R/python/bin/python3.12"
export PYTHONDONTWRITEBYTECODE=1
UV_PYTHON_DOWNLOADS=never uv pip install --python "$py" --target "$R/python/lib/python3.12/site-packages" --only-binary :all: -r macos/requirements.txt
"$py" -c 'import platform,sys;print(sys.prefix);assert platform.machine()=="arm64" and sys.prefix.endswith("/Resources/python")'
"$py" macos/test_peer.py
"$py" macos/seal.py "$APP"
codesign --force --sign - --timestamp=none "$APP"
codesign --verify --deep --strict "$APP"
mkdir "$OUT/disk"
mv "$APP" "$OUT/disk/"
ln -s /Applications "$OUT/disk/Applications"
cp macos/使用说明.txt "$OUT/disk/"
hdiutil create -ov -fs HFS+ -format UDZO -volname "LocalCutout 2.0" -srcfolder "$OUT/disk" "$OUT/LocalCutout-2.0-macOS-arm64.dmg"
cd "$OUT"
hdiutil verify *.dmg
shasum -a 256 *.dmg | tee SHA256.txt
