#!/usr/bin/env python3
"""Run dynamic-state browser evidence on the exact release transformation."""

from __future__ import annotations

import argparse
import base64
import contextlib
import http.client
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path


@contextlib.contextmanager
def fixed_temp_dir(name: str):
    """A disposable directory with a stable name, for captures that render it.

    `tempfile.TemporaryDirectory` appends a random suffix, and this harness
    writes its camera-card path into the Ingest surface — so the suffix lands in
    the screenshot. Two captures of the same build then differ in those pixels
    and therefore in sha256, which makes every baseline showing the path
    permanently unbindable: rebinding is undone by the next capture. Four
    package-dynamic baselines were in that state, and it read as evidence drift
    for three days.

    Concurrent captures would collide on the fixed name. This harness does not
    support running twice at once regardless: it binds a fixed port.
    """
    path = Path(tempfile.gettempdir()) / name
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    try:
        yield str(path)
    finally:
        shutil.rmtree(path, ignore_errors=True)


ROOT = Path(__file__).resolve().parents[1]
STAGE_SCRIPT = ROOT / "apps/shell/scripts/stage-release.py"
STAGED = ROOT / "apps/shell/build/pipeline-release"
# The bundle takes its name from tauri.conf.json productName, so a rename must
# not strand this path. test_runtime_paths pins that value equal to APP_NAME.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]
APP = ROOT / f"apps/shell/src-tauri/target/release/bundle/macos/{_PRODUCT_NAME}.app"
SEED = ROOT / "tests/seed_visual_state.py"
CAPTURE = ROOT / "tests/capture_dynamic_states.cjs"

SERVER_CODE = r"""
import sys
sys.path.insert(0, sys.argv[1])
stage, port, db = sys.argv[1:4]
import jobs
import serve

def synthetic(stages, delay):
    source = "import time\n"
    for name in stages:
        source += f"print('FILMROOM_STAGE|{name}|working in {name}', flush=True)\n"
        source += f"time.sleep({delay})\n"

    def parse(line, state):
        if not line.startswith("FILMROOM_STAGE|"):
            return {"detail": line}
        _, name, detail = line.split("|", 2)
        return {"stage": name, "detail": detail}

    return {
        "argv": lambda args, db_path: [sys.executable, "-u", "-c", source],
        "cwd": stage,
        "stages": stages,
        "parse": parse,
        "pre": lambda args, db_path: [],
    }

jobs.JOB_TYPES["analyze"] = synthetic(
    ["proxies", "features", "scoring", "ingest", "thumbnails", "detector tags"], 0.42
)
deliver_pre = jobs.JOB_TYPES["deliver_album"]["pre"]
reel_pre = jobs.JOB_TYPES["render_reel"]["pre"]
jobs.JOB_TYPES["deliver_album"] = synthetic(["preflight", "render", "verify"], 0.55)
jobs.JOB_TYPES["deliver_album"]["pre"] = deliver_pre
jobs.JOB_TYPES["render_reel"] = synthetic(["preflight", "render", "verify"], 0.55)
jobs.JOB_TYPES["render_reel"]["pre"] = reel_pre
sys.argv = ["serve.py", "--port", port, "--db", db]
serve.main()
"""


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(port: int, process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stderr = process.stderr.read() if process.stderr else ""
            raise AssertionError(
                f"dynamic staged server exited {process.returncode}: {stderr}"
            )
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            connection.request("GET", "/api/doctor")
            response = connection.getresponse()
            response.read()
            connection.close()
            if response.status == 200:
                return
        except OSError:
            time.sleep(0.05)
    raise AssertionError("dynamic staged server did not become ready")


# A real 36x64 JPEG, not a stub. The synthetic .MP4 bytes below can be
# arbitrary because nothing decodes them, but a thumbnail IS decoded: a
# zero-byte or text .jpg still fires the img `onerror` path, so a stub here
# would leave the baseline identical and the fixture a silent no-op.
PLACEHOLDER_THUMB_JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABQODxIPDRQSEBIXFRQYHjIhHhwcHj0sLiQySUBM"
    "S0dARkVQWnNiUFVtVkVGZIhlbXd7gYKBTmCNl4x9lnN+gXz/2wBDARUXFx4aHjshITt8U0ZT"
    "fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHx8fHz/wAAR"
    "CABAACQDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAb/xAAUEAEAAAAAAAAAAAAA"
    "AAAAAAAA/8QAFAEBAAAAAAAAAAAAAAAAAAAAAP/EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAM"
    "AwEAAhEDEQA/AJkAAAAAAAAAAAAAAAAAAAAAAAH/2Q=="
)


def add_ready_event(db: Path, media_root: Path) -> None:
    source_path = media_root / "synthetic" / "READY-CARD.MP4"
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_bytes(b"synthetic reviewed handoff source")
    con = sqlite3.connect(db)
    try:
        source_id = con.execute(
            """INSERT INTO sources
               (path,content_hash,mode,duration_s,width,height,fps,shot_date,venue,event_name)
               VALUES (?,?,'per-play',24,1080,1920,30,'2026-07-23','Synthetic Court',
                       'Ready Event')""",
            (
                str(source_path),
                "film-room-dynamic-ready-source-v1",
            ),
        ).lastrowid
        for index, decision in enumerate(("keep", "pick"), start=1):
            clip_id = con.execute(
                """INSERT INTO clips
                   (source_id,label,start_s,end_s,origin,proxy_path)
                   VALUES (?,?,?,?, 'operator-trigger', ?)""",
                (
                    source_id,
                    f"READY-{index:02d}",
                    float((index - 1) * 12),
                    float(index * 12),
                    f"data/proxies/Ready Event/READY-{index:02d}.mp4",
                ),
            ).lastrowid
            # Deliberately asymmetric. READY-02 gets a real thumbnail so the
            # `ready` baselines photograph the ready path — until now this
            # fixture wrote proxy_path rows and no files at all, so every tile
            # resolved to nothing and the baselines blessed the browser's own
            # broken-image glyph as the normal look of a ready Handoff. That was
            # also an active source of capture nondeterminism: two shots of the
            # same build differed by whether the placeholder had landed yet,
            # which is what the `img.complete` wait in capture_dynamic_states.cjs
            # exists to absorb. READY-01 keeps no thumbnail on purpose, so one
            # tile still exercises the missing-asset placeholder that Handoff and
            # Deliver now render. Removing that asymmetry removes the only live
            # coverage of the degraded path in these baselines.
            if index == 2:
                thumb = media_root / "data/thumbs/Ready Event" / f"READY-{index:02d}.jpg"
                thumb.parent.mkdir(parents=True, exist_ok=True)
                thumb.write_bytes(PLACEHOLDER_THUMB_JPEG)
            con.execute(
                """INSERT INTO reviews
                   (clip_id,queue,decision,rationale,decided_at)
                   VALUES (?,'reel',?,?,'2026-07-23 09:00:00')""",
                (clip_id, decision, "synthetic dynamic-state fixture"),
            )
        con.commit()
    finally:
        con.close()


def add_initial_jobs(db: Path) -> None:
    con = sqlite3.connect(db)
    try:
        con.execute(
            """INSERT INTO jobs (type,event,args,status,stage,detail)
               VALUES ('analyze','Dynamic Event',?,'queued','proxies',
                       'waiting for the supervised runner')""",
            (json.dumps({
                "event_dir": "/synthetic/camera-card/Dynamic Event",
                "event": "Dynamic Event",
            }),),
        )
        con.commit()
    finally:
        con.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--package",
        action="store_true",
        help="exercise the exact unsigned app's bundled runtime and pipeline",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.package:
        resources = APP / "Contents/Resources"
        staged = resources / "pipeline"
        runtime_python = resources / "vendor/python-runtime/bin/python3"
        assert APP.is_dir(), "build the exact unsigned app before --package"
        assert runtime_python.is_file(), "unsigned app is missing its Python runtime"
        assert staged.is_dir(), "unsigned app is missing its release pipeline"
    else:
        subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
        resources = ROOT
        staged = STAGED
        runtime_python = Path(sys.executable)

    with fixed_temp_dir("filmroom-dynamic-visual") as td:
        temporary = Path(td)
        app_root = temporary / "app-data"
        config = app_root / "config"
        archive = temporary / "archive"
        finished = temporary / "finished"
        camera_card = temporary / "camera-card" / "Dynamic Event"
        for path in (config, archive, finished, camera_card):
            path.mkdir(parents=True)
        (camera_card / "C0001.MP4").write_bytes(b"synthetic dynamic-state fixture")
        (config / "operator.json").write_text(
            json.dumps({
                "archive_mount_base": str(archive),
                "workbench_dest": str(finished),
                "raw_globs": ["C*.MP4"],
            }, indent=2) + "\n",
            encoding="utf-8",
        )

        db = app_root / "filmroom.db"
        subprocess.run(
            [
                str(runtime_python),
                "-B",
                str(SEED),
                "--db",
                str(db),
                "--media-root",
                str(app_root),
                "--schema",
                str(staged / "schema.sql"),
            ],
            cwd=ROOT,
            check=True,
        )
        add_ready_event(db, app_root)

        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_DATA_DIR": str(app_root),
            "FILMROOM_CONFIG_DIR": str(config),
            "FILMROOM_PROFILE": "release",
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "FILMROOM_AUDIT_DB": str(db),
            "FILMROOM_AUDIT_CAMERA_CARD": str(camera_card),
            "FILMROOM_DYNAMIC_RESOURCE_ROOT": str(resources),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        if args.package:
            env.update({
                "FILMROOM_DYNAMIC_CAPTURE_PREFIX": "package-",
                "FILMROOM_DYNAMIC_RECEIPT": str(
                    ROOT / "tests/visual/receipts/package-dynamic-work-state-matrix.json"
                ),
                "FILMROOM_DYNAMIC_PROFILE": (
                    "exact unsigned app bundle with bundled Python/runtime/resources "
                    "and disposable synthetic supervised workers"
                ),
                "FILMROOM_DYNAMIC_EVIDENCE_BOUNDARY": (
                    "exact-package runtime, resource, browser, and job-runner evidence; "
                    "not a native-window, real-footage, founder-outcome, "
                    "assistive-technology, signed-distribution, or "
                    "human-comprehension receipt"
                ),
                "FILMROOM_PRODUCT_REVISION": subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=ROOT,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip(),
                "FILMROOM_PYTHON": str(runtime_python),
                "PATH": (
                    str(resources / "vendor/ffmpeg-bin")
                    + os.pathsep
                    + env.get("PATH", "")
                ),
            })
        process = subprocess.Popen(
            [
                str(runtime_python),
                "-B",
                "-c",
                SERVER_CODE,
                str(staged),
                str(port),
                str(db),
            ],
            cwd=staged,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_ready(port, process)
            # Insert the queued record after jobs.ensure() so it is an actual
            # current queued state rather than correctly becoming orphaned.
            add_initial_jobs(db)
            subprocess.run(["node", str(CAPTURE)], cwd=ROOT, env=env, check=True)
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
    boundary = "unsigned package" if args.package else "staged release transform"
    print(f"exact {boundary} dynamic-state browser receipt: PASS")


if __name__ == "__main__":
    main()
