#!/usr/bin/env python3
"""Run the deterministic Desktop Review encounter on the release stage."""

from __future__ import annotations

import http.client
import hashlib
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STAGE_SCRIPT = ROOT / "apps/shell/scripts/stage-release.py"
PIPELINE = ROOT / "apps/shell/build/pipeline-release"
SAMPLE = PIPELINE / "sample/film-room-sample.mp4"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def seed(db: Path) -> None:
    con = sqlite3.connect(db)
    con.executescript((PIPELINE / "schema.sql").read_text(encoding="utf-8"))
    proxies = db.parent / "data/proxies/Native Editor Audit"
    thumbs = db.parent / "data/thumbs/Native Editor Audit"
    proxies.mkdir(parents=True, exist_ok=True)
    thumbs.mkdir(parents=True, exist_ok=True)
    portrait_video = db.parent / "portrait-review-source.mp4"
    portrait_thumb = db.parent / "portrait-grid-thumb.jpg"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(SAMPLE),
         "-vf", "crop=ih*9/16:ih,scale=360:640",
         "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
         "-movflags", "+faststart", str(portrait_video)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", "2.2", "-i",
         str(portrait_video), "-frames:v", "1", "-q:v", "3",
         str(portrait_thumb)],
        check=True,
    )
    clips = [
        ("EDITOR-001", "keep", "Native Editor Audit"),
        ("EDITOR-002", None, "Native Editor Audit"),
        ("EDITOR-003", "pick", "Native Editor Audit"),
        *((f"GRID-{index:03d}", None, "Native Editor Audit")
          for index in range(1, 97)),
        ("OTHER-001", None, "Second Event"),
    ]
    for index, (label, decision, event_name) in enumerate(clips):
        proxy = proxies / f"{label}.mp4"
        try:
            proxy.hardlink_to(portrait_video)
        except OSError:
            shutil.copy2(portrait_video, proxy)
        shutil.copy2(portrait_thumb, thumbs / f"{label}.jpg")
        # Deliberately stale landscape source dimensions exercise Review's
        # media-derived orientation fallback against a portrait proxy/thumb.
        proxy_sha = hashlib.sha256(proxy.read_bytes()).hexdigest()
        source_id = con.execute(
            """INSERT INTO sources
               (path, content_hash, mode, duration_s, width, height, fps,
                shot_date, captured_at, event_name)
               VALUES (?, ?, 'per-play', 6, 1920, 1080, 30,
                       '2026-07-23', ?, ?)""",
            (str(proxy), (proxy_sha if label == "GRID-001"
                          else f"native-editor-{index}"),
             f"2026-07-23T10:{index % 60:02d}:00-05:00", event_name),
        ).lastrowid
        clip_id = con.execute(
            """INSERT INTO clips
               (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, ?, 0, 6, 'operator-trigger', ?)""",
            (source_id, label, str(proxy)),
        ).lastrowid
        for name, value in (
            ("score_beauty", 0.8 - index * 0.1),
            ("score_story", 0.6 + index * 0.1),
            ("rank", float(index + 1)),
            ("beauty_rank", float(index + 1)),
            ("story_rank", float(3 - index)),
        ):
            con.execute(
                "INSERT INTO features (clip_id,name,value,provenance) VALUES (?,?,?,?)",
                (clip_id, name, value, "exp2e_score.py@v1 equal-weights"),
            )
        identity = {
            "format": "film-room-analysis-identity-v1",
            "engine": {
                "name": "tests/generated-native-editor-observer.py",
                "version": "generated-native-editor-observer@1",
                "sha256": "1" * 64,
            },
            "models": [{
                "role": "generated-person-volleyball-pose",
                "name": "generated-native-editor-model.bin",
                "sha256": "2" * 64,
            }],
            "runtime": {"python": "generated", "device": "synthetic"},
            "sampling": {"proxy_fps": 30, "sample_fps": 10},
            "input": {
                "source_sha256": proxy_sha,
                "proxy_sha256": proxy_sha,
                "proxy_name": proxy.name,
                "clip_start_s": 0,
                "clip_end_s": 6,
                "proxy_generation": {
                    "name": "tests/generated-native-editor-proxy-v1",
                    "sha256": "3" * 64,
                },
            },
        }
        canonical_identity = json.dumps(
            identity, sort_keys=True, separators=(",", ":")
        )
        con.execute(
            """INSERT INTO analysis_identities
                 (clip_id, identity_json, identity_sha256)
               VALUES (?, ?, ?)""",
            (clip_id, canonical_identity,
             hashlib.sha256(canonical_identity.encode()).hexdigest()),
        )
        if label in {"GRID-004", "GRID-010"}:
            con.execute(
                """INSERT INTO events
                   (source_id, clip_id, type, start_s, end_s, payload, provenance)
                   VALUES (?, ?, 'match_boundary', 0, 0, ?, 'operator@review')""",
                (source_id, clip_id,
                 '{"on": true, "match": %d}' % (1 if label == "GRID-004" else 2)),
            )
        if decision:
            con.execute(
                """INSERT INTO reviews (clip_id, queue, decision, rationale)
                   VALUES (?, 'reel', ?, 'synthetic workspace audit')""",
                (clip_id, decision),
            )
    con.commit()
    con.close()


def wait_ready(port: int, proc: subprocess.Popen) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise AssertionError(f"server exited {proc.returncode}")
        try:
            con = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            con.request("GET", "/api/doctor")
            response = con.getresponse()
            response.read()
            con.close()
            if response.status == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("server did not become ready")


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="filmroom-native-editor-browser-") as td:
        temp = Path(td)
        db = temp / "filmroom.db"
        seed(db)
        config = temp / "config"
        finished = temp / "finished"
        archive = temp / "archive"
        config.mkdir()
        finished.mkdir()
        archive.mkdir()
        (config / "operator.json").write_text(json.dumps({
            "archive_mount_base": str(archive),
            "workbench_dest": str(finished),
            "raw_globs": ["*.mp4"],
        }))
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "FILMROOM_APP_DATA_ROOT": str(temp),
            "FILMROOM_CONFIG_DIR": str(temp / "config"),
            "NODE_PATH": str(Path("/Users/operator/Workspace/dev/wip/film-room/node_modules")),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        proc = subprocess.Popen(
            [sys.executable, "-B", str(PIPELINE / "serve.py"),
             "--port", str(port), "--db", str(db)],
            cwd=ROOT, env=env, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, text=True,
        )
        try:
            wait_ready(port, proc)
            subprocess.run(
                ["node", str(ROOT / "tests/capture_native_editor_workspace.cjs")],
                cwd=ROOT, env=env, check=True,
            )
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        if proc.stderr:
            stderr = proc.stderr.read()
            if stderr.strip():
                print(stderr, file=sys.stderr)


if __name__ == "__main__":
    main()
