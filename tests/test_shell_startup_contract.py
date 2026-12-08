#!/usr/bin/env python3
"""Executable contract for the native shell's child-specific startup proof."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PIPELINE = ROOT / "pipeline"
SERVER = PIPELINE / "serve.py"


def server_env(app_root: Path, marker: Path, token: str) -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(app_root / "config"),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_READY_FILE": str(marker),
            "FILMROOM_READY_TOKEN": token,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    return env


def command(port: int, db: Path) -> list[str]:
    return [sys.executable, "-B", str(SERVER), "--port", str(port), "--db", str(db)]


def wait_for_marker(marker: Path, token: str, timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if marker.exists() and marker.read_text(encoding="utf-8") == token:
            return
        time.sleep(0.05)
    raise AssertionError("server did not publish its child-specific readiness marker")


def test_port_collision_cannot_publish_readiness() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-shell-startup-") as td:
        root = Path(td)
        app_root = root / "app-data"
        marker = root / "service-ready-collision.txt"
        token = "collision-token"
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            result = subprocess.run(
                command(port, app_root / "filmroom.db"),
                cwd=PIPELINE,
                env=server_env(app_root, marker, token),
                capture_output=True,
                text=True,
                timeout=15,
            )
        assert result.returncode != 0
        assert not marker.exists(), result.stdout + result.stderr


def test_bound_child_publishes_readiness() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-shell-startup-") as td:
        root = Path(td)
        app_root = root / "app-data"
        marker = root / "service-ready-success.txt"
        token = "success-token"
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        process = subprocess.Popen(
            command(port, app_root / "filmroom.db"),
            cwd=PIPELINE,
            env=server_env(app_root, marker, token),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_for_marker(marker, token)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/setup", timeout=5) as response:
                assert response.status == 200
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        assert process.returncode is not None


if __name__ == "__main__":
    test_port_collision_cannot_publish_readiness()
    test_bound_child_publishes_readiness()
    print("shell startup contract: PASS")
