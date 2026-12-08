"""Exp 3 step 1 (match corpus) — torso color descriptors for the 42 rally clips.

REUSES exp1 artifacts, computes nothing that already exists:
- persons.jsonl: yolo11n@1fps boxes for the whole match (exp1b config).
- court.npz: derived court mask; foot-point-in-court test identical to
  exp1b_person_signal.py (gx = cx/W*GX, gy = y2/H*GY) — excludes bench/stands.
- clip windows + labels come from data/export/timeline.json (origin
  'exp1b-segmenter', labels 'rally-<floor(start_s)>') so sightings join the
  pipeline's own clip identities.

Sampling: every 1 fps detection frame inside a rally window (players in
position); detections kept at conf >= 0.35 (persons.jsonl stores >= 0.25; the
bottom band is ghost-heavy) and box height >= 40 px (below that a torso patch
is ~10 px wide and the median is dominated by demosaic noise).

Output: derived/torsos-match.jsonl (one record per torso: clip, t, half,
lab, hex, name, conf, box) + torso crops under derived/crops/match/ for the
visual gate (contact sheets).
"""

import json
from pathlib import Path

import cv2
import numpy as np

import exp3_color as C

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
E1D = ROOT / "experiments/exp1-rally-segmentation/derived"
OUT = HERE / "derived"
CROPS = OUT / "crops/match"

CONF_MIN = 0.35
BOX_H_MIN = 40.0


def main():
    CROPS.mkdir(parents=True, exist_ok=True)

    tl = json.loads((ROOT / "data/export/timeline.json").read_text())
    clips = [c for c in tl["clips"] if c["origin"] == "exp1b-segmenter"]
    print(f"rally clips: {len(clips)}")

    z = np.load(E1D / "court.npz")
    near, far = z["near"], z["far"]
    GX, GY, W, H = int(z["gx"]), int(z["gy"]), int(z["W"]), int(z["H"])

    frames = {}  # int second -> boxes
    for line in (E1D / "persons.jsonl").read_text().splitlines():
        d = json.loads(line)
        if "_meta" in d:
            continue
        frames[int(round(d["t"]))] = d["boxes"]

    # map each wanted frame index -> (clip label, t)
    wanted = {}
    for c in clips:
        for t in sorted(frames):
            if c["start_s"] <= t <= c["end_s"]:
                wanted.setdefault(t * 30, (c["label"], t))
    print(f"frames to decode: {len(wanted)}")

    cap = cv2.VideoCapture(str(ROOT / "footage/matches/match-set1.mp4"))
    assert cap.isOpened()
    n_out, idx = 0, 0
    recs = []
    while True:
        if not cap.grab():
            break
        if idx in wanted:
            ok, frame = cap.retrieve()
            if ok:
                label, t = wanted[idx]
                for bi, (x1, y1, x2, y2, conf) in enumerate(frames[t]):
                    if conf < CONF_MIN or (y2 - y1) < BOX_H_MIN:
                        continue
                    gx = min(GX - 1, int((x1 + x2) / 2 / W * GX))
                    gy = min(GY - 1, int(y2 / H * GY))
                    if near[gy, gx]:
                        half = "near"
                    elif far[gy, gx]:
                        half = "far"
                    else:
                        continue  # bench / stands / refs off-court
                    patch = C.torso_patch(frame, (x1, y1, x2, y2))
                    if patch is None:
                        continue
                    lab = C.patch_lab_median(patch)
                    crop = f"{label}_t{t}_{bi}.jpg"
                    cv2.imwrite(str(CROPS / crop), patch)
                    recs.append({
                        "clip": label, "t": t, "half": half,
                        "conf": round(conf, 3),
                        "box_h": round(y2 - y1, 1),
                        "lab": [round(v, 2) for v in lab],
                        "hex": C.lab_to_hex(lab),
                        "name": C.name_color(lab),
                        "crop": crop,
                    })
                    n_out += 1
        idx += 1
    cap.release()

    with open(OUT / "torsos-match.jsonl", "w") as f:
        f.write(json.dumps({"_meta": {
            "source": "persons.jsonl (exp1b yolo11n@1fps) + court.npz foot-point filter",
            "conf_min": CONF_MIN, "box_h_min": BOX_H_MIN,
            "torso": "x inset 25%, y 18-52% of box; median Lab (see exp3_color.py)",
        }}) + "\n")
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print(f"torso records: {n_out} -> torsos-match.jsonl")


if __name__ == "__main__":
    main()
