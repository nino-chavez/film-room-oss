#!/bin/bash
# Bootstrap a fresh clone for the golden-master cold walk.
# Sets up the TEST TRANSPORT (fixture DB, brand config, dependency doctor) so
# the check can run at all — it deliberately does NOT smooth the pipeline's own
# machine couplings (absolute source paths, Drive mount, usernames). Those
# failures are the cold walk's data; record them, don't pre-fix them.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
FIX="$REPO/tests/golden/fixtures"

echo "== golden cold-walk bootstrap =="

# -s not -f: a zero-byte filmroom.db is not a database. Anything that opens the
# path with sqlite3 before bootstrap runs leaves one behind, and treating that as
# "already set up" is how a fresh clone gets stuck with no fixture.
if [ -s "$REPO/data/filmroom.db" ]; then
  echo "data/filmroom.db already exists — leaving it alone"
else
  mkdir -p "$REPO/data"
  cp "$FIX/filmroom-jpo.db" "$REPO/data/filmroom.db"
  echo "installed fixture DB -> data/filmroom.db"
fi

if [ -f "$REPO/config/brand-assets.json" ]; then
  echo "config/brand-assets.json already exists — leaving it alone"
else
  cat > "$REPO/config/brand-assets.json" <<EOF
{
  "_comment": "Written by bootstrap_golden.sh — points at the in-repo test fixtures.",
  "watermark_vertical": "$FIX/watermark-reel.png",
  "corner_bug_horizontal": "$FIX/wordmark-play-white.png"
}
EOF
  echo "wrote config/brand-assets.json -> repo fixtures"
fi

fail=0
for tool in ffmpeg ffprobe sqlite3 shasum; do
  command -v "$tool" >/dev/null || { echo "MISSING: $tool"; fail=1; }
done
# presence isn't capability: plain 'brew install ffmpeg' ships NO libvidstab
# (cold walk #1, finding 3) — probe the filters the render actually uses,
# same contract as the job precondition in pipeline/jobs.py (_ffmpeg_has)
if command -v ffmpeg >/dev/null; then
  filters=$(ffmpeg -hide_banner -filters 2>/dev/null)
  for f in vidstabdetect vidstabtransform colortemperature; do
    echo "$filters" | grep -q " $f " || {
      echo "MISSING: ffmpeg filter '$f' — plain brew ffmpeg lacks libvidstab;"
      echo "  install 'ffmpeg-full' (keg-only: put \$(brew --prefix ffmpeg-full)/bin first on PATH)"
      fail=1; }
  done
fi
# pipeline uses 3.10+ syntax (X | None); stock macOS python3 is 3.9 and dies
# with an opaque TypeError at import (cold walk #1, finding 1)
python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" 2>/dev/null \
  || { echo "MISSING: python3 >= 3.12 as 'python3' (brew install python@3.12; stock macOS 3.9 fails at import)"; fail=1; }
python3 -c "import PIL" 2>/dev/null || { echo "MISSING: python3 Pillow (pip3 install pillow)"; fail=1; }

# Probe the actual precondition — the first subset raw resolving via the DB —
# not the presence of some Drive mount (cold walk #1, finding 2: a mount for
# the WRONG account passes a name grep and fails at first ffprobe)
RAW=$(sqlite3 "$REPO/data/filmroom.db" \
  "SELECT path FROM sources WHERE path LIKE '%C2260.MP4' LIMIT 1" 2>/dev/null || true)
if [ -n "$RAW" ] && [ -f "$RAW" ]; then
  echo "raws reachable: $RAW"
else
  echo "MISSING: first subset raw unreachable: ${RAW:-<no DB row>}"
  echo "  either sign the origin Drive account into this machine, or copy the"
  echo "  10 subset raws locally and rebase those sources.path rows (issue #1)"
  fail=1
fi

[ "$fail" -eq 0 ] && echo "bootstrap OK — next: python3 tools/capture_golden.py check --event jpo" \
                  || echo "bootstrap incomplete — fix MISSING items above (each one is also a finding)"
