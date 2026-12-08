#!/usr/bin/env python3
"""Exp 1b — coverage stats (the Exp 1 metrics score.py does NOT compute).

Run: python3 exp1b_coverage.py [segments.json]   (default derived/segments.json)

Reports, for a prediction set vs labels.json:
  - truth rallies overlapped by >=1 prediction (Exp 1: 30/47)
  - mean fraction of each truth rally covered by its single best-overlapping prediction
    (Exp 1: 0.37)
  - list of covered / uncovered truth rally indices+windows

Convention MATCHES Exp 1 exactly (verified: reproduces 30/47 and 0.370 on
derived/segments-exp1.json): all predictions counted (no uncertain-zone drop),
and per-rally coverage = single best-overlapping prediction (not union of fragments).
"""
import json, sys
from pathlib import Path

D = Path(__file__).parent / "derived"
segfile = sys.argv[1] if len(sys.argv) > 1 else str(D / "segments.json")

pred = json.loads(Path(segfile).read_text())["rallies"]
truth = json.loads((D / "labels.json").read_text())["rallies"]

covered_idx, uncovered_idx, frac = [], [], []
for j, t in enumerate(truth):
    dur = t[1] - t[0]
    best = 0.0
    for p in pred:
        o = min(p[1], t[1]) - max(p[0], t[0])
        if o > best:
            best = o
    if best > 0:
        covered_idx.append(j); frac.append(best / dur if dur > 0 else 0.0)
    else:
        uncovered_idx.append(j); frac.append(0.0)

mean_cov = sum(frac) / len(frac) if frac else 0.0
print(f"segments: {segfile.split('/')[-1]}  ({len(pred)} predictions)")
print(f"truth rallies with >=1 overlapping prediction: {len(covered_idx)}/{len(truth)}")
print(f"mean fraction of each truth rally covered (single-best): {mean_cov:.3f}")
print(f"uncovered truth rally indices: {uncovered_idx}")
print(f"uncovered truth rally windows: {[[truth[j][0], truth[j][1]] for j in uncovered_idx]}")
