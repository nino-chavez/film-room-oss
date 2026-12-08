#!/usr/bin/env python3
"""Verify the approved IA against the exact release transformation."""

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
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STAGE_SCRIPT = ROOT / "apps/shell/scripts/stage-release.py"
STAGED = ROOT / "apps/shell/build/pipeline-release"
SEED = ROOT / "tests/seed_visual_stress.py"
CAPTURE = ROOT / "tests/capture_ia_implementation.cjs"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(port: int, process: subprocess.Popen[str]) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stderr = process.stderr.read() if process.stderr else ""
            raise AssertionError(f"IA server exited {process.returncode}: {stderr}")
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            connection.request("GET", "/api/doctor")
            response = connection.getresponse()
            response.read()
            connection.close()
            if response.status == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("IA server did not become ready")


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="filmroom-ia-") as td:
        temporary = Path(td)
        app_root = temporary / "app-data"
        config = app_root / "config"
        archive = temporary / "archive"
        finished = temporary / "finished"
        originals = temporary / "originals"
        for path in (config, archive, finished, originals):
            path.mkdir(parents=True)
        (config / "operator.json").write_text(
            json.dumps({
                "archive_mount_base": str(archive),
                "workbench_dest": str(finished),
                "originals_dest": str(originals),
                "raw_globs": ["*.MP4", "*.mp4"],
            }, indent=2) + "\n",
            encoding="utf-8",
        )
        db = app_root / "filmroom.db"
        subprocess.run(
            [sys.executable, str(SEED), "--db", str(db), "--media-root", str(app_root)],
            cwd=ROOT,
            check=True,
        )
        with sqlite3.connect(db) as connection:
            for event_name, in connection.execute(
                "SELECT DISTINCT event_name FROM sources ORDER BY event_name"
            ):
                connection.execute(
                    """INSERT INTO jobs
                       (type,event,args,status,stage,detail,created_at,started_at,finished_at)
                       VALUES ('workbench',?,?,'done','verify','synthetic current folder package',
                               '2026-07-24 12:00:00','2026-07-24 12:00:01',
                               '2026-07-24 12:00:02')""",
                    (event_name, json.dumps({"event": event_name})),
                )
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_DATA_DIR": str(app_root),
            "FILMROOM_CONFIG_DIR": str(config),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        process = subprocess.Popen(
            [sys.executable, "-B", str(STAGED / "serve.py"),
             "--port", str(port), "--db", str(db)],
            cwd=STAGED,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_ready(port, process)
            subprocess.run(["node", str(CAPTURE)], cwd=ROOT, env=env, check=True)
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
    print("exact staged IA implementation: PASS")


if __name__ == "__main__":
    main()
