#!/usr/bin/env python3
"""Exp 1c step 1 — extract timestamp-burned frame sets around each exp1b candidate.

For each candidate window [s,e] in derived/segments-exp1b.json (degenerate
zero-length entries skipped), extract frames covering [s-6, e+6] clamped to
video bounds at ~1.5 fps (capped at MAX_FRAMES per candidate by lowering fps),
downscaled to 512 px wide, absolute timestamp burned top-left via drawtext
pts offset (robust: the model reads the time off the pixel data, no index
mapping needed).

Outputs:
  derived/exp1c-frames/cand_NN/f_0001.jpg ...
  derived/exp1c-manifest.json  (per-candidate: orig window, extraction window,
                                fps, frame timestamps, file paths)

Creates NEW files only; reads existing artifacts read-only.
"""
import json, math, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
D = HERE / "derived"
VIDEO = HERE.parent.parent / "footage" / "matches" / "match-set1.mp4"
OUT = D / "exp1c-frames"
PAD_S = 6.0
BASE_FPS = 1.5
MAX_FRAMES = 40
VIDEO_S = 1207.0
FONT = "/System/Library/Fonts/Helvetica.ttc"

cands = json.loads((D / "segments-exp1b.json").read_text())["rallies"]

manifest = []
OUT.mkdir(exist_ok=True)
for i, (s, e) in enumerate(cands):
    if e - s < 1.0:  # degenerate (e.g. [779.75, 779.75]) — not a refinable window
        print(f"cand {i:02d}: SKIP degenerate [{s}, {e}]")
        continue
    w0 = max(0.0, s - PAD_S)
    w1 = min(VIDEO_S, e + PAD_S)
    dur = w1 - w0
    fps = min(BASE_FPS, MAX_FRAMES / dur)
    n = min(MAX_FRAMES, int(math.floor(dur * fps)) + 1)
    ts = [round(w0 + k / fps, 3) for k in range(n)]
    ts = [t for t in ts if t <= w1 + 1e-6]
    n = len(ts)

    cdir = OUT / f"cand_{i:02d}"
    cdir.mkdir(exist_ok=True)
    vf = (
        f"fps={fps:.6f},scale=512:-2,"
        f"drawtext=fontfile={FONT}:text='t=%{{pts\\:flt\\:{w0:.3f}}}s':"
        f"x=6:y=6:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.7:boxborderw=4"
    )
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{w0:.3f}", "-i", str(VIDEO),
        "-vf", vf, "-frames:v", str(n), "-q:v", "4",
        str(cdir / "f_%04d.jpg"),
    ]
    subprocess.run(cmd, check=True)
    files = sorted(str(p.relative_to(D)) for p in cdir.glob("f_*.jpg"))
    if len(files) != n:
        # tail clamp can shave the final frame; trust what ffmpeg produced
        ts = ts[: len(files)]
        n = len(files)
    manifest.append({
        "cand_idx": i,
        "orig_window": [s, e],
        "extract_window": [round(w0, 3), round(w1, 3)],
        "fps": round(fps, 6),
        "n_frames": n,
        "timestamps": ts,
        "files": files,
    })
    print(f"cand {i:02d}: [{s:8.2f},{e:8.2f}] -> extract [{w0:7.2f},{w1:7.2f}] "
          f"@ {fps:.3f} fps = {n} frames")

(D / "exp1c-manifest.json").write_text(json.dumps(manifest, indent=1))
tot = sum(m["n_frames"] for m in manifest)
print(f"\n{len(manifest)} candidates, {tot} frames total -> {D/'exp1c-manifest.json'}")
