#!/usr/bin/env python3
"""One frame-level extraction pass per proxy — kinematic track sidecars.

Run (repo root):  uv run python3 pipeline/extract/tracks.py \
                    --proxies <dir> --tracks <dir>

Promoted verbatim from experiments/exp4-action-tagging/exp4_extract_tracks.py
(2026-07-20) — same method, new home. Deps pinned in pyproject.toml/uv.lock.

Saves ONE .npz sidecar per clip so later rungs (detectors, fusion) never
re-extract. Sidecars are gitignored (data/analysis/.../tracks/). Resumable:
a clip whose .npz already exists is skipped, so a mid-pass crash costs only the
current clip.

Sampling: stride 2 on the 30fps proxies = 15 fps. exp2e used 10 fps (stride 3);
ball kinematics (bounce reversal, sky-ball hang time, serve contact) resolve
better at 15 fps, and the whole pass costs only a few minutes of warm MPS
inference (~9 ms/frame measured), so the finer rate is free here.

Per-frame arrays written to the npz (N = number of sampled frames):
  t        [N]        sample time (s)
  ball     [N,3,5]    up to 3 ball candidates (cx,cy,w,h,conf), NaN-padded,
                      conf-sorted desc, kept if conf >= BALL_KEEP_CONF
  persons  [N,16,5]   up to 16 person boxes (x1,y1,x2,y2,conf), NaN-padded,
                      kept if conf >= PERSON_CONF
  gshift   [N,2]      global camera translation (dx,dy) px from phase
                      correlation vs the previous sampled frame (gshift[0]=0);
                      camera-pan / jitter signal for the camera detectors
  motion   [N]        mean |gray diff| vs previous sampled frame at 180x320
                      (overall activity; motion[0] copied from motion[1])
  focus    [N]        Laplacian variance at 360x640 (blur / focus signal)
  npers    [N]        person count per frame (convenience)

Scalar meta in the npz: w,h,fps,stride,n_raw,ball_rate.

Pose keypoints are intentionally NOT extracted at rung 1: no rung-1 detector
needs them, and `celebration` (rung 0) reuses exp2e's post-window pose energy.
Rung 2 can add keypoints if a pose-detail tag (one_handed_set) is pursued.

Detector-model note: yolo11n (person cls 0 + sports-ball cls 32), imgsz=1280,
MPS — Exp 1b/2e's proven config for the ~67 px people and small ball on this
corpus. Streaming batches bound memory (a 46 s clip is ~690 sampled frames).
"""

import argparse
import time
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from device import pick_device

HERE = Path(__file__).parent
DET_WEIGHTS = str(HERE.parent / "models" / "yolo11n.pt")

SAMPLE_STRIDE = 2          # 30fps proxy -> 15fps samples
IMGSZ = 1280
DEVICE = pick_device()
DET_CONF = 0.10            # loose detector gate; we keep raw conf and filter later
PERSON_CONF = 0.40
BALL_KEEP_CONF = 0.15      # keep marginal balls for trajectory; detectors re-threshold
MAX_BALL = 3
MAX_PERS = 16
BATCH = 16
FLOW_SZ = 256             # phase-correlation working size
FOCUS_W, FOCUS_H = 640, 360
MOTION_W, MOTION_H = 180, 320


def frame_boxes(result):
    """Split one YOLO result into (persons, balls) lists of (a,b,c,d,conf)."""
    persons, balls = [], []
    for box in result.boxes:
        cls = int(box.cls.item())
        conf = float(box.conf.item())
        x1, y1, x2, y2 = (float(v) for v in box.xyxy[0].tolist())
        if cls == 0 and conf >= PERSON_CONF:
            persons.append((x1, y1, x2, y2, conf))
        elif cls == 32 and conf >= BALL_KEEP_CONF:
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            balls.append((cx, cy, x2 - x1, y2 - y1, conf))
    return persons, balls


def pad(rows, k, cols):
    out = np.full((k, cols), np.nan, dtype=np.float32)
    for i, r in enumerate(rows[:k]):
        out[i] = r
    return out


def process_clip(path, det):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    ball_rows, pers_rows = [], []       # per sampled frame: padded arrays
    gshift, motion, focus, npers = [], [], [], []
    prev_flow = None                    # float32 gray for phase corr
    prev_motion = None                  # float32 gray for motion diff
    hann = cv2.createHanningWindow((FLOW_SZ, FLOW_SZ), cv2.CV_32F)

    idx = 0
    batch, batch_small, n_sampled = [], [], 0
    w = h = None

    def flush(frames):
        nonlocal prev_flow, prev_motion
        if not frames:
            return
        results = det(frames, imgsz=IMGSZ, device=DEVICE, conf=DET_CONF,
                      classes=[0, 32], verbose=False)
        for fr, res in zip(frames, results):
            persons, balls = frame_boxes(res)
            balls.sort(key=lambda b: -b[4])
            persons.sort(key=lambda p: -(p[2] - p[0]) * (p[3] - p[1]))
            ball_rows.append(pad(balls, MAX_BALL, 5))
            pers_rows.append(pad(persons, MAX_PERS, 5))
            npers.append(len(persons))
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            small = cv2.resize(g, (MOTION_W, MOTION_H)).astype(np.float32)
            motion.append(0.0 if prev_motion is None
                          else float(np.mean(np.abs(small - prev_motion))))
            prev_motion = small
            fg = cv2.resize(g, (FLOW_SZ, FLOW_SZ)).astype(np.float32)
            if prev_flow is None:
                gshift.append((0.0, 0.0))
            else:
                (dx, dy), _ = cv2.phaseCorrelate(prev_flow, fg, hann)
                gshift.append((float(dx), float(dy)))
            prev_flow = fg
            fv = cv2.Laplacian(cv2.resize(g, (FOCUS_W, FOCUS_H)),
                               cv2.CV_64F).var()
            focus.append(float(fv))

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % SAMPLE_STRIDE == 0:
            if w is None:
                h, w = frame.shape[:2]
            batch.append(frame)
            n_sampled += 1
            if len(batch) >= BATCH:
                flush(batch)
                batch = []
        idx += 1
    flush(batch)
    cap.release()

    n = n_sampled
    if n == 0:
        return None
    t = np.arange(n, dtype=np.float32) * SAMPLE_STRIDE / fps
    motion = np.array(motion, dtype=np.float32)
    if n > 1:
        motion[0] = motion[1]
    ball = np.stack(ball_rows) if ball_rows else np.zeros((0, MAX_BALL, 5), np.float32)
    ball_rate = float(np.mean([np.isfinite(b[:, 4]).any() for b in ball])) if n else 0.0
    return dict(
        t=t,
        ball=ball,
        persons=np.stack(pers_rows),
        gshift=np.array(gshift, dtype=np.float32),
        motion=motion,
        focus=np.array(focus, dtype=np.float32),
        npers=np.array(npers, dtype=np.int16),
        w=w, h=h, fps=float(fps), stride=SAMPLE_STRIDE,
        n_raw=idx, ball_rate=ball_rate,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxies", type=Path, required=True)
    ap.add_argument("--tracks", type=Path, required=True)
    ap.add_argument("--force", action="store_true", help="re-extract existing npz")
    args = ap.parse_args()
    args.tracks.mkdir(parents=True, exist_ok=True)

    det = YOLO(DET_WEIGHTS)
    paths = sorted(args.proxies.glob("*.mp4"))
    print(f"{len(paths)} proxies -> {args.tracks}")
    t0 = time.time()
    rates = []
    for i, path in enumerate(paths, 1):
        out = args.tracks / f"{path.stem}.npz"
        if out.exists() and not args.force:
            rates.append(None)
            continue
        rec = process_clip(path, det)
        if rec is None:
            print(f"  {path.stem}: EMPTY (no frames)")
            continue
        np.savez_compressed(out, **rec)
        rates.append(rec["ball_rate"])
        if i % 20 == 0 or i == len(paths):
            seen = [r for r in rates if r is not None]
            avg = np.mean(seen) if seen else float("nan")
            print(f"  [{i}/{len(paths)}] {path.stem} "
                  f"ball_rate={rec['ball_rate']:.2f}  "
                  f"pass_avg_ball_rate={avg:.2f}  "
                  f"elapsed={time.time()-t0:.0f}s")
    seen = [r for r in rates if r is not None]
    print(f"\ndone: {len(seen)} extracted, {len(rates)-len(seen)} skipped, "
          f"{time.time()-t0:.0f}s, mean_ball_rate={np.mean(seen):.3f}"
          if seen else "\ndone: all skipped")


if __name__ == "__main__":
    main()
