#!/usr/bin/env python3
"""Start and stop the exact unsigned bundle's child without opening its GUI."""

from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
# Product display name, read from the source that names the bundle. These gates
# assert against strings the app renders, so pinning a literal makes them fail
# at the next rename (Decision 0067). test_runtime_paths pins this equal to
# filmroom.APP_NAME and the shell's APP_NAME.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]

APP = (
    ROOT
    / f"apps/shell/src-tauri/target/release/bundle/macos/{_PRODUCT_NAME}.app"
)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(port: int, path: str, timeout: float = 2) -> tuple[int, bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    connection.request("GET", path)
    response = connection.getresponse()
    body = response.read()
    status = response.status
    connection.close()
    return status, body


def main() -> None:
    resources = APP / "Contents/Resources"
    python = resources / "vendor/python-runtime/bin/python3"
    pipeline = resources / "pipeline"
    assert APP.is_dir() and python.is_file() and pipeline.is_dir(), (
        "build the unsigned app before running the packaged-process contract"
    )

    with tempfile.TemporaryDirectory(prefix="film-room-package-process-") as td:
        profile = Path(td) / "app-data"
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(profile),
            "FILMROOM_DATA_DIR": str(profile),
            "FILMROOM_CONFIG_DIR": str(profile / "config"),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_PYTHON": str(python),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        process = subprocess.Popen(
            [
                str(python), "-B", str(pipeline / "serve.py"),
                "--port", str(port), "--db", str(profile / "filmroom.db"),
            ],
            cwd=pipeline,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            deadline = time.monotonic() + 20
            doctor = None
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise AssertionError(
                        f"packaged child exited {process.returncode}: "
                        f"{process.stderr.read() if process.stderr else ''}"
                    )
                try:
                    status, payload = request(port, "/api/doctor")
                    if status == 200:
                        doctor = json.loads(payload)
                        break
                except OSError:
                    time.sleep(0.05)
            assert doctor is not None, "packaged child never became ready"
            assert doctor["first_run"] is True
            assert doctor["operator_ready"] is False
            assert doctor["checks"]["library"]["detail"].startswith("empty")
            # Decision 0070: no analysis stage, so no device probe and no
            # "Analysis engine" row can exist in the packaged machine check.
            assert "device" not in doctor["checks"], doctor["checks"].keys()
            status, payload = request(port, "/api/jobs")
            assert status == 200 and json.loads(payload) == []
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        try:
            request(port, "/api/doctor")
        except OSError:
            listener_removed = True
        else:
            listener_removed = False
        assert listener_removed, "packaged child listener survived termination"
        stderr = process.stderr.read() if process.stderr else ""
        assert not stderr, f"packaged child wrote stderr:\n{stderr}"

    print(
        "unsigned packaged child: PASS — doctor, analysis stack, empty jobs, "
        "clean listener teardown"
    )


if __name__ == "__main__":
    main()
