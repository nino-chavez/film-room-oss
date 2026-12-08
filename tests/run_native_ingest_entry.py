#!/usr/bin/env python3
"""Exercise default native-Ingest entry and recoverable picker contracts."""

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
STAGED = ROOT / "apps/shell/build/pipeline-release"
BROWSER_TEST = ROOT / "tests/capture_native_ingest_entry.cjs"
RESPONSIVE_TEST = ROOT / "tests/capture_desktop_ingest_production.cjs"
CAPABILITY = ROOT / "apps/shell/src-tauri/capabilities/console-remote.json"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(port: int, process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"staged server exited {process.returncode}")
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            connection.request("GET", "/")
            response = connection.getresponse()
            response.read()
            connection.close()
            if response.status == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("staged server did not become ready")


def verify_capability() -> None:
    capability = json.loads(CAPABILITY.read_text(encoding="utf-8"))
    assert capability["windows"] == ["console"]
    assert capability["remote"]["urls"] == ["http://127.0.0.1:*"]
    assert "dialog:default" in capability["permissions"]
    assert all("localhost" not in url and "0.0.0.0" not in url
               for url in capability["remote"]["urls"])


def main() -> None:
    verify_capability()
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="filmroom-native-ingest-") as td:
        root = Path(td)
        app_root = root / "app-data"
        archive = root / "archive"
        finished = root / "finished"
        originals = root / "originals"
        selected = root / "camera-card" / "founder-event"
        manual = root / "camera-card" / "manual-event"
        for path in (archive, finished, originals, selected, manual):
            path.mkdir(parents=True)
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(app_root / "config"),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "FILMROOM_AUDIT_ARCHIVE": str(archive),
            "FILMROOM_AUDIT_FINISHED": str(finished),
            "FILMROOM_AUDIT_ORIGINALS": str(originals),
            "FILMROOM_AUDIT_SELECTED_PATH": str(selected),
            "FILMROOM_AUDIT_MANUAL_PATH": str(manual),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        process = subprocess.Popen(
            [sys.executable, "-B", str(STAGED / "serve.py"),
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
            try:
                subprocess.run(
                    ["node", str(BROWSER_TEST)], cwd=ROOT, env=env, check=True
                )
                subprocess.run(
                    ["node", str(RESPONSIVE_TEST)], cwd=ROOT, env=env, check=True
                )
            except subprocess.CalledProcessError as error:
                browser_error = error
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
        assert (app_root / "config/operator.json").is_file()
    print("native Ingest entry and picker recovery: PASS")


if __name__ == "__main__":
    main()
