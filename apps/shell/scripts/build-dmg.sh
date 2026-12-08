#!/usr/bin/env bash
# Build the drag-to-Applications DMG layout without requiring signing credentials.
# Signing and notarization remain the responsibility of sign-notarize.sh.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHELL_DIR="$(dirname "$HERE")"
VOLNAME="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["productName"])' \
  "$SHELL_DIR/src-tauri/tauri.conf.json")"
APP="${1:-$SHELL_DIR/src-tauri/target/release/bundle/macos/$VOLNAME.app}"
DMG="${2:-$SHELL_DIR/src-tauri/target/release/bundle/macos/${VOLNAME// /-}.dmg}"

die() { echo "build-dmg: $*" >&2; exit 1; }

[[ -d "$APP" ]] || die "no app bundle at $APP"
[[ -f "$APP/Contents/Info.plist" ]] || die "missing app Info.plist at $APP"
[[ "$DMG" == *.dmg ]] || die "output must end in .dmg: $DMG"
[[ "$DMG" != "$APP" && "$DMG" != "$APP/"* ]] \
  || die "DMG output cannot be inside the app bundle"

command -v ditto >/dev/null || die "ditto is unavailable"
command -v hdiutil >/dev/null || die "hdiutil is unavailable"

STAGE="$(mktemp -d /tmp/filmroom-dmg-layout.XXXXXX)"
cleanup() {
  rm -rf "$STAGE"
}
trap cleanup EXIT

mkdir -p "$(dirname "$DMG")" "$STAGE/volume"
ditto "$APP" "$STAGE/volume/$VOLNAME.app"
ln -s /Applications "$STAGE/volume/Applications"

hdiutil create \
  -volname "$VOLNAME" \
  -srcfolder "$STAGE/volume" \
  -ov \
  -format UDZO \
  "$DMG" >/dev/null

echo "DMG layout built: $DMG"
