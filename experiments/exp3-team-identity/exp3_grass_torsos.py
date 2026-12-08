"""Exp 3 step 1 (grass corpus) — detect fresh + torso descriptors for the 14
per-play proxies (experiments/exp2-vlm-ranking/derived/proxies-2e/C*.mp4).

Detection: ultralytics yolo11n, person class, MPS, imgsz=1280 (exp1b-proven;
proxies are 720x1280 portrait so 1280 covers the long edge natively),
vid_stride=15 -> ~2 fps on the 29.97/30 fps proxies.

No court mask exists for per-play grass clips (arbitrary framing, DP: capture
angle not operator-controlled). Instead: keep boxes with height >= 12% of the
frame (players in these operator-framed clips are large; background
pedestrians/houses fall below) and conf >= 0.35. This is a *different* subject
filter than the match's court test — documented as such, not hidden.

Output: derived/torsos-grass.jsonl + crops under derived/crops/grass/.
"""

import json
from pathlib import Path

import cv2

from ultralytics import YOLO

import exp3_color as C

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
PROX = ROOT / "experiments/exp2-vlm-ranking/derived/proxies-2e"
OUT = HERE / "derived"
CROPS = OUT / "crops/grass"

CONF_MIN = 0.35
REL_H_MIN = 0.12
STRIDE = 15


def main():
    CROPS.mkdir(parents=True, exist_ok=True)
    model = YOLO("yolo11n.pt")
    recs, n = [], 0
    for mp4 in sorted(PROX.glob("C*.mp4")):
        label = mp4.stem
        results = model.predict(
            source=str(mp4), stream=True, classes=[0], conf=0.25,
            imgsz=1280, vid_stride=STRIDE, device="mps", verbose=False,
        )
        for fi, r in enumerate(results):
            t = fi * STRIDE / 29.97
            frame = r.orig_img  # BGR
            hmin = REL_H_MIN * frame.shape[0]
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
                cv2.imwrite(str(CROPS / crop), patch)
                recs.append({
                    "clip": label, "t": round(t, 2), "half": None,
                    "conf": round(float(conf), 3),
                    "box_h": round(y2 - y1, 1),
                    "lab": [round(v, 2) for v in lab],
                    "hex": C.lab_to_hex(lab),
                    "name": C.name_color(lab),
                    "crop": crop,
                })
                n += 1
        print(f"{label}: cumulative torsos {n}")

    with open(OUT / "torsos-grass.jsonl", "w") as f:
        f.write(json.dumps({"_meta": {
            "detector": "yolo11n imgsz=1280 vid_stride=15 (~2fps) conf>=0.25 mps",
            "filter": f"conf>={CONF_MIN}, box_h >= {REL_H_MIN} * frame_h (no court mask on per-play clips)",
            "torso": "x inset 25%, y 18-52% of box; median Lab (see exp3_color.py)",
        }}) + "\n")
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print(f"torso records: {n} -> torsos-grass.jsonl")


if __name__ == "__main__":
    main()
