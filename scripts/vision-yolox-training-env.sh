#!/bin/bash
# Materialize the exact disposable Decision 0060 YOLOX environment.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENVIRONMENT_PATH="${1:-}"
CACHE_PATH="${2:-}"
UV_BIN="${3:-uv}"
INPUT="$ROOT/research/vision-models/environments/yolox-training.in"
LOCK="$ROOT/research/vision-models/environments/yolox-training.lock"
EXPECTED_INPUT_SHA256="5f89b7d8b78abd5916797ecd925aae831f75fecd525017ad2f499be6a30195a6"
EXPECTED_LOCK_SHA256="acdce200765681441bdab17ea87d8dcd0b76d990bea417588c6de0121ed6058c"
EXPECTED_UV_VERSION="uv 0.9.21 (Homebrew 2025-12-30)"

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "YOLOX training environment requires Darwin arm64." >&2
  exit 1
fi

case "$UV_BIN" in
  /*) ;;
  *)
    UV_BIN="$(command -v "$UV_BIN" || true)"
    ;;
esac
if [ -z "$UV_BIN" ] || [ ! -x "$UV_BIN" ]; then
  echo "YOLOX training environment requires an executable uv path." >&2
  exit 1
fi
if [ "$("$UV_BIN" --version)" != "$EXPECTED_UV_VERSION" ]; then
  echo "YOLOX training environment requires $EXPECTED_UV_VERSION." >&2
  exit 1
fi

case "$ENVIRONMENT_PATH" in
  /private/tmp/film-room-yolox-training-venv.*) ;;
  *)
    echo "Environment path must be a unique /private/tmp/film-room-yolox-training-venv.* path." >&2
    exit 1
    ;;
esac
case "$CACHE_PATH" in
  /private/tmp/film-room-yolox-training-cache.*) ;;
  *)
    echo "Cache path must be a unique /private/tmp/film-room-yolox-training-cache.* path." >&2
    exit 1
    ;;
esac
if [ -e "$ENVIRONMENT_PATH" ] || [ -e "$CACHE_PATH" ]; then
  echo "Disposable environment and cache paths must not already exist." >&2
  exit 1
fi

if [ "$(shasum -a 256 "$INPUT" | awk '{print $1}')" != "$EXPECTED_INPUT_SHA256" ]; then
  echo "YOLOX training environment input digest changed." >&2
  exit 1
fi
if [ "$(shasum -a 256 "$LOCK" | awk '{print $1}')" != "$EXPECTED_LOCK_SHA256" ]; then
  echo "YOLOX training environment lock digest changed." >&2
  exit 1
fi

mkdir -m 700 "$CACHE_PATH"
"$UV_BIN" venv "$ENVIRONMENT_PATH" \
  --python 3.12.11 \
  --managed-python \
  --no-python-downloads \
  --no-config \
  --cache-dir "$CACHE_PATH"
"$UV_BIN" pip sync "$LOCK" \
  --python "$ENVIRONMENT_PATH/bin/python" \
  --require-hashes \
  --only-binary :all: \
  --no-config \
  --cache-dir "$CACHE_PATH"

env \
  PYTHONDONTWRITEBYTECODE=1 \
  PYTHONNOUSERSITE=1 \
  PYTORCH_ENABLE_MPS_FALLBACK=0 \
  "$ENVIRONMENT_PATH/bin/python" -B \
  "$ROOT/pipeline/vision/verify_yolox_training_environment_v2.py" \
  --expected-prefix "$ENVIRONMENT_PATH"

echo "Film Room YOLOX training environment: PASS"
