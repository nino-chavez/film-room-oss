"""Exp 3b step 1 — corrected torso extraction, both corpora.

Match: same reuse as pass 1 (persons.jsonl + court.npz + timeline.json rally
windows) with two corrections from the failed pass-1 visual gate:
  - width-capped torso band (floor-reflection fix; see exp3b_color.py),
  - sitting filter: expected standing box height by depth (12 foot-y bands,
    median box_h per band over all court records), drop h < 0.62 * expected.
    Measured yield: only 62/8212 — seated bench torsos stay upright, boxes are
    ~0.76 of standing height, above the cut. Kept (free, catches the extreme
    cases) but NOT the bench fix.
  - stillness filter (the actual bench fix): drop a box whose best IoU with
    any box in the previous 1 fps frame is >= 0.80. Measured on t=210/505/900:
    bench + seated spectators score 0.83-0.99, live court players 0.00-0.58
    (one waiting player at 0.84 — the stated cost: players standing still
    through a full second are dropped, acceptable for color sampling).
    Generalizes to any camera angle; no hand-drawn regions.
    Cost, stated: 1 fps frames that catch a player mid-jump (feet high, box
    short for its foot depth) can be dropped by the sitting filter; at 1 fps
    this is a small fraction and biases nothing color-wise.

Grass: re-runs pass-1 detection (yolo11n, imgsz=1280, ~2 fps, MPS) with the
corrected torso band. No sitting filter (no bench; casual play has arbitrary
poses) and no court mask (per-play clips, arbitrary framing) — subject filter
remains conf >= 0.35 and box_h >= 12% of frame height.

Outputs: derived/torsos3b-{match,grass}.jsonl + crops under derived/crops3b/.
"""

import json
from pathlib import Path

import cv2
import numpy as np

import exp3b_color as C

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
E1D = ROOT / "experiments/exp1-rally-segmentation/derived"
OUT = HERE / "derived"

CONF_MIN = 0.35
BOX_H_MIN = 40.0
SIT_RATIO = 0.62
N_BANDS = 12
STILL_IOU = 0.80


def _iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)


def extract_match():
    crops = OUT / "crops3b/match"
    crops.mkdir(parents=True, exist_ok=True)

    tl = json.loads((ROOT / "data/export/timeline.json").read_text())
    clips = [c for c in tl["clips"] if c["origin"] == "exp1b-segmenter"]

    z = np.load(E1D / "court.npz")
    near, far = z["near"], z["far"]
    GX, GY, W, H = int(z["gx"]), int(z["gy"]), int(z["W"]), int(z["H"])

    frames = {}
    for line in (E1D / "persons.jsonl").read_text().splitlines():
        d = json.loads(line)
        if "_meta" not in d:
            frames[int(round(d["t"]))] = d["boxes"]

    def in_court(box):
        x1, y1, x2, y2, conf = box
        if conf < CONF_MIN or (y2 - y1) < BOX_H_MIN:
            return None
        gx = min(GX - 1, int((x1 + x2) / 2 / W * GX))
        gy = min(GY - 1, int(y2 / H * GY))
        return "near" if near[gy, gx] else ("far" if far[gy, gx] else None)

    # depth model: median box height per foot-y band, over ALL court boxes
    all_court = [(b, h) for t, boxes in frames.items() for b in boxes
                 if (h := in_court(b))]
    y2s = np.array([b[3] for b, _ in all_court])
    hs = np.array([b[3] - b[1] for b, _ in all_court])
    edges = np.quantile(y2s, np.linspace(0, 1, N_BANDS + 1))
    band_med = []
    for i in range(N_BANDS):
        m = (y2s >= edges[i]) & (y2s <= edges[i + 1])
        band_med.append(float(np.median(hs[m])) if m.any() else np.nan)

    def expected_h(y2):
        i = int(np.clip(np.searchsorted(edges, y2) - 1, 0, N_BANDS - 1))
        return band_med[i]

    wanted = {}
    for c in clips:
        for t in sorted(frames):
            if c["start_s"] <= t <= c["end_s"]:
                wanted.setdefault(t * 30, (c["label"], t))

    cap = cv2.VideoCapture(str(ROOT / "footage/matches/match-set1.mp4"))
    assert cap.isOpened()
    recs, idx, n_sit, n_still = [], 0, 0, 0
    while True:
        if not cap.grab():
            break
        if idx in wanted:
            ok, frame = cap.retrieve()
            if ok:
                label, t = wanted[idx]
                prev = [b for b in frames.get(t - 1, []) if b[4] >= CONF_MIN]
                for bi, box in enumerate(frames[t]):
                    half = in_court(box)
                    if half is None:
                        continue
                    x1, y1, x2, y2, conf = box
                    if (y2 - y1) < SIT_RATIO * expected_h(y2):
                        n_sit += 1
                        continue
                    if prev and max(_iou(box, p) for p in prev) >= STILL_IOU:
                        n_still += 1
                        continue
                    patch = C.torso_patch(frame, (x1, y1, x2, y2))
                    if patch is None:
                        continue
                    lab = C.patch_lab_median(patch)
                    crop = f"{label}_t{t}_{bi}.jpg"
                    cv2.imwrite(str(crops / crop), patch)
                    recs.append({
                        "clip": label, "t": t, "half": half,
                        "conf": round(conf, 3), "box_h": round(y2 - y1, 1),
                        "lab": [round(v, 2) for v in lab],
                        "hex": C.lab_to_hex(lab), "crop": crop,
                    })
        idx += 1
    cap.release()

    with open(OUT / "torsos3b-match.jsonl", "w") as f:
        f.write(json.dumps({"_meta": {
            "source": "persons.jsonl (exp1b yolo11n@1fps) + court.npz foot-point filter",
            "conf_min": CONF_MIN, "box_h_min": BOX_H_MIN,
            "torso": "width-capped band (exp3b_color.py) — reflection fix",
            "sitting_filter": f"drop box_h < {SIT_RATIO} * median band height (12 foot-y bands); dropped {n_sit}",
            "stillness_filter": f"drop best-IoU(prev 1fps frame) >= {STILL_IOU}; dropped {n_still}",
        }}) + "\n")
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print(f"match: {len(recs)} torso records ({n_sit} sitting-dropped, {n_still} stillness-dropped)")


def extract_grass():
    from ultralytics import YOLO
    crops = OUT / "crops3b/grass"
    crops.mkdir(parents=True, exist_ok=True)
    model = YOLO("yolo11n.pt")
    recs = []
    for mp4 in sorted((ROOT / "experiments/exp2-vlm-ranking/derived/proxies-2e").glob("C*.mp4")):
        label = mp4.stem
        for fi, r in enumerate(model.predict(
                source=str(mp4), stream=True, classes=[0], conf=0.25,
                imgsz=1280, vid_stride=15, device="mps", verbose=False)):
            frame = r.orig_img
            hmin = 0.12 * frame.shape[0]
            for bi, (box, conf) in enumerate(
                    zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy())):
                x1, y1, x2, y2 = (float(v) for v in box)
                if conf < CONF_MIN or (y2 - y1) < hmin:
                    continue
                patch = C.torso_patch(frame, (x1, y1, x2, y2))
                if patch is None:
                    continue
                lab = C.patch_lab_median(patch)
                crop = f"{label}_f{fi}_{bi}.jpg"
                cv2.imwrite(str(crops / crop), patch)
                recs.append({
                    "clip": label, "t": round(fi * 15 / 29.97, 2), "half": None,
                    "conf": round(float(conf), 3), "box_h": round(y2 - y1, 1),
                    "lab": [round(v, 2) for v in lab],
                    "hex": C.lab_to_hex(lab), "crop": crop,
                })
        print(f"{label}: cumulative {len(recs)}")
    with open(OUT / "torsos3b-grass.jsonl", "w") as f:
        f.write(json.dumps({"_meta": {
            "detector": "yolo11n imgsz=1280 vid_stride=15 (~2fps) mps",
            "filter": f"conf>={CONF_MIN}, box_h >= 0.12 * frame_h; no mask, no sitting filter",
            "torso": "width-capped band (exp3b_color.py)",
        }}) + "\n")
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print(f"grass: {len(recs)} torso records")


if __name__ == "__main__":
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("match", "both"):
        extract_match()
    if which in ("grass", "both"):
        extract_grass()
