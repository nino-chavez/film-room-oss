#!/usr/bin/env python3
"""Exp 1b step 2 — derive the court / play region automatically from detections.

Run: uv run --with numpy,opencv-python-headless,scipy python3 exp1b_court.py

DP-7: no hand-tuned pixel boxes. The play region is derived from where players'
feet repeatedly ARRIVE (the bench is a dense but *static* cluster the players never
leave; the court floor has constant turnover). Method:
  1. foot point = (box center-x, box bottom-y) for every person box, all frames.
  2. per grid cell: turnover = count of empty->occupied transitions across frames.
     Bench cells stay occupied -> near-zero turnover; court floor -> high turnover.
     (Occupancy alone fails: the always-occupied bench is the occupancy hotspot.)
  3. play score = log1p(turnover); Otsu threshold on the nonzero-cell distribution
     (log compresses the heavy right-skew so Otsu separates active-floor from
     lightly-touched periphery; fully distribution-derived, no hand tuning);
     morphological close; keep the largest-AREA connected component (DP-7 safe).
  4. split near/far by the density-weighted median foot-y row *within the court mask*
     (depth proxy: far court sits higher in an oblique frame, near court lower).

Writes derived/court.npz (mask, near/far split, grid meta), derived/court_meta.json,
and derived/court_overlay.png + prints an ASCII map for token-cheap inspection.
"""
import json
from pathlib import Path

import numpy as np
import cv2
from scipy import ndimage

HERE = Path(__file__).parent
D = HERE / "derived"
VID = HERE.parent.parent / "footage" / "matches" / "match-set1.mp4"

GX, GY = 96, 54          # grid cells (20x20 px on 1920x1080)

def load_persons():
    meta, rows = None, []
    for line in (D / "persons.jsonl").read_text().splitlines():
        d = json.loads(line)
        if "_meta" in d:
            meta = d["_meta"]; continue
        rows.append(d)
    return meta, rows

def main():
    meta, rows = load_persons()
    W, H = meta["w"], meta["h"]
    n_frames = len(rows)

    # per-frame occupancy grid (bool) -> occupancy + turnover
    occ_count = np.zeros((GY, GX), dtype=np.float64)      # frames each cell occupied
    turnover = np.zeros((GY, GX), dtype=np.float64)       # empty->occupied transitions
    density = np.zeros((GY, GX), dtype=np.float64)        # total foot points
    prev = np.zeros((GY, GX), dtype=bool)
    for d in rows:
        cur = np.zeros((GY, GX), dtype=bool)
        for x1, y1, x2, y2, c in d["boxes"]:
            cx = (x1 + x2) / 2.0
            fy = y2
            gx = min(GX - 1, int(cx / W * GX))
            gy = min(GY - 1, int(fy / H * GY))
            cur[gy, gx] = True
            density[gy, gx] += 1
        occ_count += cur
        turnover += (cur & ~prev)
        prev = cur

    occ = occ_count / n_frames                            # fraction of frames occupied (diagnostic)
    play_score = np.log1p(turnover)                       # log of empty->occupied arrivals

    # Otsu on the log-turnover nonzero-cell distribution (separates active floor from
    # lightly-touched periphery; distribution-derived, no hand tuning).
    pmax = play_score.max()
    scaled = np.clip(play_score / pmax * 255.0, 0, 255).astype(np.uint8)
    nz_scaled = scaled[scaled > 0]
    thr_u, _ = cv2.threshold(nz_scaled, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thr = thr_u / 255.0 * pmax
    mask = play_score >= thr

    # morphological close then keep largest-AREA connected component (no center bias)
    mask = ndimage.binary_closing(mask, iterations=1)
    lab, nlab = ndimage.label(mask)
    if nlab > 0:
        sizes = ndimage.sum(np.ones_like(lab), lab, index=range(1, nlab + 1))
        keep = int(np.argmax(sizes)) + 1
        mask = lab == keep

    # near/far split by median foot-row within mask, weighted by density
    rows_idx = np.where(mask.any(axis=1))[0]
    dens_in = density * mask
    # weighted median row
    row_w = dens_in.sum(axis=1)
    cdf = np.cumsum(row_w) / max(row_w.sum(), 1e-9)
    split_row = int(np.searchsorted(cdf, 0.5))
    near = mask.copy(); near[:split_row, :] = False       # lower rows = near court
    far = mask.copy(); far[split_row:, :] = False          # upper rows = far court

    np.savez(D / "court.npz", mask=mask, near=near, far=far,
             play_score=play_score, occ=occ, density=density,
             gx=GX, gy=GY, split_row=split_row, W=W, H=H)
    meta_out = {"grid": [GX, GY], "otsu_thr": round(float(thr), 5),
                "n_frames": n_frames, "split_row": split_row, "split_row_frac": round(split_row / GY, 3),
                "mask_cells": int(mask.sum()), "near_cells": int(near.sum()), "far_cells": int(far.sum()),
                "method": "play_score = log1p(per-cell turnover, empty->occupied arrivals); Otsu on nonzero log-turnover cells; largest-area CC; near/far = density-weighted-median foot-row within mask"}
    (D / "court_meta.json").write_text(json.dumps(meta_out, indent=2))

    # overlay on a real frame
    cap = cv2.VideoCapture(str(VID)); cap.set(cv2.CAP_PROP_POS_FRAMES, 710 * 30)
    ok, frame = cap.read(); cap.release()
    if ok:
        cell_w, cell_h = W / GX, H / GY
        ov = frame.copy()
        for gy in range(GY):
            for gx in range(GX):
                if not mask[gy, gx]:
                    continue
                color = (0, 180, 0) if near[gy, gx] else (0, 140, 255)  # near green, far orange
                x0, y0 = int(gx * cell_w), int(gy * cell_h)
                cv2.rectangle(ov, (x0, y0), (int(x0 + cell_w), int(y0 + cell_h)), color, -1)
        frame = cv2.addWeighted(ov, 0.4, frame, 0.6, 0)
        cv2.imwrite(str(D / "court_overlay.png"), frame)

    # ASCII map for token-cheap inspection (downsampled to ~48 wide)
    print(f"otsu turnover threshold={thr:.3f}  mask_cells={mask.sum()}  split_row={split_row}/{GY}")
    print("court mask (N=near F=far .=off), rows top(far)->bottom(near):")
    step = 2
    for gy in range(0, GY, step):
        line = []
        for gx in range(0, GX, step):
            if near[gy, gx]: line.append("N")
            elif far[gy, gx]: line.append("F")
            else: line.append(".")
        print("  " + "".join(line))

if __name__ == "__main__":
    main()
