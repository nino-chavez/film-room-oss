#!/usr/bin/env python3
"""Exp 4 rung 2 — salience-truth scoring of the VLM tags + pick_probability.

Same protocol as rung 1 (exp4_score.py, whose load_truth/tag_positives we
import): recall is a raw fraction over a tag's known-positive clips; a VLM fire
on a clip that does NOT carry the tag is "unverified" (may be a real unmentioned
action), listed for spot-check, never silently a false positive; decision-value
= pick-rate among firing clips vs the 40.7% base, read in EITHER direction.

Adds the standalone pick-predictor number the kinematics couldn't produce:
rank-sum AUC of pick_probability vs the operator's pick/reject (tie-corrected,
ties=0.5 — same convention as the 0.546 rung-1 baseline).

Reads derived/rung2-raw.json (+ data/filmroom.db, derived/rung1-results.json for
the side-by-side). Writes derived/rung2-results.json and prints a report.

Run: python3 exp4_rung2_score.py
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))
from exp4_score import load_truth, tag_positives  # noqa: E402
from pipeline import taxonomy  # noqa: E402

BASE_NOTE = "base 40.7% pick rate (46/113)"
# Pick-side categories whose unverified fires actually matter to the verdict
# (spec: spot-check the tags whose detectability we're deciding, not all 31).
SPOTCHECK_TAGS = ["sky_ball", "was_it_in", "humor", "solo_block", "celebration",
                  "ace_serve", "block_touch", "defensive_play"]


def auc_ranksum(scores, labels):
    """Tie-corrected rank-sum AUC = P(pos>neg) + 0.5 P(tie). ties -> average ranks."""
    scores = np.asarray(scores, float)
    labels = np.asarray(labels, bool)
    n_pos, n_neg = int(labels.sum()), int((~labels).sum())
    if n_pos == 0 or n_neg == 0:
        return None, n_pos, n_neg
    order = np.argsort(scores, kind="mergesort")
    ranks = np.empty(len(scores), float)
    s = scores[order]
    i = 0
    while i < len(s):  # average ranks within tie groups
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    u = ranks[labels].sum() - n_pos * (n_pos + 1) / 2.0
    return round(u / (n_pos * n_neg), 4), n_pos, n_neg


def precision_at_k(scores, labels, k):
    idx = np.argsort(-np.asarray(scores, float), kind="mergesort")[:k]
    return int(np.asarray(labels, bool)[idx].sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(REPO / "data/filmroom.db"))
    ap.add_argument("--raw", default=str(HERE / "derived/rung2-raw.json"))
    ap.add_argument("--rung1", default=str(HERE / "derived/rung1-results.json"))
    ap.add_argument("--out", default=str(HERE / "derived/rung2-results.json"))
    args = ap.parse_args()

    clips, _, _ = load_truth(args.db)
    raw = json.loads(Path(args.raw).read_text())
    recs = {r["label"]: r for r in raw["records"]}
    universe = sorted(l for l in clips if l in recs)
    base_rate = sum(clips[l]["picked"] for l in universe) / len(universe)

    vtags = {l: set(recs[l]["tags"]) for l in universe}  # VLM fires per clip
    pp = {l: recs[l]["pick_probability"] for l in universe}

    rung1 = json.loads(Path(args.rung1).read_text())
    r1recall = {t: rung1["rung1"][t]["recall"] for t in rung1["rung1"]}
    r1recall["too_short"] = rung1["rung0"]["too_short"]["best_threshold"]["recall"]
    # celebration rung1 "failed" — feature uninformative (see rung1 doc)
    r1recall["celebration"] = "fail"

    per_tag = {}
    for tag in taxonomy.ACTION_TAGS:
        positives = tag_positives(clips, tag, universe)
        fires = {l for l in universe if tag in vtags[l]}
        tp = fires & positives
        unverified = sorted(fires - positives)
        if fires:
            pf = sum(clips[l]["picked"] for l in fires)
            dv = pf / len(fires)
            dv_str = f"{pf}/{len(fires)} = {dv:.0%} ({dv - base_rate:+.0%})"
        else:
            dv, dv_str = None, "no fires"
        per_tag[tag] = {
            "n_positive": len(positives),
            "recall_vlm": f"{len(tp)}/{len(positives)}" if positives else "0/0",
            "recall_rung1": r1recall.get(tag, "—"),
            "n_fires": len(fires),
            "pick_rate_firing": None if dv is None else round(dv, 3),
            "decision_value": dv_str,
            "positives": sorted(positives),
            "verified_fires": sorted(tp),
            "missed": sorted(positives - tp),
            "unverified_fires": [{"clip": l, "picked": clips[l]["picked"]} for l in unverified],
            "n_unverified": len(unverified),
        }

    # standalone pick-predictor: pick_probability vs pick/reject
    scored = [l for l in universe if pp[l] is not None]
    labels = [clips[l]["picked"] for l in scored]
    scores = [pp[l] for l in scored]
    auc, n_pos, n_neg = auc_ranksum(scores, labels)
    p_at = {k: precision_at_k(scores, labels, k) for k in (10, 20, 30)}

    report = {
        "universe_n": len(universe), "base_rate": round(base_rate, 3),
        "n_scored_for_auc": len(scored), "n_pos": n_pos, "n_neg": n_neg,
        "pick_prob_auc": auc,
        "auc_baseline_rung1_equalweights": 0.546,
        "precision_at_k": p_at,
        "precision_at_20_baseline": 11,
        "spotcheck_tags": SPOTCHECK_TAGS,
        "per_tag": per_tag,
        "raw_meta": raw["meta"],
    }
    Path(args.out).write_text(json.dumps(report, indent=2))

    print(f"universe={len(universe)}  base_rate(pick)={base_rate:.1%}  "
          f"scored={len(scored)}")
    print(f"\npick_probability AUC = {auc}  (rung-1 equal-weights baseline 0.546, chance 0.5)")
    print(f"precision@k: {p_at}   (P@20 baseline 11/20)\n")
    print(f"{'tag':22} {'pos':>4} {'R_vlm':>6} {'R_r1':>6} {'fires':>5} {'pickrate':>18}")
    for tag in taxonomy.ACTION_TAGS:
        r = per_tag[tag]
        print(f"{tag:22} {r['n_positive']:>4} {r['recall_vlm']:>6} "
              f"{str(r['recall_rung1']):>6} {r['n_fires']:>5} {r['decision_value']:>18}")
    print("\nunverified fires on spot-check tags (watch these clips):")
    for tag in SPOTCHECK_TAGS:
        uv = per_tag[tag]["unverified_fires"]
        if uv:
            print(f"  {tag}: " + ", ".join(f"{u['clip']}{'P' if u['picked'] else 'r'}" for u in uv))
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
