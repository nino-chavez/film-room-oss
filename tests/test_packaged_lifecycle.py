#!/usr/bin/env python3
"""Exercise backup and restore through the exact unsigned app resources."""

from __future__ import annotations

import hashlib
import http.client
import io
import json
import os
import socket
import sqlite3
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
# Product display name, read from the source that names the bundle. These gates
# assert against strings the app renders, so pinning a literal makes them fail
# at the next rename (Decision 0067). test_runtime_paths pins this equal to
# filmroom.APP_NAME and the shell's APP_NAME.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]

APP = ROOT / f"apps/shell/src-tauri/target/release/bundle/macos/{_PRODUCT_NAME}.app"
RECEIPT = ROOT / "tests/visual/receipts/package-lifecycle-restore.json"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(
    port: int,
    method: str,
    path: str,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, bytes, dict[str, str]]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request(method, path, body=body, headers=headers or {})
    response = connection.getresponse()
    payload = response.read()
    status = response.status
    response_headers = dict(response.getheaders())
    connection.close()
    return status, payload, response_headers


def wait_ready(port: int, process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stderr = process.stderr.read() if process.stderr else ""
            raise AssertionError(
                f"packaged lifecycle child exited {process.returncode}: {stderr}"
            )
        try:
            if request(port, "GET", "/api/lifecycle")[0] == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("packaged lifecycle child did not become ready")


def seed(schema: Path, db: Path, source: Path) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db)
    try:
        connection.executescript(schema.read_text(encoding="utf-8"))
        source_id = connection.execute(
            """INSERT INTO sources
               (path,content_hash,mode,duration_s,width,height,fps,shot_date,
                venue,event_name)
               VALUES (?,?,'per-play',12,1920,1080,30,'2026-07-23',
                       'Package Court','Package Restore Event')""",
            (str(source), "package-lifecycle-source-v1"),
        ).lastrowid
        clip_id = connection.execute(
            """INSERT INTO clips
               (source_id,label,start_s,end_s,origin,proxy_path)
               VALUES (?,'PACKAGE-01',0,12,'operator-trigger',?)""",
            (source_id, "data/proxies/Package Restore Event/PACKAGE-01.mp4"),
        ).lastrowid
        connection.execute(
            """INSERT INTO reviews
               (clip_id,queue,decision,rationale,decided_at)
               VALUES (?,'reel','keep','exact-package backup sentinel',
                       '2026-07-23 12:00:00')""",
            (clip_id,),
        )
        connection.commit()
    finally:
        connection.close()


def latest_decision(db: Path) -> str:
    connection = sqlite3.connect(db)
    try:
        return connection.execute(
            """SELECT decision FROM reviews
               WHERE clip_id=(SELECT id FROM clips WHERE label='PACKAGE-01')
               ORDER BY id DESC LIMIT 1"""
        ).fetchone()[0]
    finally:
        connection.close()


def backup_summary(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set(archive.namelist())
        assert {
            "manifest.json",
            "database/filmroom.db",
            "config/operator.json",
            "portable-export.json",
        }.issubset(names)
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["format"] == "film-room-backup"
        assert manifest["version"] == 1
        assert manifest["source_media_included"] is False
        assert manifest["table_counts"]["reviews"] >= 1
        recorded = {row["path"]: row for row in manifest["files"]}
        for name, row in recorded.items():
            payload = archive.read(name)
            assert len(payload) == row["bytes"]
            assert sha256_bytes(payload) == row["sha256"]
        database = archive.read("database/filmroom.db")
    with tempfile.TemporaryDirectory(prefix="film-room-package-backup-check-") as td:
        snapshot = Path(td) / "filmroom.db"
        snapshot.write_bytes(database)
        integrity = sqlite3.connect(snapshot)
        try:
            assert integrity.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            decision = latest_decision(snapshot)
        finally:
            integrity.close()
    return {
        "sha256": sha256_bytes(data),
        "files": sorted(names),
        "table_counts": manifest["table_counts"],
        "latest_decision": decision,
    }


def main() -> None:
    resources = APP / "Contents/Resources"
    python = resources / "vendor/python-runtime/bin/python3"
    pipeline = resources / "pipeline"
    executable = APP / "Contents/MacOS/film-room-shell"
    for path in (APP, python, pipeline, executable):
        assert path.exists(), f"build the exact unsigned app before lifecycle test: {path}"

    with tempfile.TemporaryDirectory(prefix="film-room-package-lifecycle-") as td:
        temporary = Path(td)
        app_root = temporary / "Application Support" / "com.filmroom.shell"
        config = app_root / "config"
        db = app_root / "filmroom.db"
        source_dir = temporary / "operator-source"
        finished = temporary / "operator-finished"
        source_dir.mkdir(parents=True)
        finished.mkdir(parents=True)
        source = source_dir / "C0001.MP4"
        source.write_bytes(b"exact package source sentinel")
        finished_sentinel = finished / "existing-delivery.txt"
        finished_sentinel.write_bytes(b"exact package finished-work sentinel")
        config.mkdir(parents=True)
        (config / "operator.json").write_text(
            json.dumps(
                {
                    "archive_mount_base": str(source_dir),
                    "workbench_dest": str(finished),
                    "raw_globs": ["C*.MP4"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        seed(pipeline / "schema.sql", db, source)

        port = free_port()
        env = dict(os.environ)
        env.update(
            {
                "FILMROOM_APP_DATA_ROOT": str(app_root),
                "FILMROOM_DATA_DIR": str(app_root),
                "FILMROOM_CONFIG_DIR": str(config),
                "FILMROOM_PROFILE": "release",
                "FILMROOM_PYTHON": str(python),
                "PATH": (
                    str(resources / "vendor/ffmpeg-bin")
                    + os.pathsep
                    + env.get("PATH", "")
                ),
                "PYTHONDONTWRITEBYTECODE": "1",
            }
        )
        process = subprocess.Popen(
            [
                str(python),
                "-B",
                str(pipeline / "serve.py"),
                "--port",
                str(port),
                "--db",
                str(db),
            ],
            cwd=pipeline,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_ready(port, process)
            status, backup, headers = request(port, "GET", "/api/backup")
            assert status == 200
            assert headers["Content-Type"] == "application/zip"
            original = backup_summary(backup)
            assert original["latest_decision"] == "keep"

            connection = sqlite3.connect(db)
            try:
                clip_id = connection.execute(
                    "SELECT id FROM clips WHERE label='PACKAGE-01'"
                ).fetchone()[0]
                connection.execute(
                    """INSERT INTO reviews
                       (clip_id,queue,decision,rationale,decided_at)
                       VALUES (?,'reel','reject','deliberate restore mutation',
                               '2026-07-23 12:01:00')""",
                    (clip_id,),
                )
                connection.commit()
            finally:
                connection.close()
            assert latest_decision(db) == "reject"

            before_invalid = sha256_file(db)
            status, _, _ = request(
                port,
                "POST",
                "/api/restore",
                b"not a Film Room backup",
                {
                    "Content-Type": "application/zip",
                    "X-Film-Room-Confirmation": "RESTORE",
                },
            )
            assert status == 400
            assert sha256_file(db) == before_invalid

            status, payload, _ = request(
                port,
                "POST",
                "/api/restore",
                backup,
                {
                    "Content-Type": "application/zip",
                    "X-Film-Room-Confirmation": "RESTORE",
                },
            )
            restored = json.loads(payload)
            assert status == 200
            assert restored["ok"] is True and restored["restart_required"] is True
            rollback = Path(restored["rollback_backup"])
            assert rollback.is_file() and rollback.resolve().is_relative_to(
                app_root.resolve()
            ), (
                f"rollback boundary mismatch: rollback={rollback}, "
                f"exists={rollback.is_file()}, app_root={app_root}, "
                f"response={restored}"
            )
            rollback_summary = backup_summary(rollback.read_bytes())
            assert rollback_summary["latest_decision"] == "reject"
            assert latest_decision(db) == "keep"
            assert source.read_bytes() == b"exact package source sentinel"
            assert (
                finished_sentinel.read_bytes()
                == b"exact package finished-work sentinel"
            )
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        try:
            request(port, "GET", "/api/doctor")
        except OSError:
            listener_removed = True
        else:
            listener_removed = False
        assert listener_removed, "packaged lifecycle listener survived termination"
        stderr = process.stderr.read() if process.stderr else ""
        assert not stderr, f"packaged lifecycle child wrote stderr:\n{stderr}"

    receipt = {
        "schema": 1,
        "status": "pass",
        "profile": "exact unsigned app resources and bundled Python runtime",
        "evidence_boundary": (
            "synthetic package-process lifecycle evidence; not a native-window, "
            "real-footage, founder-outcome, signed-distribution, or "
            "human-comprehension receipt"
        ),
        "product_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip(),
        "artifact_hashes": {
            "executable": sha256_file(executable),
            "pipeline/app.html": sha256_file(pipeline / "app.html"),
            "pipeline/serve.py": sha256_file(pipeline / "serve.py"),
            "pipeline/lifecycle.py": sha256_file(pipeline / "lifecycle.py"),
            "pipeline/schema.sql": sha256_file(pipeline / "schema.sql"),
        },
        "checks": {
            "backup": original,
            "invalid_archive_left_database_byte_identical": True,
            "deliberate_mutation": "keep to reject",
            "restore_result": "keep",
            "rollback": rollback_summary,
            "external_source_preserved": True,
            "existing_finished_work_preserved": True,
            "listener_removed": True,
        },
    }
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("exact unsigned package backup/restore lifecycle: PASS")


if __name__ == "__main__":
    main()
