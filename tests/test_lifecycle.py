#!/usr/bin/env python3
"""Backup/restore/exit contracts against disposable app-data profiles."""

from __future__ import annotations

import http.client
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from unittest import mock
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import lifecycle  # noqa: E402
from seed_visual_state import seed  # noqa: E402


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(port: int, method: str, path: str, body: bytes | None = None,
            headers: dict[str, str] | None = None):
    con = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    con.request(method, path, body=body, headers=headers or {})
    response = con.getresponse()
    payload = response.read()
    out_headers = dict(response.getheaders())
    status = response.status
    con.close()
    return status, payload, out_headers


def wait_ready(port: int, process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"lifecycle server exited {process.returncode}")
        try:
            if request(port, "GET", "/api/lifecycle")[0] == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("lifecycle server did not become ready")


def api_contract() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-lifecycle-api-") as td:
        root = Path(td)
        app_root = root / "Application Support" / "com.filmroom.shell"
        config = app_root / "config"
        db = app_root / "filmroom.db"
        source = root / "source"
        finished = root / "finished"
        source.mkdir()
        finished.mkdir()
        (source / "C0001.MP4").write_bytes(b"source sentinel")
        config.mkdir(parents=True)
        (config / "operator.json").write_text(json.dumps({
            "archive_mount_base": str(source),
            "workbench_dest": str(finished),
            "raw_globs": ["C*.MP4"],
        }))
        seed(db, root)
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(config),
            "FILMROOM_PROFILE": "release",
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        process = subprocess.Popen(
            [sys.executable, "-B", str(ROOT / "pipeline" / "serve.py"),
             "--port", str(port), "--db", str(db)],
            cwd=ROOT / "pipeline", env=env, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, text=True,
        )
        try:
            wait_ready(port, process)
            status, payload, _ = request(port, "GET", "/api/lifecycle")
            doc = json.loads(payload)
            assert status == 200 and doc["restore"]["confirmation"] == "RESTORE"
            assert doc["exit"]["confirmation"] == "DELETE LOCAL CUTTING BOARD DATA"
            assert doc["exit"]["package_destination"] == str(finished)
            assert doc["remove_event"]["confirmation_prefix"] == "REMOVE EVENT "
            assert any(event["event_name"] == "Audit Event"
                       for event in doc["remove_event"]["events"])

            status, backup, headers = request(port, "GET", "/api/backup")
            assert status == 200 and headers["Content-Type"] == "application/zip"
            lifecycle.validate_backup(backup)
            assert request(port, "POST", "/api/restore", backup, {
                "Content-Type": "application/zip",
            })[0] == 400
            status, payload, _ = request(port, "POST", "/api/restore", backup, {
                "Content-Type": "application/zip",
                "X-Film-Room-Confirmation": "RESTORE",
            })
            restored = json.loads(payload)
            assert status == 200 and Path(restored["rollback_backup"]).is_file()

            wrong_event_removal = json.dumps({
                "event": "Audit Event", "confirmation": "remove"
            }).encode()
            assert request(
                port, "POST", "/api/lifecycle/remove-event", wrong_event_removal
            )[0] == 400
            exact_event_removal = json.dumps({
                "event": "Audit Event",
                "confirmation": "REMOVE EVENT Audit Event",
            }).encode()
            status, payload, _ = request(
                port, "POST", "/api/lifecycle/remove-event", exact_event_removal
            )
            event_removed = json.loads(payload)
            assert status == 200 and event_removed["removed"]["clips"] == 5
            assert Path(event_removed["recovery_backup"]).is_file()
            status, payload, _ = request(port, "GET", "/api/lifecycle")
            assert status == 200
            assert all(event["event_name"] != "Audit Event"
                       for event in json.loads(payload)["remove_event"]["events"])

            wrong = json.dumps({"confirmation": "delete"}).encode()
            assert request(port, "POST", "/api/exit", wrong)[0] == 400
            exact = json.dumps({
                "confirmation": "DELETE LOCAL CUTTING BOARD DATA"
            }).encode()
            status, payload, _ = request(port, "POST", "/api/exit", exact)
            exited = json.loads(payload)
            assert status == 200 and Path(exited["exit_package"]).is_file()
            assert not db.exists() and not config.exists()
            assert (source / "C0001.MP4").read_bytes() == b"source sentinel"
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def event_removal_contract() -> None:
    """One event can leave the Library without touching its local media."""
    with tempfile.TemporaryDirectory(prefix="filmroom-event-removal-") as td:
        root = Path(td)
        app_root = root / "Application Support" / "com.filmroom.shell"
        data_dir = app_root / "data"
        config_dir = app_root / "config"
        db = app_root / "filmroom.db"
        operator = config_dir / "operator.json"
        brand = config_dir / "brand-assets.json"
        source_dir = root / "operator-source"
        finished = root / "operator-finished"
        source_dir.mkdir()
        finished.mkdir()
        source_file = source_dir / "AUDIT-CARD.MP4"
        source_file.write_bytes(b"event source sentinel")
        config_dir.mkdir(parents=True)
        operator.write_text(json.dumps({
            "archive_mount_base": str(source_dir),
            "workbench_dest": str(finished),
            "raw_globs": ["C*.MP4"],
        }))
        brand.write_text(json.dumps({"watermark_vertical": ""}))
        seed(db, root)

        con = sqlite3.connect(db)
        try:
            con.execute("PRAGMA foreign_keys=ON")
            source_id = con.execute(
                """INSERT INTO sources (path, content_hash, mode, duration_s, event_name)
                   VALUES (?, ?, 'per-play', 12, 'Keep Event')""",
                (str(source_dir / "KEEP.MP4"), "keep-event-source"),
            ).lastrowid
            keep_clip = con.execute(
                """INSERT INTO clips (source_id, label, start_s, end_s, origin)
                   VALUES (?, 'KEEP-01', 0, 12, 'operator-trigger')""",
                (source_id,),
            ).lastrowid
            con.execute(
                "INSERT INTO reviews (clip_id, queue, decision) VALUES (?, 'reel', 'keep')",
                (keep_clip,),
            )
            audit_clip = con.execute(
                "SELECT id FROM clips WHERE label = 'AUDIT-KEEP'"
            ).fetchone()[0]
            team_id = con.execute(
                "INSERT INTO teams (name, jersey_desc) VALUES ('Audit Team', 'blue')"
            ).lastrowid
            con.execute("INSERT INTO clip_teams (clip_id, team_id) VALUES (?, ?)",
                        (audit_clip, team_id))
            con.execute(
                """INSERT INTO team_sightings
                   (clip_id, team_color, provenance, resolved_team_id)
                   VALUES (?, 'blue', 'event-removal-test', ?)""",
                (audit_clip, team_id),
            )
            con.execute(
                "INSERT INTO clip_adjustments (clip_id) VALUES (?)", (audit_clip,)
            )
            con.execute(
                "INSERT INTO captions (clip_id, platform, text) VALUES (?, 'instagram', 'audit')",
                (audit_clip,),
            )
            con.execute(
                """INSERT INTO output_exclusions (event_name, output_type, clip_id)
                   VALUES ('Audit Event', 'reviewed', ?)""",
                (audit_clip,),
            )
            con.execute(
                "INSERT INTO editorial_roles (clip_id, role) VALUES (?, 'hero')",
                (audit_clip,),
            )
            con.execute(
                """INSERT INTO clip_rights (clip_id, footage_credit, rights_status)
                   VALUES (?, 'camera', 'own')""",
                (audit_clip,),
            )
            con.execute(
                """INSERT INTO worth_reviews (clip_id, destination, verdict)
                   VALUES (?, 'social', 'keep')""",
                (audit_clip,),
            )
            con.execute(
                """INSERT INTO analysis_identities
                   (clip_id, identity_json, identity_sha256)
                   VALUES (?, '{}', ?)""",
                (audit_clip, "a" * 64),
            )
            con.execute(
                """INSERT INTO analysis_order_feedback
                   (attempt_id, clip_id, event_name, reason, ordering_identity_json,
                    ordering_identity_sha256, request_sha256)
                   VALUES ('event-removal-order', ?, 'Audit Event', 'too-early', '{}', ?, ?)""",
                (audit_clip, "b" * 64, "c" * 64),
            )
            con.execute(
                """CREATE TABLE clip_recipes (
                       clip_id INTEGER PRIMARY KEY REFERENCES clips(id)
                   )"""
            )
            con.execute("INSERT INTO clip_recipes (clip_id) VALUES (?)", (audit_clip,))
            con.execute(
                "CREATE TABLE recipe_applications (event_name TEXT NOT NULL)"
            )
            con.execute(
                "INSERT INTO recipe_applications (event_name) VALUES ('Audit Event')"
            )
            con.commit()
        finally:
            con.close()

        generated = data_dir / "proxies" / "Audit Event" / "AUDIT-KEEP.mp4"
        generated.parent.mkdir(parents=True)
        generated.write_bytes(b"generated-media sentinel")

        con = sqlite3.connect(db)
        try:
            con.execute(
                """INSERT INTO jobs (type, event, args, status)
                   VALUES ('analyze', 'Keep Event', '{}', 'queued')"""
            )
            con.commit()
        finally:
            con.close()
        try:
            lifecycle.remove_event_from_library(
                event="Audit Event", app_root=app_root, db_path=db,
                config_dir=config_dir, data_dir=data_dir,
                operator_config=operator, brand_config=brand,
            )
        except lifecycle.LifecycleError as error:
            assert "queued and running work" in str(error)
        else:
            raise AssertionError("event removal ran while work was queued")
        assert not (app_root / "recovery").exists()

        con = sqlite3.connect(db)
        try:
            con.execute("DELETE FROM jobs WHERE status = 'queued'")
            con.execute("CREATE TABLE future_event_state (event_name TEXT NOT NULL)")
            con.execute(
                "INSERT INTO future_event_state (event_name) VALUES ('Audit Event')"
            )
            con.commit()
        finally:
            con.close()
        try:
            lifecycle.remove_event_from_library(
                event="Audit Event", app_root=app_root, db_path=db,
                config_dir=config_dir, data_dir=data_dir,
                operator_config=operator, brand_config=brand,
            )
        except lifecycle.LifecycleError as error:
            assert "future_event_state has event records" in str(error)
        else:
            raise AssertionError("event removal ignored an unknown event table")
        con = sqlite3.connect(db)
        try:
            assert con.execute(
                "SELECT COUNT(*) FROM sources WHERE event_name = 'Audit Event'"
            ).fetchone()[0] == 1
            con.execute("DROP TABLE future_event_state")
            con.commit()
        finally:
            con.close()

        result = lifecycle.remove_event_from_library(
            event="Audit Event", app_root=app_root, db_path=db,
            config_dir=config_dir, data_dir=data_dir,
            operator_config=operator, brand_config=brand,
        )
        assert result["removed"] == {"sources": 1, "clips": 5}
        backup = Path(result["recovery_backup"])
        assert backup.is_file() and backup.resolve().is_relative_to(app_root.resolve())
        manifest, _ = lifecycle.validate_backup(backup.read_bytes())
        assert manifest["table_counts"]["sources"] == 2
        con = sqlite3.connect(db)
        try:
            assert con.execute(
                "SELECT COUNT(*) FROM sources WHERE event_name = 'Audit Event'"
            ).fetchone()[0] == 0
            assert con.execute(
                "SELECT COUNT(*) FROM clips WHERE label = 'KEEP-01'"
            ).fetchone()[0] == 1
            assert con.execute(
                "SELECT COUNT(*) FROM jobs WHERE event = 'Audit Event'"
            ).fetchone()[0] == 0
            assert con.execute("SELECT COUNT(*) FROM clip_recipes").fetchone()[0] == 0
            assert con.execute(
                "SELECT COUNT(*) FROM recipe_applications WHERE event_name = 'Audit Event'"
            ).fetchone()[0] == 0
            assert con.execute("PRAGMA foreign_key_check").fetchall() == []
        finally:
            con.close()
        assert source_file.read_bytes() == b"event source sentinel"
        assert generated.read_bytes() == b"generated-media sentinel"


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-lifecycle-") as td:
        root = Path(td)
        app_root = root / "Application Support" / "com.filmroom.shell"
        data_dir = app_root / "data"
        config_dir = app_root / "config"
        db = app_root / "filmroom.db"
        operator = config_dir / "operator.json"
        brand = config_dir / "brand-assets.json"
        source_dir = root / "operator-source"
        finished = root / "operator-finished"
        source_dir.mkdir()
        finished.mkdir()
        (source_dir / "C0001.MP4").write_bytes(b"operator footage sentinel")
        config_dir.mkdir(parents=True)
        operator_doc = {
            "archive_mount_base": str(source_dir),
            "workbench_dest": str(finished),
            "raw_globs": ["C*.MP4"],
        }
        brand_doc = {
            "watermark_vertical": str(root / "brand" / "vertical.png"),
            "corner_bug_horizontal": str(root / "brand" / "horizontal.png"),
        }
        operator.write_text(json.dumps(operator_doc))
        brand.write_text(json.dumps(brand_doc))
        seed(db, root)

        backup = lifecycle.create_backup(db, operator, brand)
        manifest, payloads = lifecycle.validate_backup(backup)
        assert manifest["format"] == lifecycle.FORMAT
        assert manifest["source_media_included"] is False
        assert manifest["table_counts"]["clips"] == 5
        assert manifest["table_counts"]["reviews"] == 4
        assert set(payloads) == {
            lifecycle.DB_NAME,
            lifecycle.OPERATOR_NAME,
            lifecycle.BRAND_NAME,
            lifecycle.EXPORT_NAME,
        }
        portable = json.loads(payloads[lifecycle.EXPORT_NAME])
        assert portable["config"]["operator"] == operator_doc
        assert portable["config"]["brand"] == brand_doc
        assert portable["_meta"]["source_media_included"] is False

        try:
            lifecycle.validate_backup(b"not a zip")
        except lifecycle.LifecycleError:
            pass
        else:
            raise AssertionError("invalid backup was accepted")

        con = sqlite3.connect(db)
        try:
            con.execute("DELETE FROM reviews")
            con.commit()
        finally:
            con.close()
        operator.write_text(json.dumps({**operator_doc, "raw_globs": ["BROKEN"]}))

        real_replace = lifecycle.os.replace
        replace_calls = 0

        def fail_after_database(source, destination):
            nonlocal replace_calls
            replace_calls += 1
            if replace_calls == 2:
                raise OSError("synthetic config replacement failure")
            return real_replace(source, destination)

        with mock.patch.object(lifecycle.os, "replace", side_effect=fail_after_database):
            try:
                lifecycle.restore_backup(
                    backup, app_root=app_root, db_path=db, config_dir=config_dir,
                    data_dir=data_dir, operator_config=operator, brand_config=brand,
                )
            except lifecycle.LifecycleError as error:
                assert error.state_unchanged is True
                assert "previous state was restored" in str(error)
            else:
                raise AssertionError("synthetic partial restore did not fail")
        con = sqlite3.connect(db)
        try:
            assert con.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0
        finally:
            con.close()
        assert json.loads(operator.read_text())["raw_globs"] == ["BROKEN"]

        restored = lifecycle.restore_backup(
            backup, app_root=app_root, db_path=db, config_dir=config_dir,
            data_dir=data_dir, operator_config=operator, brand_config=brand,
        )
        assert restored["restart_required"] is True
        rollback = Path(restored["rollback_backup"])
        assert rollback.is_file() and rollback.resolve().is_relative_to(app_root.resolve())
        rollback_manifest, _ = lifecycle.validate_backup(rollback.read_bytes())
        assert rollback_manifest["table_counts"]["reviews"] == 0
        con = sqlite3.connect(db)
        try:
            assert con.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 4
        finally:
            con.close()
        assert json.loads(operator.read_text()) == operator_doc
        assert json.loads(brand.read_text()) == brand_doc

        (data_dir / "proxies").mkdir(parents=True)
        (data_dir / "proxies" / "rebuildable.mp4").write_bytes(b"proxy")
        (app_root / "startup-error.txt").write_text("old diagnostic")
        result = lifecycle.exit_package_and_clear(
            app_root=app_root, db_path=db, config_dir=config_dir,
            data_dir=data_dir, operator_config=operator, brand_config=brand,
            destination=finished,
        )
        exit_package = Path(result["exit_package"])
        assert exit_package.is_file() and exit_package.resolve().is_relative_to(finished.resolve())
        exit_manifest, _ = lifecycle.validate_backup(exit_package.read_bytes())
        assert exit_manifest["table_counts"]["reviews"] == 4
        assert not db.exists() and not config_dir.exists() and not data_dir.exists()
        assert not (app_root / "recovery").exists()
        assert not (app_root / "startup-error.txt").exists()
        assert (source_dir / "C0001.MP4").read_bytes() == b"operator footage sentinel"
        assert exit_package.exists(), "exit package must survive local-data deletion"

        try:
            lifecycle.assert_release_scope(ROOT, ROOT / "data" / "filmroom.db",
                                           ROOT / "config", ROOT / "data")
        except lifecycle.LifecycleError:
            pass
        else:
            raise AssertionError("source workspace was accepted as destructive app-data scope")

    event_removal_contract()
    api_contract()
    print("backup, verified restore, event removal, readable exit, and scoped deletion: PASS")


if __name__ == "__main__":
    main()
