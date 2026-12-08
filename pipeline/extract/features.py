#!/usr/bin/env python3
"""Measured CV features for both DP-8 arms, per clip.

Run (repo root):  uv run python3 pipeline/extract/features.py \
                    --proxies <dir> --out <json> --verify <dir>

Promoted verbatim from experiments/exp2-vlm-ranking/exp2e_features.py
(2026-07-20) — same method, new home; the provenance identifier recorded in
the DB stays exp2e_features.py@v1. Deps pinned in pyproject.toml/uv.lock.

Inputs : --proxies dir of selected .mp4 files (720x1280 vertical, 30fps, aspect-correct —
         see build_proxies in pipeline/analyze.py)
Outputs: --out  per-clip raw features + bookkeeping (json)
         --verify/<clip>-{apex,ball,post}.jpg  (annotated gate-checks)

Method decisions (documented, per brief):
- Sampling: every 3rd proxy frame = 10 fps.
- Models: yolo11n (person cls 0 + sports-ball cls 32) on ALL sampled frames;
  yolo11n-pose on POST-PLAY frames only. imgsz=1280, MPS — Exp 1b's proven
  config (~67 px people resolved).

GATE-CHECK REVISIONS (v2) — the first pass (last-motion-apex post windows,
nose-height celebration, conf-based ball) was visually audited on annotated
frames BEFORE any scoring; four defects were found and fixed here. These are
detection/boundary fixes, not weight tuning:
  1. Duplicate person boxes (same person detected twice, e.g. C1979/C1955)
     poisoned subject_isolation — nearest "other" person was the subject's own
     duplicate. Fix: containment dedupe (drop box if intersection covers
     >= 0.7 of the smaller box; keep larger).
  2. "Last motion apex" is a bad play/aftermath boundary in BOTH directions:
     C1870's walk-toward-camera motion extended it past the celebration;
     C1927's mid-rally lull truncated it so "post-play" pose frames were
     actually in-play block reaches. Fix: PLAY END = last frame with an
     AIRBORNE ball (conf >= 0.4, area >= 100 px^2, center in upper 60% of
     frame — a dead ball on the grass sits in the bottom third). Ball
     detection is reliable on this corpus (conf ~0.95 on all 14 clips).
     Fallback when no airborne ball seen: last motion apex (v1 method).
  3. APEX (beauty gate) frames are now restricted to the PLAY WINDOW
     (<= play end + 0.5 s): top-decile frame-diff motion among person-present
     frames WITHIN play. Without this, aftermath walk-offs — players huge
     because they approach the camera — claimed apex slots (C1870 at 3.8-4.3 s
     of a 6 s clip): the same proximity confound DP-8 gates against, in
     aftermath form. Frame-diff motion chosen over wrist-velocity for
     robustness to pose-ID churn; handheld pan contributes to it (accepted,
     reported).
  4. ball feature: detector confidence saturates (~0.95 everywhere) — zero
     discrimination. The craft signal is the ball's PROMINENCE: max airborne-
     ball bbox area near apex (px^2 at 720x1280). C1870 697 vs C1964 2333.
- POST-PLAY window: frames strictly after play end. If < 1 s remains, fall
  back to the final 25% of the clip (flag recorded).

Features:
  beauty arm (measured on apex frames)
    subject_size_at_apex : median largest-person bbox area / frame area
    subject_isolation    : median (distance from primary [largest] person
                           center to nearest other person center) /
                           sqrt(primary area); cap 5.0; sole person = 5.0
    ball_area_px         : max airborne-ball bbox area within 0.5 s of an apex
                           frame (0 if never detected)
    bg_edge_density      : median Canny edge fraction OUTSIDE the primary
                           subject bbox (dilated 10%); other people
                           intentionally count as clutter; inverted at scoring
  story arm (measured on post-play frames)
    celebration_energy   : mean raised wrists per frame — wrist kpt above the
                           higher shoulder kpt (brief-sanctioned; nose-height
                           was v1, too strict for fist-pump-class gestures),
                           kpt conf >= 0.3, summed across persons
    group_convergence    : mean pairwise person-centroid distance (frame-diag
                           normalized), first third minus last third of the
                           window; positive = converging; needs >= 2 persons
                           in >= 3 frames of each third, else 0.0. Confound:
                           camera pan/zoom moves centroids too.
    outcome_attribution  : NOT ATTEMPTED — attributing the rally outcome needs
                           net/court-side localization, and no cheap detector
                           here provides that on arbitrary handheld vertical
                           framing (DP-7: no fixed frame elements).
"""

import hashlib
import json
import math
import platform
from pathlib import Path

import cv2
import numpy as np
import torch
import ultralytics
from ultralytics import YOLO

from device import pick_device

HERE = Path(__file__).parent
MODELS = HERE.parent / "models"

SAMPLE_STRIDE = 3          # 30fps proxy -> 10fps samples
IMGSZ = 1280
DEVICE = pick_device()
PERSON_CONF = 0.40
BALL_CONF = 0.40
BALL_MIN_AREA_PX = 100.0
AIRBORNE_MAX_CY_FRAC = 0.60
KPT_CONF = 0.30
APEX_DECILE = 0.90
NEAR_APEX_S = 0.5
PLAY_END_MARGIN_S = 0.5
POST_MIN_FRAMES = 10       # 1 s at 10fps
ISOLATION_CAP = 5.0
DEDUPE_CONTAINMENT = 0.70

DET_WEIGHTS = str(MODELS / "yolo11n.pt")
POSE_WEIGHTS = str(MODELS / "yolo11n-pose.pt")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def analysis_identity(proxy: Path, duration_s: float) -> dict:
    """Exact engine/model identity persisted with every newly analyzed clip."""
    return {
        "format": "film-room-analysis-identity-v1",
        "engine": {
            "name": "pipeline/extract/features.py",
            "version": "exp2e_features.py@v1",
            "sha256": _sha256(Path(__file__).resolve()),
        },
        "models": [
            {
                "role": "person-volleyball",
                "name": Path(DET_WEIGHTS).name,
                "sha256": _sha256(Path(DET_WEIGHTS)),
            },
            {
                "role": "pose",
                "name": Path(POSE_WEIGHTS).name,
                "sha256": _sha256(Path(POSE_WEIGHTS)),
            },
        ],
        "runtime": {
            "python": platform.python_version(),
            "opencv": str(cv2.__version__),
            "numpy": str(np.__version__),
            "torch": str(torch.__version__),
            "ultralytics": str(ultralytics.__version__),
            "device": str(DEVICE),
        },
        "sampling": {
            "proxy_fps": 30,
            "sample_stride": SAMPLE_STRIDE,
            "sample_fps": 10,
            "image_size": IMGSZ,
        },
        "input": {
            # The source hash is filled and verified at database ingest, where
            # the original source and analyzed proxy are both available.
            "source_sha256": None,
            "proxy_sha256": _sha256(proxy),
            "proxy_name": proxy.name,
            "clip_start_s": 0,
            "clip_end_s": duration_s,
            "proxy_generation": {
                "name": "pipeline/analyze.py:build_proxies",
                "sha256": _sha256(HERE.parent / "analyze.py"),
            },
        },
    }

# COCO keypoint indices
NOSE, L_SHO, R_SHO, L_WRI, R_WRI = 0, 5, 6, 9, 10


def sample_frames(path: Path):
    cap = cv2.VideoCapture(str(path))
    frames, idx = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % SAMPLE_STRIDE == 0:
            frames.append(frame)
        idx += 1
    cap.release()
    return frames  # BGR, 720x1280


def motion_curve(frames):
    """Mean |gray diff| between consecutive sampled frames at 180x320."""
    small = [cv2.cvtColor(cv2.resize(f, (180, 320)), cv2.COLOR_BGR2GRAY).astype(np.float32)
             for f in frames]
    m = [0.0]
    for a, b in zip(small, small[1:]):
        m.append(float(np.mean(np.abs(b - a))))
    m[0] = m[1] if len(m) > 1 else 0.0
    return np.array(m)


def dedupe_persons(plist):
    """Drop near-duplicate boxes of the same person (containment >= 0.7)."""
    keep = []
    for p in sorted(plist, key=lambda p: -p["area"]):
        dup = False
        for q in keep:
            ix = max(0.0, min(p["x2"], q["x2"]) - max(p["x1"], q["x1"]))
            iy = max(0.0, min(p["y2"], q["y2"]) - max(p["y1"], q["y1"]))
            inter = ix * iy
            if inter / max(1.0, min(p["area"], q["area"])) >= DEDUPE_CONTAINMENT:
                dup = True
                break
        if not dup:
            keep.append(p)
    return keep


def detect_all(model, frames):
    """Deduped person boxes + ball detections per sampled frame."""
    persons, balls = [], []
    for i in range(0, len(frames), 16):
        batch = frames[i:i + 16]
        results = model(batch, imgsz=IMGSZ, device=DEVICE, conf=0.10,
                        classes=[0, 32], verbose=False)
        for r in results:
            p, b = [], []
            for box in r.boxes:
                cls = int(box.cls.item())
                conf = float(box.conf.item())
                x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
                rec = dict(conf=conf, x1=x1, y1=y1, x2=x2, y2=y2,
                           area=(x2 - x1) * (y2 - y1),
                           cx=(x1 + x2) / 2, cy=(y1 + y2) / 2)
                if cls == 0 and conf >= PERSON_CONF:
                    p.append(rec)
                elif cls == 32 and conf >= BALL_CONF:
                    b.append(rec)
            persons.append(dedupe_persons(p))
            balls.append(b)
    return persons, balls


def pose_frames(model, frames):
    """Per frame: list of person keypoint arrays (17,3) [x, y, conf]."""
    out = []
    for i in range(0, len(frames), 16):
        batch = frames[i:i + 16]
        results = model(batch, imgsz=IMGSZ, device=DEVICE, conf=0.25, verbose=False)
        for r in results:
            people = []
            if r.keypoints is not None and r.keypoints.data.numel():
                for person in r.keypoints.data.cpu().numpy():
                    people.append(person)
            out.append(people)
    return out


def raised_wrists(person_kpts):
    """Count wrists above the higher visible shoulder (image up = smaller y)."""
    k = person_kpts
    sho_ys = [k[j, 1] for j in (L_SHO, R_SHO) if k[j, 2] >= KPT_CONF]
    if not sho_ys:
        return 0
    ref_y = min(sho_ys)
    return sum(1 for w in (L_WRI, R_WRI)
               if k[w, 2] >= KPT_CONF and k[w, 1] < ref_y)


def mean_pairwise_dist(person_list, diag):
    if len(person_list) < 2:
        return None
    pts = [(p["cx"], p["cy"]) for p in person_list]
    d = [math.dist(a, b) for i, a in enumerate(pts) for b in pts[i + 1:]]
    return float(np.mean(d)) / diag


def bg_edge_density(frame, primary):
    h, w = frame.shape[:2]
    edges = cv2.Canny(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 100, 200)
    mask = np.ones((h, w), dtype=bool)
    if primary is not None:
        bw, bh = primary["x2"] - primary["x1"], primary["y2"] - primary["y1"]
        x1 = max(0, int(primary["x1"] - 0.1 * bw)); x2 = min(w, int(primary["x2"] + 0.1 * bw))
        y1 = max(0, int(primary["y1"] - 0.1 * bh)); y2 = min(h, int(primary["y2"] + 0.1 * bh))
        mask[y1:y2, x1:x2] = False
    outside = edges[mask]
    return float(np.count_nonzero(outside)) / max(1, outside.size)


def annotate_apex(frame, persons, balls, primary, label):
    img = frame.copy()
    for p in persons:
        color = (0, 200, 255) if p is primary else (0, 255, 0)
        cv2.rectangle(img, (int(p["x1"]), int(p["y1"])), (int(p["x2"]), int(p["y2"])), color, 2)
    for b in balls:
        cv2.rectangle(img, (int(b["x1"]), int(b["y1"])), (int(b["x2"]), int(b["y2"])), (255, 0, 255), 2)
        cv2.putText(img, f"ball {b['conf']:.2f}", (int(b["x1"]), max(14, int(b["y1"]) - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 255), 1)
    cv2.putText(img, label, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return img


def annotate_post(frame, kpts_people, label):
    img = frame.copy()
    for k in kpts_people:
        n = raised_wrists(k)
        for j in range(17):
            if k[j, 2] >= KPT_CONF:
                cv2.circle(img, (int(k[j, 0]), int(k[j, 1])), 3,
                           (0, 0, 255) if j in (L_WRI, R_WRI) else (0, 255, 0), -1)
        vis = k[k[:, 2] >= KPT_CONF]
        if len(vis) and n:
            cv2.putText(img, f"raised:{n}", (int(vis[:, 0].min()), max(14, int(vis[:, 1].min()) - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    cv2.putText(img, label, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return img


def airborne(b, h):
    return b["area"] >= BALL_MIN_AREA_PX and b["cy"] < AIRBORNE_MAX_CY_FRAC * h


def process_clip(path, det, pose):
    name = path.stem
    frames = sample_frames(path)
    n = len(frames)
    h, w = frames[0].shape[:2]
    diag = math.hypot(w, h)
    t = np.arange(n) / 10.0  # sample times, s

    motion = motion_curve(frames)
    persons, balls = detect_all(det, frames)
    person_present = np.array([len(p) > 0 for p in persons])

    # --- play end: last airborne-ball frame (fallback: last motion apex) ---
    airborne_idx = [i for i in range(n) if any(airborne(b, h) for b in balls[i])]
    play_end_method = "airborne_ball"
    if airborne_idx:
        play_end = airborne_idx[-1]
    else:
        play_end_method = "last_motion_apex_fallback"
        elig = np.where(person_present)[0]
        elig = elig if len(elig) else np.arange(n)
        thr = float(np.quantile(motion[elig], APEX_DECILE))
        play_end = max([int(i) for i in elig if motion[i] >= thr] or [int(elig[-1])])

    # --- apex frames: top-decile motion among person-present PLAY frames ---
    play_limit = min(n - 1, play_end + int(PLAY_END_MARGIN_S * 10))
    eligible = np.array([i for i in range(play_limit + 1) if person_present[i]])
    if len(eligible) == 0:
        eligible = np.arange(play_limit + 1)
    thr = float(np.quantile(motion[eligible], APEX_DECILE))
    apex_idx = [int(i) for i in eligible if motion[i] >= thr]
    if not apex_idx:
        apex_idx = [int(eligible[np.argmax(motion[eligible])])]

    post_idx = list(range(play_limit + 1, n))
    post_fallback = False
    if len(post_idx) < POST_MIN_FRAMES:
        post_idx = list(range(int(n * 0.75), n))
        post_fallback = True

    # --- beauty features ---
    sizes, isolations, densities = [], [], []
    for i in apex_idx:
        plist = persons[i]
        if not plist:
            continue
        primary = max(plist, key=lambda p: p["area"])
        sizes.append(primary["area"] / (w * h))
        others = [p for p in plist if p is not primary]
        if others:
            dmin = min(math.dist((primary["cx"], primary["cy"]), (o["cx"], o["cy"]))
                       for o in others)
            isolations.append(min(ISOLATION_CAP, dmin / math.sqrt(primary["area"])))
        else:
            isolations.append(ISOLATION_CAP)
        densities.append(bg_edge_density(frames[i], primary))

    near = set()
    r = int(NEAR_APEX_S * 10)
    for i in apex_idx:
        near.update(range(max(0, i - r), min(n, i + r + 1)))
    ball_best = {"conf": 0.0, "area_px": 0.0, "frame": None}
    ball_frames = 0
    for i in sorted(near):
        cand = [b for b in balls[i] if airborne(b, h)]
        if cand:
            ball_frames += 1
            top = max(cand, key=lambda b: b["area"])
            if top["area"] > ball_best["area_px"]:
                ball_best = {"conf": top["conf"], "area_px": top["area"], "frame": int(i)}

    # --- story features (pose on post window only) ---
    post_frames = [frames[i] for i in post_idx]
    kpts = pose_frames(pose, post_frames) if post_frames else []
    raised_total = sum(raised_wrists(k) for fr in kpts for k in fr)
    celebration = raised_total / max(1, len(post_idx))

    third = max(1, len(post_idx) // 3)
    first_ds = [mean_pairwise_dist(persons[i], diag) for i in post_idx[:third]]
    last_ds = [mean_pairwise_dist(persons[i], diag) for i in post_idx[-third:]]
    first_ds = [d for d in first_ds if d is not None]
    last_ds = [d for d in last_ds if d is not None]
    if len(first_ds) >= 3 and len(last_ds) >= 3:
        convergence = float(np.mean(first_ds) - np.mean(last_ds))
    else:
        convergence = 0.0

    # --- verify frames ---
    best_apex = max(apex_idx, key=lambda i: motion[i])
    plist = persons[best_apex]
    primary = max(plist, key=lambda p: p["area"]) if plist else None
    img = annotate_apex(frames[best_apex], plist, balls[best_apex], primary,
                        f"{name} APEX t={t[best_apex]:.1f}s motion={motion[best_apex]:.1f}")
    cv2.imwrite(str(VERIFY / f"{name}-apex.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if ball_best["frame"] is not None and ball_best["frame"] != best_apex:
        i = ball_best["frame"]
        pl = persons[i]
        pr = max(pl, key=lambda p: p["area"]) if pl else None
        img = annotate_apex(frames[i], pl, balls[i], pr,
                            f"{name} BALL t={t[i]:.1f}s area={ball_best['area_px']:.0f}px")
        cv2.imwrite(str(VERIFY / f"{name}-ball.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if kpts:
        j = int(np.argmax([sum(raised_wrists(k) for k in fr) for fr in kpts]))
        img = annotate_post(post_frames[j], kpts[j],
                            f"{name} POST t={t[post_idx[j]]:.1f}s")
        cv2.imwrite(str(VERIFY / f"{name}-post.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 85])

    return {
        "clip": name,
        "n_frames_sampled": n,
        "duration_s": round(n / 10.0, 1),
        "play_end_s": round(float(t[play_end]), 1),
        "play_end_method": play_end_method,
        "apex_times_s": [round(float(t[i]), 1) for i in apex_idx],
        "post_window_s": [round(float(t[post_idx[0]]), 1), round(float(t[post_idx[-1]]), 1)] if post_idx else None,
        "post_fallback_last25pct": post_fallback,
        "mean_persons_per_frame": round(float(np.mean([len(p) for p in persons])), 2),
        "features": {
            "subject_size_at_apex": round(float(np.median(sizes)), 5) if sizes else 0.0,
            "subject_isolation": round(float(np.median(isolations)), 3) if isolations else 0.0,
            "ball_area_px": round(ball_best["area_px"], 0),
            "ball_conf": round(ball_best["conf"], 3),
            "ball_frames_near_apex": ball_frames,
            "bg_edge_density": round(float(np.median(densities)), 4) if densities else None,
            "celebration_energy": round(celebration, 3),
            "group_convergence": round(convergence, 4),
        },
    }


def main():
    # Explicit paths only — the experiment-era defaults retired at promotion.
    import argparse
    global PROXIES, VERIFY, OUT_JSON
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxies", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--verify", type=Path, required=True)
    args = ap.parse_args()
    PROXIES, OUT_JSON, VERIFY = args.proxies, args.out, args.verify

    VERIFY.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    det = YOLO(DET_WEIGHTS)
    pose = YOLO(POSE_WEIGHTS)
    out = []
    for path in sorted(PROXIES.glob("*.mp4")):
        rec = process_clip(path, det, pose)
        rec["analysis_identity"] = analysis_identity(path, rec["duration_s"])
        out.append(rec)
        f = rec["features"]
        print(f"{rec['clip']}: play_end={rec['play_end_s']}s({rec['play_end_method'][:8]})  "
              f"size={f['subject_size_at_apex']}  iso={f['subject_isolation']}  "
              f"ballpx={f['ball_area_px']:.0f}  bg={f['bg_edge_density']}  "
              f"celeb={f['celebration_energy']}  conv={f['group_convergence']}"
              f"{'  [post-fallback]' if rec['post_fallback_last25pct'] else ''}")
    OUT_JSON.write_text(json.dumps(out, indent=2))
    print(f"\nwrote {OUT_JSON}")


if __name__ == "__main__":
    main()
