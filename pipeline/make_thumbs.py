#!/usr/bin/env python3
"""Poster thumbnails for the review grid.

  python3 pipeline/make_thumbs.py --proxies data/proxies/<event> --out data/thumbs/<event>

The poster keys on the operator's moment inside the trim, else an early frame
of the trimmed clip (Decision 0070). Existing jpgs skip.
"""
import argparse
import subprocess
from pathlib import Path

from filmroom import (DB_DEFAULT, clip_bounds, connect, current_moment, ffprobe,
                      stored_path)

# The jpo event's median measured apex sat 20% into the clip, so an early frame
# there is the best unmarked guess (Decision 0070, "What this costs").
EARLY_FRAME_FRACTION = 0.20


def poster_time(con, proxy: Path) -> float:
    """Seconds into the proxy for the poster frame (Decision 0070).

    The operator's moment, by the same rule the reel window and the Inspect
    marker apply (`current_moment`). Until one is marked, an early frame of the
    clip as decided: 20% into the trim, never outside it. Historical apex rows
    from the retired analysis no longer choose the poster.
    """
    row = con.execute(
        """SELECT c.id, c.start_s FROM clips c
           WHERE c.proxy_path = ?""", (stored_path(proxy),)
    ).fetchone()
    if row:
        moment_s = current_moment(con, row["id"])
        if moment_s is not None:
            return max(0.0, moment_s - row["start_s"])
        trim_start, trim_end = clip_bounds(con, row["id"])
        if trim_start is not None and trim_end is not None and trim_end > trim_start:
            return max(0.0, trim_start - row["start_s"]
                       + (trim_end - trim_start) * EARLY_FRAME_FRACTION)
    return ffprobe(proxy)["duration_s"] * EARLY_FRAME_FRACTION


def write_poster(proxy: Path, out: Path, time_s: float) -> bool:
    out.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{max(time_s, 0):.2f}",
         "-i", str(proxy), "-frames:v", "1", "-vf", "scale=360:-2",
         "-q:v", "4", str(out)],
        capture_output=True,
    )
    if result.returncode == 0 and out.exists():
        return True
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(proxy), "-frames:v", "1",
         "-vf", "scale=360:-2", "-q:v", "4", str(out)],
        capture_output=True,
    )
    return out.exists()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxies", type=Path, required=True)
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    con = connect(args.db)
    try:
        n_new = 0
        for proxy in sorted(args.proxies.glob("*.mp4")):
            out = args.out / f"{proxy.stem}.jpg"
            if out.exists():
                continue
            n_new += write_poster(proxy, out, poster_time(con, proxy))
    finally:
        con.close()
    print(f"thumbs: {n_new} new -> {args.out}")


if __name__ == "__main__":
    main()
