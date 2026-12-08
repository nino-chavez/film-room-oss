"""Exp 3b step 3 — visual gate for the corrected pass. Same sheet layout as
pass 1 (exp3_sheets.py) but reads torsos3b-*.jsonl / crops3b/ and the
exp3b sightings-3.json. Border color on match cells: green=near, magenta=far.
Also writes cluster-colored full-frame annotations for spot timestamps.
"""

import json
import random
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

import exp3b_color as C

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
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
    y0, x0 = (CELL_H - img.shape[0]) // 2, (CELL_W - img.shape[1]) // 2
    canvas[y0:y0 + img.shape[0], x0:x0 + img.shape[1]] = img
    return canvas


def sheet(title, swatch_lab, entries, out_path):
    rng = random.Random(0)
    if len(entries) > MAX_CROPS:
        entries = rng.sample(entries, MAX_CROPS)
    rows = [entries[i:i + PER_ROW] for i in range(0, len(entries), PER_ROW)]
    header = 44
    canvas = np.full((header + len(rows) * CELL_H, PER_ROW * CELL_W, 3), 24, np.uint8)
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


def annotate_match_frames(ts=(505, 210, 900, 1100)):
    """Full frames with boxes colored by record lightness class after fixes."""
    recs = [json.loads(l) for l in (OUT / "torsos3b-match.jsonl").read_text().splitlines()
            if "_meta" not in l]
    by_t = defaultdict(dict)
    for r in recs:
        bi = int(r["crop"].rsplit("_", 1)[1].split(".")[0])
        by_t[r["t"]][bi] = r
    pj = {}
    for line in (ROOT / "experiments/exp1-rally-segmentation/derived/persons.jsonl").read_text().splitlines():
        d = json.loads(line)
        if "_meta" not in d:
            pj[int(round(d["t"]))] = d["boxes"]
    cap = cv2.VideoCapture(str(ROOT / "footage/matches/match-set1.mp4"))
    for t in ts:
        cap.set(cv2.CAP_PROP_POS_FRAMES, t * 30)
        ok, frame = cap.read()
        if not ok:
            continue
        for bi, (x1, y1, x2, y2, c) in enumerate(pj.get(t, [])):
            r = by_t.get(t, {}).get(bi)
            if r is None:
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (128, 128, 128), 1)
                continue
            col = (0, 0, 255) if r["lab"][0] < 25 else ((0, 255, 0) if r["lab"][0] > 35 else (0, 255, 255))
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), col, 3)
            cv2.putText(frame, f"L{r['lab'][0]:.0f}", (int(x1), int(y1) - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)
        p = VER / f"annot3b_t{t}.jpg"
        cv2.imwrite(str(p), frame)
        print(f"wrote {p.name}")
    cap.release()


def main():
    VER.mkdir(parents=True, exist_ok=True)
    sight = json.loads((OUT / "sightings-3.json").read_text())
    for corpus in ("match", "grass"):
        recs = [json.loads(l) for l in (OUT / f"torsos3b-{corpus}.jsonl").read_text().splitlines()
                if "_meta" not in l]
        by_clip = defaultdict(list)
        for r in recs:
            by_clip[r["clip"]].append(r)
        rng = random.Random(1)
        raw = rng.sample(recs, min(MAX_CROPS, len(recs)))
        sheet(f"{corpus} 3b RAW sample n={len(recs)}", None,
              [(OUT / f"crops3b/{corpus}" / r["crop"], r["half"]) for r in raw],
              VER / f"{corpus}-3b-raw-sample.jpg")
        data = sight["corpora"][corpus]
        cand_entries = defaultdict(list)
        for c in data["clips"]:
            cents = [(s["corpus_cluster"], np.array(s["lab"])) for s in c["sightings"]]
            for r in by_clip[c["clip_label"]]:
                cid = min(cents, key=lambda t: C.delta_e(r["lab"], t[1]))[0]
                cand_entries[cid].append((OUT / f"crops3b/{corpus}" / r["crop"], r["half"]))
        for cand in data["corpus_clusters"]:
            sheet(f"{cand['id']} {cand['team_color_name']} raw={cand['team_color_hex']} "
                  f"clips={cand['n_clips']} members={cand['total_members']}",
                  cand["lab"], cand_entries.get(cand["id"], []),
                  VER / f"{corpus}-3b-cluster-{cand['id']}.jpg")
    annotate_match_frames()


if __name__ == "__main__":
    main()
