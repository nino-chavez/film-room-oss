#!/bin/bash
# Build the exact disposable macOS arm64 environment for Decision 0049.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENVIRONMENT_PATH="${1:-}"
CACHE_PATH="${2:-}"
LOCK="$ROOT/research/vision-models/environments/dfine-coreml-probe.lock"

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "D-FINE Core ML probe environment requires Darwin arm64." >&2
  exit 1
fi

if [ "$(uv --version)" != "uv 0.9.21 (Homebrew 2025-12-30)" ]; then
  echo "D-FINE Core ML probe requires uv 0.9.21 (Homebrew 2025-12-30)." >&2
  exit 1
fi

case "$ENVIRONMENT_PATH" in
  /private/tmp/film-room-dfine-coreml-probe-venv.*) ;;
  *)
    echo "Environment path must be a unique /private/tmp/film-room-dfine-coreml-probe-venv.* path." >&2
    exit 1
    ;;
esac
case "$CACHE_PATH" in
  /private/tmp/film-room-dfine-coreml-probe-cache.*) ;;
  *)
    echo "Cache path must be a unique /private/tmp/film-room-dfine-coreml-probe-cache.* path." >&2
    exit 1
    ;;
esac

if [ -e "$ENVIRONMENT_PATH" ] || [ -e "$CACHE_PATH" ]; then
  echo "Disposable environment and cache paths must not already exist." >&2
  exit 1
fi

mkdir -m 700 "$CACHE_PATH"
uv venv "$ENVIRONMENT_PATH" \
  --python 3.12.11 \
  --managed-python \
  --no-python-downloads \
  --cache-dir "$CACHE_PATH"
uv pip sync "$LOCK" \
  --python "$ENVIRONMENT_PATH/bin/python" \
  --require-hashes \
  --only-binary :all: \
  --cache-dir "$CACHE_PATH"

"$ENVIRONMENT_PATH/bin/python" -c \
  'import platform; assert platform.python_version() == "3.12.11"; assert platform.system() == "Darwin"; assert platform.machine() == "arm64"'
echo "Film Room D-FINE Core ML probe environment: PASS"
