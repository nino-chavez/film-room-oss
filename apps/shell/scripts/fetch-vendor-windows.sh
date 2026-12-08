#!/bin/bash
# Assembles apps/shell/vendor-windows/ — the Windows x64 sidecar runtime
# (ADR-0010 W2), cross-assembled from macOS. Mirrors fetch-vendor.sh: same
# python-build-standalone release tag, same uv.lock, same pin table.
#
# Cross-assembly notes:
# - Wheels install via `uv pip install --python-platform windows` so
#   environment markers (colorama and friends: `platform_system == "Windows"`)
#   evaluate against the TARGET, not this Mac — host pip would silently skip
#   them.
# - Verification here is STRUCTURAL only (layout, dist-info versions, wheel
#   tags, no ELF/Mach-O leakage). The import-level check needs a Windows
#   machine — it lands in the W3 partner walk as: python.exe -c
#   "import PIL, yaml" and a failing `import torch` check.
# - ffmpeg.exe/ffprobe.exe are produced by build-ffmpeg-windows.sh into
#   vendor-windows/ffmpeg-bin and verified there.
set -euo pipefail

SHELL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$(cd "$SHELL_DIR/../.." && pwd)"
VENDOR="$SHELL_DIR/vendor-windows"
DL="$VENDOR/dl"
SITE="$VENDOR/python-runtime/Lib/site-packages"
mkdir -p "$DL"

# Same 20260718 release as the macOS vendor; sha from the release SHA256SUMS
# (the macOS line in that file matches fetch-vendor.sh's pin — one source).
PY_URL='https://github.com/astral-sh/python-build-standalone/releases/download/20260718/cpython-3.12.13%2B20260718-x86_64-pc-windows-msvc-install_only.tar.gz'
PY_SHA='56c9dd9681c4810cb8bfdec277ee2606d8ab17e678e5bc2bd138eb8098e330b6'

die() { echo "vendor-windows: $*" >&2; exit 1; }

if [[ -z "${FILM_ROOM_WINDOWS_LOCK_MODE:-}" ]]; then
  LOCK_MODE="python-build"
  [[ "${1:-build}" == "verify" ]] && LOCK_MODE="python-verify"
  exec python3 "$SHELL_DIR/scripts/windows_build_lock.py" "$LOCK_MODE" -- \
    bash "$0" "$@"
fi

[[ "$(uname -s)" == "Darwin" ]] || die "cross-assembly recipe runs on the macOS build machine"
for tool in curl shasum tar uv python3; do
  command -v "$tool" >/dev/null || die "required tool is missing: $tool"
done

fetch() { # url sha dest
  local url="$1" sha="$2" dest="$3"
  if [[ ! -f "$dest" ]] || ! echo "$sha  $dest" | shasum -a 256 -c - >/dev/null 2>&1; then
    curl -fL --retry 2 --connect-timeout 20 --max-time 600 -o "$dest" "$url"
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
  [[ -f "$VENDOR/python-runtime/python.exe" ]] \
    || die "python.exe missing at python-runtime root (Windows layout)"
  ls "$VENDOR/python-runtime"/python3*.dll >/dev/null 2>&1 \
    || die "python3*.dll missing beside python.exe"

  # Same pin table as fetch-vendor.sh, keyed by dist name instead of module
  # (no imports possible off-Windows).
  python3 - "$SITE" <<'PY'
import pathlib, sys
site = pathlib.Path(sys.argv[1])
expected = {
    "pillow": "12.3.0",
    "pyyaml": "6.0.3",
}
BINARY = {"pillow"}
infos = {}
for d in site.glob("*.dist-info"):
    name, _, ver = d.name.removesuffix(".dist-info").rpartition("-")
    infos[name.lower().replace("-", "_")] = (ver, d)
missing = {n: v for n, v in expected.items() if infos.get(n, ("",))[0] != v}
if missing:
    raise SystemExit(f"dist-info version mismatch/missing: "
                     f"{ {n: (infos.get(n, ('absent',))[0], v) for n, v in missing.items()} }")
retired = {"torch", "torchvision", "ultralytics", "ultralytics_thop",
           "numpy", "opencv_python", "opencv_python_headless"}
present = sorted(retired & infos.keys())
if present:
    raise SystemExit(f"retired Python packages still ship: {present}")
for name in BINARY:
    wheel = (infos[name][1] / "WHEEL").read_text()
    tags = [l.split(":", 1)[1].strip() for l in wheel.splitlines() if l.startswith("Tag:")]
    if not any("win_amd64" in t for t in tags):
        raise SystemExit(f"{name} wheel is not win_amd64: {tags}")
    if any(("macosx" in t or "linux" in t) for t in tags):
        raise SystemExit(f"{name} wheel carries a non-Windows tag: {tags}")
stray = [p for ext in ("*.so", "*.dylib") for p in site.rglob(ext)]
if stray:
    raise SystemExit(f"non-Windows binaries leaked into site-packages: {stray[:5]}")
if not list(site.rglob("*.pyd")):
    raise SystemExit("no .pyd extension modules found — binary wheels absent?")
weights = sorted(str(path.relative_to(site)) for path in site.rglob("*.pt"))
if weights:
    raise SystemExit(f"YOLO weights still ship: {weights[:5]}")
print("structural verify: PASS (import-level check deferred to a Windows machine)")
PY
}

write_manifest() {
  python3 - "$VENDOR" <<'PY'
import hashlib
import os
import sys
from pathlib import Path

vendor = Path(sys.argv[1])
paths = [
    vendor / "dl/cpython-windows.tar.gz",
    vendor / "dl/requirements.lock.txt",
    *sorted(
        path
        for path in (vendor / "python-runtime").rglob("*")
        if path.is_file()
    ),
]
def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()

payload = "".join(
    f"{digest(path)}  {path.relative_to(vendor).as_posix()}\n"
    for path in paths
)
target = vendor / "BUILD-MANIFEST.sha256"
temporary = vendor / f".BUILD-MANIFEST.sha256.tmp.{os.getpid()}"
try:
    with temporary.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, target)
finally:
    temporary.unlink(missing_ok=True)
PY
}

if [[ "${1:-build}" == "verify" ]]; then
  verify_vendor
  python3 "$SHELL_DIR/scripts/verify-windows-sidecars.py" --python-only
  exit 0
elif [[ "${1:-build}" != "build" ]]; then
  echo "usage: $0 [build|verify]" >&2
  exit 64
fi

fetch "$PY_URL" "$PY_SHA" "$DL/cpython-windows.tar.gz"

rm -rf "$VENDOR/python-runtime"
tar -xzf "$DL/cpython-windows.tar.gz" -C "$VENDOR"
mv "$VENDOR/python" "$VENDOR/python-runtime"

rm -f "$DL/requirements.full.lock.txt"
uv export --quiet --project "$PROJECT_ROOT" --locked --no-dev --no-emit-project \
  --format requirements.txt --output-file "$DL/requirements.full.lock.txt"
write_runtime_requirements "$DL/requirements.full.lock.txt" "$DL/requirements.lock.txt"
rm -f "$DL/requirements.full.lock.txt"
# Marker evaluation + wheel selection against the TARGET platform; hashes
# still enforced from the export.
uv pip install --quiet --require-hashes --only-binary :all: \
  --python-platform windows --python-version 3.12 \
  --target "$SITE" -r "$DL/requirements.lock.txt"

verify_vendor
write_manifest
python3 "$SHELL_DIR/scripts/verify-windows-sidecars.py" --python-only

echo "vendor-windows ready: $(du -sh "$VENDOR/python-runtime" | cut -f1) python runtime (ffmpeg via build-ffmpeg-windows.sh)"
