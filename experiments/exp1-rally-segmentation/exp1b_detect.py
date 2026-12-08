#!/usr/bin/env python3
"""Exp 1b step 1 — person detection at ~1fps over the full match.

Run: uv run --with ultralytics,opencv-python-headless python3 exp1b_detect.py

Writes derived/persons.jsonl (one line per sampled frame: {t, boxes:[[x1,y1,x2,y2,conf],...]})
and a few annotated verification frames to derived/verify/ so we can eyeball whether
the detector resolves FAR-COURT players (the whole premise of Exp 1b — Exp 1's 17
fully-missed rallies were suspected far-court/oblique motion loss).

Deliberately class-filtered to person (class 0). vid_stride=30 on 30fps video => 1fps.
"""
import json, sys
from pathlib import Path

import cv2
from ultralytics import YOLO

HERE = Path(__file__).parent
D = HERE / "derived"
VID = HERE.parent.parent / "footage" / "matches" / "match-set1.mp4"
VERIFY_DIR = D / "verify"
VERIFY_DIR.mkdir(parents=True, exist_ok=True)

IMGSZ = int(sys.argv[1]) if len(sys.argv) > 1 else 1280
MODEL = sys.argv[2] if len(sys.argv) > 2 else str(
    HERE.parent.parent / "pipeline" / "models" / "yolo11n.pt")  # weights promoted 2026-07-20
CONF = 0.25
VID_STRIDE = 30  # 30fps -> 1fps
# mid-rally timestamps (from labels.json live rallies) — far-court players should show here
VERIFY_T = {126, 198, 490, 710, 990}

def pick_device():
    try:
        import torch
        if torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"

def main():
    dev = pick_device()
    model = YOLO(MODEL)
    print(f"model={MODEL} imgsz={IMGSZ} device={dev} conf={CONF}")

    cap = cv2.VideoCapture(str(VID))
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()

    out = (D / "persons.jsonl").open("w")
    out.write(json.dumps({"_meta": {"video": VID.name, "w": W, "h": H, "fps": round(fps, 3),
                                    "vid_stride": VID_STRIDE, "model": MODEL, "imgsz": IMGSZ,
                                    "conf": CONF, "device": dev, "class": "person(0)"}}) + "\n")

    results = model.predict(source=str(VID), vid_stride=VID_STRIDE, stream=True,
                            classes=[0], imgsz=IMGSZ, conf=CONF, device=dev, verbose=False)
    n = 0
    for i, r in enumerate(results):
        t = i * VID_STRIDE / fps
        boxes = []
        if r.boxes is not None and len(r.boxes):
            xyxy = r.boxes.xyxy.cpu().numpy()
            confs = r.boxes.conf.cpu().numpy()
            for (x1, y1, x2, y2), c in zip(xyxy, confs):
                boxes.append([round(float(x1), 1), round(float(y1), 1),
                              round(float(x2), 1), round(float(y2), 1), round(float(c), 3)])
        out.write(json.dumps({"t": round(t, 2), "boxes": boxes}) + "\n")
        if round(t) in VERIFY_T:
            frame = r.plot()  # annotated BGR frame
            cv2.imwrite(str(VERIFY_DIR / f"t{round(t):04d}_n{len(boxes)}.jpg"), frame)
        n += 1
        if n % 120 == 0:
            print(f"  {n} frames  (t={t:.0f}s)")
    out.close()
    print(f"done: {n} sampled frames -> derived/persons.jsonl (expected ~{int(1207)})")

if __name__ == "__main__":
    main()
