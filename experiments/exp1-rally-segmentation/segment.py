#!/usr/bin/env python3
"""Exp 1 step 2 — fuse cheap signals into candidate rally segments.

Run: uv run --with numpy,scipy python3 segment.py
Reads derived/audio.wav + derived/motion.log; writes derived/segments.json
and derived/signals.csv (1 row / 0.25s: motion, rms, whistle-band ratio).

Segmentation model (deliberately dumb — this experiment measures how far
cheap-and-deterministic gets on real footage before any ML):
  rally  = sustained motion above threshold
  bounds = snapped to nearby whistle-band peaks when one exists within SNAP_S
"""
import json, re, wave
from pathlib import Path

import numpy as np
from scipy.signal import spectrogram, medfilt

HERE = Path(__file__).parent
D = HERE / "derived"
HOP_S = 0.25          # common timeline resolution
MOTION_ON = None      # auto: Otsu-style split, see below
MIN_RALLY_S = 4.0     # shorter motion bursts are not rallies
MERGE_GAP_S = 2.0     # motion dips shorter than this stay inside one rally
SNAP_S = 3.0          # max distance to snap a boundary to a whistle peak

def load_motion():
    """motion.log: frame N + lavfi.signalstats.YAVG=<v> pairs at 4fps."""
    ts, vals = [], []
    t = None
    for line in (D / "motion.log").read_text().splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            t = float(m.group(1)); continue
        m = re.search(r"lavfi\.signalstats\.YAVG=([0-9.]+)", line)
        if m and t is not None:
            ts.append(t); vals.append(float(m.group(1)))
    return np.array(ts), np.array(vals)

def load_audio():
    with wave.open(str(D / "audio.wav")) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return sr, x

def resample_to_hop(ts, vals, t_max):
    grid = np.arange(0, t_max, HOP_S)
    return grid, np.interp(grid, ts, vals)

def main():
    mts, mvals = load_motion()
    sr, x = load_audio()
    t_max = len(x) / sr

    # RMS envelope + whistle-band (2-4.5kHz) energy ratio on the hop grid
    f, tt, S = spectrogram(x, fs=sr, nperseg=2048, noverlap=1024)
    total = S.sum(axis=0) + 1e-9
    whistle = S[(f >= 2000) & (f <= 4500)].sum(axis=0) / total
    rms = np.sqrt((S * (f[:, None] > 0)).sum(axis=0))

    grid, motion = resample_to_hop(mts, mvals, t_max)
    _, wh = resample_to_hop(tt, whistle, t_max)
    _, env = resample_to_hop(tt, rms, t_max)

    motion_s = medfilt(motion, 9)  # ~2s median filter kills camera jitter spikes

    # auto threshold: midpoint between the two motion modes (idle vs play)
    lo, hi = np.percentile(motion_s, [20, 90])
    thr = MOTION_ON if MOTION_ON is not None else lo + 0.45 * (hi - lo)

    on = motion_s > thr
    # merge short gaps, drop short segments
    segs = []
    start = None
    for i, v in enumerate(on):
        if v and start is None:
            start = grid[i]
        elif not v and start is not None:
            segs.append([start, grid[i]]); start = None
    if start is not None:
        segs.append([start, grid[-1]])

    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < MERGE_GAP_S:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    rallies = [s for s in merged if s[1] - s[0] >= MIN_RALLY_S]

    # snap boundaries to whistle peaks (top-decile whistle ratio)
    wthr = np.percentile(wh, 90)
    peaks = grid[wh > wthr]
    def snap(t):
        if len(peaks) == 0:
            return t
        p = peaks[np.argmin(np.abs(peaks - t))]
        return float(p) if abs(p - t) <= SNAP_S else t
    rallies = [[round(snap(a), 2), round(snap(b), 2)] for a, b in rallies]

    out = {
        "_meta": {"hop_s": HOP_S, "motion_thr": round(float(thr), 3),
                  "min_rally_s": MIN_RALLY_S, "merge_gap_s": MERGE_GAP_S,
                  "snap_s": SNAP_S, "n_rallies": len(rallies),
                  "video_s": round(float(t_max), 1)},
        "rallies": rallies,
    }
    (D / "segments.json").write_text(json.dumps(out, indent=2))

    rows = ["t,motion,rms,whistle_ratio"]
    rows += [f"{grid[i]:.2f},{motion_s[i]:.3f},{env[i]:.4f},{wh[i]:.4f}" for i in range(len(grid))]
    (D / "signals.csv").write_text("\n".join(rows))

    dur = sum(b - a for a, b in rallies)
    print(f"rallies: {len(rallies)}  play-time: {dur:.0f}s / {t_max:.0f}s "
          f"({100*dur/t_max:.0f}%)  thr={thr:.2f}")
    for a, b in rallies[:10]:
        print(f"  {a:7.1f} - {b:7.1f}  ({b-a:.1f}s)")

if __name__ == "__main__":
    main()
