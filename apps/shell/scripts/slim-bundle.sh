#!/usr/bin/env bash
# Remove what the Tauri resource copy leaves behind, in place.
#
#   apps/shell/scripts/slim-bundle.sh [path/to/Film Room.app]
#
# MUST run BEFORE signing — it changes bundle contents, and a signature taken
# first would no longer match. sign-notarize.sh calls it as its step 0; it is
# also runnable on its own so a rig can check a bundle without signing one.
# Idempotent: a second run finds nothing to do.
#
# Two things the copier leaves:
#   - the interpreter, three times. bin/python and bin/python3 are SYMLINKS in
#     the vendor directory; the resource copier dereferences them, so an 18M
#     binary ships three times. Restoring the links is the same bytes the
#     vendor build intended, 37M lighter, and codesign skips symlinks (it walks
#     -type f), so the real python3.12 is still signed exactly once.
#   - __pycache__ under the copied pipeline/: stale bytecode from whatever the
#     dev machine last ran. Python regenerates it; shipping it means shipping a
#     second, older copy of our own source.
#
# The vendored stdlib's own __pycache__ stays — that one is a real startup
# cache for code we did not write and are not editing.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHELL_DIR="$(dirname "$HERE")"
PRODUCT_NAME="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["productName"])' \
  "$SHELL_DIR/src-tauri/tauri.conf.json")"
APP="${1:-$SHELL_DIR/src-tauri/target/release/bundle/macos/$PRODUCT_NAME.app}"
[[ -d "$APP" ]] || { echo "slim-bundle: no app bundle at $APP" >&2; exit 1; }

before="$(du -sk "$APP" | cut -f1)"

PYBIN="$APP/Contents/Resources/vendor/python-runtime/bin"
if [[ -f "$PYBIN/python3.12" ]]; then
  for dup in python python3; do
    if [[ -f "$PYBIN/$dup" && ! -L "$PYBIN/$dup" ]]; then
      rm -f "$PYBIN/$dup"
      ln -s python3.12 "$PYBIN/$dup"
    fi
  done
fi

if [[ -d "$APP/Contents/Resources/pipeline" ]]; then
  find "$APP/Contents/Resources/pipeline" -name __pycache__ -type d -prune \
    -exec rm -rf {} +
fi

after="$(du -sk "$APP" | cut -f1)"
echo "slim-bundle: $(( (before - after) / 1024 ))M removed, bundle now $(( after / 1024 ))M"
