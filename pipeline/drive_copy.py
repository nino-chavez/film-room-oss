#!/usr/bin/env python3
"""Raws -> Drive archive (publish chain stage 2) as a script.

Copies the event's selected MP4 sources to the Drive mount folder — flat, original
camera names, full dump (rejects ride; archive role). Skips files whose
name + size already match on the mount, so reruns resume. Refuses when the
Google Drive app is not running: the mount accepts writes with the app
closed and NOTHING syncs (bitten 2026-07-19). The mount is the local
replica — confirm the folder in the Drive web UI before treating raws as
archived; clean_local re-checks at release time.

  python3 pipeline/drive_copy.py --event <event> --folder media-<pepper>-<year>-vids
  python3 pipeline/drive_copy.py --src <dir> --folder <folder>     # explicit dir form

The file list comes from the substrate (sources.path for the event) unless
--src overrides — the DB knows where raws live; a conventional path breaks
the moment they move.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from filmroom import (DB_DEFAULT, OperatorConfigError, connect, matching_raws,
                      operator_value, resolve_stored_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--event", help="event name — file list from sources.path")
    ap.add_argument("--src", type=Path,
                    help="explicit camera-card dir (uses configured patterns; overrides --event)")
    ap.add_argument("--folder", required=True, help="Drive folder name under lets-pepper/")
    ap.add_argument("--mount-base", type=Path,
                    help="archive mount dir (default: operator config archive_mount_base)")
    args = ap.parse_args()
    try:
        mount_base = args.mount_base or Path(operator_value("archive_mount_base")).expanduser()
        raw_globs = operator_value("raw_globs")
    except OperatorConfigError as e:
        sys.exit(str(e))

    drive_up = subprocess.run(["pgrep", "-f", "Google Drive"],
                              capture_output=True).returncode == 0
    if not drive_up:
        sys.exit("Google Drive desktop is NOT running — the mount would accept the "
                 "copy and nothing would sync. Start it (open -a 'Google Drive') "
                 "and rerun.")
    if args.src:
        try:
            raws = matching_raws(args.src, raw_globs)
        except ValueError as error:
            sys.exit(str(error))
    elif args.event:
        con = connect(args.db)
        raws = [resolve_stored_path(r["path"]) for r in con.execute(
            "SELECT path FROM sources WHERE event_name = ? ORDER BY path",
            (args.event,))]
        con.close()
    else:
        sys.exit("need --event or --src")
    raws = [f for f in raws if f.exists()]
    if not raws:
        sys.exit(f"no raws found for {'--src ' + str(args.src) if args.src else '--event ' + str(args.event)}")
    dest = mount_base / args.folder
    dest.mkdir(parents=True, exist_ok=True)

    copied = skipped = 0
    for i, f in enumerate(raws, 1):
        target = dest / f.name
        if target.exists() and target.stat().st_size == f.stat().st_size:
            skipped += 1
        else:
            print(f"[{i}/{len(raws)}] {f.name}", flush=True)
            shutil.copy2(f, target)
            copied += 1
    print(f"\ndrive copy: {copied} copied, {skipped} already on mount -> {dest}")
    print("mount is the local replica — verify the folder in the Drive WEB UI "
          "before trusting the archive.")


if __name__ == "__main__":
    main()
