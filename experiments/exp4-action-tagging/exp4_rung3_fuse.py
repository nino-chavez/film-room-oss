#!/usr/bin/env python3
"""Exp 4 rung 3 — fuse rung-1 detector fires + rung-2 VLM tags/pick_probability
into a pick/reject predictor. $0 (no API).

Leakage discipline (the whole point of the gate):
  * Features are chosen by A-PRIORI STRUCTURE, never by which tags happen to
    correlate with picks across the 113 (that would peek at every label):
      - pick_probability                         (the VLM's own estimate)
      - 4 grouped binaries, one per taxonomy.py section (play-shape /
        moment-story / errors / craft-routing) — grouping from the source
        comments, NOT from observed pick-rate; the logistic learns each group's
        lean inside every fold.
      - 3 rung-1 reject detectors whose lean was established independently in
        rung 1: service_error, too_short, camera_issues.
  * HEADLINE for fusion is leave-one-out (LOO): n=113 is tiny, so an in-sample
    logistic AUC is optimistic. We report LOO and in-sample side by side.
  * The single cleanest number is pick_probability ALONE — no model, no fitting,
    zero leakage (computed in rung 2, echoed here). Fusion is reported as the
    increment rung-1 + grouped tags add on top of it.

Guard (spec): the reject-side service_error signal must not sink the two
celebration/solo-block PICKS it also fires on (C1824, C1843). We report their
VLM tags, their rung-1 service_error fire, and their final fusion ranks.

Reads derived/rung2-raw.json, derived/detector-fires.json, data/filmroom.db.
Writes derived/rung3-results.json. Run: python3 exp4_rung3_fuse.py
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
from exp4_score import load_truth  # noqa: E402
from exp4_rung2_tag import GROUPS  # source-parsed taxonomy sections  # noqa: E402
from exp4_rung2_score import auc_ranksum, precision_at_k  # noqa: E402

PLAY, MOMENT, ERRORS, CRAFT = (GROUPS["play shape"],
                               GROUPS["moment / story"],
                               GROUPS["errors (reject-side, but queryable)"],
                               GROUPS["craft / routing"])
FEATURES = ["pick_prob", "vlm_play_shape", "vlm_moment_story", "vlm_errors",
            "vlm_craft_routing", "r1_service_error", "r1_too_short", "r1_camera_issues"]
GUARD_CLIPS = ["C1824", "C1843"]  # celebration/solo-block picks that fire r1 service_error
TOO_SHORT_S = 2.5


def logistic_fit(X, y, lam=1.0, lr=0.3, iters=3000):
    """L2-regularized logistic via gradient descent. Intercept unregularized.
    X standardized upstream. Deterministic (zero init)."""
    n, d = X.shape
    Xb = np.hstack([np.ones((n, 1)), X])
    w = np.zeros(d + 1)
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-Xb @ w))
        grad = Xb.T @ (p - y) / n
        grad[1:] += lam * w[1:] / n
        w -= lr * grad
    return w


def predict(w, X):
    Xb = np.hstack([np.ones((len(X), 1)), X])
    return 1.0 / (1.0 + np.exp(-Xb @ w))


def standardize_fit(X):
    mu = X.mean(0)
    sd = X.std(0)
    sd[sd < 1e-9] = 1.0
    return mu, sd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(REPO / "data/filmroom.db"))
    ap.add_argument("--raw", default=str(HERE / "derived/rung2-raw.json"))
    ap.add_argument("--fires", default=str(HERE / "derived/detector-fires.json"))
    ap.add_argument("--out", default=str(HERE / "derived/rung3-results.json"))
    ap.add_argument("--lam", type=float, default=1.0)
    args = ap.parse_args()

    clips, _, dur = load_truth(args.db)
    recs = {r["label"]: r for r in json.loads(Path(args.raw).read_text())["records"]}
    fires = json.loads(Path(args.fires).read_text())
    universe = sorted(l for l in clips if l in recs and recs[l]["pick_probability"] is not None)

    def feat(l):
        t = set(recs[l]["tags"])
        return [
            recs[l]["pick_probability"],
            float(any(x in t for x in PLAY)),
            float(any(x in t for x in MOMENT)),
            float(any(x in t for x in ERRORS)),
            float(any(x in t for x in CRAFT)),
            float(fires.get(l, {}).get("service_error", {}).get("fires", False)),
            float(dur.get(l, 99) <= TOO_SHORT_S),
            float(fires.get(l, {}).get("camera_issues", {}).get("fires", False)),
        ]

    X = np.array([feat(l) for l in universe])
    y = np.array([float(clips[l]["picked"]) for l in universe])
    n = len(universe)
    base = y.mean()

    # --- headline: pick_probability alone (zero fit, zero leakage) ---
    pp = X[:, 0]
    pp_auc, _, _ = auc_ranksum(pp, y.astype(bool))
    pp_p20 = precision_at_k(pp, y.astype(bool), 20)

    # --- fusion: in-sample logistic ---
    mu, sd = standardize_fit(X)
    Xs = (X - mu) / sd
    w_full = logistic_fit(Xs, y, lam=args.lam)
    insample = predict(w_full, Xs)
    is_auc, _, _ = auc_ranksum(insample, y.astype(bool))
    is_p20 = precision_at_k(insample, y.astype(bool), 20)

    # --- fusion: leave-one-out (HONEST headline) ---
    loo = np.zeros(n)
    for i in range(n):
        tr = np.ones(n, bool)
        tr[i] = False
        mu_i, sd_i = standardize_fit(X[tr])
        Xtr = (X[tr] - mu_i) / sd_i
        w = logistic_fit(Xtr, y[tr], lam=args.lam)
        loo[i] = predict(w, ((X[i:i + 1] - mu_i) / sd_i))[0]
    loo_auc, _, _ = auc_ranksum(loo, y.astype(bool))
    loo_p20 = precision_at_k(loo, y.astype(bool), 20)

    # --- transparent rule-based fusion (guard baked in) ---
    # score = pp, boosted by moment/story picks, deranked by errors + rung-1
    # reject fires; the r1_service_error derank is SUPPRESSED when the clip
    # carries a pick-side moment/story or solo-block/celebration tag (the guard).
    def rule_score(l):
        t = set(recs[l]["tags"])
        s = recs[l]["pick_probability"]
        if t & set(MOMENT):
            s += 0.15
        if t & set(ERRORS):
            s -= 0.20
        pick_side = bool(t & set(MOMENT)) or ("solo_block" in t) or ("celebration" in t)
        if fires.get(l, {}).get("service_error", {}).get("fires") and not pick_side:
            s -= 0.25
        if dur.get(l, 99) <= TOO_SHORT_S:
            s -= 0.30
        if fires.get(l, {}).get("camera_issues", {}).get("fires"):
            s -= 0.10
        return s
    rule = np.array([rule_score(l) for l in universe])
    rule_auc, _, _ = auc_ranksum(rule, y.astype(bool))
    rule_p20 = precision_at_k(rule, y.astype(bool), 20)

    # --- guard verification on C1824 / C1843 ---
    def rank_of(scores, label):  # 1 = highest predicted pick prob
        idx = {l: r + 1 for r, l in enumerate(
            sorted(universe, key=lambda x: -scores[universe.index(x)]))}
        return idx.get(label)
    guard = {}
    for c in GUARD_CLIPS:
        if c not in universe:
            guard[c] = {"in_universe": False}
            continue
        guard[c] = {
            "in_universe": True, "picked": clips[c]["picked"],
            "vlm_tags": recs[c]["tags"],
            "pick_probability": recs[c]["pick_probability"],
            "r1_service_error_fires": bool(fires.get(c, {}).get("service_error", {}).get("fires")),
            "loo_fusion_rank": rank_of(loo, c),
            "rule_fusion_rank": rank_of(rule, c),
            "pickprob_rank": rank_of(pp, c),
            "of_n": n,
        }

    coefs = {f: round(float(w), 3) for f, w in zip(["intercept"] + FEATURES, w_full)}
    gate1 = (loo_auc is not None and loo_auc >= 0.75)
    gate2 = (loo_p20 >= 14)

    report = {
        "universe_n": n, "base_rate": round(base, 3),
        "gates": {"auc_ge_0.75": gate1, "precision_at_20_ge_14": gate2,
                  "either_passes": bool(gate1 or gate2)},
        "headline_pick_prob_alone": {"auc": pp_auc, "precision_at_20": pp_p20,
                                     "note": "zero fit, zero leakage — the cleanest number"},
        "fusion_logistic_loo": {"auc": loo_auc, "precision_at_20": loo_p20,
                                "note": "HONEST fusion headline (leave-one-out)"},
        "fusion_logistic_insample": {"auc": is_auc, "precision_at_20": is_p20,
                                     "note": "optimistic — in-sample fit, for reference only"},
        "fusion_rule_based": {"auc": rule_auc, "precision_at_20": rule_p20,
                              "note": "transparent, guard baked in"},
        "baselines": {"auc_equalweights": 0.546, "precision_at_20": 11, "chance_auc": 0.5},
        "features": FEATURES,
        "logistic_coefficients_full_fit": coefs,
        "guard_service_error_vs_celebration_picks": guard,
    }
    Path(args.out).write_text(json.dumps(
        report, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))

    print(f"universe={n}  base={base:.1%}\n")
    print(f"HEADLINE  pick_probability alone : AUC={pp_auc}  P@20={pp_p20}/20")
    print(f"FUSION    logistic LOO (honest)  : AUC={loo_auc}  P@20={loo_p20}/20")
    print(f"          logistic in-sample     : AUC={is_auc}  P@20={is_p20}/20")
    print(f"          rule-based (guarded)    : AUC={rule_auc}  P@20={rule_p20}/20")
    print(f"baselines: AUC 0.546 / P@20 11/20   gates: AUC>=0.75 {gate1}  P@20>=14 {gate2}")
    print(f"\ncoefficients (full fit, standardized): {coefs}")
    print("\nguard (service_error must not sink these picks):")
    for c, g in guard.items():
        if g.get("in_universe"):
            print(f"  {c} pick={g['picked']} tags={g['vlm_tags']} "
                  f"r1_service={g['r1_service_error_fires']} "
                  f"LOO_rank={g['loo_fusion_rank']}/{n} rule_rank={g['rule_fusion_rank']}/{n}")
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
