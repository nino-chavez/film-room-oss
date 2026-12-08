#!/usr/bin/env python3
"""Run adversarial and accessibility browser receipts on the exact release stage."""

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
SEED = ROOT / "tests/seed_visual_stress.py"
CAPTURES = (
    ROOT / "tests/capture_visual_stress.cjs",
    ROOT / "tests/capture_accessibility_proxy.cjs",
    ROOT / "tests/capture_look_feel_documents.cjs",
)
FFMPEG_BIN = Path(
    os.environ.get("FILMROOM_AUDIT_FFMPEG_BIN")
    or ROOT / "apps/shell/vendor/ffmpeg-bin"
).expanduser().resolve()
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


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="filmroom-staged-visual-") as td:
        app_root = Path(td) / "app-data"
        db = app_root / "filmroom.db"
        subprocess.run(
            [sys.executable, str(SEED), "--db", str(db),
             "--media-root", str(app_root)],
            cwd=ROOT,
            check=True,
        )
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(app_root / "config"),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        if FFMPEG_BIN.is_dir():
            env["PATH"] = str(FFMPEG_BIN) + os.pathsep + env.get("PATH", "")
        proc = subprocess.Popen(
            [str(PYTHON_RUNTIME), "-B", str(STAGED / "serve.py"), "--port", str(port),
             "--db", str(db)],
            cwd=STAGED,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_ready(port, proc)
            for capture in CAPTURES:
                subprocess.run(["node", str(capture)], cwd=ROOT, env=env, check=True)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    print("exact staged adversarial and accessibility browser receipts: PASS")


if __name__ == "__main__":
    main()
