#!/usr/bin/env bash
# film-room boot script — serves http://localhost:8765 (Stage 0 recipe; smoke
# suite and browse-tool both boot through this). Review queue at /, click-through
# UX prototype at /mock.
set -euo pipefail
PORT="${PORT:-8765}"
# Idempotent boot: kill whatever holds the port first. A pkill of the bash
# wrapper orphans the python child, which then holds the port while the new
# boot dies on bind — a stale server that silently serves old routes
# (bitten 2026-07-20, 47-minute-old orphan).
lsof -ti ":$PORT" 2>/dev/null | xargs kill 2>/dev/null || true
sleep 0.5
cd "$(dirname "$0")/pipeline"
exec python3 serve.py --port "$PORT" "$@"
