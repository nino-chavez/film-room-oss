#!/usr/bin/env python3
"""Seed a large, adversarial Film Room library for browser and layout audits.

The data is synthetic. It combines realistic long operator labels with strings
that would execute if database or file-derived values were inserted into HTML
without context-appropriate escaping.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCORES = "exp2e_score.py@v1 equal-weights"
PROVENANCE = "visual-stress-seed@v1"
INJECTION = '<img data-film-room-injection src=x onerror="window.__FILMROOM_INJECTION__=1">'
LONG_EVENT = (
    "2026 Midwest Invitational Championship — Saturday Court Four — "
    "18U Open Division Gold Bracket"
)
LONG_RATIONALE = (
    "The reaction after the final point stays readable even in a vertical crop; "
    "preserve the full celebration and the scoreboard context for the editor."
)


def seed(db_path: Path, media_root: Path, clip_count: int = 128) -> None:
    if clip_count < 120:
        raise SystemExit("stress seed requires at least 120 clips")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript((ROOT / "pipeline/schema.sql").read_text(encoding="utf-8"))
    if con.execute("SELECT COUNT(*) FROM clips").fetchone()[0]:
        raise SystemExit(f"stress seed refuses non-empty database: {db_path}")

    sources: list[int] = []
    event_names = [LONG_EVENT, f"Adversarial event {INJECTION}"]
    for event_index, event_name in enumerate(event_names):
        source_path = media_root / "missing" / f"STRESS-CARD-{event_index + 1}.MP4"
        source_id = con.execute(
            """INSERT INTO sources
               (path, content_hash, mode, duration_s, width, height, fps,
                shot_date, venue, event_name)
               VALUES (?, ?, 'per-play', ?, 1080, 1920, 59.94, ?, ?, ?)""",
            (
                str(source_path),
                f"film-room-visual-stress-source-{event_index + 1}",
                float(clip_count * 14),
                f"2026-07-{22 - event_index:02d}",
                f"Court {event_index + 4} — Fieldhouse Championship Pavilion",
                event_name,
            ),
        ).lastrowid
        sources.append(source_id)

    for index in range(1, clip_count + 1):
        source_id = sources[index % len(sources)]
        start = float((index - 1) * 14)
        if index == 1:
            label = f"STRESS-INJECTION-{INJECTION}"
        elif index == 2:
            label = (
                "CHAMPIONSHIP-MATCH-POINT-CELEBRATION-WITH-TEAM-AND-"
                "SCOREBOARD-CONTEXT-0002"
            )
        else:
            label = f"STRESS-{index:04d}-COURT-{(index % 8) + 1}-RALLY-{(index % 17) + 1:02d}"
        clip_id = con.execute(
            """INSERT INTO clips
               (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, ?, ?, ?, 'operator-trigger', ?)""",
            (
                source_id,
                label,
                start,
                start + 12,
                f"data/proxies/{event_names[index % len(event_names)]}/{label}.mp4",
            ),
        ).lastrowid
        for name, value in (
            ("score_beauty", 0.45 + (index % 50) / 100),
            ("score_story", 0.40 + (index % 55) / 100),
            ("rank", float(index)),
            ("beauty_rank", float((index * 7) % clip_count + 1)),
            ("story_rank", float((index * 11) % clip_count + 1)),
        ):
            con.execute(
                "INSERT INTO features (clip_id,name,value,provenance) VALUES (?,?,?,?)",
                (clip_id, name, value, SCORES),
            )
        tag = INJECTION if index == 1 else (
            "extended-celebration-after-championship-match-point" if index % 9 == 0
            else "celebration" if index % 3 == 0 else "rally"
        )
        con.execute(
            """INSERT INTO events
               (source_id,clip_id,type,start_s,end_s,payload,provenance)
               VALUES (?,?,?,?,?,?,?)""",
            (
                source_id,
                clip_id,
                "action_tag",
                start,
                start + 12,
                json.dumps({"tag": tag, "source": "operator"}),
                INJECTION if index == 1 else PROVENANCE,
            ),
        )
        if index % 5 == 0:
            con.execute(
                """INSERT INTO events
                   (source_id,clip_id,type,start_s,end_s,payload,provenance)
                   VALUES (?,?,?,?,?,?,?)""",
                (
                    source_id,
                    clip_id,
                    "action_tag",
                    start,
                    start + 12,
                    json.dumps({"tag": "operator-confirmed-play", "source": "operator"}),
                    "mine_rationales@visual-stress",
                ),
            )
        if index % 4:
            decision = ("keep", "pick", "reject")[index % 3]
            rationale = INJECTION if index == 1 else LONG_RATIONALE if index % 11 == 0 else None
            con.execute(
                """INSERT INTO reviews (clip_id,queue,decision,rationale,decided_at)
                   VALUES (?,'reel',?,?,?)""",
                (clip_id, decision, rationale, f"2026-07-22 13:{index % 60:02d}:00"),
            )
        if index % 19 == 0:
            con.execute(
                """INSERT INTO captions (clip_id,platform,text,updated_at)
                   VALUES (?,'instagram',?,'2026-07-22 14:00:00')""",
                (clip_id, INJECTION if index == 19 else LONG_RATIONALE),
            )

    con.execute(
        """INSERT INTO jobs
           (id,type,event,args,status,stage,detail,created_at,started_at,finished_at)
           VALUES (9901,'delivery_report',?,'{}','failed',?,?,'2026-07-22 14:00:00',
                   '2026-07-22 14:00:01','2026-07-22 14:00:02')""",
        (f"Job event {INJECTION}", f"stage {INJECTION}", f"detail {INJECTION}"),
    )
    con.commit()
    con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--media-root", required=True, type=Path)
    parser.add_argument("--clip-count", type=int, default=128)
    args = parser.parse_args()
    seed(args.db.resolve(), args.media_root.resolve(), args.clip_count)
    print(f"visual stress state seeded: {args.db} ({args.clip_count} clips)")


if __name__ == "__main__":
    main()
