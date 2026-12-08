#!/usr/bin/env bash
# Compatibility entry point for local ingest. The Python runner builds playback
# proxies, ingests clips, and writes posters without loading vision models.
set -euo pipefail

RESOURCE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [[ -n "${FILMROOM_PYTHON:-}" ]]; then
  PYTHON="$FILMROOM_PYTHON"
elif [[ -x "$RESOURCE_ROOT/vendor/python-runtime/bin/python3" ]]; then
  PYTHON="$RESOURCE_ROOT/vendor/python-runtime/bin/python3"
else
  PYTHON=python3
fi

exec "$PYTHON" "$RESOURCE_ROOT/pipeline/analyze.py" "$@"
