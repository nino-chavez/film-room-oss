#!/bin/bash
# Build a non-Developer-ID, sample-omitting app for packaged-shell validation only.
# This cannot create or satisfy the release package gate.
set -euo pipefail

SHELL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(cd "$SHELL_DIR/../.." && pwd)"
AUDIT_STAGE="$SHELL_DIR/build/pipeline-audit"
AUDIT_MANIFEST="$SHELL_DIR/build/AUDIT-BUILD-MANIFEST.sha256"
AUDIT_NAME="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["productName"])' \
  "$SHELL_DIR/src-tauri/tauri.audit.conf.json")"
AUDIT_APP="$SHELL_DIR/src-tauri/target/release/bundle/macos/$AUDIT_NAME.app"

case "$AUDIT_STAGE" in
  "$SHELL_DIR/build/pipeline-audit") ;;
  *) echo "audit build: unsafe stage path: $AUDIT_STAGE" >&2; exit 2 ;;
esac
# The guard is that the rm -rf target stays inside the bundle dir and carries the
# name the audit config declares — not that it matches a literal typed twice.
case "$AUDIT_APP" in
  "$SHELL_DIR/src-tauri/target/release/bundle/macos/"*.app) ;;
  *) echo "audit build: unsafe app path: $AUDIT_APP" >&2; exit 2 ;;
esac
[[ -n "$AUDIT_NAME" ]] || { echo "audit build: empty productName in tauri.audit.conf.json" >&2; exit 2; }

rm -rf "$AUDIT_STAGE" "$AUDIT_APP"
mkdir -p "$AUDIT_STAGE"
python3 "$ROOT/tests/stage_visual_shell.py" --destination "$AUDIT_STAGE" --omit-sample
bash "$SHELL_DIR/scripts/fetch-vendor.sh" verify

(
  cd "$ROOT"
  {
    shasum -a 256 \
      apps/shell/src-tauri/tauri.audit.conf.json \
      apps/shell/src-tauri/Cargo.lock \
      rust-toolchain.toml \
      apps/shell/vendor/BUILD-MANIFEST.sha256 \
      docs/terminology.md \
      tests/stage_visual_shell.py
    find apps/shell/build/pipeline-audit -type f -print0 \
      | sort -z | xargs -0 shasum -a 256
  } > apps/shell/build/AUDIT-BUILD-MANIFEST.sha256
)

(
  cd "$SHELL_DIR"
  npx tauri build --bundles app --no-sign --config src-tauri/tauri.audit.conf.json
)

RESOURCES="$AUDIT_APP/Contents/Resources"
mkdir -p "$RESOURCES/vendor"
cp -R "$SHELL_DIR/vendor/python-runtime" "$RESOURCES/vendor/python-runtime"
cp -R "$SHELL_DIR/vendor/ffmpeg-bin" "$RESOURCES/vendor/ffmpeg-bin"
cp -R "$AUDIT_STAGE" "$RESOURCES/pipeline"
cp -R "$SHELL_DIR/legal" "$RESOURCES/legal"
mkdir -p "$RESOURCES/docs"
cp "$ROOT/docs/terminology.md" "$RESOURCES/docs/terminology.md"
cp "$AUDIT_MANIFEST" "$RESOURCES/AUDIT-BUILD-MANIFEST.sha256"

python3 "$SHELL_DIR/scripts/verify-audit-bundle.py" "$AUDIT_APP"
echo "audit app ready (ad hoc linker signature only; not a release artifact): $AUDIT_APP"
