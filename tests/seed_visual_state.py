#!/usr/bin/env python3
"""Seed deterministic, synthetic Film Room UI states for visual regression.

The seed intentionally references missing media. That makes broken-poster,
missing-source, grade-preview failure, and job-recovery states reproducible
without private footage or a bundled onboarding sample.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCORES = "exp2e_score.py@v1 equal-weights"
PROVENANCE = "visual-audit-seed@v1"


def seed(
    db_path: Path,
    media_root: Path,
    schema_path: Path | None = None,
) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys=ON")
    schema = schema_path or ROOT / "pipeline/schema.sql"
    con.executescript(schema.read_text(encoding="utf-8"))
    if con.execute("SELECT COUNT(*) FROM clips").fetchone()[0]:
        raise SystemExit(f"visual seed refuses non-empty database: {db_path}")

    source_path = media_root / "missing" / "AUDIT-CARD.MP4"
    source_id = con.execute(
        """INSERT INTO sources
           (path, content_hash, mode, duration_s, width, height, fps,
            shot_date, venue, event_name)
           VALUES (?, ?, 'per-play', 48, 1080, 1920, 30,
                   '2026-07-22', 'Audit Court', 'Audit Event')""",
        (str(source_path), "film-room-visual-audit-source-v1"),
    ).lastrowid

    decisions = [
        ("AUDIT-KEEP", "keep", "usable coverage and clean framing"),
        ("AUDIT-HIGHLIGHT", "pick", "clear reaction and clean frame"),
        ("AUDIT-REJECT", "reject", "camera movement obscures the play"),
        ("AUDIT-UNDECIDED", None, None),
    ]
    for index, (label, decision, rationale) in enumerate(decisions, start=1):
        start = float((index - 1) * 12)
        clip_id = con.execute(
            """INSERT INTO clips
               (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, ?, ?, ?, 'operator-trigger', ?)""",
            (source_id, label, start, start + 12,
             f"data/proxies/Audit Event/{label}.mp4"),
        ).lastrowid
        for name, value in (
            ("score_beauty", 0.82 - index * 0.05),
            ("score_story", 0.62 + index * 0.04),
            ("rank", float(index)),
            ("beauty_rank", float(index)),
            ("story_rank", float(5 - index)),
        ):
            con.execute(
                "INSERT INTO features (clip_id,name,value,provenance) VALUES (?,?,?,?)",
                (clip_id, name, value, SCORES),
            )
        apex = start + 6.5
        for kind, t0, t1, payload in (
            ("apex", apex, apex + 0.05, {"source": "visual-audit"}),
            ("play_end", start + 8.0, start + 8.05, {"source": "visual-audit"}),
            ("post_window", start + 6.0, start + 9.0, {"source": "visual-audit"}),
            ("action_tag", start, start + 12, {"tag": "rally", "source": "operator"}),
        ):
            con.execute(
                """INSERT INTO events
                   (source_id,clip_id,type,start_s,end_s,payload,provenance)
                   VALUES (?,?,?,?,?,?,?)""",
                (source_id, clip_id, kind, t0, t1, json.dumps(payload), PROVENANCE),
            )
        if decision:
            con.execute(
                """INSERT INTO reviews (clip_id,queue,decision,rationale,decided_at)
                   VALUES (?,'reel',?,?,?)""",
                (clip_id, decision, rationale, f"2026-07-22 12:0{index}:00"),
            )

    rally_id = con.execute(
        """INSERT INTO clips
           (source_id,label,start_s,end_s,origin,proxy_path)
           VALUES (?,'AUDIT-RALLY',4,11,'exp1b-segmenter',?)""",
        (source_id, "data/proxies/Audit Event/AUDIT-RALLY.mp4"),
    ).lastrowid
    con.execute(
        """INSERT INTO reviews
           (clip_id,queue,decision,adjusted_start_s,adjusted_end_s,decided_at)
           VALUES (?,'rally','trim',5,10,'2026-07-22 12:10:00')""",
        (rally_id,),
    )

    jobs = [
        ("analyze", "Blocked Event", "failed", "preflight",
         "event directory missing", {"event_dir": str(media_root / "missing-card"),
                                     "event": "Blocked Event"}),
        ("deliver_album", "Audit Event", "partial", "render",
         "3 of 4 local files completed; one source needs attention", {"event": "Audit Event"}),
        ("render_reel", "Audit Event", "cancelled", "render",
         "cancelled by operator; completed files preserved", {"event": "Audit Event"}),
        ("workbench", "Audit Event", "orphaned", "link",
         "app closed while this ran; rerun is safe", {"event": "Audit Event"}),
        ("delivery_report", "Audit Event", "done", "report",
         "private event report generated locally", {"event": "Audit Event"}),
    ]
    for index, (kind, event, status, stage, detail, args) in enumerate(jobs, start=1):
        con.execute(
            """INSERT INTO jobs
               (id,type,event,args,status,stage,detail,done_n,total_n,
                created_at,started_at,finished_at)
               VALUES (?,?,?,?,?,?,?,?,?,'2026-07-22 12:20:00',
                       '2026-07-22 12:20:01','2026-07-22 12:20:05')""",
            (900 + index, kind, event, json.dumps(args), status, stage, detail,
             3 if status == "partial" else None,
             4 if status == "partial" else None),
        )
    con.commit()
    con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--media-root", required=True, type=Path)
    parser.add_argument("--schema", type=Path)
    args = parser.parse_args()
    seed(
        args.db.resolve(),
        args.media_root.resolve(),
        args.schema.resolve() if args.schema else None,
    )
    print(f"visual audit state seeded: {args.db}")


if __name__ == "__main__":
    main()
