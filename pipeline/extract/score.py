#!/usr/bin/env python3
"""Transparent two-armed scorer over measured CV features (DP-8).

Run (repo root):  uv run python3 pipeline/extract/score.py \
                    --raw <features-raw.json> --out <features.json>
      (stdlib only — runs in the pinned env for uniformity)

Promoted verbatim from experiments/exp2-vlm-ranking/exp2e_score.py
(2026-07-20) — same method, new home; the provenance identifier recorded in
the DB stays exp2e_score.py@v1.

Input : --raw  per-clip raw features (from features.py)
Output: --out  raw + normalized + arm scores + ranks; unscoreable records stay
               present with `unscoreable: true` so their exact analysis identity
               reaches the local feedback boundary without becoming a score
        audit table on stdout

Scoring (documented choices):
- Normalization: min-max to [0,1] across the 14-clip corpus (preserves
  magnitude spacing so the audit table shows HOW MUCH better, not just order;
  rank-normalize was the alternative — rejected because it hides ties and
  near-ties, which matter at n=14).
- ball uses sqrt(area): perceived ball size scales with diameter, and raw
  area's right skew (C1927 at 12389 px^2) would compress everyone else.
- bg cleanliness = 1 - norm(edge density).
- BEAUTY arm  = mean(size, isolation, ball, cleanliness)   [equal weights]
- STORY arm   = mean(celebration, convergence)             [equal weights]
- FINAL = max(beauty, story) — DP-8's OR semantics: a clip earns the reel
  through either arm.

ONE hand-tune after seeing equal-weight results (brief allows exactly one;
labeled FITTED-TO-N=3, not validated): drop subject_isolation from the beauty
arm (weight 0). Justification from the measurements, not from chasing ranks:
nearest-person distance ANTI-correlates with the picks on this footage —
C1964's hero serve apex scores iso 0.03 (blockers crowd the server in the
2D frame) while unpicked C1943 scores 1.00. The craft quality the operator
names is visual separation against background (DOF/sky), which planar
person-to-person distance does not measure. Story weights untouched.
"""

import json
import math
from pathlib import Path

OPERATOR_PICKS = {"C1870", "C1964", "C1955"}
FALSE_POSITIVE = {"C1979"}


def minmax(vals):
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-12:
        return [0.5] * len(vals)  # constant feature carries no signal
    return [(v - lo) / (hi - lo) for v in vals]


def main():
    # Explicit paths only — the experiment-era defaults retired at promotion.
    import argparse
    global RAW, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    RAW, OUT = args.raw, args.out

    all_recs = json.loads(RAW.read_text())
    used = ("subject_size_at_apex", "subject_isolation", "ball_area_px",
            "bg_edge_density", "celebration_energy", "group_convergence")
    clips = [c for c in all_recs if all(c["features"].get(k) is not None for k in used)]
    unscoreable = [dict(c, unscoreable=True) for c in all_recs
                   if any(c["features"].get(k) is None for k in used)]
    skipped = [c["clip"] for c in unscoreable]
    if unscoreable:
        # degenerate captures (no subject/ball in frame) — unscoreable, ingested bare
        print(f"skipped unscoreable: {', '.join(skipped)}")
    names = [c["clip"] for c in clips]
    f = {c["clip"]: c["features"] for c in clips}
    if not clips:
        # A camera folder may contain only degenerate/empty clips. That is not
        # a corpus to rank, but it is still footage the operator must be able
        # to inspect, decide, and report. Preserve its exact analysis identity
        # while leaving it unranked and bare in the review substrate.
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(unscoreable, indent=2) + "\n")
        print(f"no scoreable clips; {len(all_recs)} selected clips will be ingested "
              "bare and placed after ranked clips")
        print(f"wrote {OUT}")
        return

    norm = {}
    norm["size"] = minmax([f[n]["subject_size_at_apex"] for n in names])
    norm["iso"] = minmax([f[n]["subject_isolation"] for n in names])
    norm["ball"] = minmax([math.sqrt(f[n]["ball_area_px"]) for n in names])
    norm["clean"] = [1 - v for v in minmax([f[n]["bg_edge_density"] for n in names])]
    norm["celeb"] = minmax([f[n]["celebration_energy"] for n in names])
    norm["conv"] = minmax([f[n]["group_convergence"] for n in names])

    def score(beauty_keys, label):
        rows = []
        for i, n in enumerate(names):
            beauty = sum(norm[k][i] for k in beauty_keys) / len(beauty_keys)
            story = (norm["celeb"][i] + norm["conv"][i]) / 2
            rows.append({
                "clip": n,
                "norm": {k: round(norm[k][i], 3) for k in norm},
                "beauty": round(beauty, 3),
                "story": round(story, 3),
                "final": round(max(beauty, story), 3),
                "arm": "beauty" if beauty >= story else "story",
            })
        for key in ("beauty", "story", "final"):
            order = sorted(rows, key=lambda r: -r[key])
            for rank, r in enumerate(order, 1):
                r[f"{key}_rank"] = rank
        rows.sort(key=lambda r: -r["final"])
        for r in rows:
            r["rank"] = r.pop("final_rank")

        print(f"\n== {label} ==")
        hdr = (f"{'rk':>2} {'clip':<6} {'size':>5} {'iso':>5} {'ball':>5} {'clean':>5} "
               f"{'celeb':>5} {'conv':>5} | {'beauty':>6}(rk) {'story':>6}(rk) {'final':>6} {'arm':<6} mark")
        print(hdr)
        print("-" * len(hdr))
        for r in rows:
            n = r["norm"]
            mark = "PICK" if r["clip"] in OPERATOR_PICKS else ("FP" if r["clip"] in FALSE_POSITIVE else "")
            print(f"{r['rank']:>2} {r['clip']:<6} {n['size']:>5.2f} {n['iso']:>5.2f} {n['ball']:>5.2f} "
                  f"{n['clean']:>5.2f} {n['celeb']:>5.2f} {n['conv']:>5.2f} | "
                  f"{r['beauty']:>6.3f} ({r['beauty_rank']:>2}) {r['story']:>6.3f} ({r['story_rank']:>2}) "
                  f"{r['final']:>6.3f} {r['arm']:<6} {mark}")
        return rows

    equal = score(["size", "iso", "ball", "clean"], "EQUAL WEIGHTS (pre-registered)")
    fitted = score(["size", "ball", "clean"],
                   "FITTED-TO-N=3 (one hand-tune: isolation dropped from beauty; NOT validated)")

    by_clip = {c["clip"]: c for c in clips}
    merged = []
    for r in equal:
        rec = dict(by_clip[r["clip"]])
        rec["equal_weights"] = {k: r[k] for k in ("norm", "beauty", "story", "final", "arm",
                                                  "rank", "beauty_rank", "story_rank")}
        fr = next(x for x in fitted if x["clip"] == r["clip"])
        rec["fitted_n3"] = {k: fr[k] for k in ("beauty", "story", "final", "arm",
                                               "rank", "beauty_rank", "story_rank")}
        merged.append(rec)
    merged.sort(key=lambda r: r["equal_weights"]["rank"])
    merged.extend(unscoreable)
    OUT.write_text(json.dumps(merged, indent=2))
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
