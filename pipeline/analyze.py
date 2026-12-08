#!/usr/bin/env python3
"""film-room ingest — per-play event corpus -> proxies + posters -> timeline.

  python3 pipeline/analyze.py <event-dir> [event-name] [shot-date] [venue] [filename-pattern ...]

Env: FILMROOM_DB=<path> targets an alternate DB (rehearsals/dry runs);
default is data/filmroom.db.

Builds aspect-correct playback proxies, ingests bare clips, and writes posters.
It does not load a model or extract/scoring features. Existing observations stay
in the timeline as historical provenance.
"""
import os
import subprocess
import sys
from pathlib import Path

from filmroom import DATA_DIR, DEFAULT_RAW_GLOBS, matching_raws

PIPELINE = Path(__file__).resolve().parent


def say(line: str) -> None:
    print(line, flush=True)


def run(argv: list) -> None:
    rc = subprocess.run([str(a) for a in argv]).returncode
    if rc:
        sys.exit(rc)


def build_proxies(samples: Path, out: Path, raw_globs: list[str]) -> None:
    """Build 720x1280, 30fps, audio-free playback proxies."""
    out.mkdir(parents=True, exist_ok=True)
    for source in matching_raws(samples, raw_globs):
        target = out / f"{source.stem}.mp4"
        if target.exists():
            continue
        tmp = out / f".{source.stem}.transcoding.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-i", source,
             "-vf", "fps=30,scale=-2:1280",
             "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-an", tmp])
        tmp.replace(target)
        say(f"done: {source.stem}")
    say(f"proxies -> {out}")


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(
            "usage: analyze.py <event-dir> [event-name] [shot-date] [venue] "
            "[filename-pattern ...]"
        )
    event_dir = Path(sys.argv[1])
    event = (sys.argv[2] if len(sys.argv) > 2 else "") or event_dir.name
    shot_date = sys.argv[3] if len(sys.argv) > 3 else ""
    venue = sys.argv[4] if len(sys.argv) > 4 else ""
    raw_globs = sys.argv[5:] or list(DEFAULT_RAW_GLOBS)
    db = os.environ.get("FILMROOM_DB", "")
    proxies = DATA_DIR / "proxies" / event
    db_args = ["--db", db] if db else []
    python = [os.environ.get("FILMROOM_PYTHON") or sys.executable]

    say(f"== 1/3 proxies ({event_dir} -> {proxies})")
    build_proxies(event_dir, proxies, raw_globs)

    say("== 2/3 ingest")
    run([*python, PIPELINE / "filmroom.py", *db_args, "ingest-clips",
         "--samples", event_dir, "--proxies", proxies, "--event-name", event,
         *(["--shot-date", shot_date] if shot_date else []),
         *(["--venue", venue] if venue else []),
         *(item for pattern in raw_globs for item in ("--raw-glob", pattern))])

    say("== 3/3 posters")
    run([*python, PIPELINE / "make_thumbs.py", "--proxies", proxies,
         *db_args, "--out", DATA_DIR / "thumbs" / event])


if __name__ == "__main__":
    main()
