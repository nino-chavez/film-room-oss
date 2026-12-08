"""Exp 3 step 3 — visual gate. Contact sheets of actual torso crops per
corpus-level cluster (and a raw random sample per corpus), written to
derived/verify-3/. The gate: LOOK at these before trusting any number.

Match sheets: cell border encodes court half (green=near, magenta=far) so
referee/side contamination and the white-split question are eyeballable.
Each sheet header carries the cluster's representative swatch + hex + name.
"""

import json
import random
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

import exp3_color as C

HERE = Path(__file__).parent
OUT = HERE / "derived"
VER = OUT / "verify-3"

CELL_W, CELL_H, PER_ROW, MAX_CROPS = 56, 72, 18, 180
BORDER = {"near": (60, 200, 60), "far": (200, 60, 200), None: (128, 128, 128)}


def cell(img_path, half):
    img = cv2.imread(str(img_path))
    if img is None:
        img = np.zeros((CELL_H, CELL_W, 3), np.uint8)
    h, w = img.shape[:2]
    s = min((CELL_W - 4) / w, (CELL_H - 4) / h)
    img = cv2.resize(img, (max(1, int(w * s)), max(1, int(h * s))))
    canvas = np.full((CELL_H, CELL_W, 3), 24, np.uint8)
    cv2.rectangle(canvas, (0, 0), (CELL_W - 1, CELL_H - 1), BORDER.get(half), 2)
    y0 = (CELL_H - img.shape[0]) // 2
    x0 = (CELL_W - img.shape[1]) // 2
    canvas[y0:y0 + img.shape[0], x0:x0 + img.shape[1]] = img
    return canvas


def sheet(title, swatch_lab, entries, out_path):
    """entries: [(crop_path, half)]"""
    rng = random.Random(0)
    if len(entries) > MAX_CROPS:
        entries = rng.sample(entries, MAX_CROPS)
    rows = [entries[i:i + PER_ROW] for i in range(0, len(entries), PER_ROW)]
    grid_h = len(rows) * CELL_H
    grid_w = PER_ROW * CELL_W
    header = 44
    canvas = np.full((header + grid_h, grid_w, 3), 24, np.uint8)
    if swatch_lab is not None:
        bgr = tuple(int(v) for v in C.lab_to_bgr(swatch_lab))
        cv2.rectangle(canvas, (6, 6), (70, header - 8), bgr, -1)
    cv2.putText(canvas, title, (84, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (240, 240, 240), 1, cv2.LINE_AA)
    for ri, row in enumerate(rows):
        for ci, (p, half) in enumerate(row):
            canvas[header + ri * CELL_H: header + (ri + 1) * CELL_H,
                   ci * CELL_W:(ci + 1) * CELL_W] = cell(p, half)
    cv2.imwrite(str(out_path), canvas)
    print(f"wrote {out_path.name} ({len(entries)} crops)")


def main():
    VER.mkdir(parents=True, exist_ok=True)
    sight = json.loads((OUT / "sightings-3.json").read_text())

    for corpus, prefix in (("match", "M"), ("grass", "G")):
        recs = []
        for line in (OUT / f"torsos-{corpus}.jsonl").read_text().splitlines():
            d = json.loads(line)
            if "_meta" not in d:
                recs.append(d)
        by_clip = defaultdict(list)
        for r in recs:
            by_clip[r["clip"]].append(r)

        # raw random sample
        rng = random.Random(1)
        raw = rng.sample(recs, min(MAX_CROPS, len(recs)))
        sheet(f"{corpus} RAW sample n={len(recs)}", None,
              [(OUT / f"crops/{corpus}" / r["crop"], r["half"]) for r in raw],
              VER / f"{corpus}-raw-sample.jpg")

        # per corpus-cluster sheets: membership derived from per-clip sightings
        data = sight["corpora"][corpus]
        # rebuild member lists: per clip, assign each record to nearest sighting center
        cand_entries = defaultdict(list)
        for c in data["clips"]:
            rlist = by_clip[c["clip_label"]]
            cents = [(s["corpus_cluster"], np.array(s["lab"])) for s in c["sightings"]]
            for r in rlist:
                cid = min(cents, key=lambda t: C.delta_e(r["lab"], t[1]))[0]
                cand_entries[cid].append((OUT / f"crops/{corpus}" / r["crop"], r["half"]))
        for cand in data["corpus_clusters"]:
            cid = cand["id"]
            sheet(f"{cid} {cand['team_color_name']} {cand['team_color_hex']} "
                  f"clips={cand['n_clips']} members={cand['total_members']}",
                  cand["lab"], cand_entries.get(cid, []),
                  VER / f"{corpus}-cluster-{cid}.jpg")


if __name__ == "__main__":
    main()
