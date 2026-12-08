#!/usr/bin/env python3
"""Serve and verify the repository-local Decision 0035 prototype."""

from __future__ import annotations

import http.client
import os
import socket
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "tests/capture_native_visual_prototype.cjs"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(port: int, process: subprocess.Popen[str]) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"prototype server exited {process.returncode}")
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            connection.request(
                "GET",
                "/docs/provenance/archive/native-workstation-visual-0035/prototype/",
            )
            response = connection.getresponse()
            response.read()
            connection.close()
            if response.status == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("prototype server did not become ready")


def main() -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "tests/test_native_visual_prototype.py")],
        cwd=ROOT,
        check=True,
    )
    port = free_port()
    env = dict(os.environ)
    env["FILMROOM_PROTOTYPE_URL"] = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=ROOT,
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
    print("native workstation visual prototype: PASS")


if __name__ == "__main__":
    main()
