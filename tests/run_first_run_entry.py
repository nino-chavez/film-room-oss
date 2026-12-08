#!/usr/bin/env python3
"""Stage and exercise repaired real-footage entry plus current first-run visuals."""

from __future__ import annotations

import http.client
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STAGE_SCRIPT = ROOT / "apps/shell/scripts/stage-release.py"
STAGED = ROOT / "apps/shell/build/pipeline-release"
ENTRY_CAPTURE = ROOT / "tests/capture_first_run_entry.cjs"
SAMPLE_CAPTURE = ROOT / "tests/capture_first_run.cjs"
PYTHON_RUNTIME = Path(
    os.environ.get("FILMROOM_AUDIT_PYTHON") or sys.executable
).expanduser().resolve()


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


def run_capture(script: Path, prefix: str, *, exercise_entry: bool = False) -> None:
    with tempfile.TemporaryDirectory(prefix=prefix) as td:
        app_root = Path(td) / "app-data"
        archive = Path(td) / "archive"
        finished = Path(td) / "finished"
        archive.mkdir()
        finished.mkdir()
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(app_root / "config"),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "FILMROOM_AUDIT_ARCHIVE": str(archive),
            "FILMROOM_AUDIT_FINISHED": str(finished),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        proc = subprocess.Popen(
            [str(PYTHON_RUNTIME), "-B", str(STAGED / "serve.py"),
             "--port", str(port), "--db", str(app_root / "filmroom.db")],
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
                subprocess.run(["node", str(script)], cwd=ROOT, env=env, check=True)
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
            if server_stderr:
                print("staged server stderr:\n" + server_stderr, file=sys.stderr)
            raise capture_error
        if exercise_entry:
            operator = app_root / "config/operator.json"
            assert operator.is_file(), "ready-state encounter did not save setup"


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    run_capture(
        ENTRY_CAPTURE,
        "filmroom-first-run-entry-",
        exercise_entry=True,
    )
    run_capture(SAMPLE_CAPTURE, "filmroom-first-run-sample-")
    print("first-run entry and current visual evidence: PASS")


if __name__ == "__main__":
    main()
