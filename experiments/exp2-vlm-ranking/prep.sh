#!/usr/bin/env bash
# Exp 2 prep — conform HFR clips to analysis proxies, extract audio stats, build contact sheets.
# Usage: ./prep.sh <samples-dir>   (defaults to ../../footage/samples)
set -euo pipefail

SAMPLES="${1:-$(cd "$(dirname "$0")/../../footage/samples" && pwd)}"
OUT="$(cd "$(dirname "$0")" && pwd)/derived"
mkdir -p "$OUT/proxies" "$OUT/sheets"

echo "clip,duration_s,mean_db,max_db" > "$OUT/audio-stats.csv"

for f in "$SAMPLES"/*.MP4; do
  name="$(basename "$f" .MP4)"

  # 30fps 720p proxy, audio kept (VLMs use it); HFR original untouched for slo-mo renders
  if [ ! -f "$OUT/proxies/$name.mp4" ]; then
    ffmpeg -v error -y -i "$f" -vf "fps=30,scale=1280:720" \
      -c:v libx264 -crf 23 -preset fast -c:a aac -b:a 128k \
      "$OUT/proxies/$name.mp4"
  fi

  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  vol=$(ffmpeg -i "$f" -af volumedetect -f null - 2>&1 | awk '/mean_volume/{m=$5} /max_volume/{x=$5} END{print m","x}')
  echo "$name,$dur,$vol" >> "$OUT/audio-stats.csv"

  # 4x3 contact sheet, 12 evenly-spaced frames, ~1200px wide (read-guard friendly)
  if [ ! -f "$OUT/sheets/$name.jpg" ]; then
    rate=$(awk -v d="$dur" 'BEGIN{printf "%.6f", 12.2/d}')
    ffmpeg -v error -y -i "$f" -vf "fps=$rate,scale=300:-1,tile=4x3" \
      -frames:v 1 -q:v 4 "$OUT/sheets/$name.jpg"
  fi
  echo "done: $name"
done

echo "prep complete → $OUT"
