#!/usr/bin/env python3
"""Cold-process checks against the exact pipeline tree bundled in the app."""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
STAGE_SCRIPT = ROOT / "apps" / "shell" / "scripts" / "stage-release.py"
STAGED = ROOT / "apps" / "shell" / "build" / "pipeline-release"


def tree_digest() -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in STAGED.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(STAGED)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(port: int, method: str, path: str, body: dict | None = None):
    con = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    raw = json.dumps(body).encode() if body is not None else None
    con.request(method, path, body=raw)
    response = con.getresponse()
    payload = response.read()
    con.close()
    return response.status, payload


def wait_ready(port: int, proc: subprocess.Popen) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise AssertionError(f"staged server exited {proc.returncode}")
        try:
            status, _ = request(port, "GET", "/")
            if status == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("staged server did not become ready")


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    before = tree_digest()
    with tempfile.TemporaryDirectory(prefix="filmroom-release-") as td:
        app_root = Path(td) / "app-data"
        archive = Path(td) / "archive"
        workbench = Path(td) / "finished"
        archive.mkdir()
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(app_root / "config"),
            "FILMROOM_PROFILE": "release",
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        proc = subprocess.Popen(
            [sys.executable, "-B", str(STAGED / "serve.py"), "--port", str(port),
             "--db", str(app_root / "filmroom.db")],
            cwd=STAGED,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_ready(port, proc)
            for retired in ("/mock", "/classic"):
                status, _ = request(port, "GET", retired)
                assert status == 404, (retired, status)
            status, payload = request(port, "GET", "/release-info")
            assert status == 200 and b"Compatibility, privacy, and beta limits" in payload
            status, payload = request(port, "GET", "/ui.css")
            assert status == 200 and b'@import url("/tokens/desktop.css")' in payload
            status, payload = request(port, "GET", "/review-v2.css")
            assert status == 200 and b".direct-review-shell" in payload
            status, payload = request(port, "GET", "/deliver-v2.css")
            assert status == 200 and b".deliver2-manifest-panel" in payload
            status, payload = request(port, "GET", "/deliver-v2.js")
            assert status == 200 and b"window.drawDesktopDeliver" in payload
            status, payload = request(port, "GET", "/tokens/desktop.css")
            assert status == 200 and b"--film-desktop-bg-lch" in payload

            status, payload = request(port, "POST", "/api/setup/operator", {
                "archive_mount_base": str(archive),
                "workbench_dest": str(workbench),
                "raw_globs": ["C*.MP4"],
            })
            assert status == 200, payload
            assert (app_root / "config" / "operator.json").is_file()

            status, payload = request(port, "GET", "/api/lifecycle")
            lifecycle_doc = json.loads(payload)
            assert status == 200
            assert lifecycle_doc["restore"]["confirmation"] == "RESTORE"
            assert lifecycle_doc["exit"]["package_destination"] == str(workbench)

            for unavailable in ("gallery_ingest", "album_publish", "clean_local"):
                status, payload = request(port, "POST", "/api/jobs", {
                    "type": unavailable,
                    "args": {},
                })
                assert status == 409, (unavailable, status, payload)
                assert b"unknown job type" in payload
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)

        assert (app_root / "filmroom.db").is_file()
        assert not any(STAGED.rglob("__pycache__"))
    assert tree_digest() == before, "staged resources changed while the server ran"
    print("release profile runtime: PASS")


if __name__ == "__main__":
    main()
