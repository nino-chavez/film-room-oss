#!/usr/bin/env bash
# Exp 1 step 1 — extract cheap signals from the continuous match video.
# Outputs (in derived/): audio.wav (16k mono), motion.log (per-frame YAVG of
# frame-difference at 4fps), sheets/*.jpg (labeling contact sheets, 1 frame/2s).
set -euo pipefail

SRC="${1:-$(cd "$(dirname "$0")/../../footage/matches" && pwd)/match-set1.mp4}"
OUT="$(cd "$(dirname "$0")" && pwd)/derived"
mkdir -p "$OUT/sheets"

# 1. audio for envelope + whistle-band analysis
[ -f "$OUT/audio.wav" ] || ffmpeg -v error -y -i "$SRC" -vn -ac 1 -ar 16000 "$OUT/audio.wav"

# 2. motion signal: mean luma of frame-difference, 4fps, tiny grayscale
[ -f "$OUT/motion.log" ] || ffmpeg -v error -y -i "$SRC" \
  -vf "fps=4,scale=160:90,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=$OUT/motion.log" \
  -f null -

# 3. labeling sheets: 1 frame / 2s, 6x5 grid => 60s of video per sheet
if [ -z "$(ls "$OUT/sheets" 2>/dev/null)" ]; then
  ffmpeg -v error -y -i "$SRC" -vf "fps=0.5,scale=200:-1,tile=6x5" -q:v 5 "$OUT/sheets/sheet-%03d.jpg"
fi

echo "signals extracted -> $OUT"
