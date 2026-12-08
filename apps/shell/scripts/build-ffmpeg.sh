#!/usr/bin/env bash
# Build the exact macOS arm64 FFmpeg sidecars Film Room ships and assemble the
# corresponding-source bundle that travels with the app. The source inputs,
# checksums, configuration, capability probes, and smoke render are all part of
# one fail-closed recipe; do not replace the output with a similar binary.
set -euo pipefail

SHELL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENDOR="$SHELL_DIR/vendor"
DOWNLOADS="$VENDOR/dl/ffmpeg-source"
BIN_DIR="$VENDOR/ffmpeg-bin"
SOURCE_BUNDLE="$SHELL_DIR/legal/dist/ffmpeg-source"

FFMPEG_VERSION="8.0.1"
X264_COMMIT="b35605ace3ddf7c1a5d67a2eb553f034aef41d55"
VIDSTAB_VERSION="1.1.1"
PKGCONF_VERSION="2.5.1"

FFMPEG_ARCHIVE="ffmpeg-${FFMPEG_VERSION}.tar.xz"
X264_ARCHIVE="x264-${X264_COMMIT}.tar.bz2"
VIDSTAB_ARCHIVE="vid.stab-v${VIDSTAB_VERSION}.tar.gz"
PKGCONF_ARCHIVE="pkgconf-${PKGCONF_VERSION}.tar.xz"

FFMPEG_URL="https://ffmpeg.org/releases/${FFMPEG_ARCHIVE}"
X264_URL="https://code.videolan.org/videolan/x264/-/archive/${X264_COMMIT}/${X264_ARCHIVE}"
VIDSTAB_URL="https://github.com/georgmartius/vid.stab/archive/refs/tags/v${VIDSTAB_VERSION}.tar.gz"
PKGCONF_URL="https://distfiles.ariadne.space/pkgconf/${PKGCONF_ARCHIVE}"

FFMPEG_SHA="05ee0b03119b45c0bdb4df654b96802e909e0a752f72e4fe3794f487229e5a41"
X264_SHA="6eeb82934e69fd51e043bd8c5b0d152839638d1ce7aa4eea65a3fedcf83ff224"
VIDSTAB_SHA="9001b6df73933555e56deac19a0f225aae152abbc0e97dc70034814a1943f3d4"
PKGCONF_SHA="cd05c9589b9f86ecf044c10a2269822bc9eb001eced2582cfffd658b0a50c243"

die() { echo "ffmpeg build: $*" >&2; exit 1; }

[[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]] \
  || die "this release recipe targets macOS arm64"
for tool in clang cmake curl file make otool python3 shasum tar; do
  command -v "$tool" >/dev/null || die "required build tool is missing: $tool"
done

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

WORK="$(mktemp -d /private/tmp/filmroom-ffmpeg-build.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT
PREFIX="$WORK/prefix"
mkdir -p "$PREFIX" "$WORK/build-pkgconf" "$WORK/build-vidstab"

tar -xf "$DOWNLOADS/$FFMPEG_ARCHIVE" -C "$WORK"
tar -xf "$DOWNLOADS/$X264_ARCHIVE" -C "$WORK"
tar -xf "$DOWNLOADS/$VIDSTAB_ARCHIVE" -C "$WORK"
tar -xf "$DOWNLOADS/$PKGCONF_ARCHIVE" -C "$WORK"

JOBS="$(sysctl -n hw.logicalcpu 2>/dev/null || echo 4)"

# pkgconf is a build tool only. Building it here avoids an undeclared
# Homebrew dependency while still letting FFmpeg verify the two static libs.
(
  cd "$WORK/build-pkgconf"
  "$WORK/pkgconf-${PKGCONF_VERSION}/configure" \
    --prefix="$PREFIX" --disable-shared --enable-static
  make -j"$JOBS" install
)

(
  cd "$WORK/x264-${X264_COMMIT}"
  ./configure --prefix="$PREFIX" --enable-static --disable-cli \
    --disable-lsmash --disable-swscale --disable-ffms --disable-opencl
  make -j"$JOBS" install-lib-static
)

cmake -S "$WORK/vid.stab-${VIDSTAB_VERSION}" -B "$WORK/build-vidstab" \
  -DCMAKE_INSTALL_PREFIX="$PREFIX" \
  -DBUILD_SHARED_LIBS=OFF -DUSE_OMP=OFF -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build "$WORK/build-vidstab" --parallel "$JOBS" --target install

(
  cd "$WORK/ffmpeg-${FFMPEG_VERSION}"
  ./configure \
    --prefix="$PREFIX/ffmpeg-install" \
    --cc=clang --arch=arm64 \
    --disable-shared --enable-static --disable-doc --disable-debug \
    --disable-ffplay --disable-autodetect \
    --enable-gpl --enable-libx264 --enable-libvidstab --enable-zlib \
    --enable-videotoolbox --enable-audiotoolbox --enable-neon \
    --pkg-config="$PREFIX/bin/pkgconf" --pkg-config-flags=--static \
    --extra-cflags="-I$PREFIX/include" --extra-ldflags="-L$PREFIX/lib"
  make -j"$JOBS" ffmpeg ffprobe
)

FFMPEG="$WORK/ffmpeg-${FFMPEG_VERSION}/ffmpeg"
FFPROBE="$WORK/ffmpeg-${FFMPEG_VERSION}/ffprobe"

for executable in "$FFMPEG" "$FFPROBE"; do
  [[ "$(file -b "$executable")" == *"Mach-O 64-bit executable arm64"* ]] \
    || die "wrong binary architecture: $executable"
  unexpected="$(otool -L "$executable" | tail -n +2 | awk '{print $1}' \
    | grep -Ev '^(/usr/lib/|/System/Library/)' || true)"
  [[ -z "$unexpected" ]] \
    || die "binary links a non-system library: $unexpected"
done

filters="$($FFMPEG -hide_banner -filters 2>/dev/null)"
for filter in vidstabdetect vidstabtransform colortemperature; do
  grep -q "$filter" <<<"$filters" || die "built FFmpeg is missing $filter"
done
$FFMPEG -hide_banner -encoders 2>/dev/null | grep -q 'libx264' \
  || die "built FFmpeg is missing libx264"

# Exercise the actual Film Room dependency shape, not only capability strings.
$FFMPEG -hide_banner -loglevel error -f lavfi \
  -i testsrc2=size=640x360:rate=30:duration=2 \
  -c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p -an "$WORK/input.mp4"
$FFMPEG -hide_banner -loglevel error -i "$WORK/input.mp4" \
  -vf "vidstabdetect=result=$WORK/transforms.trf" -f null -
$FFMPEG -hide_banner -loglevel error -i "$WORK/input.mp4" \
  -vf "vidstabtransform=input=$WORK/transforms.trf:smoothing=15,colortemperature=temperature=6500" \
  -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -an "$WORK/output.mp4"
$FFPROBE -v error -select_streams v:0 -show_entries stream=codec_name \
  -of default=noprint_wrappers=1:nokey=1 "$WORK/output.mp4" | grep -qx h264 \
  || die "FFmpeg smoke render was not H.264"

rm -rf "$BIN_DIR"
mkdir -p "$BIN_DIR"
cp "$FFMPEG" "$FFPROBE" "$BIN_DIR/"
chmod +x "$BIN_DIR/ffmpeg" "$BIN_DIR/ffprobe"

# Ship exact compressed source inputs and applicable license texts with the
# app. The receipt binds the unsigned sidecars to this bundle; code signing is
# the later packaging step and will change the outer Mach-O bytes.
rm -rf "$SOURCE_BUNDLE"
mkdir -p "$SOURCE_BUNDLE/sources" "$SOURCE_BUNDLE/licenses"
cp "$DOWNLOADS/$FFMPEG_ARCHIVE" "$DOWNLOADS/$X264_ARCHIVE" \
  "$DOWNLOADS/$VIDSTAB_ARCHIVE" "$DOWNLOADS/$PKGCONF_ARCHIVE" \
  "$SOURCE_BUNDLE/sources/"
cp "$WORK/ffmpeg-${FFMPEG_VERSION}/COPYING.GPLv2" \
  "$SOURCE_BUNDLE/licenses/FFmpeg-COPYING.GPLv2"
cp "$WORK/x264-${X264_COMMIT}/COPYING" \
  "$SOURCE_BUNDLE/licenses/x264-COPYING"
cp "$WORK/vid.stab-${VIDSTAB_VERSION}/LICENSE" \
  "$SOURCE_BUNDLE/licenses/vid.stab-LICENSE"
cp "$0" "$SOURCE_BUNDLE/BUILD-RECIPE.sh"

python3 - "$SOURCE_BUNDLE" "$FFMPEG_VERSION" "$FFMPEG_URL" \
  "$X264_COMMIT" "$X264_URL" "$VIDSTAB_VERSION" "$VIDSTAB_URL" \
  "$PKGCONF_VERSION" "$PKGCONF_URL" <<'PY'
import sys
from pathlib import Path

bundle = Path(sys.argv[1])
ffmpeg_version, ffmpeg_url = sys.argv[2:4]
x264_commit, x264_url = sys.argv[4:6]
vidstab_version, vidstab_url = sys.argv[6:8]
pkgconf_version, pkgconf_url = sys.argv[8:10]
text = f"""# Film Room FFmpeg corresponding source

This bundle contains the exact source inputs and build recipe for the unsigned
macOS arm64 ffmpeg and ffprobe executables shipped with Film Room 0.1.

- FFmpeg {ffmpeg_version}: {ffmpeg_url}
- x264 {x264_commit}: {x264_url}
- vid.stab {vidstab_version}: {vidstab_url}
- pkgconf {pkgconf_version} (build tool only): {pkgconf_url}

Run BUILD-RECIPE.sh on Apple silicon with Xcode Command Line Tools and CMake.
The recipe downloads only when an exact cached archive is absent, verifies all
four source hashes, builds static x264 and vid.stab into the FFmpeg executables,
and runs the Film Room stabilization/grade/H.264 smoke render.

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

python3 - "$BIN_DIR" "$SOURCE_BUNDLE" <<'PY'
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

bin_dir = Path(sys.argv[1])
bundle = Path(sys.argv[2])

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

version = subprocess.run(
    [str(bin_dir / "ffmpeg"), "-hide_banner", "-version"],
    check=True, capture_output=True, text=True,
).stdout.splitlines()
receipt = {
    "schema": 1,
    "target": "macos-arm64",
    "ffmpeg_version": version[0].split()[2],
    "configure": next(line.removeprefix("configuration: ") for line in version
                      if line.startswith("configuration: ")),
    "unsigned_binaries": {
        "ffmpeg_sha256": sha(bin_dir / "ffmpeg"),
        "ffprobe_sha256": sha(bin_dir / "ffprobe"),
    },
    "source_manifest_sha256": sha(bundle / "SOURCE-MANIFEST.sha256"),
    "recipe_sha256": sha(bundle / "BUILD-RECIPE.sh"),
    "build_host": {
        "macos": platform.mac_ver()[0],
        "machine": platform.machine(),
        "clang": subprocess.run(["clang", "--version"], check=True,
                                capture_output=True, text=True).stdout.splitlines()[0],
    },
}
(bundle / "BUILD-RECEIPT.json").write_text(
    json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
)
PY

echo "ffmpeg source build: PASS — $($BIN_DIR/ffmpeg -version | head -n 1)"
echo "source evidence: $SOURCE_BUNDLE"
