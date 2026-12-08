#!/usr/bin/env bash
# Geometry-correct analysis proxies. Promoted verbatim from
# experiments/exp2-vlm-ranking/exp2e_prep.sh (2026-07-20).
#
# WHY THIS EXISTS: the exp1-era prep forced `scale=1280:720` on the auto-rotated vertical
# input (originals are 1920x1080 + rotation=90 side data => display 1080x1920).
# That squashed the 9:16 frame into 16:9 — people ~3x too wide, ball an ellipse.
# Unusable for CV geometry (bbox areas, distances, pose). These proxies keep
# aspect: 720x1280 vertical @ 30fps, no audio (2e is vision-only).
set -euo pipefail

SAMPLES="${1:?usage: proxies.sh <input-dir> <out-dir> [raw-glob ...]}"
OUT="${2:?usage: proxies.sh <input-dir> <out-dir> [raw-glob ...]}"
RESOURCE_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
if (( $# > 2 )); then
  RAW_GLOBS=("${@:3}")
else
  RAW_GLOBS=("*.MP4" "*.mp4")
fi
SELECT_ARGS=()
for pattern in "${RAW_GLOBS[@]}"; do
  SELECT_ARGS+=("--raw-glob=$pattern")
done
PYTHON="${FILMROOM_PYTHON:-python3}"
mkdir -p "$OUT"

count=0
while IFS= read -r -d '' f; do
  count=$((count + 1))
  name="$(basename "$f")"; name="${name%.*}"
  if [ ! -f "$OUT/$name.mp4" ]; then
    # autorotate (default) applies rotation before filters; -2:1280 preserves aspect
    # The loop's stdin is the NUL-separated source list. Prevent ffmpeg's
    # interactive command reader from consuming bytes from the next path.
    ffmpeg -nostdin -v error -y -i "$f" -vf "fps=30,scale=-2:1280" \
      -c:v libx264 -crf 20 -preset fast -an "$OUT/$name.mp4"
    echo "done: $name"
  fi
done < <(
  "$PYTHON" "$RESOURCE_ROOT/pipeline/filmroom.py" select-raws \
    --samples "$SAMPLES" "${SELECT_ARGS[@]}" --print0
)

if (( count == 0 )); then
  echo "no MP4 clips matched the configured camera patterns in $SAMPLES: ${RAW_GLOBS[*]}" >&2
  exit 2
fi

echo "proxies -> $OUT"
