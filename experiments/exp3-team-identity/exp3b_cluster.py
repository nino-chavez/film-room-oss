"""Exp 3b step 2 — per-clip clustering + corpus candidates + sightings-3.json.

Same per-clip core as pass 1 (k-means k=2..4 by silhouette, post-merge
dE<12, min-cluster max(3, 5%), confidence = tightness * support). Two fixes:

- Corpus agglomeration is SEED-ANCHORED: clusters sorted by size; each joins
  the first candidate whose SEED center (not a running mean) is within dE<14,
  else seeds a new candidate. Pass 1 updated a weighted-mean center on every
  join and chained from the white kit (L~50) down to a phantom "charcoal L~44"
  corpus color. Representative color = weighted median of member cluster
  centers, computed after assignment.

- Exposure-anchored naming (exp3b_color.corpus_gain): team_color_name is
  computed at corpus gain; team_color_hex stays raw pixels; hex_lit carries
  the gain-applied swatch for operator UI.

Interpretation stays out of per-sighting records (ADR-0002: AI never names
teams); corpus-level `corpus_notes` strings carry flagged readings (e.g. the
libero hypothesis) for the operator.
"""

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

import exp3b_color as C

HERE = Path(__file__).parent
OUT = HERE / "derived"

MERGE_DE = 12.0
JOIN_DE = 14.0
SEED = 0


def load(corpus):
    by_clip = defaultdict(list)
    for line in (OUT / f"torsos3b-{corpus}.jsonl").read_text().splitlines():
        d = json.loads(line)
        if "_meta" not in d:
            by_clip[d["clip"]].append(d)
    return by_clip


def cluster_clip(recs):
    X = np.array([r["lab"] for r in recs], dtype=float)
    n = len(X)
    if n < 6:
        labels, best_sil = np.zeros(n, dtype=int), None
    else:
        best_sil, labels = -1.0, np.zeros(n, dtype=int)
        for k in range(2, min(4, n - 1) + 1):
            km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(X)
            s = silhouette_score(X, km.labels_)
            if s > best_sil:
                best_sil, labels = s, km.labels_.copy()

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
        out.append({
            "center": [round(v, 2) for v in center],
            "members": g, "n": len(g),
            "conf": round(tight * min(1.0, len(g) / 8.0), 2),
            "mean_de": round(float(np.mean(dists)), 1),
        })
    out.sort(key=lambda c: -c["n"])
    return out, (round(float(best_sil), 3) if best_sil is not None else None)


def agglomerate(all_clusters):
    items = sorted(all_clusters, key=lambda t: -t[1]["n"])
    cands = []
    for clip, cl in items:
        c = np.array(cl["center"], dtype=float)
        hit = next((k for k in cands if C.delta_e(c, k["seed"]) < JOIN_DE), None)
        if hit is None:
            cands.append({"seed": c.copy(), "assigned": [(clip, cl)]})
        else:
            hit["assigned"].append((clip, cl))
    for k in cands:
        centers = np.array([cl["center"] for _, cl in k["assigned"]], dtype=float)
        weights = np.array([cl["n"] for _, cl in k["assigned"]], dtype=float)
        order = np.argsort(centers[:, 0])
        csum = np.cumsum(weights[order])
        med_i = order[int(np.searchsorted(csum, csum[-1] / 2))]
        # weighted-median per channel would decouple L/a/b; use the member
        # cluster whose weight straddles the median lightness as representative
        k["center"] = centers[med_i]
        k["weight"] = float(weights.sum())
        k["clips"] = defaultdict(int)
        for clip, cl in k["assigned"]:
            k["clips"][clip] += cl["n"]
    cands.sort(key=lambda k: (-len(k["clips"]), -k["weight"]))
    return cands


def run_corpus(corpus, prefix):
    by_clip = load(corpus)
    clip_rows, all_clusters, clip_sil = [], [], {}
    for clip in sorted(by_clip):
        clusters, sil = cluster_clip(by_clip[clip])
        clip_sil[clip] = sil
        all_clusters += [(clip, cl) for cl in clusters]
        clip_rows.append((clip, by_clip[clip], clusters))

    cands = agglomerate(all_clusters)
    n_clips = len(by_clip)
    gain = C.corpus_gain([(k["center"], len(k["clips"]) / n_clips) for k in cands])

    cand_rows = []
    for i, k in enumerate(cands):
        k["id"] = f"{prefix}{i}"
        cand_rows.append({
            "id": k["id"],
            "team_color_hex": C.lab_to_hex(k["center"]),
            "hex_lit": C.lab_to_hex([min(100, k["center"][0] * gain), k["center"][1], k["center"][2]]),
            "team_color_name": C.name_color(k["center"], gain),
            "team_color_name_raw": C.name_color(k["center"]),
            "lab": [round(v, 2) for v in k["center"]],
            "n_clips": len(k["clips"]),
            "present_in_frac": round(len(k["clips"]) / n_clips, 3),
            "total_members": int(k["weight"]),
            "members_per_clip_mean": round(k["weight"] / len(k["clips"]), 1),
        })

    cl2cand = {id(cl): k["id"] for k in cands for _, cl in k["assigned"]}
    clips_out = []
    for clip, recs, clusters in clip_rows:
        sightings = []
        for cl in clusters:
            sightings.append({
                "team_color_hex": C.lab_to_hex(cl["center"]),
                "hex_lit": C.lab_to_hex([min(100, cl["center"][0] * gain), cl["center"][1], cl["center"][2]]),
                "team_color_name": C.name_color(cl["center"], gain),
                "n_members": cl["n"],
                "confidence": cl["conf"],
                "jersey_text": None,
                "corpus_cluster": cl2cand[id(cl)],
                "lab": cl["center"],
                "mean_de": cl["mean_de"],
            })
        clips_out.append({
            "clip_label": clip, "n_torso_samples": len(recs),
            "silhouette": clip_sil[clip], "sightings": sightings,
        })
    return clips_out, cand_rows, cands, clip_rows, gain


def match_extras(cands, clip_rows, clips_out):
    n_clips = len(clip_rows)
    top2 = [c["id"] for c in cands[:2]] if len(cands) >= 2 else []
    both = sum(1 for c in clips_out
               if len(top2) == 2 and set(top2) <= {s["corpus_cluster"] for s in c["sightings"]})
    consistency = {
        "top2_candidates": top2, "clips_with_both": both, "n_clips": n_clips,
        "both_present_frac": round(both / n_clips, 3),
    }
    dom = cands[0]
    members = []
    for clip, cl in dom["assigned"]:
        recs = next(r for c2, r, _ in clip_rows if c2 == clip)
        members += [recs[i] for i in cl["members"]]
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
            "median_lab_near": [round(float(v), 2) for v in mn],
            "median_lab_far": [round(float(v), 2) for v in mf],
            "delta_e_medians": round(C.delta_e(mn, mf), 2),
            "delta_chroma_ab_only": round(float(np.linalg.norm(mn[1:] - mf[1:])), 2),
            "nearest_median_balanced_acc": round((acc_n + acc_f) / 2, 3),
            "note": "near/far court half = team-side proxy; side, team and gym "
                    "lighting are confounded — a lightness-only gap is not kit evidence",
        }
    return consistency, probe


def main():
    out = {"_meta": {
        "provenance": "exp3b_cluster@2",
        "method": "median-Lab torso descriptors (width-capped band); per-clip k-means "
                  "k=2..4 by silhouette, post-merge dE<12, min max(3,5%); seed-anchored "
                  "corpus agglomeration dE<14; exposure-anchored naming",
        "jersey_text": "always null in exp3: at 1080p full-court framing jersey numbers "
                       "are ~8-20 px tall — below OCR floor; a later rung (needs tracking "
                       "+ close crops)",
    }, "corpora": {}}

    clips_m, cand_m, cands_m, rows_m, gain_m = run_corpus("match", "M")
    consistency, probe = match_extras(cands_m, rows_m, clips_m)
    out["corpora"]["match"] = {
        "exposure_gain": round(gain_m, 3),
        "clips": clips_m, "corpus_clusters": cand_m,
        "consistency": consistency, "white_split_probe": probe,
        "corpus_notes": [],  # filled below
    }

    clips_g, cand_g, cands_g, rows_g, gain_g = run_corpus("grass", "G")
    out["corpora"]["grass"] = {
        "exposure_gain": round(gain_g, 3),
        "clips": clips_g, "corpus_clusters": cand_g,
        "corpus_notes": [],
    }

    # mechanical corpus notes (interpretation for the operator, not verdicts)
    m_notes = out["corpora"]["match"]["corpus_notes"]
    if len(cand_m) >= 2:
        a, b = cand_m[0], cand_m[1]
        if abs(a["lab"][0] - b["lab"][0]) > 20 and C.delta_e(
                [0] + a["lab"][1:], [0] + b["lab"][1:]) < 10:
            m_notes.append(
                "Top-2 corpus colors differ almost only in lightness — on this corpus "
                "both teams wear light kits; color does NOT separate the two teams.")
            m_notes.append(
                f"{b['id']} ({b['team_color_name']}) contains the real libero contrast "
                "kits (visually verified: black/navy with gold lettering) but its "
                "n_members is inflated by detector-box artifacts (navy wall/structure "
                "patches, shorts bleed) — purity ~10-15% by 180-crop visual sample; "
                "treat its member counts as support-for-existence, not size. "
                "See exp3-results.md contamination section; operator resolves.")
    g_notes = out["corpora"]["grass"]["corpus_notes"]
    if cand_g and cand_g[0]["present_in_frac"] < 0.75:
        g_notes.append(
            "No corpus color is present in >=75% of clips — no consistent team kits "
            "in this corpus (casual grass play, unmatched clothing/shirtless).")

    (OUT / "sightings-3.json").write_text(json.dumps(out, indent=1))

    for name, cand_rows, clips_out, gain in (("match", cand_m, clips_m, gain_m),
                                             ("grass", cand_g, clips_g, gain_g)):
        print(f"\n== {name} (exposure gain {gain:.2f}) ==")
        for c in cand_rows:
            print(f"  {c['id']}: {c['team_color_name']:<10} raw={c['team_color_hex']} "
                  f"lit={c['hex_lit']} clips {c['n_clips']}/{len(clips_out)} "
                  f"members {c['total_members']} ({c['members_per_clip_mean']}/clip)")
    print(f"\nmatch consistency: {consistency}")
    print(f"white split probe: {probe}")
    print(f"match notes: {m_notes}")
    print(f"grass notes: {g_notes}")

    with open(OUT / "per-clip-summary.txt", "w") as f:
        for name, clips_out in (("match", clips_m), ("grass", clips_g)):
            f.write(f"== {name} ==\n")
            for c in clips_out:
                s = "; ".join(f"{x['team_color_name']} {x['team_color_hex']} n={x['n_members']} "
                              f"conf={x['confidence']} ({x['corpus_cluster']})"
                              for x in c["sightings"])
                f.write(f"{c['clip_label']:<12} N={c['n_torso_samples']:<4} "
                        f"sil={c['silhouette']}  {s}\n")
    print("wrote sightings-3.json + per-clip-summary.txt")


if __name__ == "__main__":
    main()
