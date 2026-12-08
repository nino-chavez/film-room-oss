#!/usr/bin/env python3
"""Extract-layer smoke probe — capability, not correctness.

Answers one question for whatever interpreter runs it (production venv,
vendored app runtime, a cold-walk rig): can this environment actually run
the extract stack end to end? Device resolution, weight loading, and one
real inference on a frame pulled from the golden subset via the DB.

This is NOT the extractor golden gate (no baselined outputs yet — that
gate is still open, tracked as portability item 13). It is the
presence-vs-capability doctor for extract/, same contract shape as
bootstrap_golden.sh's ffmpeg filter probe.

Usage: python3 tools/smoke_extract.py [--db PATH]
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "pipeline" / "extract"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path,
                    default=ROOT / "tests" / "golden" / "fixtures" / "filmroom-jpo.db")
    args = ap.parse_args()

    from device import pick_device            # noqa: E402
    dev = pick_device()
    print(f"device: {dev}")

    from ultralytics import YOLO               # noqa: E402
    det = YOLO(str(ROOT / "pipeline" / "models" / "yolo11n.pt"))
    pose = YOLO(str(ROOT / "pipeline" / "models" / "yolo11n-pose.pt"))
    print("weights: yolo11n + yolo11n-pose loaded")

    from filmroom import connect               # noqa: E402
    row = connect(args.db).execute(
        "SELECT s.path FROM clips c JOIN sources s ON s.id = c.source_id "
        "WHERE c.label = 'C2260'"
    ).fetchone()
    if row is None or not Path(row[0]).exists():
        print("SKIP inference: golden raw C2260 not resolvable on this machine")
        return

    import cv2                                 # noqa: E402
    cap = cv2.VideoCapture(row[0])
    cap.set(cv2.CAP_PROP_POS_FRAMES, 100)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        sys.exit("FAIL: could not decode a frame from the golden raw")

    r = det.predict(frame, device=dev, verbose=False)[0]
    persons = int((r.boxes.cls == 0).sum()) if r.boxes is not None else 0
    print(f"inference: {len(r.boxes) if r.boxes is not None else 0} boxes, "
          f"{persons} persons on frame 100 of C2260 via {dev}")
    if persons == 0:
        sys.exit("FAIL: zero persons detected on a volleyball frame — "
                 "stack runs but output is not credible")
    print("smoke: PASS")


if __name__ == "__main__":
    main()
