#!/bin/bash
# Build the unsigned-but-verifiable .app. Signing/notarization is a separate,
# credentialed step and refuses until third-party source compliance is ready.
set -euo pipefail

SHELL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(cd "$SHELL_DIR/../.." && pwd)"

python3 "$SHELL_DIR/scripts/stage-release.py"
bash "$SHELL_DIR/scripts/fetch-vendor.sh" verify

mkdir -p "$SHELL_DIR/build"
(
  cd "$ROOT"
  shasum -a 256 uv.lock package-lock.json rust-toolchain.toml \
    apps/shell/release-profile.yml apps/shell/src-tauri/Cargo.lock \
    apps/shell/src-tauri/tauri.conf.json apps/shell/vendor/BUILD-MANIFEST.sha256 \
    > apps/shell/build/RELEASE-BUILD-MANIFEST.sha256
)

(
  cd "$SHELL_DIR"
  npx tauri build --bundles app
)
python3 "$SHELL_DIR/scripts/verify-bundle.py"
