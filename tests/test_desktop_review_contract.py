from __future__ import annotations

import sqlite3
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import deliver_album  # noqa: E402
import filmroom  # noqa: E402
import serve  # noqa: E402
import taxonomy  # noqa: E402


def review_substrate() -> tuple[sqlite3.Connection, int]:
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    filmroom.init_db(connection)
    source_id = connection.execute(
        """INSERT INTO sources
           (path, content_hash, mode, duration_s, event_name)
           VALUES ('/tmp/desktop-review-source.mp4', 'desktop-review-source',
                   'per-play', 8, 'Desktop Review Contract')"""
    ).lastrowid
    clip_id = connection.execute(
        """INSERT INTO clips
           (source_id, label, start_s, end_s, origin, proxy_path)
           VALUES (?, 'DESKTOP-001', 0, 8, 'operator-trigger',
                   '/tmp/desktop-review-proxy.mp4')""",
        (source_id,),
    ).lastrowid
    connection.commit()
    return connection, clip_id


def test_undecided_is_append_only_and_output_safe() -> None:
    connection, clip_id = review_substrate()
    try:
        connection.execute(
            "INSERT INTO reviews (clip_id, queue, decision) VALUES (?, 'reel', 'keep')",
            (clip_id,),
        )
        connection.execute(
            """INSERT INTO reviews (clip_id, queue, decision)
               VALUES (?, 'reel', 'undecided')""",
            (clip_id,),
        )
        connection.commit()

        assert serve.latest_review(connection, clip_id, "reel") is None
        assert [
            row["decision"]
            for row in connection.execute(
                "SELECT decision FROM reviews WHERE clip_id = ? ORDER BY id",
                (clip_id,),
            )
        ] == ["keep", "undecided"]
        assert deliver_album.keeps(connection, "Desktop Review Contract", None) == []

        connection.execute(
            "INSERT INTO reviews (clip_id, queue, decision) VALUES (?, 'reel', 'keep')",
            (clip_id,),
        )
        connection.commit()
        assert serve.latest_review(connection, clip_id, "reel")["decision"] == "keep"
        assert len(deliver_album.keeps(
            connection, "Desktop Review Contract", None
        )) == 1
    finally:
        connection.close()


def test_schema_and_runtime_share_the_undecided_vocabulary() -> None:
    connection, _ = review_substrate()
    try:
        reviews_ddl = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name = 'reviews'"
        ).fetchone()["sql"]
        assert filmroom.SCHEMA_VERSION == 7
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 7
        assert "undecided" in taxonomy.DECISIONS
        assert "'undecided'" in reviews_ddl
    finally:
        connection.close()


def test_undecided_can_retain_operator_rationale_without_output_membership() -> None:
    connection, clip_id = review_substrate()
    try:
        connection.execute(
            """INSERT INTO reviews (clip_id, queue, decision, rationale)
               VALUES (?, 'reel', 'undecided', 'Needs a steadier ending')""",
            (clip_id,),
        )
        connection.commit()

        latest = serve.latest_review_record(connection, clip_id, "reel")
        assert latest["decision"] == "undecided"
        assert latest["rationale"] == "Needs a steadier ending"
        assert serve.latest_review(connection, clip_id, "reel") is None
        assert deliver_album.keeps(
            connection, "Desktop Review Contract", None
        ) == []
    finally:
        connection.close()
