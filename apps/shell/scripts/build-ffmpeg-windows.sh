#!/usr/bin/env bash
# Cross-build the Windows x64 FFmpeg sidecars Film Room ships (ADR-0010 W2)
# and assemble the corresponding-source bundle that travels with the app.
# Mirrors build-ffmpeg.sh: same pinned sources, same fail-closed recipe, same
# legal-evidence flow. Differences, all deliberate:
#   - mingw-w64 cross toolchain instead of clang/arm64
#   - no videotoolbox/audiotoolbox/neon (ADR-0010: the Apple hwaccel was
#     compiled in but never load-bearing — the render chain is libx264 +
#     vidstab + colortemperature, all portable)
#   - zlib built from pinned source for the target (macOS used the system one;
#     mingw ships none)
#   - capture devices off (--disable-devices, lavfi indev kept for the smoke
#     render): mingw enables dshow/gdigrab/vfwcap unconditionally, dragging in
#     AVICAP32.dll — dead weight in a file-transcode sidecar
#   - capability probes and the smoke render need EXECUTION: they run under
#     wine when present, otherwise they are recorded as deferred-to-Windows in
#     the receipt. Structural checks (PE32+, system-DLL-only imports) always
#     run.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHELL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_MODE="false"
if [[ -f "$SHELL_DIR/src-tauri/tauri.conf.json" ]]; then
  REPO_MODE="true"
  VENDOR="$SHELL_DIR/vendor-windows"
  DOWNLOADS="$VENDOR/dl/ffmpeg-source"
  BIN_DIR="$VENDOR/ffmpeg-bin"
  SOURCE_BUNDLE="$SHELL_DIR/legal/dist/ffmpeg-source-windows"
else
  # The copy shipped in the corresponding-source bundle is independently
  # runnable. It consumes the bundled archives and keeps all regenerated
  # outputs below an adjacent rebuild-output/ directory.
  VENDOR="$SCRIPT_DIR/rebuild-output/vendor-windows"
  DOWNLOADS="$SCRIPT_DIR/sources"
  BIN_DIR="$VENDOR/ffmpeg-bin"
  SOURCE_BUNDLE="$SCRIPT_DIR/rebuild-output/ffmpeg-source-windows"
fi

CROSS="x86_64-w64-mingw32"

FFMPEG_VERSION="8.0.1"
X264_COMMIT="b35605ace3ddf7c1a5d67a2eb553f034aef41d55"
VIDSTAB_VERSION="1.1.1"
PKGCONF_VERSION="2.5.1"
ZLIB_VERSION="1.3.1"

FFMPEG_ARCHIVE="ffmpeg-${FFMPEG_VERSION}.tar.xz"
X264_ARCHIVE="x264-${X264_COMMIT}.tar.bz2"
VIDSTAB_ARCHIVE="vid.stab-v${VIDSTAB_VERSION}.tar.gz"
PKGCONF_ARCHIVE="pkgconf-${PKGCONF_VERSION}.tar.xz"
ZLIB_ARCHIVE="zlib-${ZLIB_VERSION}.tar.gz"

FFMPEG_URL="https://ffmpeg.org/releases/${FFMPEG_ARCHIVE}"
X264_URL="https://code.videolan.org/videolan/x264/-/archive/${X264_COMMIT}/${X264_ARCHIVE}"
VIDSTAB_URL="https://github.com/georgmartius/vid.stab/archive/refs/tags/v${VIDSTAB_VERSION}.tar.gz"
PKGCONF_URL="https://distfiles.ariadne.space/pkgconf/${PKGCONF_ARCHIVE}"
# github release URL: zlib.net keeps only the current release at the top path
ZLIB_URL="https://github.com/madler/zlib/releases/download/v${ZLIB_VERSION}/zlib-${ZLIB_VERSION}.tar.gz"

FFMPEG_SHA="05ee0b03119b45c0bdb4df654b96802e909e0a752f72e4fe3794f487229e5a41"
X264_SHA="6eeb82934e69fd51e043bd8c5b0d152839638d1ce7aa4eea65a3fedcf83ff224"
VIDSTAB_SHA="9001b6df73933555e56deac19a0f225aae152abbc0e97dc70034814a1943f3d4"
PKGCONF_SHA="cd05c9589b9f86ecf044c10a2269822bc9eb001eced2582cfffd658b0a50c243"
ZLIB_SHA="9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23"

die() { echo "ffmpeg windows build: $*" >&2; exit 1; }

if [[ "${1:-}" == "--print-build-contract" ]]; then
  echo "repo_mode=$REPO_MODE"
  echo "downloads=$DOWNLOADS"
  echo "binary_output=$BIN_DIR"
  echo "source_output=$SOURCE_BUNDLE"
  exit 0
elif [[ "$#" -ne 0 ]]; then
  echo "usage: $0 [--print-build-contract]" >&2
  exit 64
fi

if [[ "$REPO_MODE" == "true" \
    && -z "${FILM_ROOM_WINDOWS_LOCK_MODE:-}" ]]; then
  [[ -f "$SHELL_DIR/scripts/windows_build_lock.py" ]] \
    || die "repository Windows build lock helper is missing"
  exec python3 "$SHELL_DIR/scripts/windows_build_lock.py" ffmpeg-build -- \
    bash "$0" "$@"
fi

[[ "$(uname -s)" == "Darwin" ]] || die "cross recipe runs on the macOS build machine"
# nasm: x264's x86_64 asm needs it (the arm64 recipe uses clang's integrated
# assembler); building --disable-asm would gut encode speed on the CPU-bound
# target platform.
for tool in "${CROSS}-gcc" "${CROSS}-windres" "${CROSS}-objdump" \
            cmake curl file make nasm python3 shasum tar; do
  command -v "$tool" >/dev/null || die "required build tool is missing: $tool"
done

MINGW_GCC_VERSION="$("${CROSS}-gcc" --version | sed -n '1p')"
CMAKE_VERSION="$(cmake --version | sed -n '1p')"
MAKE_VERSION="$(make --version | sed -n '1p')"
NASM_VERSION="$(nasm -v)"
HOST_PYTHON_VERSION="$(python3 --version 2>&1)"
BUILD_HOST_ARCH="$(uname -m)"

mkdir -p "$DOWNLOADS"

fetch() { # url sha destination
  local url="$1" sha="$2" destination="$3"
  if [[ ! -f "$destination" ]] \
      || ! echo "$sha  $destination" | shasum -a 256 -c - >/dev/null 2>&1; then
    curl -fL --retry 2 --connect-timeout 20 --max-time 300 \
      -o "$destination" "$url"
  fi
  echo "$sha  $destination" | shasum -a 256 -c -
}

fetch "$FFMPEG_URL" "$FFMPEG_SHA" "$DOWNLOADS/$FFMPEG_ARCHIVE"
fetch "$X264_URL" "$X264_SHA" "$DOWNLOADS/$X264_ARCHIVE"
fetch "$VIDSTAB_URL" "$VIDSTAB_SHA" "$DOWNLOADS/$VIDSTAB_ARCHIVE"
fetch "$PKGCONF_URL" "$PKGCONF_SHA" "$DOWNLOADS/$PKGCONF_ARCHIVE"
fetch "$ZLIB_URL" "$ZLIB_SHA" "$DOWNLOADS/$ZLIB_ARCHIVE"

WORK="$(mktemp -d /private/tmp/filmroom-ffmpeg-win-build.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT
PREFIX="$WORK/prefix"
mkdir -p "$PREFIX" "$WORK/build-pkgconf" "$WORK/build-vidstab"

tar -xf "$DOWNLOADS/$FFMPEG_ARCHIVE" -C "$WORK"
tar -xf "$DOWNLOADS/$X264_ARCHIVE" -C "$WORK"
tar -xf "$DOWNLOADS/$VIDSTAB_ARCHIVE" -C "$WORK"
tar -xf "$DOWNLOADS/$PKGCONF_ARCHIVE" -C "$WORK"
tar -xf "$DOWNLOADS/$ZLIB_ARCHIVE" -C "$WORK"

JOBS="$(sysctl -n hw.logicalcpu 2>/dev/null || echo 4)"

# pkgconf runs on the HOST (build tool only) — native build, same as macOS.
(
  cd "$WORK/build-pkgconf"
  "$WORK/pkgconf-${PKGCONF_VERSION}/configure" \
    --prefix="$PREFIX" --disable-shared --enable-static
  make -j"$JOBS" install
)

# Everything below is TARGET (Windows x64) code.
(
  cd "$WORK/zlib-${ZLIB_VERSION}"
  CHOST="$CROSS" ./configure --prefix="$PREFIX" --static
  make -j"$JOBS" install
)

(
  cd "$WORK/x264-${X264_COMMIT}"
  ./configure --prefix="$PREFIX" --host="$CROSS" --cross-prefix="${CROSS}-" \
    --enable-static --disable-cli \
    --disable-lsmash --disable-swscale --disable-ffms --disable-opencl
  make -j"$JOBS" install-lib-static
)

cmake -S "$WORK/vid.stab-${VIDSTAB_VERSION}" -B "$WORK/build-vidstab" \
  -DCMAKE_SYSTEM_NAME=Windows -DCMAKE_SYSTEM_PROCESSOR=x86_64 \
  -DCMAKE_C_COMPILER="${CROSS}-gcc" -DCMAKE_RC_COMPILER="${CROSS}-windres" \
  -DCMAKE_FIND_ROOT_PATH="$PREFIX" \
  -DCMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER \
  -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=ONLY \
  -DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=ONLY \
  -DCMAKE_INSTALL_PREFIX="$PREFIX" \
  -DBUILD_SHARED_LIBS=OFF -DUSE_OMP=OFF -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build "$WORK/build-vidstab" --parallel "$JOBS" --target install

(
  cd "$WORK/ffmpeg-${FFMPEG_VERSION}"
  ./configure \
    --prefix="$PREFIX/ffmpeg-install" \
    --enable-cross-compile --cross-prefix="${CROSS}-" \
    --arch=x86_64 --target-os=mingw32 \
    --disable-shared --enable-static --disable-doc --disable-debug \
    --disable-ffplay --disable-autodetect \
    --disable-devices --enable-indev=lavfi \
    --enable-gpl --enable-libx264 --enable-libvidstab --enable-zlib \
    --pkg-config="$PREFIX/bin/pkgconf" --pkg-config-flags=--static \
    --extra-cflags="-I$PREFIX/include" \
    --extra-ldflags="-static -L$PREFIX/lib"
  # EXESUF: mingw targets name the make targets ffmpeg.exe/ffprobe.exe
  make -j"$JOBS" ffmpeg.exe ffprobe.exe
)

FFMPEG="$WORK/ffmpeg-${FFMPEG_VERSION}/ffmpeg.exe"
FFPROBE="$WORK/ffmpeg-${FFMPEG_VERSION}/ffprobe.exe"
[[ -f "$FFMPEG" && -f "$FFPROBE" ]] || die "cross build produced no .exe outputs"

# Structural verification — always runs.
for executable in "$FFMPEG" "$FFPROBE"; do
  [[ "$(file -b "$executable")" == PE32+*x86-64* ]] \
    || die "wrong binary format: $executable ($(file -b "$executable"))"
  unexpected="$("${CROSS}-objdump" -p "$executable" | awk '/DLL Name:/{print $3}' \
    | grep -Eiv '^(ADVAPI32|KERNEL32|msvcrt|USER32|SHELL32|WS2_32|ole32|OLEAUT32|bcrypt|CRYPT32|GDI32|IMM32|PSAPI|SETUPAPI|SHLWAPI|VERSION|Secur32|Avrt|api-ms-[a-z0-9-]+)\.dll$' || true)"
  [[ -z "$unexpected" ]] \
    || die "binary imports a non-system DLL (static link leak): $unexpected"
done

# Capability + smoke — execution needed; wine when available, else deferred.
PROBE_LEVEL="structural-only (wine absent; capability + smoke render deferred to a Windows machine — run docs/launch/windows-build.md § On-Windows verification)"
WINE_EXECUTION="not_available"
WINE="$(command -v wine64 || command -v wine || true)"
if [[ -n "$WINE" ]]; then
  filters="$("$WINE" "$FFMPEG" -hide_banner -filters 2>/dev/null)"
  for filter in vidstabdetect vidstabtransform colortemperature; do
    grep -q "$filter" <<<"$filters" || die "built FFmpeg is missing $filter"
  done
  "$WINE" "$FFMPEG" -hide_banner -encoders 2>/dev/null | grep -q 'libx264' \
    || die "built FFmpeg is missing libx264"
  "$WINE" "$FFMPEG" -hide_banner -loglevel error -f lavfi \
    -i testsrc2=size=640x360:rate=30:duration=2 \
    -c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p -an "$WORK/input.mp4"
  "$WINE" "$FFMPEG" -hide_banner -loglevel error -i "$WORK/input.mp4" \
    -vf "vidstabdetect=result=$WORK/transforms.trf" -f null -
  "$WINE" "$FFMPEG" -hide_banner -loglevel error -i "$WORK/input.mp4" \
    -vf "vidstabtransform=input=$WORK/transforms.trf:smoothing=15,colortemperature=temperature=6500" \
    -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -an "$WORK/output.mp4"
  "$WINE" "$FFPROBE" -v error -select_streams v:0 -show_entries stream=codec_name \
    -of default=noprint_wrappers=1:nokey=1 "$WORK/output.mp4" | grep -q h264 \
    || die "FFmpeg smoke render was not H.264"
  PROBE_LEVEL="wine-probed (filters + libx264 + stabilization/grade/H.264 smoke render)"
  WINE_EXECUTION="passed"
fi

rm -rf "$BIN_DIR"
mkdir -p "$BIN_DIR"
cp "$FFMPEG" "$FFPROBE" "$BIN_DIR/"

# Corresponding-source bundle, mirroring the macOS flow.
rm -rf "$SOURCE_BUNDLE"
mkdir -p "$SOURCE_BUNDLE/sources" "$SOURCE_BUNDLE/licenses"
cp "$DOWNLOADS/$FFMPEG_ARCHIVE" "$DOWNLOADS/$X264_ARCHIVE" \
  "$DOWNLOADS/$VIDSTAB_ARCHIVE" "$DOWNLOADS/$PKGCONF_ARCHIVE" \
  "$DOWNLOADS/$ZLIB_ARCHIVE" "$SOURCE_BUNDLE/sources/"
cp "$WORK/ffmpeg-${FFMPEG_VERSION}/COPYING.GPLv2" \
  "$SOURCE_BUNDLE/licenses/FFmpeg-COPYING.GPLv2"
cp "$WORK/x264-${X264_COMMIT}/COPYING" \
  "$SOURCE_BUNDLE/licenses/x264-COPYING"
cp "$WORK/vid.stab-${VIDSTAB_VERSION}/LICENSE" \
  "$SOURCE_BUNDLE/licenses/vid.stab-LICENSE"
cp "$WORK/zlib-${ZLIB_VERSION}/LICENSE" \
  "$SOURCE_BUNDLE/licenses/zlib-LICENSE"
cp "${BASH_SOURCE[0]}" "$SOURCE_BUNDLE/BUILD-RECIPE.sh"

python3 - "$SOURCE_BUNDLE" "$FFMPEG_VERSION" "$FFMPEG_URL" \
  "$X264_COMMIT" "$X264_URL" "$VIDSTAB_VERSION" "$VIDSTAB_URL" \
  "$PKGCONF_VERSION" "$PKGCONF_URL" "$ZLIB_VERSION" "$ZLIB_URL" <<'PY'
import sys
from pathlib import Path

bundle = Path(sys.argv[1])
ffmpeg_version, ffmpeg_url = sys.argv[2:4]
x264_commit, x264_url = sys.argv[4:6]
vidstab_version, vidstab_url = sys.argv[6:8]
pkgconf_version, pkgconf_url = sys.argv[8:10]
zlib_version, zlib_url = sys.argv[10:12]
text = f"""# Film Room FFmpeg corresponding source (Windows x64)

This bundle contains the exact source inputs and build recipe for the unsigned
Windows x64 ffmpeg.exe and ffprobe.exe executables shipped with Film Room.

- FFmpeg {ffmpeg_version}: {ffmpeg_url}
- x264 {x264_commit}: {x264_url}
- vid.stab {vidstab_version}: {vidstab_url}
- zlib {zlib_version}: {zlib_url}
- pkgconf {pkgconf_version} (build tool only): {pkgconf_url}

Run BUILD-RECIPE.sh on macOS with the mingw-w64 cross toolchain and CMake
(the shipped binaries are cross-built), or adapt the same configure flags to
a native mingw-w64 environment on Windows. The recipe downloads only when an
exact cached archive is absent, verifies all five source hashes, builds
static zlib, x264, and vid.stab into the FFmpeg executables, and verifies
PE32+ format with system-DLL-only imports. Capability probes and the
stabilization/grade/H.264 smoke render run under wine when available and are
otherwise executed on Windows before release.

When this bundled copy runs directly, it consumes the archives in sources/
and writes regenerated binaries and evidence below rebuild-output/. Repository
coordination locks and the Film Room packaging verifier are intentionally not
required for that standalone corresponding-source rebuild.

This technical evidence is not legal advice and does not address codec-patent
licensing or distribution requirements outside the software-license sources.
"""
(bundle / "SOURCE-README.md").write_text(text, encoding="utf-8")
PY

(
  cd "$SOURCE_BUNDLE"
  shasum -a 256 BUILD-RECIPE.sh SOURCE-README.md licenses/* sources/* \
    > SOURCE-MANIFEST.sha256
)

python3 - "$BIN_DIR" "$SOURCE_BUNDLE" "$PROBE_LEVEL" "$WINE_EXECUTION" \
  "$FFMPEG_VERSION" "$X264_COMMIT" "$VIDSTAB_VERSION" \
  "$PKGCONF_VERSION" "$ZLIB_VERSION" "$MINGW_GCC_VERSION" \
  "$CMAKE_VERSION" "$MAKE_VERSION" "$NASM_VERSION" \
  "$HOST_PYTHON_VERSION" "$BUILD_HOST_ARCH" <<'PY'
import hashlib
import json
import os
import sys
from pathlib import Path

bin_dir, bundle = Path(sys.argv[1]), Path(sys.argv[2])
probe_level, wine_execution = sys.argv[3:5]
ffmpeg, x264, vidstab, pkgconf, zlib = sys.argv[5:10]
mingw_gcc, cmake, make, nasm, host_python, host_arch = sys.argv[10:16]
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
receipt = {
    "schema": "film-room-windows-ffmpeg-sidecars-v1",
    "artifact": "film-room windows x64 ffmpeg sidecars",
    "package_target": "x86_64-pc-windows-msvc",
    "sidecar_target": "x86_64-w64-mingw32",
    "unsigned": True,
    "versions": {
        "ffmpeg": ffmpeg,
        "x264": x264,
        "vidstab": vidstab,
        "pkgconf": pkgconf,
        "zlib": zlib,
    },
    "build_host": {
        "os": "Darwin",
        "architecture": host_arch,
    },
    "build_tools": {
        "mingw_gcc": mingw_gcc,
        "cmake": cmake,
        "make": make,
        "nasm": nasm,
        "host_python": host_python,
    },
    "binaries": {
        "ffmpeg.exe": {"sha256": digest(bin_dir / "ffmpeg.exe")},
        "ffprobe.exe": {"sha256": digest(bin_dir / "ffprobe.exe")},
    },
    "source_manifest_sha256": digest(bundle / "SOURCE-MANIFEST.sha256"),
    "build_recipe_sha256": digest(bundle / "BUILD-RECIPE.sh"),
    "verification": {
        "structural": "passed",
        "wine_execution": wine_execution,
        "native_windows_execution": "not_attempted",
        "detail": probe_level,
    },
}
target = bin_dir / "BUILD-RECEIPT.json"
temporary = bin_dir / f".BUILD-RECEIPT.json.tmp.{os.getpid()}"
try:
    with temporary.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, target)
finally:
    temporary.unlink(missing_ok=True)
print(json.dumps(receipt, indent=2, sort_keys=True))
PY

if [[ "$REPO_MODE" == "true" ]]; then
  [[ -f "$SHELL_DIR/scripts/verify-windows-sidecars.py" ]] \
    || die "repository Windows sidecar verifier is missing"
  python3 "$SHELL_DIR/scripts/verify-windows-sidecars.py" --ffmpeg-only
fi

echo "windows ffmpeg ready: $(du -sh "$BIN_DIR" | cut -f1) — $PROBE_LEVEL"
