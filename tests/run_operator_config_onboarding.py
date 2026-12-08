#!/usr/bin/env python3
"""Stage and exercise operator setup recovery without real footage."""

from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STAGE_SCRIPT = ROOT / "apps/shell/scripts/stage-release.py"
DECLARED_STAGED = ROOT / "apps/shell/build/pipeline-release"
EXTERNAL_STAGED = os.environ.get("FILMROOM_AUDIT_PIPELINE")
STAGED = (Path(EXTERNAL_STAGED).expanduser().resolve()
          if EXTERNAL_STAGED else DECLARED_STAGED)
PYTHON_RUNTIME = Path(
    os.environ.get("FILMROOM_AUDIT_PYTHON") or sys.executable
).expanduser().resolve()
BROWSER_TEST = ROOT / "tests/capture_operator_config_onboarding.cjs"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(port: int, method: str, path: str, body=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    raw = json.dumps(body).encode() if body is not None else None
    connection.request(method, path, body=raw)
    response = connection.getresponse()
    payload = response.read()
    status = response.status
    connection.close()
    return status, payload


def wait_ready(port: int, process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"staged server exited {process.returncode}")
        try:
            if request(port, "GET", "/")[0] == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("staged server did not become ready")


def main() -> None:
    if EXTERNAL_STAGED:
        assert STAGED.is_dir(), f"packaged pipeline not found: {STAGED}"
    else:
        subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="filmroom-operator-onboarding-") as td:
        root = Path(td)
        app_root = root / "app-data"
        archive = root / "archive"
        finished = root / "finished"
        selected = root / "camera-card" / "synthetic-founder-event"
        for path in (archive, finished, selected):
            path.mkdir(parents=True)
        (selected / "C0001.MP4").write_bytes(b"synthetic path fixture only")

        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(app_root / "config"),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "FILMROOM_AUDIT_ARCHIVE": str(archive),
            "FILMROOM_AUDIT_FINISHED": str(finished),
            "FILMROOM_AUDIT_SELECTED_PATH": str(selected),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        process = subprocess.Popen(
            [str(PYTHON_RUNTIME), "-B", str(STAGED / "serve.py"),
             "--port", str(port), "--db", str(app_root / "filmroom.db")],
            cwd=STAGED,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        browser_error: subprocess.CalledProcessError | None = None
        try:
            wait_ready(port, process)
            status, payload = request(port, "GET", "/api/setup/operator")
            assert status == 200
            assert json.loads(payload) == {
                "ready": False,
                "copy_ready": False,
                "config": {},
                "missing": [
                    "archive_mount_base", "workbench_dest", "raw_globs"
                ],
            }
            try:
                subprocess.run(
                    ["node", str(BROWSER_TEST)], cwd=ROOT, env=env, check=True
                )
            except subprocess.CalledProcessError as error:
                browser_error = error

            operator = app_root / "config" / "operator.json"
            assert operator.is_file(), "browser encounter did not provision setup"
            before = operator.read_bytes()
            status, payload = request(port, "GET", "/api/setup/operator")
            assert status == 200 and json.loads(payload)["ready"] is True

            status, payload = request(port, "POST", "/api/setup/operator", {
                "archive_mount_base": str(archive),
                "workbench_dest": str(finished),
                "raw_globs": ["../*.MP4"],
            })
            assert status == 400
            assert b"not another folder" in payload
            assert operator.read_bytes() == before, (
                "rejected setup must leave the existing operator file unchanged"
            )

            status, payload = request(port, "POST", "/api/jobs", {
                "type": "analyze",
                "args": {
                    "event_dir": str(root / "missing-synthetic-event"),
                    "event": "missing-synthetic-event",
                },
            })
            refused = json.loads(payload)
            assert status == 409
            assert "setup_required" not in refused
            assert any("event dir not found" in item
                       for item in refused["preconditions"])
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        stderr = process.stderr.read() if process.stderr else ""
        if browser_error:
            if stderr:
                print("staged server stderr:\n" + stderr, file=sys.stderr)
            raise browser_error
        if stderr:
            raise AssertionError("staged server wrote stderr:\n" + stderr)
    print("operator config onboarding encounter: PASS")


if __name__ == "__main__":
    main()
