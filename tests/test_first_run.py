#!/usr/bin/env python3
"""Cold first-value contract against the exact staged release profile."""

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
from urllib.parse import quote


ROOT = Path(__file__).resolve().parent.parent
STAGE_SCRIPT = ROOT / "apps" / "shell" / "scripts" / "stage-release.py"
STAGED = ROOT / "apps" / "shell" / "build" / "pipeline-release"

# The sample event name derives from the product name (serve.SAMPLE_EVENT,
# Decision 0067 phase 3). Read productName rather than importing serve — these
# gates run against a staged release and must not touch the real data dir.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]
SAMPLE_EVENT = f"{_PRODUCT_NAME} Sample"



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


def request(port: int, method: str, path: str, body=None, headers=None):
    con = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    raw = json.dumps(body).encode() if body is not None else None
    con.request(method, path, body=raw, headers=headers or {})
    response = con.getresponse()
    payload = response.read()
    out_headers = dict(response.getheaders())
    status = response.status
    con.close()
    return status, payload, out_headers


def wait_ready(port: int, proc: subprocess.Popen) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise AssertionError(f"staged server exited {proc.returncode}")
        try:
            if request(port, "GET", "/")[0] == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("staged server did not become ready")


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    before = tree_digest()
    with tempfile.TemporaryDirectory(prefix="filmroom-first-run-") as td:
        app_root = Path(td) / "app-data"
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

            # A website in the operator's browser cannot drive the local API,
            # and a rebound Host cannot read it as its own origin.
            assert request(
                port, "POST", "/api/sample/install",
                headers={"Origin": "https://attacker.invalid"},
            )[0] == 403
            assert request(port, "GET", "/api/doctor", headers={
                "Host": "attacker.invalid",
            })[0] == 403

            status, page, headers = request(port, "GET", "/")
            assert status == 200 and b"first-run setup" in page
            assert b"Learn with one sample clip" in page
            assert "frame-ancestors 'none'" in headers.get(
                "Content-Security-Policy", ""
            )
            assert headers.get("X-Content-Type-Options") == "nosniff"
            status, help_page, _ = request(port, "GET", "/help")
            assert status == 200 and b"The four-step job" in help_page
            assert b"Compatibility, privacy, and beta limits" in help_page
            status, release_info, _ = request(port, "GET", "/release-info")
            assert status == 200 and b"Apple-silicon Mac" in release_info
            assert b"analytics SDK" in release_info and b"MP4" in release_info

            status, payload, _ = request(port, "POST", "/api/sample/install")
            assert status == 200, payload
            assert not (app_root / "config" / "operator.json").exists(), (
                "practice must not require or fabricate operator storage settings"
            )
            # The sample is replayable and idempotent.
            assert request(port, "POST", "/api/sample/install")[0] == 200

            status, page, _ = request(port, "GET", "/")
            assert status == 200 and b"Ingest" in page and b"Settings" in page
            status, payload, _ = request(port, "GET", "/api/queue/reel")
            assert status == 200
            queue = json.loads(payload)
            assert len(queue) == 1 and queue[0]["label"] == "SAMPLE-001", queue
            assert queue[0]["event_name"] == SAMPLE_EVENT
            assert queue[0]["proxy_path"] == (
                f"data/proxies/{SAMPLE_EVENT}/SAMPLE-001.mp4"
            )

            media = f"/media/data/proxies/{quote(SAMPLE_EVENT)}/SAMPLE-001.mp4"
            status, body, headers = request(
                port, "GET", media, headers={"Range": "bytes=0-127"}
            )
            assert status == 206 and len(body) == 128
            assert headers.get("Accept-Ranges") == "bytes"
            status, thumb, _ = request(
                port, "GET", f"/media/data/thumbs/{quote(SAMPLE_EVENT)}/SAMPLE-001.jpg"
            )
            assert status == 200 and thumb.startswith(b"\xff\xd8")

            status, payload, _ = request(port, "POST", "/api/review", {
                "label": "SAMPLE-001",
                "queue": "reel",
                "decision": "keep",
                "rationale": "practice decision",
            })
            assert status == 200, payload
            status, payload, _ = request(port, "GET", "/api/queue/reel")
            queue = json.loads(payload)
            assert queue[0]["review"]["decision"] == "keep"

            status, payload, headers = request(port, "GET", "/api/export/timeline")
            assert status == 200
            exported = json.loads(payload)
            assert exported["_meta"]["format"] == "film-room-portable-export"
            assert exported["_meta"]["source_media_included"] is False
            assert exported["tables"]["reviews"][0]["decision"] == "keep"
            assert "attachment" in headers.get("Content-Disposition", "")
            status, backup, headers = request(port, "GET", "/api/backup")
            assert status == 200 and backup.startswith(b"PK")
            assert headers.get("Content-Type") == "application/zip"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)

        assert (app_root / "filmroom.db").is_file()
        assert (app_root / "data" / "proxies" / SAMPLE_EVENT /
                "SAMPLE-001.mp4").is_file()
        assert not any(STAGED.rglob("__pycache__"))
    assert tree_digest() == before, "staged resources changed during first run"
    print("first-run activation: PASS")


if __name__ == "__main__":
    main()
