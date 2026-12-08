#!/usr/bin/env python3
"""Exp 4 rungs 0-1 — salience-truth scoring.

Ground truth is SALIENCE-truth, not presence-truth: a mined rationale names what
made the decision, not everything in the clip. So (per exp4-spec.md):
  * recall is a raw fraction against the tag's known-positive clips;
  * a detector firing on a clip that does NOT carry this tag is "unverified"
    (it may contain the action unmentioned) — listed for spot-check, never
    silently counted as a false positive;
  * decision-value = pick-rate among firing clips, reported as distance from the
    41% base rate in EITHER direction (a reject-predictor is as useful as a
    pick-predictor for the queue-ranking / auto-derank wiring).

Reads: data/filmroom.db (ground truth), derived/detector-fires.json,
derived/evidence.json (from exp4_detectors.py). Writes derived/rung1-results.json
and prints a full report used to compose exp4-rung01-results.md.

Run: python3 experiments/exp4-action-tagging/exp4_score.py
"""

import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
REPO = HERE.parent.parent
DB = REPO / "data" / "filmroom.db"
FIRES = HERE / "derived" / "detector-fires.json"
EVID = HERE / "derived" / "evidence.json"
OUT = HERE / "derived" / "rung1-results.json"
MINED = "mine_rationales.py@v1"
EXP2E = "exp2e_features.py@v1"

# detector tag -> (primary evidence key, direction) for distribution-rank report.
# direction "lo" = smaller value is more positive-indicating; "hi" = larger.
RANK_SIGNAL = {
    "sky_ball": ("apex_frac", "lo"),
    "clean_camera": ("jitter", "lo"),
    "camera_issues": ("jitter", "hi"),
    "unusable": ("person_frac", "lo"),
    "bounce_kill": ("bounce_speed", "hi"),
    "rally": ("duration_s", "hi"),
    "was_it_in": ("wasitin_edge", "lo"),
    "ace_serve": ("early_ball_rate", "hi"),
    "service_error": ("reversals", "lo"),
}


def load_truth(db):
    con = sqlite3.connect(db)
    clips = {}  # label -> {picked, tags:set}
    for label, in con.execute(
            "SELECT label FROM clips WHERE proxy_path IS NOT NULL"):
        clips[label] = {"picked": False, "tags": set()}
    for label, in con.execute(
            "SELECT DISTINCT c.label FROM reviews r JOIN clips c ON c.id=r.clip_id "
            "WHERE r.decision='pick' AND c.proxy_path IS NOT NULL"):
        clips[label]["picked"] = True
    for label, payload in con.execute(
            "SELECT c.label, e.payload FROM events e JOIN clips c ON c.id=e.clip_id "
            "WHERE e.provenance=? AND c.proxy_path IS NOT NULL", (MINED,)):
        clips[label]["tags"].add(json.loads(payload)["tag"])
    # rung-0 aggregates
    celeb = {label: v for label, v in con.execute(
        "SELECT c.label, f.value FROM features f JOIN clips c ON c.id=f.clip_id "
        "WHERE f.name='celebration_energy' AND f.provenance=? "
        "AND c.proxy_path IS NOT NULL", (EXP2E,))}
    dur = {label: round(e - s, 2) for label, s, e in con.execute(
        "SELECT label, start_s, end_s FROM clips WHERE proxy_path IS NOT NULL")}
    con.close()
    return clips, celeb, dur


def tag_positives(clips, tag, universe):
    return {l for l in universe if tag in clips[l]["tags"]}


def ranks(evid, signal, direction, positives, universe):
    """Distribution rank (1=most positive-indicating) of each positive clip."""
    vals = [(l, evid[l][signal]) for l in universe if evid[l].get(signal) is not None]
    vals.sort(key=lambda kv: kv[1], reverse=(direction == "hi"))
    order = {l: i + 1 for i, (l, _) in enumerate(vals)}
    n = len(vals)
    return {l: (order.get(l), round(evid[l].get(signal), 3) if evid[l].get(signal) is not None else None)
            for l in sorted(positives)}, n


def score_detector(tag, fires_map, clips, evid, universe, base_rate):
    positives = tag_positives(clips, tag, universe)
    fires = {l for l in universe if fires_map[l][tag]["fires"]}
    tp = fires & positives
    verified = sorted(tp)
    unverified = sorted(fires - positives)
    recall = f"{len(tp)}/{len(positives)}" if positives else "0/0"
    # decision-value: pick-rate among firing clips
    if fires:
        pick_fires = sum(1 for l in fires if clips[l]["picked"])
        dv = pick_fires / len(fires)
        dv_str = f"{pick_fires}/{len(fires)} = {dv:.0%}  (base {base_rate:.0%}, {dv-base_rate:+.0%})"
    else:
        dv = None
        dv_str = "no fires"
    sig, direction = RANK_SIGNAL[tag]
    rk, n = ranks(evid, sig, direction, positives, universe)
    return {
        "tag": tag,
        "positives": sorted(positives),
        "n_positive": len(positives),
        "n_fires": len(fires),
        "recall": recall,
        "verified_fires": verified,
        "unverified_fires": [{"clip": l, "picked": clips[l]["picked"]} for l in unverified],
        "n_unverified": len(unverified),
        "decision_value": dv_str,
        "pick_rate_firing": None if dv is None else round(dv, 3),
        "rank_signal": sig, "rank_direction": direction, "rank_n": n,
        "positive_ranks": {l: {"rank": rk[l][0], sig: rk[l][1]} for l in rk},
        "missed": sorted(positives - tp),
    }


def sweep_threshold(values, positives, universe, clips, base_rate, ge=True):
    """Best threshold over a scalar feature. ge=True: fire if value>=thr
    (larger=positive); ge=False: fire if value<=thr (smaller=positive)."""
    cand = sorted({values[l] for l in universe if l in values})
    best = None
    for thr in cand:
        fires = {l for l in universe if l in values and
                 (values[l] >= thr if ge else values[l] <= thr)}
        tp = fires & positives
        rec = len(tp) / len(positives) if positives else 0.0
        prec_verified = len(tp) / len(fires) if fires else 0.0
        # rank by recall then fewest total fires (tightest that keeps recall)
        key = (rec, -len(fires))
        if best is None or key > best["key"]:
            pick_fires = sum(1 for l in fires if clips[l]["picked"])
            best = {"key": key, "thr": thr, "n_fires": len(fires),
                    "recall": f"{len(tp)}/{len(positives)}",
                    "verified_precision": f"{len(tp)}/{len(fires)}" if fires else "0/0",
                    "pick_rate_firing": round(pick_fires/len(fires), 3) if fires else None,
                    "unverified": sorted(fires - positives)}
    if best:
        best.pop("key")
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DB)
    ap.add_argument("--fires", type=Path, default=FIRES)
    ap.add_argument("--evid", type=Path, default=EVID)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    clips, celeb, dur = load_truth(args.db)
    fires_map = json.loads(args.fires.read_text())
    evid = json.loads(args.evid.read_text())
    universe = sorted(set(fires_map) & set(clips))  # extracted AND has proxy
    base_rate = sum(1 for l in universe if clips[l]["picked"]) / len(universe)

    report = {"universe_n": len(universe), "base_rate": round(base_rate, 3),
              "rung0": {}, "rung1": {}}

    # --- rung 0 ---
    celeb_pos = tag_positives(clips, "celebration", universe)
    celeb_rk, celeb_n = ranks(
        {l: {"celebration_energy": celeb.get(l)} for l in universe},
        "celebration_energy", "hi", celeb_pos, [l for l in universe if l in celeb])
    report["rung0"]["celebration"] = {
        "positives": sorted(celeb_pos),
        "positive_values": {l: celeb.get(l) for l in sorted(celeb_pos)},
        "positive_ranks": {l: celeb_rk[l][0] for l in celeb_rk},
        "rank_n": celeb_n,
        "best_threshold": sweep_threshold(celeb, celeb_pos, universe, clips, base_rate, ge=True),
    }
    short_pos = tag_positives(clips, "too_short", universe)
    report["rung0"]["too_short"] = {
        "positives": sorted(short_pos),
        "positive_durations": {l: dur.get(l) for l in sorted(short_pos)},
        "best_threshold": sweep_threshold(dur, short_pos, universe, clips, base_rate, ge=False),
        "sorted_shortest": sorted(dur.items(), key=lambda kv: kv[1])[:6],
    }

    # --- rung 1 ---
    for tag in RANK_SIGNAL:
        report["rung1"][tag] = score_detector(tag, fires_map, clips, evid, universe, base_rate)

    args.out.write_text(json.dumps(report, indent=2))

    # --- printed report ---
    print(f"universe={len(universe)} clips  base_rate(pick)={base_rate:.1%}\n")
    print("=== RUNG 0 ===")
    c = report["rung0"]["celebration"]
    print(f"celebration: positives {c['positives']}  values {c['positive_values']}")
    print(f"  ranks among {c['rank_n']} clips w/ feature: {c['positive_ranks']}")
    print(f"  best threshold: {c['best_threshold']}")
    s = report["rung0"]["too_short"]
    print(f"too_short: positives {s['positives']} dur {s['positive_durations']}")
    print(f"  best threshold: {s['best_threshold']}")
    print(f"  shortest clips: {s['sorted_shortest']}\n")

    print("=== RUNG 1 ===")
    for tag in RANK_SIGNAL:
        r = report["rung1"][tag]
        print(f"\n{tag}: positives={r['n_positive']} {r['positives']}")
        print(f"  recall={r['recall']}  fires={r['n_fires']}  "
              f"verified={r['verified_fires']}  missed={r['missed']}")
        print(f"  decision-value: {r['decision_value']}")
        print(f"  ranks ({r['rank_signal']} {r['rank_direction']}, n={r['rank_n']}): "
              f"{r['positive_ranks']}")
        uv = r["unverified_fires"]
        print(f"  unverified fires ({r['n_unverified']}): "
              f"{[(u['clip'], 'P' if u['picked'] else 'r') for u in uv]}")
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
