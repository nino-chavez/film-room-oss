#!/usr/bin/env python3
"""Exp 1b step 3 — court-masked, near/far-normalized motion.

Run: uv run --with numpy,opencv-python-headless python3 exp1b_motion.py

Exp 1's global frame-diff motion missed 17 far-court rallies: far players are
~200px on a bright floor, so their motion is swamped by the near half in a single
global average. Fix: restrict motion to the derived court mask, split near/far,
and normalize EACH half to its own dynamic range (a far-court rally, weak in
absolute luma terms, becomes prominent relative to far-court idle).

Decodes video at 4fps / 480x270 gray via ffmpeg (matches the 0.25s hop grid).
Per-half normalization mirrors segment.py's own auto-threshold: (x - p20)/(p90 - p20),
so 0~idle and 1~typical-active for that half — distribution-derived, no score tuning.
Combined = max(near_n, far_n): activity in EITHER half registers (recall recovery).

Writes derived/masked_motion.csv (t, m_near_raw, m_far_raw, near_n, far_n, motion_masked).
"""
import subprocess
from pathlib import Path

import numpy as np
import cv2

HERE = Path(__file__).parent
D = HERE / "derived"
VID = HERE.parent.parent / "footage" / "matches" / "match-set1.mp4"
FPS = 4
DW, DH = 480, 270
HOP_S = 1.0 / FPS

def load_masks():
    z = np.load(D / "court.npz")
    near = z["near"].astype(np.uint8)
    far = z["far"].astype(np.uint8)
    near = cv2.resize(near, (DW, DH), interpolation=cv2.INTER_NEAREST).astype(bool)
    far = cv2.resize(far, (DW, DH), interpolation=cv2.INTER_NEAREST).astype(bool)
    return near, far

def norm_half(x):
    """(x - p20)/(p90 - p20), clipped at 0 — same idle/active split segment.py uses."""
    lo, hi = np.percentile(x, [20, 90])
    if hi - lo < 1e-9:
        return np.zeros_like(x)
    return np.clip((x - lo) / (hi - lo), 0, None)

def main():
    near, far = load_masks()
    n_near, n_far = int(near.sum()), int(far.sum())

    cmd = ["ffmpeg", "-v", "error", "-i", str(VID),
           "-vf", f"fps={FPS},scale={DW}:{DH},format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=DW * DH * 8)
    fsize = DW * DH

    prev = None
    m_near, m_far = [], []
    while True:
        buf = proc.stdout.read(fsize)
        if len(buf) < fsize:
            break
        frame = np.frombuffer(buf, dtype=np.uint8).reshape(DH, DW).astype(np.float32)
        if prev is not None:
            diff = np.abs(frame - prev)
            m_near.append(diff[near].mean() if n_near else 0.0)
            m_far.append(diff[far].mean() if n_far else 0.0)
        prev = frame
    proc.stdout.close(); proc.wait()

    m_near = np.array(m_near); m_far = np.array(m_far)
    near_n = norm_half(m_near)
    far_n = norm_half(m_far)
    motion_masked = np.maximum(near_n, far_n)
    # timeline: first diff is between frame0 and frame1 -> t = 0.25 (matches motion.log)
    t = (np.arange(len(m_near)) + 1) * HOP_S

    rows = ["t,m_near_raw,m_far_raw,near_n,far_n,motion_masked"]
    rows += [f"{t[i]:.2f},{m_near[i]:.4f},{m_far[i]:.4f},{near_n[i]:.4f},{far_n[i]:.4f},{motion_masked[i]:.4f}"
             for i in range(len(m_near))]
    (D / "masked_motion.csv").write_text("\n".join(rows))
    print(f"frames={len(m_near)+1}  near_cells={n_near} far_cells={n_far}")
    print(f"m_near raw p50/p90: {np.percentile(m_near,50):.2f}/{np.percentile(m_near,90):.2f}   "
          f"m_far raw p50/p90: {np.percentile(m_far,50):.2f}/{np.percentile(m_far,90):.2f}")
    print(f"far/near raw-p90 ratio: {np.percentile(m_far,90)/max(np.percentile(m_near,90),1e-9):.2f} "
          f"(far is dimmer -> per-half norm equalizes it)")

if __name__ == "__main__":
    main()
