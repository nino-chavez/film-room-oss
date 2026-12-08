"""Exp 3 step 2 — per-clip kit-color clustering + corpus-level candidates.

Per clip (descriptors = median-Lab torso colors from step 1):
- k-means (fixed seed, n_init=10) for k=2..4; k chosen by silhouette.
- Post-merge clusters whose centers sit within dE(76) < 12 — same kit under
  lighting variation, not two kits (k-means happily splits one jersey into
  lit/shaded halves; the merge undoes that instead of trusting k blindly).
- Drop clusters with n < max(3, 5% of samples): transient passers-by, ghosts.
- If merging collapses everything, the clip is single-kit (k=1).
- Cluster confidence = tightness * support, both in [0,1]:
    tightness = 1 - mean_dE(members, center)/25   (25 ~ a smear spanning
                distinct plausible kit colors, not one kit)
    support   = min(1, n_members/8)
  Heuristic v1 — the shape ("tight, well-populated clusters score high") is
  what matters for operator triage, not the constants.

Corpus level: greedy agglomeration of per-clip cluster centers (weight-sorted,
join threshold dE < 14) -> corpus candidates; per-candidate clip-presence.
Match extra: consistency = fraction of the 42 rally clips containing both
top-2 candidates; white-split probe = can Lab tell near-half whites from
far-half whites at all (dE of group medians + nearest-median assignment
accuracy, chance = 0.5). near/far is a side proxy (exp1b split_row), valid
because volleyball teams keep to their own court side.

Output: derived/sightings-3.json (jersey_text always null — see _meta note).
"""

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

import exp3_color as C

HERE = Path(__file__).parent
OUT = HERE / "derived"

MERGE_DE = 12.0
JOIN_DE = 14.0
SEED = 0


def load(corpus):
    recs = []
    for line in (OUT / f"torsos-{corpus}.jsonl").read_text().splitlines():
        d = json.loads(line)
        if "_meta" not in d:
            recs.append(d)
    by_clip = defaultdict(list)
    for r in recs:
        by_clip[r["clip"]].append(r)
    return by_clip


def cluster_clip(recs):
    """-> list of clusters: {center(lab), members(indices), n, conf, sil}"""
    X = np.array([r["lab"] for r in recs], dtype=float)
    n = len(X)
    if n < 6:
        labels = np.zeros(n, dtype=int)
        best_sil = None
    else:
        best_sil, labels = -1.0, np.zeros(n, dtype=int)
        for k in range(2, min(4, n - 1) + 1):
            km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(X)
            s = silhouette_score(X, km.labels_)
            if s > best_sil:
                best_sil, labels = s, km.labels_.copy()

    # groups -> post-merge by center proximity
    groups = [list(np.where(labels == g)[0]) for g in sorted(set(labels))]
    merged = True
    while merged and len(groups) > 1:
        merged = False
        centers = [np.median(X[g], axis=0) for g in groups]
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if C.delta_e(centers[i], centers[j]) < MERGE_DE:
                    groups[i] += groups[j]
                    del groups[j]
                    merged = True
                    break
            if merged:
                break

    min_n = max(3, int(np.ceil(0.05 * n)))
    kept = [g for g in groups if len(g) >= min_n] or [list(range(n))]

    out = []
    for g in kept:
        center = np.median(X[g], axis=0)
        dists = [C.delta_e(X[i], center) for i in g]
        tight = max(0.0, min(1.0, 1.0 - float(np.mean(dists)) / 25.0))
        support = min(1.0, len(g) / 8.0)
        out.append({
            "center": [round(v, 2) for v in center],
            "members": g, "n": len(g),
            "conf": round(tight * support, 2),
            "mean_de": round(float(np.mean(dists)), 1),
        })
    out.sort(key=lambda c: -c["n"])
    return out, (round(float(best_sil), 3) if best_sil is not None else None)


def agglomerate(all_clusters):
    """all_clusters: [(clip, cluster_dict)] -> candidates."""
    items = sorted(all_clusters, key=lambda t: -t[1]["n"])
    cands = []  # {center, weight, clips:{clip:members}}
    for clip, cl in items:
        c = np.array(cl["center"], dtype=float)
        hit = None
        for cand in cands:
            if C.delta_e(c, cand["center"]) < JOIN_DE:
                hit = cand
                break
        if hit is None:
            cands.append({"center": c.copy(), "weight": cl["n"],
                          "clips": {clip: cl["n"]}, "assigned": [(clip, cl)]})
        else:
            w = hit["weight"]
            hit["center"] = (hit["center"] * w + c * cl["n"]) / (w + cl["n"])
            hit["weight"] = w + cl["n"]
            hit["clips"][clip] = hit["clips"].get(clip, 0) + cl["n"]
            hit["assigned"].append((clip, cl))
    cands.sort(key=lambda c: -len(c["clips"]))
    return cands


def run_corpus(corpus, prefix):
    by_clip = load(corpus)
    clip_rows, all_clusters, clip_sil = [], [], {}
    for clip in sorted(by_clip):
        recs = by_clip[clip]
        clusters, sil = cluster_clip(recs)
        clip_sil[clip] = sil
        for cl in clusters:
            all_clusters.append((clip, cl))
        clip_rows.append((clip, recs, clusters))

    cands = agglomerate(all_clusters)
    n_clips = len(by_clip)
    cand_rows = []
    for i, cand in enumerate(cands):
        cid = f"{prefix}{i}"
        cand["id"] = cid
        cand_rows.append({
            "id": cid,
            "team_color_hex": C.lab_to_hex(cand["center"]),
            "team_color_name": C.name_color(cand["center"]),
            "lab": [round(v, 2) for v in cand["center"]],
            "n_clips": len(cand["clips"]),
            "present_in_frac": round(len(cand["clips"]) / n_clips, 3),
            "total_members": int(cand["weight"]),
        })

    # per-clip sightings, linked to corpus candidate ids
    cl2cand = {}
    for cand in cands:
        for clip, cl in cand["assigned"]:
            cl2cand[id(cl)] = cand["id"]
    clips_out = []
    for clip, recs, clusters in clip_rows:
        sightings = []
        for cl in clusters:
            sightings.append({
                "team_color_hex": C.lab_to_hex(cl["center"]),
                "team_color_name": C.name_color(cl["center"]),
                "n_members": cl["n"],
                "confidence": cl["conf"],
                "jersey_text": None,
                "corpus_cluster": cl2cand[id(cl)],
                "lab": cl["center"],
                "mean_de": cl["mean_de"],
            })
        clips_out.append({
            "clip_label": clip,
            "n_torso_samples": len(recs),
            "silhouette": clip_sil[clip],
            "sightings": sightings,
        })
    return clips_out, cand_rows, cands, clip_rows


def match_extras(cands, clip_rows, clips_out):
    """consistency (top-2 candidates) + near/far white split probe."""
    n_clips = len(clip_rows)
    top2 = [c["id"] for c in cands[:2]] if len(cands) >= 2 else []
    both = 0
    for c in clips_out:
        ids = {s["corpus_cluster"] for s in c["sightings"]}
        if len(top2) == 2 and set(top2) <= ids:
            both += 1
    consistency = {
        "top2_candidates": top2,
        "clips_with_both": both,
        "n_clips": n_clips,
        "both_present_frac": round(both / n_clips, 3),
    }

    # white-split probe on the dominant candidate's members
    dom = cands[0]
    members = []
    for clip, cl in dom["assigned"]:
        recs = next(r for c2, r, _ in clip_rows if c2 == clip)
        for i in cl["members"]:
            members.append(recs[i])
    near = np.array([m["lab"] for m in members if m["half"] == "near"], dtype=float)
    far = np.array([m["lab"] for m in members if m["half"] == "far"], dtype=float)
    probe = None
    if len(near) >= 20 and len(far) >= 20:
        mn, mf = np.median(near, axis=0), np.median(far, axis=0)
        acc_n = float(np.mean([C.delta_e(x, mn) < C.delta_e(x, mf) for x in near]))
        acc_f = float(np.mean([C.delta_e(x, mf) < C.delta_e(x, mn) for x in far]))
        probe = {
            "dominant_candidate": dom["id"],
            "n_near": len(near), "n_far": len(far),
            "median_lab_near": [round(v, 2) for v in mn],
            "median_lab_far": [round(v, 2) for v in mf],
            "delta_e_medians": round(C.delta_e(mn, mf), 2),
            "nearest_median_balanced_acc": round((acc_n + acc_f) / 2, 3),
            "note": "chance = 0.5; near/far court half is the team-side proxy",
        }
    return consistency, probe


def main():
    out = {"_meta": {
        "provenance": "exp3_cluster@1",
        "method": "median-Lab torso descriptors; per-clip k-means k=2..4 by silhouette, "
                  "post-merge dE<12, min-cluster max(3,5%); corpus greedy agglomeration dE<14",
        "jersey_text": "always null in exp3: at 1080p full-court framing jersey numbers are "
                       "~8-20 px tall (far court players ~70-120 px total) — below OCR floor; "
                       "number reading is a later rung needing tracked close crops",
    }, "corpora": {}}

    clips_m, cand_m, cands_m, rows_m = run_corpus("match", "M")
    consistency, probe = match_extras(cands_m, rows_m, clips_m)
    out["corpora"]["match"] = {
        "clips": clips_m, "corpus_clusters": cand_m,
        "consistency": consistency, "white_split_probe": probe,
    }

    clips_g, cand_g, cands_g, rows_g = run_corpus("grass", "G")
    out["corpora"]["grass"] = {"clips": clips_g, "corpus_clusters": cand_g}

    (OUT / "sightings-3.json").write_text(json.dumps(out, indent=1))

    # console summary
    for name, cand_rows, clips_out in (("match", cand_m, clips_m), ("grass", cand_g, clips_g)):
        print(f"\n== {name} corpus candidates ==")
        for c in cand_rows:
            print(f"  {c['id']}: {c['team_color_name']:<10} {c['team_color_hex']} "
                  f"clips {c['n_clips']}/{len(clips_out)} members {c['total_members']}")
    print(f"\nmatch consistency: {consistency}")
    print(f"white split probe: {probe}")

    # dump per-clip table for the results doc
    with open(OUT / "per-clip-summary.txt", "w") as f:
        for name, clips_out in (("match", clips_m), ("grass", clips_g)):
            f.write(f"== {name} ==\n")
            for c in clips_out:
                s = "; ".join(f"{x['team_color_name']} {x['team_color_hex']} "
                              f"n={x['n_members']} conf={x['confidence']} ({x['corpus_cluster']})"
                              for x in c["sightings"])
                f.write(f"{c['clip_label']:<12} N={c['n_torso_samples']:<4} sil={c['silhouette']}  {s}\n")
    print("wrote sightings-3.json + per-clip-summary.txt")


if __name__ == "__main__":
    main()
