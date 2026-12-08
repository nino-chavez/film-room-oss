from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import filmroom  # noqa: E402
import make_thumbs  # noqa: E402
import serve  # noqa: E402


def substrate() -> tuple[sqlite3.Connection, int, int]:
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    filmroom.init_db(con)
    source_id = con.execute(
        """INSERT INTO sources (path, mode, duration_s, event_name)
           VALUES ('/tmp/moment-source.mp4', 'per-play', 10, 'Moment test')"""
    ).lastrowid
    clip_id = con.execute(
        """INSERT INTO clips (source_id, label, start_s, end_s, origin, proxy_path)
           VALUES (?, 'MOMENT-001', 0, 10, 'operator-trigger',
                   '/tmp/moment-proxy.mp4')""",
        (source_id,),
    ).lastrowid
    con.commit()
    return con, source_id, clip_id


def test_moment_makes_a_keep_clip_highlight_and_keeps_its_review_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    con, _source_id, clip_id = substrate()
    monkeypatch.setattr(serve, "refresh_poster", lambda *_args: None)
    try:
        con.execute(
            """INSERT INTO reviews (clip_id, queue, decision, rationale,
                                     adjusted_start_s, adjusted_end_s)
               VALUES (?, 'reel', 'keep', ?, ?, ?)""",
            (clip_id, "clean pass", 1.25, 8.75),
        )
        result = serve.record_moment(con, "MOMENT-001", 4.0)
        assert result["decision_changed"] is True
        assert result["review"] == {
            "id": result["review"]["id"], "decision": "pick",
            "rationale": "clean pass", "adjusted_start_s": 1.25,
            "adjusted_end_s": 8.75, "decided_at": result["review"]["decided_at"],
        }
        assert result["review_rationale"] == "clean pass"
        reviews = con.execute(
            """SELECT decision, rationale, adjusted_start_s, adjusted_end_s
               FROM reviews WHERE clip_id = ? AND queue = 'reel' ORDER BY id""",
            (clip_id,),
        ).fetchall()
        assert [tuple(row) for row in reviews] == [
            ("keep", "clean pass", 1.25, 8.75),
            ("pick", "clean pass", 1.25, 8.75),
        ]
        assert con.execute("SELECT COUNT(*) FROM events WHERE type='moment'").fetchone()[0] == 1
    finally:
        con.close()


def test_moment_persists_when_proxy_is_missing() -> None:
    # The moment is the operator's editorial record; a missing proxy (Library
    # "Media unavailable") must not lose it. No monkeypatch: the substrate's
    # proxy path does not exist, so refresh_poster really fails.
    con, _source_id, clip_id = substrate()
    try:
        con.execute(
            "INSERT INTO reviews (clip_id, queue, decision) VALUES (?, 'reel', 'pick')",
            (clip_id,),
        )
        result = serve.record_moment(con, "MOMENT-001", 4.0)
        assert result["decision_changed"] is False
        assert result["moment"]["poster"] == "unavailable"
        assert con.execute(
            "SELECT COUNT(*) FROM reviews WHERE clip_id = ? AND queue = 'reel'", (clip_id,)
        ).fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM events WHERE type='moment'").fetchone()[0] == 1
        con.execute("UPDATE clips SET proxy_path = NULL WHERE id = ?", (clip_id,))
        result = serve.record_moment(con, "MOMENT-001", 5.0)
        assert result["decision_changed"] is False
        assert result["moment"]["poster"] == "unavailable"
        assert con.execute(
            "SELECT COUNT(*) FROM reviews WHERE clip_id = ? AND queue = 'reel'", (clip_id,)
        ).fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM events WHERE type='moment'").fetchone()[0] == 2
    finally:
        con.close()


def test_latest_moment_wins_before_historical_apex(monkeypatch: pytest.MonkeyPatch) -> None:
    con, source_id, clip_id = substrate()
    try:
        con.executemany(
            """INSERT INTO events (source_id, clip_id, type, start_s, provenance)
               VALUES (?, ?, 'apex', ?, 'historical')""",
            [(source_id, clip_id, 2.0), (source_id, clip_id, 7.0)],
        )
        con.executemany(
            """INSERT INTO events (source_id, clip_id, type, start_s, end_s, provenance)
               VALUES (?, ?, 'moment', ?, ?, 'operator')""",
            [(source_id, clip_id, 3.0, 3.0), (source_id, clip_id, 6.0, 6.0)],
        )
        con.commit()
        start, end, anchor = filmroom.resolve_window(con, clip_id)
        assert anchor == 6.0
        assert (start, end) == (4.0, 8.5)
    finally:
        con.close()


def test_historical_analysis_no_longer_shapes_the_window() -> None:
    # Decision 0070: the moment replaces the apex anchor. Historical apex,
    # play-end, and celebration rows stay as history and change nothing.
    con, source_id, clip_id = substrate()
    try:
        con.executemany(
            """INSERT INTO events (source_id, clip_id, type, start_s, end_s, provenance)
               VALUES (?, ?, ?, ?, ?, 'historical')""",
            [(source_id, clip_id, "apex", 7.0, None),
             (source_id, clip_id, "play_end", 8.0, None),
             (source_id, clip_id, "post_window", 8.0, 9.5)],
        )
        con.execute(
            """INSERT INTO features (clip_id, name, value, provenance)
               VALUES (?, 'celebration_energy', 1.0, 'historical')""",
            (clip_id,),
        )
        con.commit()
        assert filmroom.resolve_window(con, clip_id) == (0.0, 10.0, None)
        _add_moment(con, source_id, clip_id, 3.0)
        con.commit()
        assert filmroom.resolve_window(con, clip_id) == (1.0, 5.5, 3.0)
    finally:
        con.close()


def test_poster_fallback_uses_twenty_percent_of_proxy_duration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    con, source_id, clip_id = substrate()
    proxy = tmp_path / "MOMENT-001.mp4"
    proxy.touch()
    try:
        con.execute(
            "UPDATE clips SET proxy_path = ? WHERE id = ?",
            (filmroom.stored_path(proxy), clip_id),
        )
        con.commit()
        monkeypatch.setattr(make_thumbs, "ffprobe", lambda _path: {"duration_s": 10.0})
        assert make_thumbs.poster_time(con, proxy) == 2.0
        # Trimmed: 20% into the clip as decided, never outside it.
        _set_trim(con, clip_id, 5.0, 8.0)
        con.commit()
        assert make_thumbs.poster_time(con, proxy) == pytest.approx(5.6)
    finally:
        con.close()


def test_moment_outside_the_current_trim_is_refused() -> None:
    # The reel only honours moments inside the trim (resolve_window), so the
    # endpoint must refuse what the reel would ignore, or the UI shows a mark
    # that never renders.
    con, _source_id, clip_id = substrate()
    try:
        con.execute(
            "INSERT INTO reviews (clip_id, queue, decision) VALUES (?, 'reel', 'keep')",
            (clip_id,),
        )
        con.execute(
            "INSERT INTO clip_adjustments (clip_id, trim_start_s, trim_end_s) VALUES (?, 3.0, 8.0)",
            (clip_id,),
        )
        with pytest.raises(serve.MomentError, match="current trim") as error:
            serve.record_moment(con, "MOMENT-001", 9.0)
        assert error.value.status == 409
        assert con.execute(
            "SELECT COUNT(*) FROM reviews WHERE clip_id = ? AND queue = 'reel'", (clip_id,)
        ).fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM events WHERE type='moment'").fetchone()[0] == 0
    finally:
        con.close()


def test_v6_install_gets_a_recovery_copy_before_the_moment_rebuild(tmp_path: Path) -> None:
    # A v6 install already has match_boundary but not moment. Before this
    # test, _migration_required looked for match_boundary, so open_database
    # took no backup while init_db rebuilt events to add moment: the
    # operator's real events table would have been rebuilt with no recovery
    # copy. Build that exact v6 shape from the current schema, then open it.
    schema = (ROOT / "pipeline/schema.sql").read_text(encoding="utf-8")
    v6 = (schema
          .replace("'match_boundary', 'moment'", "'match_boundary'")
          .replace(f"PRAGMA user_version = {filmroom.SCHEMA_VERSION};", "PRAGMA user_version = 6;"))
    assert v6 != schema
    db = tmp_path / "data/filmroom.db"
    db.parent.mkdir(parents=True)
    seed = sqlite3.connect(db)
    seed.executescript(v6)
    source_id = seed.execute(
        "INSERT INTO sources (path, mode, duration_s, event_name) VALUES ('/tmp/v6.mp4', 'per-play', 10, 'v6')"
    ).lastrowid
    clip_id = seed.execute(
        "INSERT INTO clips (source_id, label, start_s, end_s, origin) VALUES (?, 'V6-001', 0, 10, 'operator-trigger')",
        (source_id,),
    ).lastrowid
    seed.execute(
        "INSERT INTO events (source_id, clip_id, type, start_s, provenance) VALUES (?, ?, 'apex', 2.0, 'historical')",
        (source_id, clip_id),
    )
    seed.commit()
    seed.close()

    con = filmroom.open_database(db)
    try:
        assert con.execute("PRAGMA user_version").fetchone()[0] == filmroom.SCHEMA_VERSION == 7
        assert "'moment'" in con.execute(
            "SELECT sql FROM sqlite_master WHERE name='events'").fetchone()[0]
        assert con.execute("SELECT COUNT(*) FROM events WHERE type='apex'").fetchone()[0] == 1
    finally:
        con.close()
    backups = sorted((db.parent / "recovery").glob("pre-migration-v6-*.db"))
    assert len(backups) == 1, backups
    # The product's own rollback accepts it, because 6 is older than 7.
    filmroom.restore_pre_migration_database(db, backups[0])
    restored = sqlite3.connect(db)
    try:
        assert restored.execute("PRAGMA user_version").fetchone()[0] == 6
        assert "'moment'" not in restored.execute(
            "SELECT sql FROM sqlite_master WHERE name='events'").fetchone()[0]
    finally:
        restored.close()


def test_init_db_keeps_the_events_index_when_it_rebuilds_the_table(tmp_path: Path) -> None:
    # The jpo fixture predates the moment type, so init_db rebuilds events.
    # A renamed table carries its index along; the rebuild must recreate it
    # in the same init, not leave 13k rows unindexed until the next launch.
    fixture = ROOT / "tests/golden/fixtures/filmroom-jpo.db"
    db = tmp_path / "jpo.db"
    db.write_bytes(fixture.read_bytes())
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    try:
        assert "'moment'" not in con.execute(
            "SELECT sql FROM sqlite_master WHERE name='events'").fetchone()["sql"]
        filmroom.init_db(con)
        con.commit()
        names = {r["name"] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='events'")}
        assert "idx_events_source_type" in names, names
    finally:
        con.close()


def _set_trim(con: sqlite3.Connection, clip_id: int, start: float, end: float) -> None:
    con.execute(
        """INSERT INTO clip_adjustments (clip_id, trim_start_s, trim_end_s)
           VALUES (?, ?, ?) ON CONFLICT(clip_id) DO UPDATE SET
           trim_start_s=excluded.trim_start_s, trim_end_s=excluded.trim_end_s""",
        (clip_id, start, end),
    )


def _add_moment(con: sqlite3.Connection, source_id: int, clip_id: int, at: float) -> None:
    con.execute(
        """INSERT INTO events (source_id, clip_id, type, start_s, end_s, provenance)
           VALUES (?, ?, 'moment', ?, ?, 'operator')""",
        (source_id, clip_id, at, at),
    )


@pytest.mark.parametrize("moments,trim,expected", [
    ([6.0, 4.0], (5.0, 8.0), 6.0),   # the adversarial case: latest (4) is outside the trim
    ([4.0], (5.0, 8.0), None),       # the only moment is outside the trim
    ([4.0, 6.0], (5.0, 8.0), 6.0),   # latest is inside
    ([6.0, 7.0], (0.0, 10.0), 7.0),  # untrimmed: plain latest wins
])
def test_mark_then_trim_reel_and_poster_agree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                              moments, trim, expected) -> None:
    # Moments marked first, trim saved after. The reel window, the poster, and
    # the rule the Inspect marker mirrors must all pick the same moment. The
    # substrate also carries historical apexes inserted out of time order
    # (7 then 2): they once sent the poster and the reel to different instants
    # when the trim excluded every moment.
    con, source_id, clip_id = substrate()
    proxy = tmp_path / "MOMENT-001.mp4"
    proxy.touch()
    try:
        con.execute("UPDATE clips SET proxy_path = ? WHERE id = ?",
                    (filmroom.stored_path(proxy), clip_id))
        con.executemany(
            """INSERT INTO events (source_id, clip_id, type, start_s, provenance)
               VALUES (?, ?, 'apex', ?, 'historical')""",
            [(source_id, clip_id, 7.0), (source_id, clip_id, 2.0)],
        )
        for at in moments:
            _add_moment(con, source_id, clip_id, at)
        _set_trim(con, clip_id, *trim)
        con.commit()
        assert filmroom.current_moment(con, clip_id) == expected
        anchor = filmroom.resolve_window(con, clip_id)[2]
        monkeypatch.setattr(make_thumbs, "ffprobe", lambda _path: {"duration_s": 10.0})
        poster = make_thumbs.poster_time(con, proxy)
        if expected is None:
            assert anchor is None
            # 20% into the trim; the historical apexes choose nothing
            assert poster == pytest.approx(trim[0] + (trim[1] - trim[0]) * 0.20)
        else:
            assert anchor == expected
            assert poster == pytest.approx(expected)  # clip starts at 0
    finally:
        con.close()


def test_inspect_marker_applies_the_trim_rule() -> None:
    # The timeline marker is drawn in app.html; it must filter by the trim the
    # same way filmroom.current_moment does, or the UI shows a moment the reel
    # ignores.
    app = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    assert "event.start_s > value.trim_start_s && event.start_s < value.trim_end_s" in app
    assert "const moment = currentMomentOf(clip);" in app


def test_inspect_refuses_a_while_the_trim_is_unsaved_and_states_any_moment() -> None:
    # Adversarial re-review finding 11: with saved bounds 0-10 and an unsaved
    # draft of 5-8, A at 4 was accepted by the server (saved trim) and then
    # hidden by the marker (draft trim). A now waits for the trim to be saved.
    app = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    record = app[app.index("async function recordMoment()"):]
    record = record[:record.index("\n  }\n")]
    assert "if (trimUnsaved(clip)) {" in record
    assert "Save or reset the trim before marking the moment." in record
    # Only the trim counts: a colour-only edit must not block A.
    helper = app[app.index("const trimUnsaved = clip =>"):]
    helper = helper[:helper.index("\n  };")]
    assert "trim_start_s" in helper and "trim_end_s" in helper
    assert "exposure" not in helper and "saturation" not in helper
    # The Moment line reports an existing moment before any decision rule, so
    # it cannot say "not marked" while the timeline shows the marker.
    line = app[app.index("function renderMomentLine(clip)"):]
    line = line[:line.index("\n  }\n")]
    assert line.index("if (moment)") < line.index("currentDecision(clip) !== 'pick'")


def test_v6_number_with_moment_already_in_events_still_gets_a_recovery_copy(tmp_path: Path) -> None:
    # The pre-fix candidate rebuilt events (adding moment) but left
    # user_version at 6 and took no backup. Opening such a library must still
    # take a recovery copy before advancing to 7.
    schema = (ROOT / "pipeline/schema.sql").read_text(encoding="utf-8")
    v6_with_moment = schema.replace(
        f"PRAGMA user_version = {filmroom.SCHEMA_VERSION};", "PRAGMA user_version = 6;")
    db = tmp_path / "data/filmroom.db"
    db.parent.mkdir(parents=True)
    seed = sqlite3.connect(db)
    seed.executescript(v6_with_moment)
    seed.commit()
    seed.close()
    con = filmroom.open_database(db)
    try:
        assert con.execute("PRAGMA user_version").fetchone()[0] == 7
    finally:
        con.close()
    assert len(list((db.parent / "recovery").glob("pre-migration-v6-*.db"))) == 1


def test_rebuild_refuses_objects_schema_sql_does_not_define(tmp_path: Path) -> None:
    schema = (ROOT / "pipeline/schema.sql").read_text(encoding="utf-8")
    v6 = (schema
          .replace("'match_boundary', 'moment'", "'match_boundary'")
          .replace(f"PRAGMA user_version = {filmroom.SCHEMA_VERSION};", "PRAGMA user_version = 6;"))
    db = tmp_path / "data/filmroom.db"
    db.parent.mkdir(parents=True)
    seed = sqlite3.connect(db)
    seed.executescript(v6)
    seed.execute("CREATE INDEX local_events_payload ON events(payload)")
    seed.commit()
    seed.close()
    with pytest.raises(filmroom.MigrationError, match="local_events_payload"):
        filmroom.open_database(db)
    after = sqlite3.connect(db)
    try:
        assert after.execute("PRAGMA user_version").fetchone()[0] == 6
        assert "'moment'" not in after.execute(
            "SELECT sql FROM sqlite_master WHERE name='events'").fetchone()[0]
        assert after.execute(
            "SELECT 1 FROM sqlite_master WHERE name='local_events_payload'").fetchone()
    finally:
        after.close()
    assert len(list((db.parent / "recovery").glob("pre-migration-v6-*.db"))) == 1



@pytest.mark.parametrize("ddl,name", [
    # same name as the canonical index, different definition: once silently
    # replaced by schema.sql's version
    ("DROP INDEX idx_events_source_type; "
     "CREATE INDEX idx_events_source_type ON events(payload)", "idx_events_source_type"),
    ("CREATE TRIGGER local_events_guard AFTER INSERT ON events BEGIN SELECT 1; END",
     "local_events_guard"),
])
def test_rebuild_refuses_same_name_or_unknown_objects(tmp_path: Path, ddl: str, name: str) -> None:
    schema = (ROOT / "pipeline/schema.sql").read_text(encoding="utf-8")
    v6 = (schema
          .replace("'match_boundary', 'moment'", "'match_boundary'")
          .replace(f"PRAGMA user_version = {filmroom.SCHEMA_VERSION};", "PRAGMA user_version = 6;"))
    db = tmp_path / "data/filmroom.db"
    db.parent.mkdir(parents=True)
    seed = sqlite3.connect(db)
    seed.executescript(v6)
    seed.executescript(ddl)
    seed.commit()
    before = seed.execute("SELECT sql FROM sqlite_master WHERE name = ?", (name,)).fetchone()[0]
    seed.close()
    with pytest.raises(filmroom.MigrationError, match=name):
        filmroom.open_database(db)
    after = sqlite3.connect(db)
    try:
        assert after.execute("PRAGMA user_version").fetchone()[0] == 6
        assert after.execute(
            "SELECT sql FROM sqlite_master WHERE name = ?", (name,)).fetchone()[0] == before
    finally:
        after.close()
    assert len(list((db.parent / "recovery").glob("pre-migration-v6-*.db"))) == 1

def test_practice_sample_writes_no_analysis_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not (ROOT / "pipeline/sample/film-room-sample.mp4").is_file():
        pytest.skip("sample clip not present in this checkout")
    monkeypatch.setattr(serve, "DATA_DIR", tmp_path)
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    filmroom.init_db(con)
    try:
        serve.install_sample(con)
        clip_id = con.execute("SELECT id FROM clips WHERE label='SAMPLE-001'").fetchone()["id"]
        assert con.execute("SELECT COUNT(*) FROM features WHERE clip_id=?", (clip_id,)).fetchone()[0] == 0
        assert con.execute(
            "SELECT COUNT(*) FROM analysis_identities WHERE clip_id=?", (clip_id,)).fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM events WHERE clip_id=?", (clip_id,)).fetchone()[0] == 0
    finally:
        con.close()


def test_manifest_free_render_follows_capture_order_not_rank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Decision 0070: the retired analysis rank orders nothing. Two Highlight
    # clips whose historical ranks invert their capture order must render in
    # capture order when no job manifest fixes the order.
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    filmroom.init_db(con)
    try:
        for label, captured, rank in (("EARLY-CAPTURE", "2026-09-01T10:00:00", 2.0),
                                      ("LATE-CAPTURE", "2026-09-01T11:00:00", 1.0)):
            source_id = con.execute(
                """INSERT INTO sources (path, mode, duration_s, event_name, captured_at)
                   VALUES (?, 'per-play', 10, 'Order test', ?)""",
                (f"/tmp/{label}.mp4", captured),
            ).lastrowid
            clip_id = con.execute(
                """INSERT INTO clips (source_id, label, start_s, end_s, origin)
                   VALUES (?, ?, 0, 10, 'operator-trigger')""",
                (source_id, label),
            ).lastrowid
            con.execute(
                """INSERT INTO features (clip_id, name, value, provenance)
                   VALUES (?, 'rank', ?, 'historical')""",
                (clip_id, rank),
            )
            con.execute(
                "INSERT INTO reviews (clip_id, queue, decision) VALUES (?, 'reel', 'pick')",
                (clip_id,),
            )
        con.commit()
        monkeypatch.setattr(filmroom.subprocess, "run", lambda *_args, **_kwargs: None)
        monkeypatch.setattr(filmroom, "ffprobe", lambda _path: {
            "width": 1080, "height": 1920, "duration_s": 5.0, "fps": 30})
        filmroom.render_reel(con, tmp_path, 4.0, "apex", event="Order test")
        sidecar = json.loads((tmp_path / "Order test" / "reel.json").read_text())
        assert [clip["label"] for clip in sidecar["clips"]] == ["EARLY-CAPTURE", "LATE-CAPTURE"]
    finally:
        con.close()


def test_a_waits_for_a_pending_rationale_save_before_promoting() -> None:
    # Option (a): A can save a Highlight decision. A rationale save already in
    # flight carries the old decision and, landing second, would restore it.
    # performDecision awaits that save; A must too, and must not interleave
    # with a decision save in progress.
    app = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    record = app[app.index("async function recordMoment()"):]
    record = record[:record.index("\n  }\n")]
    assert "reviewActionPending) return;" in record
    wait = record.index("if (clip._rationaleSavePromise) await clip._rationaleSavePromise;")
    assert wait < record.index("const previousReview = clip.review")
    assert wait < record.index("fetch('/api/moment'")


def test_decisions_on_the_open_clip_keep_the_playhead() -> None:
    # Round-two captures showed A's promotion and same-clip undo reloading the
    # player, which sent the playhead back to 0:00 right after the operator
    # placed it. Redraws for the clip already in the player skip the reload.
    app = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    body = app[app.index("function renderInspect({reloadMedia = true} = {})"):]
    body = body[:body.index("\n  }\n")]
    assert body.index("if (!reloadMedia) return;") < body.index("inspectVideo.load();")
    record = app[app.index("async function recordMoment()"):]
    record = record[:record.index("\n  }\n")]
    assert "renderInspect({reloadMedia: false});" in record
    assert "renderInspect({reloadMedia: !sameClip});" in app
