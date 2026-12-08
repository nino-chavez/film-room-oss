#!/usr/bin/env python3
"""Exp 1c step 3 — per-model diagnostics beyond the score wrapper.

Run: python3 exp1c_analyze.py <slug>

Reads derived/exp1c-raw-<slug>.json + labels.json and reports:
  - no_rally drops split into: correct rejections (no truth overlap of the
    ORIGINAL candidate) vs REAL-RALLY DROPS (original candidate overlapped truth)
  - per-refined-segment: best-IoU truth rally, start/end deltas
  - boundary bias (mean/median start and end delta over matched pairs)
  - worst refinements by |start delta| + |end delta| (for failure reading)
"""
import json, sys
from pathlib import Path

D = Path(__file__).parent / "derived"
SLUG = sys.argv[1]

raw = json.loads((D / f"exp1c-raw-{SLUG}.json").read_text())
truth = json.loads((D / "labels.json").read_text())["rallies"]

def overlap(a, b):
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))

def iou(a, b):
    inter = overlap(a, b)
    union = max(a[1], b[1]) - min(a[0], b[0])
    return inter / union if union > 0 else 0.0

print(f"model: {raw['meta']['model']}  cost ${raw['meta']['cost_usd']}")
print(f"statuses: refined {raw['meta']['refined']}  no_rally {raw['meta']['no_rally']}"
      f"  fallback {raw['meta']['fallback']}  multi-rally {raw['meta']['n_multi_rally']}")

# --- no_rally audit ---
bad_drops, ok_drops = [], []
for r in raw["records"]:
    if r["status"] != "no_rally":
        continue
    ow = r["orig_window"]
    hit = [t for t in truth if overlap(ow, t) > 0]
    (bad_drops if hit else ok_drops).append((r["cand_idx"], ow, hit))
print(f"\nno_rally correct rejections (orig window overlaps no truth): {len(ok_drops)}")
for i, ow, _ in ok_drops:
    print(f"  cand {i:02d} {ow}")
print(f"no_rally REAL-RALLY DROPS (orig window overlapped truth): {len(bad_drops)}")
for i, ow, hit in bad_drops:
    print(f"  cand {i:02d} {ow} overlapped truth {hit}")

# --- refined-segment deltas ---
rows = []
for r in raw["records"]:
    if r["status"] != "refined":
        continue
    for a, b, c in r["rallies"]:
        best = max(truth, key=lambda t: iou([a, b], t))
        v = iou([a, b], best)
        if v > 0:
            rows.append((r["cand_idx"], [a, b], best, v, a - best[0], b - best[1], c))
        else:
            rows.append((r["cand_idx"], [a, b], None, 0.0, None, None, c))

matched = [x for x in rows if x[2]]
if matched:
    ds = sorted(x[4] for x in matched); de = sorted(x[5] for x in matched)
    n = len(ds)
    print(f"\nmatched refined segments: {n}")
    print(f"start delta (pred-truth): mean {sum(ds)/n:+.2f}s  median {ds[n//2]:+.2f}s")
    print(f"end   delta (pred-truth): mean {sum(de)/n:+.2f}s  median {de[n//2]:+.2f}s")
    print(f"mean IoU of matched refined segments: {sum(x[3] for x in matched)/n:.3f}")
    print("\nworst refinements by |dstart|+|dend|:")
    for cand, seg, t, v, dstart, dend, conf in sorted(
            matched, key=lambda x: -(abs(x[4]) + abs(x[5])))[:6]:
        print(f"  cand {cand:02d} pred {seg} vs truth {t}  IoU {v:.2f} "
              f" dstart {dstart:+.1f}s dend {dend:+.1f}s conf {conf}")
orphans = [x for x in rows if not x[2]]
if orphans:
    print(f"\nrefined segments with NO truth overlap: {len(orphans)}")
    for cand, seg, *_ in orphans:
        print(f"  cand {cand:02d} {seg}")
