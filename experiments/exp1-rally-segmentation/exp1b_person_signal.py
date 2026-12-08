#!/usr/bin/env python3
"""Exp 1b step 4 — person-count-in-play-region (+ formation spread) on the 0.25s grid.

Run: uv run --with numpy python3 exp1b_person_signal.py

Per 1fps detection frame, count persons whose foot-point falls inside the derived
court mask (bench/spectators already excluded by the mask). Also computes formation
spread = std of in-court foot-x (the labeler's live/dead discriminator: players
spread across court = live; converged-at-net / drifted-to-bench = dead). Interpolated
to the 0.25s grid so it aligns with masked_motion.csv.

Writes derived/person_signal.csv (t, n_court, n_near, n_far, spread).
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
D = HERE / "derived"
HOP_S = 0.25

def main():
    z = np.load(D / "court.npz")
    near, far = z["near"], z["far"]
    GX, GY = int(z["gx"]), int(z["gy"])
    W, H = int(z["W"]), int(z["H"])

    meta, rows = None, []
    for line in (D / "persons.jsonl").read_text().splitlines():
        d = json.loads(line)
        if "_meta" in d:
            meta = d["_meta"]; continue
        rows.append(d)

    ts, n_court, n_near, n_far, spread = [], [], [], [], []
    for d in rows:
        cn = cf = 0
        xs = []
        for x1, y1, x2, y2, c in d["boxes"]:
            gx = min(GX - 1, int((x1 + x2) / 2 / W * GX))
            gy = min(GY - 1, int(y2 / H * GY))
            if near[gy, gx]:
                cn += 1; xs.append((x1 + x2) / 2 / W)
            elif far[gy, gx]:
                cf += 1; xs.append((x1 + x2) / 2 / W)
        ts.append(d["t"]); n_near.append(cn); n_far.append(cf); n_court.append(cn + cf)
        spread.append(float(np.std(xs)) if len(xs) >= 2 else 0.0)

    ts = np.array(ts)
    t_max = ts[-1]
    grid = np.arange(HOP_S, t_max, HOP_S)
    def ip(v):
        return np.interp(grid, ts, np.array(v, dtype=float))

    g_court, g_near, g_far, g_spread = ip(n_court), ip(n_near), ip(n_far), ip(spread)
    rows_out = ["t,n_court,n_near,n_far,spread"]
    rows_out += [f"{grid[i]:.2f},{g_court[i]:.2f},{g_near[i]:.2f},{g_far[i]:.2f},{g_spread[i]:.4f}"
                 for i in range(len(grid))]
    (D / "person_signal.csv").write_text("\n".join(rows_out))

    nc = np.array(n_court)
    print(f"detection frames={len(rows)}  grid points={len(grid)}")
    print(f"n_court/frame  p10/p50/p90: {np.percentile(nc,10):.0f}/{np.percentile(nc,50):.0f}/{np.percentile(nc,90):.0f}")
    print(f"spread p10/p50/p90: {np.percentile(spread,10):.3f}/{np.percentile(spread,50):.3f}/{np.percentile(spread,90):.3f}")

if __name__ == "__main__":
    main()
