#!/usr/bin/env python3
"""Stage the exact release profile and capture its first-run sample journey."""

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

# The sample event name derives from the product name (serve.SAMPLE_EVENT,
# Decision 0067 phase 3). Read productName rather than importing serve — these
# gates run against a staged release and must not touch the real data dir.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]
SAMPLE_EVENT = f"{_PRODUCT_NAME} Sample"

STAGE_SCRIPT = ROOT / "apps/shell/scripts/stage-release.py"
STAGED = ROOT / "apps/shell/build/pipeline-release"
CAPTURE = ROOT / "tests/capture_first_run.cjs"
FFMPEG_BIN = ROOT / "apps/shell/vendor/ffmpeg-bin"
PYTHON_RUNTIME = ROOT / "apps/shell/vendor/python-runtime/bin/python3"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(port: int, proc: subprocess.Popen) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise AssertionError(f"staged server exited {proc.returncode}")
        try:
            con = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            con.request("GET", "/")
            response = con.getresponse()
            response.read()
            con.close()
            if response.status == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("staged server did not become ready")


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="filmroom-first-run-visual-") as td:
        app_root = Path(td) / "app-data"
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(app_root / "config"),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PATH": str(FFMPEG_BIN) + os.pathsep + env.get("PATH", ""),
        })
        proc = subprocess.Popen(
            [str(PYTHON_RUNTIME), "-B", str(STAGED / "serve.py"), "--port", str(port),
             "--db", str(app_root / "filmroom.db")],
            cwd=STAGED,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        capture_error: subprocess.CalledProcessError | None = None
        try:
            wait_ready(port, proc)
            try:
                subprocess.run(["node", str(CAPTURE)], cwd=ROOT, env=env, check=True)
            except subprocess.CalledProcessError as error:
                capture_error = error
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        server_stderr = proc.stderr.read() if proc.stderr else ""
        if capture_error:
            db = app_root / "filmroom.db"
            if db.is_file():
                con = sqlite3.connect(db)
                try:
                    print(
                        "failure database state: " + repr({
                            "clips": con.execute("SELECT COUNT(*) FROM clips").fetchone()[0],
                            "sources": con.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
                            "reviews": con.execute("SELECT COUNT(*) FROM reviews").fetchone()[0],
                        }),
                        file=sys.stderr,
                    )
                finally:
                    con.close()
            if server_stderr:
                print("staged server stderr:\n" + server_stderr, file=sys.stderr)
            raise capture_error

        db = app_root / "filmroom.db"
        con = sqlite3.connect(db)
        try:
            row = con.execute(
                """SELECT c.label, r.decision FROM clips c
                   JOIN reviews r ON r.clip_id=c.id WHERE c.label='SAMPLE-001'"""
            ).fetchone()
            assert row == ("SAMPLE-001", "keep")
        finally:
            con.close()
        installed = app_root / f"data/proxies/{SAMPLE_EVENT}/SAMPLE-001.mp4"
        assert installed.read_bytes() == (
            ROOT / "pipeline/sample/film-room-sample.mp4"
        ).read_bytes()
    print("exact staged first-run visual journey: PASS")


if __name__ == "__main__":
    main()
