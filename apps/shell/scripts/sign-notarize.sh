#!/usr/bin/env bash
# Developer ID signing -> notarization -> stapled DMG (prescription item 3).
#
# Two-submission flow, deliberately: the .app is notarized and stapled BEFORE
# the DMG is built, so the app itself passes Gatekeeper offline (the rig's
# cold-walk installs without assuming network); then the DMG is signed,
# notarized, and stapled as the distribution artifact.
#
# One-time setup (App Store Connect API key from Users and Access -> Integrations):
#   apps/shell/scripts/sign-notarize.sh setup --key <AuthKey_XXX.p8> --key-id <XXX> --issuer <uuid>
# Then:
#   apps/shell/scripts/sign-notarize.sh run [path/to/Film Room.app]
#
# Requires: a "Developer ID Application" identity in the keychain, notarytool
# and stapler (Command Line Tools >= 13). GPL ffmpeg stays an exec'd sidecar
# (ADR-0003/0007): it is signed like every other Mach-O, never linked.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHELL_DIR="$(dirname "$HERE")"
ENTITLEMENTS="$SHELL_DIR/src-tauri/entitlements.plist"
PROFILE="filmroom-notary"
VOLNAME="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["productName"])' \
  "$SHELL_DIR/src-tauri/tauri.conf.json")"

die() { echo "sign-notarize: $*" >&2; exit 1; }

cmd="${1:-run}"
shift || true

if [[ "$cmd" == "preflight" ]]; then
  status=0
  for tool in codesign ditto hdiutil security spctl xcrun; do
    if command -v "$tool" >/dev/null; then
      echo "tool: PASS — $tool"
    else
      echo "tool: BLOCKED — $tool is unavailable" >&2
      status=1
    fi
  done
  if xcrun notarytool --version >/dev/null 2>&1 \
    && xcrun --find stapler >/dev/null 2>&1; then
    echo "Apple notarization tools: PASS"
  else
    echo "Apple notarization tools: BLOCKED — notarytool or stapler is unavailable" >&2
    status=1
  fi
  IDENTITY="$(security find-identity -v -p codesigning \
    | awk -F'"' '/Developer ID Application/ {print $2; exit}')"
  if [[ -n "$IDENTITY" ]]; then
    echo "Developer ID Application identity: PASS — $IDENTITY"
  else
    echo "Developer ID Application identity: BLOCKED — no valid identity in keychain" >&2
    status=1
  fi
  if xcrun notarytool history \
      --keychain-profile "$PROFILE" --output-format json >/dev/null 2>&1; then
    echo "notary profile: PASS — $PROFILE is accepted by Apple"
  else
    echo "notary profile: BLOCKED — $PROFILE is missing or rejected" >&2
    status=1
  fi
  if [[ "$status" == "0" ]]; then
    echo "signing preflight: PASS"
  else
    echo "signing preflight: BLOCKED" >&2
  fi
  exit "$status"
fi

if [[ "$cmd" == "setup" ]]; then
  key="" key_id="" issuer=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --key) key="$2"; shift 2 ;;
      --key-id) key_id="$2"; shift 2 ;;
      --issuer) issuer="$2"; shift 2 ;;
      *) die "unknown setup arg: $1" ;;
    esac
  done
  [[ -f "$key" && -n "$key_id" && -n "$issuer" ]] \
    || die "setup needs --key <p8> --key-id <id> --issuer <uuid>"
  xcrun notarytool store-credentials "$PROFILE" \
    --key "$key" --key-id "$key_id" --issuer "$issuer"
  echo "notary profile '$PROFILE' stored in keychain"
  exit 0
fi

[[ "$cmd" == "run" ]] || die "usage: sign-notarize.sh [setup|preflight|run] ..."

python3 "$SHELL_DIR/scripts/verify-ffmpeg-compliance.py"

APP="${1:-$SHELL_DIR/src-tauri/target/release/bundle/macos/$VOLNAME.app}"
[[ -d "$APP" ]] || die "no app bundle at $APP — build first (cargo tauri build)"
[[ -f "$ENTITLEMENTS" ]] || die "missing $ENTITLEMENTS"

IDENTITY="$(security find-identity -v -p codesigning \
  | awk -F'"' '/Developer ID Application/ {print $2; exit}')"
[[ -n "$IDENTITY" ]] || die "no 'Developer ID Application' identity in keychain"
echo "identity: $IDENTITY"

STAGE="$(mktemp -d /tmp/filmroom-dmg.XXXXXX)"
trap 'rm -rf "$STAGE"' EXIT

# --- 0. slim the built bundle ------------------------------------------------
# Before signing, never after: it changes bundle contents (see slim-bundle.sh).
echo "== slimming bundle"
"$HERE/slim-bundle.sh" "$APP"

# --- 1. deep sign, inside-out ------------------------------------------------
# Every Mach-O gets hardened runtime + timestamp. Only executables that host
# the Python stack need the entitlements; dylibs carry none.
echo "== signing nested Mach-Os"
find "$APP" -type f ! -name '*.py' ! -name '*.pyc' -print0 \
  | while IFS= read -r -d '' f; do
      case "$(file -b "$f")" in Mach-O*) printf '%s\0' "$f" ;; esac
    done > "$STAGE/machos" || true
n=0
while IFS= read -r -d '' f; do
  args=(--force --options runtime --timestamp --sign "$IDENTITY")
  case "$(file -b "$f")" in
    *executable*) args+=(--entitlements "$ENTITLEMENTS") ;;
  esac
  codesign "${args[@]}" "$f"
  n=$((n + 1))
done < "$STAGE/machos"
echo "   $n Mach-Os signed"

echo "== signing app bundle"
codesign --force --options runtime --timestamp \
  --entitlements "$ENTITLEMENTS" --sign "$IDENTITY" "$APP"
codesign --verify --deep --strict "$APP"
echo "   verify --deep --strict OK"

# --- 2. notarize + staple the app -------------------------------------------
echo "== notarizing app"
ditto -c -k --keepParent "$APP" "$STAGE/app.zip"
xcrun notarytool submit "$STAGE/app.zip" --keychain-profile "$PROFILE" --wait
xcrun stapler staple "$APP"
spctl --assess --type execute -v "$APP"
echo "   app notarized, stapled, Gatekeeper-assessed"

# --- 3. DMG: build, sign, notarize, staple -----------------------------------
echo "== building DMG"
DMG="$SHELL_DIR/src-tauri/target/release/bundle/macos/${VOLNAME// /-}.dmg"
"$HERE/build-dmg.sh" "$APP" "$DMG"
"$HERE/verify-dmg-layout.sh" "$DMG"
codesign --force --timestamp --sign "$IDENTITY" "$DMG"

echo "== notarizing DMG"
xcrun notarytool submit "$DMG" --keychain-profile "$PROFILE" --wait
xcrun stapler staple "$DMG"
spctl --assess --type open --context context:primary-signature -v "$DMG"

echo "DONE: $DMG"
