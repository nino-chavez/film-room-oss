#!/usr/bin/env python3
"""Run the deterministic Decision 0046 Handoff encounter on release-stage files."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from run_native_editor_workspace import (
    PIPELINE,
    ROOT,
    STAGE_SCRIPT,
    free_port,
    seed,
    wait_ready,
)


def seed_handoff(db: Path) -> None:
    """Add one Reject and a shared original so all count boundaries are visible."""
    with sqlite3.connect(db) as connection:
        clip_id = connection.execute(
            "SELECT id FROM clips WHERE label = 'GRID-001'"
        ).fetchone()[0]
        connection.execute(
            """INSERT INTO reviews (clip_id, queue, decision, rationale, decided_at)
               VALUES (?, 'reel', 'reject', 'synthetic handoff contract',
                       '2026-07-28 10:00:00')""",
            (clip_id,),
        )
        connection.execute(
            """UPDATE reviews
               SET decided_at = '2026-07-28 10:00:00'
               WHERE clip_id IN (
                 SELECT c.id FROM clips c JOIN sources s ON s.id = c.source_id
                 WHERE s.event_name = 'Native Editor Audit'
               )"""
        )
        keep_id = connection.execute(
            "SELECT id FROM clips WHERE label = 'EDITOR-001'"
        ).fetchone()[0]
        keep_source_id = connection.execute(
            "SELECT source_id FROM clips WHERE id = ?",
            (keep_id,),
        ).fetchone()[0]
        connection.execute(
            """UPDATE clips SET source_id = ?
               WHERE label = 'EDITOR-003'""",
            (keep_source_id,),
        )
        connection.execute(
            """INSERT INTO events
               (source_id, clip_id, type, start_s, end_s, payload, provenance)
               SELECT source_id, id, 'action_tag', 0, 0,
                      '{"tag":"operator-confirmed"}', 'mine_rationales@contract'
               FROM clips WHERE id = ?""",
            (keep_id,),
        )


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(
        prefix="filmroom-native-handoff-browser-"
    ) as td:
        temp = Path(td)
        app_root = temp / "app-data"
        config = app_root / "config"
        archive = temp / "archive"
        finished = temp / "finished"
        originals = temp / "originals"
        portable = temp / "EDITOR-SSD"
        for path in (app_root, config, archive, finished, originals, portable):
            path.mkdir(parents=True, exist_ok=True)
        (config / "operator.json").write_text(
            json.dumps(
                {
                    "archive_mount_base": str(archive),
                    "workbench_dest": str(finished),
                    "originals_dest": str(originals),
                    "raw_globs": ["*.MP4", "*.mp4"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        db = app_root / "filmroom.db"
        seed(db)
        seed_handoff(db)
        port = free_port()
        env = dict(os.environ)
        env.update(
            {
                "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
                "FILMROOM_AUDIT_DB": str(db),
                "FILMROOM_AUDIT_HANDOFF_DESTINATION": str(finished),
                "FILMROOM_AUDIT_PORTABLE_DESTINATION": str(portable),
                "FILMROOM_APP_DATA_ROOT": str(app_root),
                "FILMROOM_DATA_DIR": str(app_root),
                "FILMROOM_CONFIG_DIR": str(config),
                "NODE_PATH": str(ROOT / "node_modules"),
                "PYTHONDONTWRITEBYTECODE": "1",
            }
        )
        process = subprocess.Popen(
            [
                sys.executable,
                "-B",
                str(PIPELINE / "serve.py"),
                "--port",
                str(port),
                "--db",
                str(db),
            ],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_ready(port, process)
            subprocess.run(
                ["node", str(ROOT / "tests/capture_native_handoff_workspace.cjs")],
                cwd=ROOT,
                env=env,
                check=True,
            )
        finally:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
        if process.stderr:
            stderr = process.stderr.read()
            if stderr.strip():
                print(stderr, file=sys.stderr)


if __name__ == "__main__":
    main()
