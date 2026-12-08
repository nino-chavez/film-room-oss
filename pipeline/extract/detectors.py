#!/usr/bin/env python3
"""Deterministic, thresholded, explainable detectors over track sidecars.

Promoted verbatim from experiments/exp4-action-tagging/exp4_detectors.py
(2026-07-20) — same rules, same thresholds, new home.

Consumes the per-clip .npz tracks written by tracks.py. Every
detector is a fixed-threshold rule over kinematic evidence — no learned models
(n=113 is far too small). Each returns {"fires": bool, "evidence": {...}} with
the raw numbers behind the decision so a firing can always be explained.

Two entry points:
  evidence(track)  -> flat dict of every raw signal for one clip (calibration)
  detect(track)    -> {tag: {"fires", "evidence"}} using the THRESHOLDS below

CLI (repo root):
  uv run python3 pipeline/extract/detectors.py --tracks <dir> --out <json>
  ... --dump-evidence   # evidence table instead of writing fires

Thresholds were set by inspecting where each tag's known-positive clips fall in
the 113-clip evidence distribution (see exp4-rung01-results.md "chosen
thresholds"), then choosing a cut with visible margin. With 1-7 positives per
tag every threshold is fit to those points, not a boundary proven to
generalise; the results doc reports each positive's distribution rank so the
separation (or lack of it) is visible, not hidden behind a tuned number.
"""

import argparse
import json
from pathlib import Path

import numpy as np

BALL_CONF = 0.25          # detector-side ball gate (extraction kept >=0.15)
AIRBORNE_CY_FRAC = 0.60   # ball above this line (from top) counts as airborne

# --- thresholds (calibrated post-extraction against known-positive clips;
# see exp4-rung01-results.md for the distribution each was cut against) ---
THRESHOLDS = dict(
    sky_apex_frac=0.30,       # apex reaches upper 30% of frame (from top)
    sky_hang_s=1.0,           # ball stays in upper half this long (s)
    clean_jitter=3.50,        # median camera jerk (px/frame^2) at/below -> smooth
    clean_focus_min=150.0,    # blurriest frame's Laplacian var above -> in focus
    issues_jitter=5.50,       # camera jerk at/above -> shaky (~p90)
    issues_focus_min=30.0,    # blurriest frame below -> soft/blurry
    unusable_person_frac=0.35,  # persons present in < this frac of frames
    unusable_ball_rate=0.30,    # ball seen in < this frac of frames
    bounce_down_speed=45.0,   # px/frame downward ball speed before a low reversal
    bounce_low_cy=0.62,       # reversal must occur below this line (from top)
    rally_dur_s=10.0,         # sustained play length (s)
    rally_reversals=15,       # ball vertical-direction changes (arcs)
    wasitin_edge_frac=0.12,   # ball landing within this frac of person-region edge
    # serve partials (spec: rung "1+2" — expect weak, measure honestly)
    ace_dur_s=12.0,           # serve = short-ish point
    ace_early_ball=0.40,      # ball tracked in the opening third
    ace_max_reversals=25,     # not a long rally
    serr_max_reversals=8,     # dead point, ball barely rallied
    serr_max_ball_rate=0.45,  # ball rarely tracked (failed serve)
    serr_max_dur_s=12.0,
)


def _ball_series(track, conf=BALL_CONF):
    """Best (highest-conf) ball per frame; NaN where none above `conf`."""
    ball = track["ball"]
    n = len(ball)
    cx = np.full(n, np.nan); cy = np.full(n, np.nan)
    area = np.full(n, np.nan); cf = np.full(n, np.nan)
    for i in range(n):
        cand = ball[i]
        m = np.isfinite(cand[:, 4]) & (cand[:, 4] >= conf)
        if m.any():
            j = int(np.nanargmax(np.where(m, cand[:, 4], -1)))
            cx[i], cy[i] = cand[j, 0], cand[j, 1]
            area[i] = cand[j, 2] * cand[j, 3]; cf[i] = cand[j, 4]
    return cx, cy, area, cf


def _runs(mask):
    """Lengths of consecutive True runs in a bool array."""
    out, run = [], 0
    for v in mask:
        if v:
            run += 1
        elif run:
            out.append(run); run = 0
    if run:
        out.append(run)
    return out


def _foot_points(track):
    """(x, y) foot points (box bottom-centre) across all frames, finite only."""
    p = track["persons"]                       # [N,16,5]
    x1, y1, x2, y2 = p[..., 0], p[..., 1], p[..., 2], p[..., 3]
    fx = (x1 + x2) / 2.0
    fy = y2
    m = np.isfinite(fx) & np.isfinite(fy)
    return fx[m], fy[m]


def evidence(track):
    """Flat dict of every raw signal used by the detectors, for one clip."""
    H = float(track["h"]); W = float(track["w"])
    fps = float(track["fps"]); stride = int(track["stride"])
    fps_s = fps / stride
    t = track["t"]; dur = float(t[-1]) if len(t) else 0.0
    npers = track["npers"].astype(float)
    focus = track["focus"]; motion = track["motion"]
    gshift = track["gshift"]

    cx, cy, area, cf = _ball_series(track)
    airborne = np.isfinite(cy) & (cy < AIRBORNE_CY_FRAC * H)
    have_ball = np.isfinite(cy)
    ball_rate = float(np.mean(have_ball)) if len(cy) else 0.0

    # sky_ball: apex height (min cy) + hang time in upper half
    apex_frac = float(np.nanmin(cy) / H) if have_ball.any() else 1.0
    upper_half = np.isfinite(cy) & (cy < 0.5 * H)
    hang_s = (max(_runs(upper_half)) / fps_s) if upper_half.any() else 0.0

    # camera: jerk (2nd diff of per-frame shift) and focus floor
    if len(gshift) >= 3:
        jerk = np.linalg.norm(np.diff(gshift, axis=0, n=2), axis=1)
        jitter = float(np.median(jerk))
        jitter_p90 = float(np.percentile(jerk, 90))
    else:
        jitter = jitter_p90 = 0.0
    pan_mag = float(np.median(np.linalg.norm(gshift, axis=1))) if len(gshift) else 0.0
    focus_min = float(np.min(focus)) if len(focus) else 0.0
    focus_med = float(np.median(focus)) if len(focus) else 0.0

    # presence
    person_frac = float(np.mean(npers > 0)) if len(npers) else 0.0
    mean_npers = float(np.mean(npers)) if len(npers) else 0.0

    # ball vertical kinematics: vy>0 is downward (cy increases)
    vy = np.diff(cy)
    fin = np.isfinite(vy)
    # direction reversals among finite-velocity samples (arc count proxy)
    sign = np.sign(vy[fin])
    sign = sign[sign != 0]
    reversals = int(np.sum(np.abs(np.diff(sign)) > 1)) if len(sign) > 1 else 0
    max_down = float(np.nanmax(vy)) if fin.any() else 0.0

    # bounce: fast descent then reversal (down->up) below bounce line
    bounce_speed = 0.0
    bounce_cy = np.nan
    for i in range(1, len(vy)):
        if (np.isfinite(vy[i - 1]) and np.isfinite(vy[i])
                and vy[i - 1] > 0 and vy[i] < 0            # down then up
                and np.isfinite(cy[i]) and cy[i] > THRESHOLDS["bounce_low_cy"] * H):
            if vy[i - 1] > bounce_speed:
                bounce_speed = float(vy[i - 1]); bounce_cy = float(cy[i] / H)

    # was_it_in cheap proxy: distance of ball landing point to person-region edge
    fx, fy = _foot_points(track)
    wasitin_edge = 1.0
    landing_cx = landing_cy = np.nan
    if have_ball.any() and len(fx) > 5:
        li = int(np.nanargmax(np.where(np.isfinite(cy), cy, -1)))  # lowest ball
        landing_cx, landing_cy = float(cx[li]), float(cy[li])
        xlo, xhi = np.percentile(fx, 5), np.percentile(fx, 95)
        span = max(1.0, xhi - xlo)
        # signed distance outside [xlo,xhi] normalised by span; near 0 = at edge
        d_edge = min(abs(landing_cx - xlo), abs(landing_cx - xhi)) / span
        wasitin_edge = float(d_edge)

    # serve proxy: ball active in the opening third, then long vertical travel
    early = have_ball[: max(1, len(cy) // 3)]
    early_ball_rate = float(np.mean(early)) if len(early) else 0.0

    return dict(
        duration_s=round(dur, 2), ball_rate=round(ball_rate, 3),
        apex_frac=round(apex_frac, 3), hang_s=round(hang_s, 2),
        jitter=round(jitter, 3), jitter_p90=round(jitter_p90, 3),
        pan_mag=round(pan_mag, 3),
        focus_min=round(focus_min, 1), focus_med=round(focus_med, 1),
        person_frac=round(person_frac, 3), mean_npers=round(mean_npers, 2),
        reversals=reversals, max_down_speed=round(max_down, 1),
        bounce_speed=round(bounce_speed, 1),
        bounce_cy=None if np.isnan(bounce_cy) else round(bounce_cy, 3),
        wasitin_edge=round(wasitin_edge, 3),
        landing_cy=None if np.isnan(landing_cy) else round(landing_cy / H, 3),
        early_ball_rate=round(early_ball_rate, 3),
    )


def detect(track):
    """Per-detector {fires, evidence} using the calibrated THRESHOLDS."""
    e = evidence(track)
    T = THRESHOLDS
    d = {}

    d["sky_ball"] = dict(
        fires=bool(e["apex_frac"] <= T["sky_apex_frac"] and e["hang_s"] >= T["sky_hang_s"]),
        evidence={k: e[k] for k in ("apex_frac", "hang_s", "ball_rate")})

    d["clean_camera"] = dict(
        fires=bool(e["jitter"] <= T["clean_jitter"] and e["focus_min"] >= T["clean_focus_min"]),
        evidence={k: e[k] for k in ("jitter", "focus_min", "pan_mag")})

    d["camera_issues"] = dict(
        fires=bool(e["jitter"] >= T["issues_jitter"] or e["focus_min"] <= T["issues_focus_min"]),
        evidence={k: e[k] for k in ("jitter", "jitter_p90", "focus_min")})

    d["unusable"] = dict(
        fires=bool(e["person_frac"] < T["unusable_person_frac"] and e["ball_rate"] < T["unusable_ball_rate"]),
        evidence={k: e[k] for k in ("person_frac", "ball_rate", "mean_npers", "focus_med")})

    d["bounce_kill"] = dict(
        fires=bool(e["bounce_speed"] >= T["bounce_down_speed"]),
        evidence={k: e[k] for k in ("bounce_speed", "bounce_cy", "max_down_speed")})

    d["rally"] = dict(
        fires=bool(e["duration_s"] >= T["rally_dur_s"] and e["reversals"] >= T["rally_reversals"]),
        evidence={k: e[k] for k in ("duration_s", "reversals", "ball_rate")})

    d["was_it_in"] = dict(
        fires=bool(e["wasitin_edge"] <= T["wasitin_edge_frac"] and e["ball_rate"] > 0.3),
        evidence={k: e[k] for k in ("wasitin_edge", "landing_cy", "ball_rate")})

    # serve partials: no rung-1 signal isolates a serve contact (needs net /
    # contact parsing), so these are deliberately loose proxies, measured not
    # trusted. ace_serve = a short point with an early tracked ball; service_error
    # = a "dead" point (ball barely rallied, very few direction changes).
    d["ace_serve"] = dict(
        fires=bool(e["duration_s"] <= T["ace_dur_s"] and e["early_ball_rate"] >= T["ace_early_ball"]
                   and e["reversals"] <= T["ace_max_reversals"]),
        evidence={k: e[k] for k in ("duration_s", "early_ball_rate", "reversals")})

    d["service_error"] = dict(
        fires=bool(e["reversals"] <= T["serr_max_reversals"] and e["ball_rate"] < T["serr_max_ball_rate"]
                   and e["duration_s"] < T["serr_max_dur_s"]),
        evidence={k: e[k] for k in ("reversals", "ball_rate", "duration_s")})

    return d


def load_tracks(tracks_dir):
    out = {}
    for p in sorted(Path(tracks_dir).glob("*.npz")):
        out[p.stem] = dict(np.load(p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracks", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dump-evidence", action="store_true")
    args = ap.parse_args()

    tracks = load_tracks(args.tracks)
    if args.dump_evidence:
        ev = {name: evidence(t) for name, t in tracks.items()}
        args.out.parent.mkdir(parents=True, exist_ok=True)
        (args.out.parent / "evidence.json").write_text(json.dumps(ev, indent=2))
        print(f"wrote evidence for {len(ev)} clips -> {args.out.parent/'evidence.json'}")
        return

    fires = {name: detect(t) for name, t in tracks.items()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(fires, indent=2))
    n = len(fires)
    print(f"wrote detector fires for {n} clips -> {args.out}")
    for det in ("sky_ball", "clean_camera", "camera_issues", "unusable",
                "bounce_kill", "rally", "was_it_in", "ace_serve", "service_error"):
        k = sum(1 for f in fires.values() if f[det]["fires"])
        print(f"  {det}: {k}/{n} fire")


if __name__ == "__main__":
    main()
