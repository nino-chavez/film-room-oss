"""Exp 3 shared color utilities — torso patch geometry, Lab descriptors, naming.

Design choices (documented per exp3 brief):

- Torso patch: from a person bbox (x1,y1,x2,y2), take x in [x1+0.25w, x2-0.25w],
  y in [y1+0.18h, y1+0.52h]. The 25% x-inset avoids background bleed at box edges
  (YOLO boxes are loose on moving limbs); the y band starts below the head
  (~top 18% standing, more when crouched — the median descriptor absorbs the
  crouch case) and ends above the shorts. Patches smaller than 6x6 px are dropped.

- Descriptor: per-channel MEDIAN of the patch in CIELab (true scale: L 0..100,
  a/b signed). Median, not mean: robust to <=50% contamination (jersey numbers,
  crossing arms, skin at the neckline). Lab, not HSV: white/gray/black kits have
  undefined hue and near-zero saturation, so hue-based methods collapse them into
  noise; in Lab the L axis separates light/dark kits and a/b separate saturated
  colors, and Euclidean distance (CIE76) is perceptually roughly uniform — one
  metric serves gym whites and outdoor saturated colors.

- Naming: cosmetic only (clustering runs in Lab). Achromatic rule first —
  chroma < 16 names by L alone (white/silver/gray/charcoal/black); gym-floor
  bounce puts a warm cast (b ~ +10..18) on white jerseys, so pure
  nearest-palette would misname whites as tan. Chromatic names by nearest
  palette entry in Lab. Threshold 16 calibrated on the match gate-check frames.
"""

import numpy as np
import cv2

# ---- torso patch ----

X_INSET = 0.25
Y_TOP = 0.18
Y_BOT = 0.52
MIN_PATCH = 6


def torso_patch(frame, box):
    """frame: BGR ndarray; box: (x1,y1,x2,y2). Returns patch or None."""
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    px1 = int(round(x1 + X_INSET * w))
    px2 = int(round(x2 - X_INSET * w))
    py1 = int(round(y1 + Y_TOP * h))
    py2 = int(round(y1 + Y_BOT * h))
    px1, py1 = max(0, px1), max(0, py1)
    px2 = min(frame.shape[1], px2)
    py2 = min(frame.shape[0], py2)
    if px2 - px1 < MIN_PATCH or py2 - py1 < MIN_PATCH:
        return None
    return frame[py1:py2, px1:px2]


# ---- Lab descriptor ----

def patch_lab_median(patch):
    """Median CIELab (true scale) of a BGR patch."""
    lab = cv2.cvtColor(patch, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float64)
    med = np.median(lab, axis=0)
    return [med[0] * 100.0 / 255.0, med[1] - 128.0, med[2] - 128.0]


def lab_to_bgr(lab):
    """True-scale Lab -> BGR uint8 triple (for swatches/hex)."""
    l, a, b = lab
    px = np.array([[[l * 255.0 / 100.0, a + 128.0, b + 128.0]]], dtype=np.uint8)
    return cv2.cvtColor(px, cv2.COLOR_LAB2BGR)[0, 0]


def lab_to_hex(lab):
    b, g, r = (int(v) for v in lab_to_bgr(lab))
    return f"#{r:02x}{g:02x}{b:02x}"


def delta_e(l1, l2):
    """CIE76 — adequate at kit-color granularity."""
    return float(np.linalg.norm(np.asarray(l1, dtype=float) - np.asarray(l2, dtype=float)))


# ---- naming ----

_ACHROMATIC = [  # (max L bound, name) — chroma < CHROMA_THR
    (33, "black"), (52, "charcoal"), (70, "gray"), (85, "silver"), (200, "white"),
]
CHROMA_THR = 16.0

_PALETTE_RGB = {
    "navy": (28, 35, 84),
    "royal-blue": (65, 105, 225),
    "blue": (0, 90, 190),
    "light-blue": (135, 190, 235),
    "teal": (0, 128, 128),
    "green": (34, 139, 34),
    "lime": (160, 205, 70),
    "yellow": (240, 220, 60),
    "gold": (218, 165, 32),
    "orange": (245, 130, 20),
    "red": (200, 30, 40),
    "maroon": (128, 20, 40),
    "pink": (255, 105, 180),
    "purple": (110, 40, 140),
    "brown": (120, 78, 40),
    "tan": (205, 175, 140),
    "skin": (198, 158, 128),
    "skin-dark": (125, 88, 62),
}


def _palette_lab():
    out = {}
    for name, (r, g, b) in _PALETTE_RGB.items():
        px = np.array([[[b, g, r]]], dtype=np.uint8)
        lab = cv2.cvtColor(px, cv2.COLOR_BGR2LAB)[0, 0].astype(np.float64)
        out[name] = [lab[0] * 100.0 / 255.0, lab[1] - 128.0, lab[2] - 128.0]
    return out


PALETTE_LAB = _palette_lab()


def name_color(lab):
    l, a, b = lab
    chroma = float(np.hypot(a, b))
    if chroma < CHROMA_THR:
        for bound, name in _ACHROMATIC:
            if l <= bound:
                return name
    return min(PALETTE_LAB, key=lambda n: delta_e(lab, PALETTE_LAB[n]))
