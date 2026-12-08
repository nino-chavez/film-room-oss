#!/bin/bash
# Assembles apps/shell/vendor/ — the sidecar runtime the bundled app ships.
# Everything is pinned by URL + sha256 and gated by the same capability probes
# the pipeline itself runs (jobs.py _ffmpeg_has, bootstrap_golden.sh doctor).
# vendor/ is gitignored; this script is the reproducible record.
#
# Provenance notes:
# - CPython: astral-sh/python-build-standalone install_only build. Relocatable,
#   pip-capable (the Pillow/PyYAML slice needs real pip; a PyInstaller freeze
#   would wall there). PSF license.
# - ffmpeg/ffprobe: built from pinned FFmpeg, x264, and vid.stab sources by
#   build-ffmpeg.sh. The exact source archives, licenses, recipe, manifest, and
#   unsigned-binary receipt accompany the app under Resources/legal.
set -euo pipefail

SHELL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$(cd "$SHELL_DIR/../.." && pwd)"
VENDOR="$SHELL_DIR/vendor"
DL="$VENDOR/dl"
mkdir -p "$DL"

PY_URL='https://github.com/astral-sh/python-build-standalone/releases/download/20260718/cpython-3.12.13%2B20260718-aarch64-apple-darwin-install_only.tar.gz'
PY_SHA='62aeee6161d57303a71a138b75fd5cc6fb8c89c4b1d9c7f0a052d89fa0b6652b'

fetch() { # url sha dest
  local url="$1" sha="$2" dest="$3"
  if [[ ! -f "$dest" ]] || ! echo "$sha  $dest" | shasum -a 256 -c - >/dev/null 2>&1; then
    curl -sL --max-time 300 -o "$dest" "$url"
  fi
  echo "$sha  $dest" | shasum -a 256 -c -
}

write_runtime_requirements() { # exported-requirements destination
  python3 - "$1" "$2" <<'PY'
from pathlib import Path
import sys

source = Path(sys.argv[1])
destination = Path(sys.argv[2])
keep = {"pillow", "pyyaml"}
blocks: list[list[str]] = []
current: list[str] = []
for line in source.read_text(encoding="utf-8").splitlines(keepends=True):
    if line and line[0].isalnum():
        if current:
            blocks.append(current)
        current = [line]
    elif current:
        current.append(line)
if current:
    blocks.append(current)

selected = []
for block in blocks:
    name = block[0].split("==", 1)[0].strip().lower().replace("_", "-")
    if name in keep:
        selected.extend(block)
        keep.remove(name)
if keep:
    raise SystemExit(f"runtime requirements missing from uv export: {sorted(keep)}")
destination.write_text("".join(selected), encoding="utf-8")
PY
}

verify_vendor() {
  [[ -x "$VENDOR/python-runtime/bin/python3" ]] \
    || { echo "FAIL: vendored python is missing" >&2; exit 1; }
  [[ -x "$VENDOR/ffmpeg-bin/ffmpeg" && -x "$VENDOR/ffmpeg-bin/ffprobe" ]] \
    || { echo "FAIL: vendored ffmpeg/ffprobe are missing" >&2; exit 1; }

  local filters
  filters=$("$VENDOR/ffmpeg-bin/ffmpeg" -hide_banner -filters 2>/dev/null)
  for f in vidstabdetect vidstabtransform colortemperature; do
    grep -q "$f" <<<"$filters" || { echo "FAIL: bundled ffmpeg missing $f" >&2; exit 1; }
  done
  for executable in "$VENDOR/ffmpeg-bin/ffmpeg" "$VENDOR/ffmpeg-bin/ffprobe"; do
    local unexpected
    unexpected=$(otool -L "$executable" | tail -n +2 | awk '{print $1}' \
      | grep -Ev '^(/usr/lib/|/System/Library/)' || true)
    [[ -z "$unexpected" ]] \
      || { echo "FAIL: bundled ffmpeg links non-system dylibs: $unexpected" >&2; exit 1; }
  done
  python3 "$SHELL_DIR/scripts/verify-ffmpeg-compliance.py"
  "$VENDOR/python-runtime/bin/python3" - <<'PY'
import importlib.util
import PIL, yaml
expected = {
    "PIL": "12.3.0",
    "yaml": "6.0.3",
}
actual = {
    "PIL": PIL.__version__,
    "yaml": yaml.__version__,
}
wrong = {name: (actual[name], want) for name, want in expected.items()
         if actual[name] != want}
if wrong:
    raise SystemExit(f"vendor version mismatch: {wrong}")
for module in ("torch", "torchvision", "ultralytics", "cv2", "numpy"):
    if importlib.util.find_spec(module) is not None:
        raise SystemExit(f"retired runtime module still ships: {module}")
    try:
        __import__(module)
    except ModuleNotFoundError:
        continue
    raise SystemExit(f"retired runtime module unexpectedly imports: {module}")
PY
  echo "vendor verify: PASS"
}

if [[ "${1:-build}" == "verify" ]]; then
  verify_vendor
  exit 0
elif [[ "${1:-build}" != "build" ]]; then
  echo "usage: $0 [build|verify]" >&2
  exit 64
fi

fetch "$PY_URL" "$PY_SHA" "$DL/cpython.tar.gz"

# Python runtime + third-party packages. The retained serve/render path imports
# Pillow + PyYAML. Extractor and vision dependencies stay in uv.lock as research
# provenance, but do not ship in the app runtime.
rm -rf "$VENDOR/python-runtime"
tar -xzf "$DL/cpython.tar.gz" -C "$VENDOR"
mv "$VENDOR/python" "$VENDOR/python-runtime"
command -v uv >/dev/null || { echo "FAIL: uv is required to export uv.lock" >&2; exit 1; }
rm -f "$DL/requirements.lock.txt" "$DL/requirements.full.lock.txt"
uv export --project "$PROJECT_ROOT" --locked --no-dev --no-emit-project \
  --format requirements.txt --output-file "$DL/requirements.full.lock.txt"
write_runtime_requirements "$DL/requirements.full.lock.txt" "$DL/requirements.lock.txt"
rm -f "$DL/requirements.full.lock.txt"
"$VENDOR/python-runtime/bin/python3" -m pip install --quiet --require-hashes \
  -r "$DL/requirements.lock.txt"

# The runtime installs nothing after vendor build.
PY_SP="$VENDOR/python-runtime/lib/python3.12/site-packages"
rm -rf "$PY_SP"/pip "$PY_SP"/pip-*.dist-info

# ffmpeg/ffprobe + exact source evidence
bash "$SHELL_DIR/scripts/build-ffmpeg.sh"

verify_vendor

(
  cd "$VENDOR"
  shasum -a 256 dl/cpython.tar.gz dl/requirements.lock.txt python-runtime/bin/python3 \
    ffmpeg-bin/ffmpeg ffmpeg-bin/ffprobe > BUILD-MANIFEST.sha256
)

echo "vendor ready: $(du -sh "$VENDOR/python-runtime" | cut -f1) python, $(du -sh "$VENDOR/ffmpeg-bin" | cut -f1) ffmpeg"
