#!/bin/bash
# Build the unsigned-but-verifiable Windows NSIS installer, cross-compiled
# from macOS (ADR-0010 W2; docs/launch/windows-build.md). Mirrors
# build-release.sh: stage -> vendor verify -> manifest -> bundle -> verify.
# Authenticode signing is a separate, credentialed step (W4) and only happens
# after the unsigned partner walk passes (ADR-0010 sequencing).
#
# Toolchain: rustup target x86_64-pc-windows-msvc, cargo-xwin (fetches the
# MSVC CRT/SDK on first run — cached under ~/Library/Caches/cargo-xwin),
# brew llvm (clang-cl + lld-link; Xcode's toolchain cannot emit/link PE),
# makensis (brew nsis) for the installer.
set -euo pipefail

SHELL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="x86_64-pc-windows-msvc"

die() { echo "windows release build: $*" >&2; exit 1; }

if [[ -z "${FILM_ROOM_WINDOWS_LOCK_MODE:-}" ]]; then
  exec python3 "$SHELL_DIR/scripts/windows_build_lock.py" release -- \
    bash "$0" "$@"
fi

for tool in cargo-xwin git makensis rustup python3 shasum npx 7zz \
            file x86_64-w64-mingw32-objdump; do
  command -v "$tool" >/dev/null || die "required tool is missing: $tool"
done
[[ "$(cargo-xwin --version)" == "cargo-xwin 0.23.0" ]] \
  || die "cargo-xwin is not the pinned 0.23.0 release"
rustup target list --installed | grep -qx "$TARGET" \
  || die "rust target $TARGET is not installed (rustup target add $TARGET)"
# brew llvm is keg-only (clang-cl, llvm-lib); lld is its own formula
# (lld-link). Surface the keg, then require all three.
[[ -d /opt/homebrew/opt/llvm/bin ]] && export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
for tool in clang-cl llvm-lib lld-link; do
  command -v "$tool" >/dev/null \
    || die "$tool is missing (brew install llvm lld)"
done

[[ -z "${XWIN_CACHE_DIR+x}" ]] \
  || die "XWIN_CACHE_DIR overrides are outside the W2 evidence contract"
unset XWIN_VARIANT XWIN_INCLUDE_ATL XWIN_INCLUDE_DEBUG_LIBS \
  XWIN_INCLUDE_DEBUG_SYMBOLS
export XWIN_CROSS_COMPILER="clang-cl"
export XWIN_VERSION="17"
export XWIN_SDK_VERSION="10.0.26100"
export XWIN_CRT_VERSION="14.44.17.14"

# Populate a fresh default cache before its exact bytes are captured. The
# shared manifest validates DONE plus every SDK/CRT file and safe symlink, so a
# successful cargo-xwin early return is not itself treated as evidence.
cargo-xwin cache xwin \
  --cross-compiler "$XWIN_CROSS_COMPILER" \
  --xwin-version "$XWIN_VERSION" \
  --xwin-sdk-version "$XWIN_SDK_VERSION" \
  --xwin-crt-version "$XWIN_CRT_VERSION"

python3 "$SHELL_DIR/scripts/stage-release.py"
bash "$SHELL_DIR/scripts/fetch-vendor-windows.sh" verify
python3 "$SHELL_DIR/scripts/verify-windows-sidecars.py" --ffmpeg-only
python3 "$SHELL_DIR/scripts/write_windows_release_manifest.py"

BUNDLE_DIR="$SHELL_DIR/src-tauri/target/$TARGET/release/bundle/nsis"
# The exact output name comes from tauri.conf.json — never glob the bundle
# dir, which keeps prior-version installers around (a stale pick would bind
# the recorded sha256 to the wrong artifact).
INSTALLER="$BUNDLE_DIR/$(python3 - "$SHELL_DIR/src-tauri/tauri.conf.json" <<'PY'
import json, sys
conf = json.load(open(sys.argv[1]))
print(f"{conf['productName']}_{conf['version']}_x64-setup.exe")
PY
)"
rm -f "$INSTALLER"

(
  cd "$SHELL_DIR"
  [[ "$(npx --no-install tauri --version)" == "tauri-cli 2.11.2" ]] \
    || die "local Tauri CLI is not the locked 2.11.2 release"
  npx --no-install tauri build --ci --no-sign \
    --runner cargo-xwin --target "$TARGET" -- --locked
)

# Structural verification — what a Mac can prove about a Windows installer.
[[ -f "$INSTALLER" ]] || die "expected installer missing: $INSTALLER"
[[ "$(file -b "$INSTALLER")" == PE32*Nullsoft* ]] \
  || die "installer is not an NSIS PE executable: $(file -b "$INSTALLER")"
python3 "$SHELL_DIR/scripts/verify-installer-windows.py" "$INSTALLER"
shasum -a 256 "$INSTALLER"
echo "unsigned Windows installer ready: $INSTALLER ($(du -sh "$INSTALLER" | cut -f1))"
echo "next: docs/launch/windows-build.md § On-Windows verification, then the W3 partner walk"
