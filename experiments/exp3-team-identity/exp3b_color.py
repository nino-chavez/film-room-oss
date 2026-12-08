"""Exp 3b shared utilities — corrected torso geometry + exposure-anchored naming.

Pass 1 (exp3_color.py / exp3_match_torsos.py) failed its visual gate: the
contact sheets + annotated frames (derived/verify-3/_annot_t505*.jpg) showed
the "black kit" cluster (26% of records) was mostly artifact:

  A. Floor-reflection-stretched YOLO boxes — the polished gym floor mirrors
     players and YOLO merges player+reflection into boxes up to ~2x true
     height, so a pure height-fraction torso band slides off the jersey onto
     shorts/reflection/floor.
  B. Ref stand + net-post structures (navy) inside loose boxes.
  C. The exp1b court mask includes the home-bench lane at its right edge —
     seated bench players were sampled as court players.

Fixes here (each measured, see exp3-results.md):
  A+B. Width-capped torso band: y in [y1+min(0.18h, 0.65w), y1+min(0.52h, 2.0w)],
     x inset 25%. Shoulder width is immune to the vertical reflection stretch;
     head+neck ~0.65w, torso ~1.35w below it. For well-proportioned boxes
     (h ~ 3w) the height fractions bind and behavior matches pass 1.
  C. Sitting filter (extractor, match only): expected standing box height as a
     function of image depth (median box_h in 12 foot-y bands over the whole
     corpus); drop boxes with h < 0.62 * expected(y2). Sitting compresses a box
     to ~0.5 of standing at equal depth; a defensive crouch stays above ~0.7.
     (Mask erosion was tried and REJECTED: 1-cell erosion guts 449->207 cells,
     drops 48% of all records yet KEEPS the measured bench box. A whole-video
     static-box filter was also tried and REJECTED: bench sitters jitter too
     much for key-frequency matching — scores ~0.2, ref stand 0.03.)

Naming: raw-pixel Lab is faithful but misleading to the operator — this gym
footage is underexposed (whole-corpus torso L p95 = 59; the visibly-white kit
sits at L 45-53, i.e. "charcoal" by absolute naming). Sightings therefore
carry BOTH: team_color_hex stays raw; team_color_name comes from
exposure-anchored Lab where corpus gain g = 90 / L(lightest major corpus
cluster), clamped to [1.0, 2.5], scales L only. Assumption stated: the
lightest major kit cluster is near-white fabric — verified visually on both
corpora here; revisit for a corpus with no light kit.
"""

import numpy as np
import cv2

X_INSET = 0.25
Y_TOP_H, Y_TOP_W = 0.18, 0.65
Y_BOT_H, Y_BOT_W = 0.52, 2.0
MIN_PATCH = 6


def torso_patch(frame, box):
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    px1 = int(round(x1 + X_INSET * w))
    px2 = int(round(x2 - X_INSET * w))
    py1 = int(round(y1 + min(Y_TOP_H * h, Y_TOP_W * w)))
    py2 = int(round(y1 + min(Y_BOT_H * h, Y_BOT_W * w)))
    px1, py1 = max(0, px1), max(0, py1)
    px2 = min(frame.shape[1], px2)
    py2 = min(frame.shape[0], py2)
    if px2 - px1 < MIN_PATCH or py2 - py1 < MIN_PATCH:
        return None
    return frame[py1:py2, px1:px2]


def patch_lab_median(patch):
    lab = cv2.cvtColor(patch, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float64)
    med = np.median(lab, axis=0)
    return [med[0] * 100.0 / 255.0, med[1] - 128.0, med[2] - 128.0]


def lab_to_bgr(lab):
    l, a, b = lab
    l = min(100.0, max(0.0, l))
    px = np.array([[[l * 255.0 / 100.0, a + 128.0, b + 128.0]]], dtype=np.uint8)
    return cv2.cvtColor(px, cv2.COLOR_LAB2BGR)[0, 0]


def lab_to_hex(lab):
    b, g, r = (int(v) for v in lab_to_bgr(lab))
    return f"#{r:02x}{g:02x}{b:02x}"


def delta_e(l1, l2):
    return float(np.linalg.norm(np.asarray(l1, dtype=float) - np.asarray(l2, dtype=float)))


_ACHROMATIC = [
    (33, "black"), (52, "charcoal"), (70, "gray"), (85, "silver"), (200, "white"),
]
CHROMA_THR = 16.0

_PALETTE_RGB = {
    "navy": (28, 35, 84), "royal-blue": (65, 105, 225), "blue": (0, 90, 190),
    "light-blue": (135, 190, 235), "teal": (0, 128, 128), "green": (34, 139, 34),
    "lime": (160, 205, 70), "yellow": (240, 220, 60), "gold": (218, 165, 32),
    "orange": (245, 130, 20), "red": (200, 30, 40), "maroon": (128, 20, 40),
    "pink": (255, 105, 180), "purple": (110, 40, 140), "brown": (120, 78, 40),
    "tan": (205, 175, 140), "skin": (198, 158, 128), "skin-dark": (125, 88, 62),
}


def _palette_lab():
    out = {}
    for name, (r, g, b) in _PALETTE_RGB.items():
        px = np.array([[[b, g, r]]], dtype=np.uint8)
        lab = cv2.cvtColor(px, cv2.COLOR_BGR2LAB)[0, 0].astype(np.float64)
        out[name] = [lab[0] * 100.0 / 255.0, lab[1] - 128.0, lab[2] - 128.0]
    return out


PALETTE_LAB = _palette_lab()


def name_color(lab, gain=1.0):
    """gain scales L only (exposure anchor); 1.0 = raw naming."""
    l, a, b = lab
    l = min(100.0, l * gain)
    chroma = float(np.hypot(a, b))
    if chroma < CHROMA_THR:
        for bound, name in _ACHROMATIC:
            if l <= bound:
                return name
    return min(PALETTE_LAB, key=lambda n: delta_e([l, a, b], PALETTE_LAB[n]))


def corpus_gain(candidate_centers_with_presence, min_presence=0.25):
    """gain = 90 / L(lightest major candidate); clamp [1.0, 2.5]."""
    majors = [c for c, p in candidate_centers_with_presence if p >= min_presence]
    if not majors:
        return 1.0
    l_max = max(c[0] for c in majors)
    if l_max <= 0:
        return 1.0
    return float(min(2.5, max(1.0, 90.0 / l_max)))
