#!/usr/bin/env python3
"""Exp 1b — signal-vs-label separability diagnostic (justifies far-court-only evidence).

Run: uv run --with numpy python3 exp1b_diagnose.py

For each candidate signal, compares its median over labeled-LIVE grid points vs
labeled-DEAD grid points, scaled by the signal's own IQR. This is a DIAGNOSTIC used
to choose the fusion STRUCTURE (which band carries play), NOT to tune thresholds —
the segmentation thresholds are committed from signal distributions in exp1b_segment.py
before scoring. Disclosed confound: with no held-out set, this band-selection saw the
labels; a truly blind test needs fresh footage.

Key finding it records: the NEAR/foreground band is anti-correlated with live play
(it is the substitution-walking lane); the FAR/mid-court band is the only positively-
associated band -> evidence = far-court motion, not max(near,far).
"""
import json
from pathlib import Path
import numpy as np

D = Path(__file__).parent / "derived"

def rd(p):
    L = (D / p).read_text().splitlines(); h = L[0].split(",")
    c = {k: [] for k in h}
    for ln in L[1:]:
        for k, v in zip(h, ln.split(",")):
            c[k].append(float(v))
    return {k: np.array(v) for k, v in c.items()}

def main():
    mm, ps, sig = rd("masked_motion.csv"), rd("person_signal.csv"), rd("signals.csv")
    g = mm["t"]
    live = np.zeros(len(g), bool)
    for a, b in json.loads((D / "labels.json").read_text())["rallies"]:
        live |= (g >= a) & (g <= b)
    al = lambda t, v: np.interp(g, t, v)
    feats = {
        "motion_masked max(n,f)": mm["motion_masked"],
        "near_n (foreground)": mm["near_n"], "far_n (mid-court)": mm["far_n"],
        "m_near_raw": mm["m_near_raw"], "m_far_raw": mm["m_far_raw"],
        "n_court": al(ps["t"], ps["n_court"]), "spread": al(ps["t"], ps["spread"]),
        "global_motion (exp1)": al(sig["t"], sig["motion"]), "whistle": al(sig["t"], sig["whistle_ratio"]),
    }
    print(f"grid pts: live={live.sum()} dead={(~live).sum()} ({100*live.mean():.0f}% live)")
    print(f"{'signal':24s}{'live_med':>10s}{'dead_med':>10s}{'separation':>12s}")
    for k, v in feats.items():
        lm, dm = np.median(v[live]), np.median(v[~live])
        iqr = (np.percentile(v, 75) - np.percentile(v, 25)) or 1e-9
        print(f"{k:24s}{lm:10.3f}{dm:10.3f}{(lm - dm) / iqr:12.2f}")

if __name__ == "__main__":
    main()
