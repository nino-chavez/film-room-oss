#!/usr/bin/env python3
"""Workbench stage (2026-07-19): after multipass + uploads, materialize the
operator's selections as a browsable, treatment-oriented folder tree.

  python3 pipeline/workbench.py --event jpo \
      [--dest <build root; default: operator config workbench_dest>] \
      [--mount <fallback dir for labels missing a substrate source path>]

The tree is SYMLINKS to the source raws (local dump or archive mount) —
zero bytes, survives clean_local, hydrates on open, editors follow them.
Where symlinks aren't available (Windows without Developer Mode), each entry
degrades to a hardlink, then a copy — the mode used is recorded in the run
summary and README (a missing source can only be symlinked; the fallbacks
fail loudly). Rebuilt from the substrate on every run (delete + relink), so
re-triage or new marks just mean re-running this.

  <dest>/<event>/
    01-highlights-for-reels/     latest decision = pick
    02-compilation-pools/<tag>-detected/   keeps carrying compilation-relevant
                                 detector tags (labeled 'detected': operator
                                 tags are authoritative when present)
    03-by-match/M01..Mnn/        from operator match marks (g), chrono runs
    04-keeps-all/                every keep + highlight
"""
import argparse
import json
import os
import shutil
from pathlib import Path

from filmroom import (DATA_DIR, DB_DEFAULT, OperatorConfigError, connect,
                      operator_value, resolve_stored_path)

COMP_TAGS = ("sky_ball", "bounce_kill", "ace_serve", "rally", "was_it_in")


def _materialize(dst: Path, src: Path) -> str:
    """Symlink when the platform allows (zero bytes, hydrates on open);
    degrade to hardlink, then copy (Windows without Developer Mode, or
    cross-volume). Returns the mode used. Fallbacks need src to exist —
    a dangling target only works as a symlink, so let those fail loudly."""
    try:
        dst.symlink_to(src)
        return "symlink"
    except OSError:
        pass
    try:
        os.link(src, dst)
        return "hardlink"
    except OSError:
        pass
    shutil.copy2(src, dst)
    return "copy"


def match_map(con, event):
    """label -> match number; same derivation as the app (chrono runs between marks)."""
    rows = con.execute(
        """SELECT c.label, e.payload FROM clips c
           JOIN sources s ON s.id = c.source_id
           LEFT JOIN events e ON e.id = (SELECT MAX(id) FROM events
                                         WHERE clip_id = c.id AND type = 'match_boundary')
           WHERE s.event_name = ? AND c.origin = 'operator-trigger'
           ORDER BY c.label""", (event,)).fetchall()
    out, current, max_seen, first = {}, 1, 1, True
    for r in rows:
        p = json.loads(r["payload"]) if r["payload"] else None
        if p and p.get("on"):
            current = p["match"] if p.get("match") is not None else (1 if first else max_seen + 1)
            max_seen = max(max_seen, current)
        out[r["label"]] = current
        first = False
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--event", required=True)
    ap.add_argument("--dest", type=Path,
                    help="workbench build root (default: operator config workbench_dest)")
    ap.add_argument("--mount", type=Path,
                    help="fallback raw dir for labels missing a substrate source path")
    args = ap.parse_args()
    try:
        dest = args.dest or Path(operator_value("workbench_dest")).expanduser()
    except OperatorConfigError as e:
        raise SystemExit(str(e))

    con = connect(args.db)
    rows = con.execute(
        """SELECT c.label, c.id AS clip_id, r.decision, s.path AS src_path FROM clips c
           JOIN sources s ON s.id = c.source_id
           JOIN reviews r ON r.id = (SELECT MAX(id) FROM reviews
                                     WHERE clip_id = c.id AND queue = 'reel')
           WHERE s.event_name = ? AND r.decision IN ('keep', 'pick')
           ORDER BY c.label""", (args.event,)).fetchall()
    if not rows:
        raise SystemExit(f"no keeps for event {args.event!r}")
    tags = {}
    for r in rows:
        tags[r["label"]] = {json.loads(e["payload"])["tag"]
                            for e in con.execute(
                                "SELECT payload FROM events WHERE clip_id=? AND type='action_tag'",
                                (r["clip_id"],)) if e["payload"]}
    # Pool hints: unvetted detector fires stay OUT of the substrate (Exp 4 rule)
    # but are honest browsing aids here, always suffixed '-detected'.
    fires_file = DATA_DIR / "analysis" / args.event / "detector-fires.json"
    if fires_file.exists():
        for label, dets in json.load(open(fires_file)).items():
            if label in tags:
                tags[label] |= {d for d, v in dets.items() if v.get("fires")}
    matches = match_map(con, args.event)

    # link target = the substrate's sources.path (correct wherever the raws
    # live — local dump or Drive mount); --mount stays as a fallback for
    # labels whose source path is gone.
    src_of = {r["label"]: Path(r["src_path"]) for r in rows}

    def raw(label):
        p = src_of.get(label)
        if p is not None:
            return resolve_stored_path(p)
        if args.mount is None:
            raise SystemExit(f"{label}: no source path in substrate — pass --mount "
                             f"to link against an archive dir anyway")
        return args.mount / f"{label}.MP4"   # link anyway; hydrates when Drive syncs it

    root = dest / args.event
    if root.exists():
        shutil.rmtree(root)
    modes: set[str] = set()
    def link(d, label):
        d.mkdir(parents=True, exist_ok=True)
        modes.add(_materialize(d / f"{label}.MP4", raw(label)))

    hi = [r["label"] for r in rows if r["decision"] == "pick"]
    for lbl in hi:
        link(root / "01-highlights-for-reels", lbl)
    for tag in COMP_TAGS:
        members = [r["label"] for r in rows if tag in tags.get(r["label"], ())]
        for lbl in members:
            link(root / "02-compilation-pools" / f"{tag}-detected", lbl)
    for r in rows:
        m = matches.get(r["label"], 1)
        mdir = "M00-between-matches" if m == 0 else f"M{m:02d}"
        link(root / "03-by-match" / mdir, r["label"])
        link(root / "04-keeps-all", r["label"])
    n_m = len({matches.get(r["label"], 1) for r in rows})
    link_desc = "/".join(sorted(modes)) or "symlink"
    (root / "README.txt").write_text(
        f"{args.event} workbench — rebuilt from the film-room substrate; "
        f"entries are {link_desc} links to the source raws\n"
        f"highlights: {len(hi)} ({', '.join(hi)})\n"
        f"keeps total: {len(rows)} · matches: {n_m}\n"
        f"compilation pools are DETECTOR-tagged hints (operator tags override when present)\n"
        f"re-run pipeline/workbench.py --event {args.event} after any re-triage or new marks\n")
    print(f"workbench -> {root} · {len(hi)} highlights · {len(rows)} keeps · "
          f"{n_m} matches · links: {link_desc} · pools: " +
          ", ".join(f"{t}:{sum(1 for r in rows if t in tags.get(r['label'], ()))}" for t in COMP_TAGS))


if __name__ == "__main__":
    main()
