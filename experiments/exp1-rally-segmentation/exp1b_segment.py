#!/usr/bin/env python3
"""Exp 1b step 5 — fuse person-gated + court-masked motion into rally segments.

Run: uv run --with numpy,scipy python3 exp1b_segment.py

Improves on segment.py (do NOT modify that file — comparability) by replacing the
single GLOBAL motion signal, which averaged rally motion against the whole idle
frame and missed 17 far-court rallies, with:
  evidence E = FAR-court masked, self-normalized motion  x  person-presence gate
Then hysteresis on E, whistle-snap identical to segment.py.

Why far-court only (not max(near,far)): signal-vs-label diagnostics showed the
NEAR/foreground band is the substitution-walking lane — its motion is if anything
higher during dead time (separation -0.03), so it fired dead-time false segments.
The FAR/mid-court band (where rally action lives) is the only band positively
associated with live play (separation +0.13). Using far-court alone is a structural
fix (foreground contamination), not a threshold nudge.

ALL thresholds are distribution-derived and committed here BEFORE scoring — no
score-driven tuning (Exp 1's headline was "zero tuning iterations"; Exp 1b keeps
the same discipline so the before/after table is honest):
  - motion smoothing: medfilt(9) ~2s               (same as segment.py)
  - person gate: ramp 0->1 over n_court p05..p25    (suppress only clear low-pop stretches)
  - hysteresis: on when E > p20+0.50*(p90-p20), off when E < p20+0.25*(p90-p20)
                (segment.py used a single 0.45 cut; 0.50/0.25 brackets it)
  - min_rally 4s, merge_gap 2s, whistle snap 3s     (all identical to segment.py)

Writes derived/segments.json (so UNCHANGED score.py reads it) + derived/segments-exp1b.json.
"""
import json
from pathlib import Path

import numpy as np
from scipy.signal import medfilt

HERE = Path(__file__).parent
D = HERE / "derived"
HOP_S = 0.25
MIN_RALLY_S = 4.0
MERGE_GAP_S = 2.0
SNAP_S = 3.0
HYST_HI = 0.50   # onset coefficient on (p90-p20) span of evidence
HYST_LO = 0.25   # release coefficient (hysteresis)

def read_csv(path):
    lines = path.read_text().splitlines()
    hdr = lines[0].split(",")
    cols = {h: [] for h in hdr}
    for ln in lines[1:]:
        for h, v in zip(hdr, ln.split(",")):
            cols[h].append(float(v))
    return {h: np.array(v) for h, v in cols.items()}

def main():
    mm = read_csv(D / "masked_motion.csv")
    ps = read_csv(D / "person_signal.csv")
    sig = read_csv(D / "signals.csv")   # reuse Exp 1's whistle band (audio unchanged)

    grid = mm["t"]                      # 0.25s grid from the masked-motion pass
    motion = medfilt(mm["far_n"], 9)    # far/mid-court band only (see header)
    n_court = np.interp(grid, ps["t"], ps["n_court"])
    n_court = medfilt(n_court, 9)
    whistle = np.interp(grid, sig["t"], sig["whistle_ratio"])

    # person-presence gate: 0 below p05 count (bench/timeout), 1 at/above p25
    c_lo, c_mid = np.percentile(n_court, [5, 25])
    gate = np.clip((n_court - c_lo) / max(c_mid - c_lo, 1e-9), 0.0, 1.0)

    evidence = motion * gate

    lo, hi = np.percentile(evidence, [20, 90])
    thr_hi = lo + HYST_HI * (hi - lo)
    thr_lo = lo + HYST_LO * (hi - lo)

    # hysteresis state machine
    on = np.zeros(len(evidence), dtype=bool)
    active = False
    for i, e in enumerate(evidence):
        if not active and e > thr_hi:
            active = True
        elif active and e < thr_lo:
            active = False
        on[i] = active

    segs, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = grid[i]
        elif not v and start is not None:
            segs.append([start, grid[i]]); start = None
    if start is not None:
        segs.append([start, grid[-1]])

    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < MERGE_GAP_S:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    rallies = [s for s in merged if s[1] - s[0] >= MIN_RALLY_S]

    # snap boundaries to whistle peaks (top-decile), identical to segment.py
    wthr = np.percentile(whistle, 90)
    peaks = grid[whistle > wthr]
    def snap(t):
        if len(peaks) == 0:
            return t
        p = peaks[np.argmin(np.abs(peaks - t))]
        return float(p) if abs(p - t) <= SNAP_S else t
    rallies = [[round(snap(a), 2), round(snap(b), 2)] for a, b in rallies]

    out = {"_meta": {"hop_s": HOP_S, "min_rally_s": MIN_RALLY_S, "merge_gap_s": MERGE_GAP_S,
                     "snap_s": SNAP_S, "hyst_hi": HYST_HI, "hyst_lo": HYST_LO,
                     "thr_hi": round(float(thr_hi), 4), "thr_lo": round(float(thr_lo), 4),
                     "gate_c_lo": round(float(c_lo), 2), "gate_c_mid": round(float(c_mid), 2),
                     "n_rallies": len(rallies), "video_s": round(float(grid[-1]), 1),
                     "evidence": "far-court masked self-normalized motion x person-presence gate; hysteresis; whistle-snap"},
           "rallies": rallies}
    (D / "segments.json").write_text(json.dumps(out, indent=2))
    (D / "segments-exp1b.json").write_text(json.dumps(out, indent=2))

    dur = sum(b - a for a, b in rallies)
    print(f"rallies: {len(rallies)}  play-time: {dur:.0f}s / {grid[-1]:.0f}s ({100*dur/grid[-1]:.0f}%)")
    print(f"thr_hi={thr_hi:.4f} thr_lo={thr_lo:.4f}  gate ramp n_court {c_lo:.1f}->{c_mid:.1f}")
    for a, b in rallies[:8]:
        print(f"  {a:7.1f} - {b:7.1f}  ({b-a:.1f}s)")

if __name__ == "__main__":
    main()
