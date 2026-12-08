#!/usr/bin/env bash
# Verify an already signed, notarized, and stapled Film Room app + DMG.
# This is deliberately separate from credential preflight and from the signing
# mutation so a frozen artifact can be rechecked without contacting Apple.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHELL_DIR="$(dirname "$HERE")"
DEFAULT_DIR="$SHELL_DIR/src-tauri/target/release/bundle/macos"
PRODUCT_NAME="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["productName"])' \
  "$SHELL_DIR/src-tauri/tauri.conf.json")"
APP="${1:-$DEFAULT_DIR/$PRODUCT_NAME.app}"
DMG="${2:-$DEFAULT_DIR/${PRODUCT_NAME// /-}.dmg}"

die() { echo "signed release verification: BLOCKED — $*" >&2; exit 1; }

[[ -d "$APP" ]] || die "missing app bundle: $APP"
[[ -f "$DMG" ]] || die "missing DMG: $DMG"

for tool in codesign hdiutil shasum spctl xcrun; do
  command -v "$tool" >/dev/null || die "$tool is unavailable"
done

codesign --verify --deep --strict "$APP"
xcrun stapler validate "$APP"
spctl --assess --type execute -v "$APP"

codesign --verify --strict "$DMG"
xcrun stapler validate "$DMG"
spctl --assess --type open --context context:primary-signature -v "$DMG"
"$HERE/verify-dmg-layout.sh" "$DMG"

python3 "$HERE/verify-bundle.py" "$APP"

echo "signed app executable SHA-256:"
shasum -a 256 "$APP/Contents/MacOS/film-room-shell"
echo "signed FFmpeg SHA-256:"
shasum -a 256 "$APP/Contents/Resources/vendor/ffmpeg-bin/ffmpeg"
echo "signed FFprobe SHA-256:"
shasum -a 256 "$APP/Contents/Resources/vendor/ffmpeg-bin/ffprobe"
echo "signed and stapled DMG SHA-256:"
shasum -a 256 "$DMG"
echo "signed release verification: PASS"
