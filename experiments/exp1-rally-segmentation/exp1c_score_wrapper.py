#!/usr/bin/env python3
"""Exp 1c — score a segments file against labels WITHOUT touching score.py.

Logic is replicated VERBATIM from score.py (same greedy IoU>=0.5 matching,
same boundary tolerance metric, same uncertain-zone exclusion). The ONLY
change: the predictions path is a CLI argument instead of the hardcoded
derived/segments.json, and a play-time fraction line is appended.

Run: python3 exp1c_score_wrapper.py <segments.json> [tolerance_s]

Verification gate (run before trusting any exp1c number): scoring
derived/segments-exp1b.json must reproduce exp1b's published numbers
(segment IoU P 0.15 / R 0.13; +/-3s 0.50/0.37; +/-5s 0.78/0.59).
"""
import json, sys
from pathlib import Path

D = Path(__file__).parent / "derived"
SEGFILE = Path(sys.argv[1])
TOL_S = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0

pred = json.loads(SEGFILE.read_text())["rallies"]
lab = json.loads((D / "labels.json").read_text())
truth = lab["rallies"]
uncertain = [(a, b) for a, b, *_ in lab.get("uncertain", [])]

def in_uncertain(seg):
    return any(not (seg[1] < a or seg[0] > b) for a, b in uncertain)

# drop predictions that fall wholly inside uncertain stretches (excluded, not wrong)
pred_eval = [p for p in pred if not in_uncertain(p)]

def iou(a, b):
    inter = max(0.0, min(a[1], b[1]) - max(a[0], b[0]))
    union = max(a[1], b[1]) - min(a[0], b[0])
    return inter / union if union > 0 else 0.0

# segment-level greedy matching
matched_t, matched_p = set(), set()
for i, p in enumerate(pred_eval):
    best, bj = 0.0, None
    for j, t in enumerate(truth):
        if j in matched_t:
            continue
        v = iou(p, t)
        if v > best:
            best, bj = v, j
    if best >= 0.5:
        matched_p.add(i); matched_t.add(bj)

seg_p = len(matched_p) / len(pred_eval) if pred_eval else 0.0
seg_r = len(matched_t) / len(truth) if truth else 0.0

# boundary-level
pb = [x for s in pred_eval for x in s]
tb = [x for s in truth for x in s]
hit_p = sum(any(abs(x - y) <= TOL_S for y in tb) for x in pb)
hit_t = sum(any(abs(x - y) <= TOL_S for y in pb) for x in tb)
b_p = hit_p / len(pb) if pb else 0.0
b_r = hit_t / len(tb) if tb else 0.0

print(f"labels: {len(truth)} rallies | predictions: {len(pred)} "
      f"({len(pred) - len(pred_eval)} excluded as uncertain-zone)")
print(f"segment IoU>=0.5   precision {seg_p:.2f}  recall {seg_r:.2f}")
print(f"boundary +/-{TOL_S:.0f}s    precision {b_p:.2f}  recall {b_r:.2f}")

fn = [t for j, t in enumerate(truth) if j not in matched_t]
fp = [p for i, p in enumerate(pred_eval) if i not in matched_p]
if fn: print("missed rallies:", [[round(a,1), round(b,1)] for a, b in fn][:12])
if fp: print("false positives:", [[round(a,1), round(b,1)] for a, b in fp][:12])

# --- exp1c addition (below the verbatim block): play-time fraction ---
VIDEO_S = 1207.0
play = sum(b - a for a, b in pred)
print(f"play-time fraction: {play/VIDEO_S:.1%} ({play:.1f}s of {VIDEO_S:.0f}s)")
