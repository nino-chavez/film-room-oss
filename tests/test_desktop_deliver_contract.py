from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import filmroom  # noqa: E402
import jobs  # noqa: E402
import serve  # noqa: E402


def deliver_substrate(tmp_path: Path) -> tuple[Path, sqlite3.Connection, dict[str, int]]:
    """A disposable, event-scoped Review substrate for Deliver contracts."""
    db_path = tmp_path / "filmroom.db"
    con = filmroom.connect(db_path)
    filmroom.init_db(con)
    source_id = con.execute(
        """INSERT INTO sources (path, content_hash, mode, duration_s, event_name)
           VALUES (?, ?, 'per-play', 12, 'Deliver Contract Event')""",
        (str(tmp_path / "source.mp4"), "deliver-contract-source"),
    ).lastrowid
    ids = {}
    for label, decision in (("KEEP-002", "keep"), ("PICK-001", "pick"),
                            ("REJECT-003", "reject"), ("WAIT-004", "undecided")):
        clip_id = con.execute(
            """INSERT INTO clips (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, ?, 0, 12, 'operator-trigger', ?)""",
            (source_id, label, str(tmp_path / f"{label}.mp4")),
        ).lastrowid
        con.execute(
            "INSERT INTO reviews (clip_id, queue, decision, rationale) VALUES (?, 'reel', ?, ?)",
            (clip_id, decision, f"{label} rationale"),
        )
        ids[label] = clip_id
    con.commit()
    return db_path, con, ids


def test_desktop_deliver_shell_has_exact_five_output_ia_and_no_old_peer_controls() -> None:
    html = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    script = (ROOT / "pipeline/deliver-v2.js").read_text(encoding="utf-8")

    for asset in ('href="/deliver-v2.css"', 'src="/deliver-v2.js"'):
        assert asset in html
    for output in ("reviewed", "highlights", "report", "captions", "files"):
        assert f"{output}: {{" in script
    for title in ("Reviewed clips", "Highlight reel", "Event report", "Caption drafts", "Generated files"):
        assert title in script
    assert "deliver2-output-rail" in html
    assert "deliver2-manifest-panel" in html
    assert "deliver2-utility-panel" in html

    # Decision 0045 removes these from the active Deliver composition, without
    # authorizing deletion of their substrate elsewhere in the product.
    publish = html[html.index('<section id="publish"'):html.index('<section id="handoff"')]
    for old_peer in ("archive", "gallery", "workbench", "disk release", "policy"):
        assert old_peer not in publish.lower()


def test_schema_v4_persists_output_exclusions_without_rewriting_review(tmp_path: Path) -> None:
    _, con, ids = deliver_substrate(tmp_path)
    try:
        assert filmroom.SCHEMA_VERSION == 7
        assert con.execute("PRAGMA user_version").fetchone()[0] == 7
        ddl = con.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'output_exclusions'"
        ).fetchone()["sql"]
        assert "event_name" in ddl and "output_type" in ddl and "clip_id" in ddl

        before = [dict(row) for row in con.execute(
            "SELECT decision, rationale FROM reviews WHERE clip_id = ?", (ids["PICK-001"],)
        )]
        con.execute(
            """INSERT INTO output_exclusions (event_name, output_type, clip_id)
               VALUES ('Deliver Contract Event', 'reviewed', ?)""",
            (ids["PICK-001"],),
        )
        con.commit()

        persisted = con.execute(
            "SELECT output_type, clip_id FROM output_exclusions WHERE event_name = ?",
            ("Deliver Contract Event",),
        ).fetchone()
        assert dict(persisted) == {"output_type": "reviewed", "clip_id": ids["PICK-001"]}
        assert [dict(row) for row in con.execute(
            "SELECT decision, rationale FROM reviews WHERE clip_id = ?", (ids["PICK-001"],)
        )] == before
        assert con.execute(
            "SELECT COUNT(*) FROM output_exclusions WHERE output_type = 'highlights'"
        ).fetchone()[0] == 0
    finally:
        con.close()


def test_job_manifest_snapshots_exact_event_membership_and_explicit_order(tmp_path: Path) -> None:
    db_path, con, _ = deliver_substrate(tmp_path)
    try:
        args = {
            "event": "Deliver Contract Event",
            "labels": ["PICK-001", "KEEP-002"],
            "delivery_name": "Contract reviewed clips",
        }
        assert jobs._snapshot_output_manifest(args, db_path, "reviewed") == []
        snapshot = json.loads(json.dumps(args["manifest"]))  # immutable job payload shape
        assert snapshot["output_type"] == "reviewed"
        assert snapshot["order"] == ["PICK-001", "KEEP-002"]
        assert [clip["label"] for clip in snapshot["clips"]] == ["PICK-001", "KEEP-002"]
        assert all(clip["decision_revision"]["decision"] in {"keep", "pick"}
                   for clip in snapshot["clips"])
        assert snapshot["renderer"]

        # Later Review work affects a later manifest, never this captured input.
        con.execute(
            "INSERT INTO reviews (clip_id, queue, decision) VALUES (?, 'reel', 'reject')",
            (snapshot["clips"][0]["clip_id"],),
        )
        con.commit()
        assert snapshot["order"] == ["PICK-001", "KEEP-002"]
        assert snapshot["clips"][0]["decision_revision"]["decision"] == "pick"

        stale_args = {"event": "Deliver Contract Event", "labels": ["PICK-001"]}
        assert jobs._snapshot_output_manifest(stale_args, db_path, "reviewed") == [
            "output manifest no longer matches saved Review decisions: PICK-001"
        ]

        con.execute(
            """INSERT INTO output_exclusions (event_name, output_type, clip_id)
               VALUES ('Deliver Contract Event', 'reviewed', ?)""",
            (snapshot["clips"][1]["clip_id"],),
        )
        con.commit()
        excluded_args = {"event": "Deliver Contract Event", "labels": ["KEEP-002"]}
        assert jobs._snapshot_output_manifest(excluded_args, db_path, "reviewed") == [
            "output manifest includes saved exclusions: KEEP-002"
        ]
    finally:
        con.close()


def test_generated_files_require_both_completed_record_and_local_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path, con, _ = deliver_substrate(tmp_path)
    data_dir = tmp_path / "data"
    monkeypatch.setattr(serve, "DATA_DIR", data_dir)
    monkeypatch.setattr(serve, "RENDER_DIR", data_dir / "renders")
    monkeypatch.setattr(serve, "APP_ROOT", tmp_path)
    try:
        con.executescript(jobs.JOBS_SCHEMA)
        report = data_dir / "reports" / "Deliver Contract Event.html"
        report.parent.mkdir(parents=True)
        report.write_text("<html>local report</html>", encoding="utf-8")

        # A file alone is not a generated artifact.
        assert serve.deliver_state(con, "Deliver Contract Event")["artifacts"] == []
        con.execute(
            """INSERT INTO jobs (type, event, args, status, finished_at)
               VALUES ('delivery_report', 'Deliver Contract Event', ?, 'done', datetime('now'))""",
            (
                json.dumps(
                    {
                        "title": "Contract report",
                        "report_manifest": {
                            "version": 1,
                            "output_type": "report",
                            "event": "Deliver Contract Event",
                        },
                    }
                ),
            ),
        )
        con.commit()
        # A recorded job plus its HTML is still incomplete without provenance.
        assert serve.deliver_state(con, "Deliver Contract Event")["artifacts"] == []
        sidecar = report.with_suffix(".json")
        sidecar.write_text(
            json.dumps(
                {
                    "artifact": report.name,
                    "event": "Deliver Contract Event",
                    "job_manifest": {
                        "version": 1,
                        "output_type": "report",
                        "event": "Deliver Contract Event",
                    },
                }
            ),
            encoding="utf-8",
        )
        artifacts = serve.deliver_state(con, "Deliver Contract Event")["artifacts"]
        assert len(artifacts) == 1
        artifact = artifacts[0]
        assert artifact["id"] == "report"
        assert artifact["kind"] == "HTML"
        assert artifact["name"] == "Contract report"
        assert artifact["count"] == 1
        assert artifact["size_bytes"] == report.stat().st_size + sidecar.stat().st_size
        assert artifact["sidecar"] is True
        assert artifact["reveal"] == "report"
        assert artifact["completed_at"]
        assert artifact["url"].endswith("reports/Deliver%20Contract%20Event.html")
    finally:
        con.close()


def test_deliver_jobs_snapshot_report_facts_and_reject_duplicate_activation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path, con, _ = deliver_substrate(tmp_path)

    class DormantThread:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def start(self) -> None:
            pass

    monkeypatch.setattr(jobs.threading, "Thread", DormantThread)
    first: dict = {}
    try:
        first = jobs.launch(
            db_path,
            "delivery_report",
            {"event": "Deliver Contract Event", "title": "Contract report"},
        )
        assert first.get("id")
        stored = json.loads(con.execute(
            "SELECT args FROM jobs WHERE id = ?", (first["id"],)
        ).fetchone()["args"])
        manifest = stored["report_manifest"]
        assert manifest["output_type"] == "report"
        assert manifest["event"] == "Deliver Contract Event"
        assert manifest["renderer"]
        assert manifest["facts"]["clips"] == 4
        assert manifest["facts"]["reviewed"] == 4

        duplicate = jobs.launch(
            db_path,
            "delivery_report",
            {"event": "Deliver Contract Event", "title": "Second report"},
        )
        assert duplicate["preconditions"] == [
            f"delivery_report job #{first['id']} is already active for "
            "'Deliver Contract Event'"
        ]
        assert con.execute(
            """SELECT COUNT(*) FROM jobs
               WHERE type = 'delivery_report' AND event = 'Deliver Contract Event'"""
        ).fetchone()[0] == 1
    finally:
        if first.get("id"):
            jobs._starting.discard(first["id"])
        con.close()


def test_static_routes_and_responsive_keyboard_contracts_remain_source_bound() -> None:
    server = (ROOT / "pipeline/serve.py").read_text(encoding="utf-8")
    script = (ROOT / "pipeline/deliver-v2.js").read_text(encoding="utf-8")
    css = (ROOT / "pipeline/deliver-v2.css").read_text(encoding="utf-8")
    html = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")

    assert 'path == "/deliver-v2.css"' in server
    assert 'path == "/deliver-v2.js"' in server
    assert 'path == "/api/deliver/state"' in server
    assert 'path.split("?")[0] == "/api/deliver/exclusions"' in server
    for source_contract in (
        'event.key === "?" && !editable',
        'event.key === "Escape"',
        'event.metaKey || event.ctrlKey',
        'event.key === "Enter" && !editable',
        '"ArrowUp", "ArrowDown"',
        'event.key === " "',
        '"ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"',
    ):
        assert source_contract in script
    assert "Editable fields and native controls own their keystrokes" not in script
    assert "Keep, Highlight, Reject, rationale, trim, and correction remain Review actions." in html
    assert "@media (max-width: 900px)" in css
    assert "overflow-x: auto" in css
    assert "#publish #chain.deliver2-layout" in css
    assert "height: clamp(510px, calc(100dvh - 224px), 760px)" in css
    assert "height: clamp(480px, 70dvh, 620px)" in css
    assert 'grid-template-areas:\n      "rail"\n      "manifest"\n      "utility"' in css
    assert "object-fit: contain" in css


def test_deliver_state_language_and_recovery_stay_output_specific() -> None:
    script = (ROOT / "pipeline/deliver-v2.js").read_text(encoding="utf-8")

    for consequence in (
        "this reviewed-clips manifest",
        "this reel manifest",
        "the report's reviewed work",
        "not eligible for caption drafts",
        "Recorded generated-file history is unchanged",
    ):
        assert consequence in script
    assert "Generate this reviewed manifest" not in script
    assert 'countLabel(candidates.length, "clip")' in script
    assert 'countLabel(model.artifacts.length, "artifact")' in script
    assert 'window.filmRoomOpenSettings("identity")' in script
    assert 'window.location.href = "/setup?mode=window&from=deliver&section=identity"' in script
    assert '<a href="/setup?return=deliver">Set delivery identity</a>' not in script
    assert "No recorded local output is available to reveal." in script
