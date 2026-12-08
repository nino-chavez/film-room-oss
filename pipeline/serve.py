#!/usr/bin/env python3
"""film-room review queue server (DP-3: queue, not verdicts).

  python3 serve.py [--port 8765] [--db ../data/filmroom.db]

Serves the queue UI, a small JSON API over the timeline DB, and media with
HTTP Range support (required for <video> seeking and #t= fragments).
Local-first: binds 127.0.0.1 only.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import captions
import club
import copy_gate
import export_clipmap
import handoff_package
import jobs
import lifecycle
import make_thumbs
import policy_ledger
import queue_worth
import taxonomy
from deliver_album import grade_chain
from filmroom import (APP_NAME, APP_ROOT, CAPTURE_ORDER_SQL, CONFIG_DIR,
                      CONFIRM_WIPE, DATA_DIR,
                      OPERATOR_CONFIG,
                      OPERATOR_KEYS, RESOURCE_ROOT, ROOT, DB_DEFAULT,
                      OperatorConfigError, clip_bounds, connect, content_hash,
                      ffprobe, export_document, freshness_windows,
                      init_db, operator_value, reset_operator_cache,
                      open_database, resolve_stored_path, reveal_in_file_manager,
                      rights_defaults, stored_path)

HERE = Path(__file__).resolve().parent
CHUNK = 1 << 16
RENDER_DIR = DATA_DIR / "renders"
_render_proc: subprocess.Popen | None = None

# Persisted identity, NOT a display string: this is the event_name stored in the
# sources table and the directory name under data/proxies and data/thumbs. It is
# deliberately not derived from APP_NAME — renaming the product must not orphan
# the sample event on an installed machine. See filmroom.APP_NAME.
#
# DECIDED AT RENAME TIME, 2026-08-11 (the fork was found by the 2026-07-26 dry
# run, not guessed; Decision 0067 sweep phase 3 resolved it). event_name IS
# rendered — app.html prints it in the Library monitor line — so a fresh install
# of a renamed product would show an event still carrying the old brand. The two
# options, with the cost of each:
#   (a) keep pinned — every future install shows the old brand name forever;
#   (b) derive f"{APP_NAME} Sample" — correct for new installs, but an existing
#       install's sample stops matching the app.html practice-guide comparison
#       and degrades to an ordinary event (cosmetic; affects current beta users).
# (b) TAKEN 2026-08-11, when APP_NAME changed to "Cutting Board" under Decision
# 0067 — the condition this comment named in advance.
# The affected population is the current internal alpha, small
# enough to name; a permanently wrong brand on every future install is the worse
# trade. The degradation is exactly one thing: an existing install's retained
# sample keeps its old event_name, so `eventFilter === '{{SAMPLE_EVENT}}'` in
# app.html no longer matches and the practice guide stops rendering for it. No
# data moves and nothing is orphaned — help.html #first-run says so in the UI.
SAMPLE_EVENT = f"{APP_NAME} Sample"

BRAND_CONFIG = CONFIG_DIR / "brand-assets.json"
RELEASE_PROFILE = os.environ.get("FILMROOM_PROFILE") == "release"
STATE_CHANGE_LOCK = threading.RLock()
PAGES = {
    "/": "app.html",
    "/index.html": "app.html",
    "/setup": "setup.html",
    "/help": "help.html",
    "/release-info": "release-info.html",
}
# FILMROOM_PILOT_START
PAGES.update({"/mock": "mock.html", "/classic": "queue.html"})
# FILMROOM_PILOT_END


# Page templating is a literal token swap, not a template engine: the pages ship
# as static HTML with no build step (see the /ui.css note below), so the product
# name is injected at serve time from the constants above.
_PAGE_TOKENS = {
    "{{APP_NAME}}": APP_NAME,
    "{{APP_NAME_UPPER}}": APP_NAME.upper(),
    "{{CONFIRM_WIPE}}": CONFIRM_WIPE,
    "{{SAMPLE_EVENT}}": SAMPLE_EVENT,
}


def page_text(name: str) -> str:
    """The exact page text the browser receives, tokens already resolved."""
    text = (HERE / name).read_text(encoding="utf-8")
    for token, value in _PAGE_TOKENS.items():
        text = text.replace(token, value)
    return text


def _inline_script_csp() -> str:
    """Bind inline scripts to their exact shipped bytes; event handlers stay blocked.

    Hashes MUST be computed from page_text(), not from the file on disk: the
    served bytes are the substituted ones, and hashing the raw template would
    block every inline script the moment APP_NAME stops being the token's own
    length-identical placeholder."""
    hashes: set[str] = set()
    pattern = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.I | re.S)
    for name in sorted(set(PAGES.values())):
        if not (HERE / name).is_file():
            continue
        for script in pattern.findall(page_text(name)):
            digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
            hashes.add(f"'sha256-{digest}'")
    return " ".join(sorted(hashes)) or "'none'"


INLINE_SCRIPT_CSP = _inline_script_csp()


def truth_frame_time(requested: float, duration_s: float, fps: float) -> float:
    """Keep a truth-frame seek on a decodable frame, including at video end."""
    duration_s = max(0.0, float(duration_s))
    fps = max(1.0, float(fps or 30.0))
    # ffmpeg receives a two-decimal seek below. Leave two frame intervals so
    # rounding cannot put the seek just beyond the final presentation timestamp.
    last_frame = max(0.0, duration_s - (2.0 / fps))
    return max(0.0, min(float(requested), last_frame))


def install_sample(con: sqlite3.Connection) -> dict:
    """Install one privacy-safe practice clip into app data, idempotently."""
    source = HERE / "sample" / "film-room-sample.mp4"
    if not source.is_file():
        raise FileNotFoundError("the onboarding sample is not bundled in this build")
    # Use the same owned proxy/thumb layout as real ingests so the normal
    # media and poster URL transforms work without a sample-only exception.
    dest = DATA_DIR / "proxies" / SAMPLE_EVENT / "SAMPLE-001.mp4"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or content_hash(dest) != content_hash(source):
        shutil.copy2(source, dest)
    probe = ffprobe(dest)
    path = stored_path(dest)
    con.execute(
        """INSERT INTO sources
             (path, content_hash, mode, duration_s, width, height, fps,
              shot_date, venue, event_name)
           VALUES (?, ?, 'per-play', ?, ?, ?, ?, NULL, 'Practice project', ?)
           ON CONFLICT(path) DO UPDATE SET
             content_hash=excluded.content_hash, duration_s=excluded.duration_s,
             width=excluded.width, height=excluded.height, fps=excluded.fps,
             venue=excluded.venue, event_name=excluded.event_name""",
        (path, content_hash(dest), probe["duration_s"], probe["width"],
         probe["height"], probe["fps"], SAMPLE_EVENT),
    )
    source_id = con.execute("SELECT id FROM sources WHERE path = ?", (path,)).fetchone()["id"]
    con.execute(
        """INSERT INTO clips (source_id, label, start_s, end_s, origin, proxy_path)
           VALUES (?, 'SAMPLE-001', 0, ?, 'operator-trigger', ?)
           ON CONFLICT(label) DO UPDATE SET source_id=excluded.source_id,
             start_s=0, end_s=excluded.end_s, proxy_path=excluded.proxy_path""",
        (source_id, probe["duration_s"], path),
    )
    # Decision 0070: the practice clip is ingested bare, like any new clip.
    # It no longer writes generated features, analysis identities, or
    # apex/play-end events; rows an older build wrote stay as history.
    duration = probe["duration_s"]
    poster_s = min(2.6, duration * 0.45)
    con.commit()

    thumb = DATA_DIR / "thumbs" / SAMPLE_EVENT / "SAMPLE-001.jpg"
    thumb.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{poster_s:.2f}", "-i", str(dest),
         "-frames:v", "1", "-q:v", "3", str(thumb)],
        capture_output=True,
        check=False,
    )
    return {"ok": True, "event": SAMPLE_EVENT, "label": "SAMPLE-001"}


def _first_run(con) -> bool:
    """Nothing configured AND nothing ingested — the unambiguous fresh-machine
    state. '/' serves the setup surface instead of an empty console; once the
    operator saves config (or anything lands in the DB) the console is back
    and /setup stays reachable for edits."""
    if OPERATOR_CONFIG.exists():
        return False
    return con.execute("SELECT COUNT(*) AS n FROM clips").fetchone()["n"] == 0


def _valid_raw_glob(value) -> bool:
    return (
        isinstance(value, str)
        and bool(value.strip())
        and "/" not in value
        and "\\" not in value
        and ".." not in value
        and "**" not in value
        and "\x00" not in value
        and "\n" not in value
        and "\r" not in value
    )


def _operator_setup_state() -> dict:
    """Read real-footage setup independently from sample/library state.

    Installing the practice clip is not evidence that the operator chose an
    archive, a finished-work destination, or a camera filename contract.
    Existing valid operator.json files remain the authority; missing, partial,
    or unreadable files become an in-app setup requirement.
    """
    config = {}
    for key in OPERATOR_KEYS:
        try:
            value = operator_value(key)
        except OperatorConfigError:
            continue
        if key == "raw_globs":
            if (isinstance(value, list) and value
                    and all(_valid_raw_glob(item) for item in value)):
                config[key] = [item.strip() for item in value]
        elif isinstance(value, str) and value.strip():
            config[key] = value.strip()
    try:
        originals_dest = operator_value("originals_dest")
    except OperatorConfigError:
        originals_dest = None
    if isinstance(originals_dest, str) and originals_dest.strip():
        expanded = Path(originals_dest).expanduser()
        if expanded.is_absolute():
            config["originals_dest"] = originals_dest.strip()
    missing = [key for key in OPERATOR_KEYS if key not in config]
    return {
        "ready": not missing,
        "copy_ready": "originals_dest" in config and not missing,
        "config": config,
        "missing": missing,
    }


def _doctor(con) -> dict:
    """Capability probes, not presence checks (cold walk #1: python present/
    wrong version, mount present/wrong account, ffmpeg present/wrong build).
    Each check: status ok|warn|fail, plain-language detail, fix when not ok."""
    checks = {}

    ff = shutil.which("ffmpeg")
    if not ff:
        checks["ffmpeg"] = {
            "status": "fail", "label": "Video engine",
            "detail": "ffmpeg was not found",
            "fix": "The packaged app carries its own. Running from source, "
                   "install an ffmpeg build that includes the vidstab and "
                   "colortemperature filters."}
    elif jobs._ffmpeg_has("vidstabdetect", "vidstabtransform", "colortemperature"):
        checks["ffmpeg"] = {
            "status": "ok", "label": "Video engine",
            "detail": "ffmpeg found, stabilization and grading filters confirmed"}
    else:
        checks["ffmpeg"] = {
            "status": "fail", "label": "Video engine",
            "detail": "an ffmpeg exists but it can't stabilize or grade "
                      "(missing vidstab/colortemperature filters)",
            "fix": "Install a build with --enable-libvidstab — the default "
                   "brew build may not include it."}
    if not shutil.which("ffprobe"):
        checks["ffprobe"] = {
            "status": "fail", "label": "Video inspector",
            "detail": "ffprobe was not found",
            "fix": "ffprobe ships alongside ffmpeg — install the same build."}
    else:
        checks["ffprobe"] = {"status": "ok", "label": "Video inspector",
                             "detail": "ffprobe found"}

    setup = _operator_setup_state()
    vals = {key: setup["config"].get(key) for key in OPERATOR_KEYS}
    originals_dest = setup["config"].get("originals_dest")
    if vals["archive_mount_base"] is None:
        checks["storage"] = {
            "status": "warn", "label": "Footage archive",
            "detail": "no archive location set",
            "fix": f"Point {APP_NAME} at the folder your raw footage backs up "
                   "to (a cloud-synced folder, NAS path, or external disk)."}
    elif Path(str(vals["archive_mount_base"])).expanduser().exists():
        checks["storage"] = {
            "status": "ok", "label": "Footage archive",
            "detail": f"archive reachable at {vals['archive_mount_base']}"}
    else:
        checks["storage"] = {
            "status": "warn", "label": "Footage archive",
            "detail": f"archive set to {vals['archive_mount_base']} but that "
                      "folder isn't reachable right now",
            "fix": "Is the drive mounted, and signed into the right account? "
                   "The path must exist on this machine."}
    if vals["workbench_dest"] is None:
        checks["workbench"] = {
            "status": "warn", "label": "Finished-work folder",
            "detail": "no workbench folder set",
            "fix": "Choose where finished clips and handoff folders should land."}
    else:
        dest = Path(str(vals["workbench_dest"])).expanduser()
        checks["workbench"] = {
            "status": "ok", "label": "Finished-work folder",
            "detail": f"{vals['workbench_dest']}"
                      + ("" if dest.exists() else " (will be created on first use)")}
    if not vals["raw_globs"]:
        checks["raw_globs"] = {
            "status": "warn", "label": "Camera file pattern",
            "detail": "no camera filename pattern set",
            "fix": f"Tell {APP_NAME} what your camera names its files "
                   "(default: *.MP4 and *.mp4)."}
    else:
        checks["raw_globs"] = {
            "status": "ok", "label": "Camera file pattern",
            "detail": ", ".join(map(str, vals["raw_globs"]))}
    if originals_dest:
        destination = Path(str(originals_dest)).expanduser()
        checks["originals"] = {
            "status": "ok", "label": "Verified originals",
            "detail": f"{originals_dest}"
                      + ("" if destination.exists()
                         else " (will be created on first verified copy)")}
    else:
        checks["originals"] = {
            "status": "warn", "label": "Verified originals",
            "detail": "no destination chosen; local-folder preparation still works",
            "fix": "Choose this folder to copy and verify removable cards "
                   "before preparing them."}

    # I-2: two marks with two owners — the club's overlay and the operator's
    # own wordmark (club.ROLES). Both are resolved through club.py so the
    # doctor checks the same files a render will actually composite.
    try:
        found = club.assets()
        missing = [str(p) for p in found.values() if not p.is_file()]
        if missing:
            brand = {"status": "warn", "label": "Your brand on the clips",
                     "detail": "these marks are named but aren't on disk: "
                               + ", ".join(missing),
                     "fix": "Re-add the PNGs on this page — they get copied "
                            "into the app so a moved original can't change "
                            "work you already delivered."}
        else:
            brand = {"status": "ok", "label": "Your brand on the clips",
                     "detail": ", ".join(f"{club.ROLES[k]}: {p.name}"
                                         for k, p in found.items())}
    except FileNotFoundError:
        brand = {"status": "warn", "label": "Your brand on the clips",
                 "detail": "no marks configured — you can review and cut "
                           "without them, but publishing waits until they're set",
                 "fix": "Add the club's vertical watermark and your own "
                        "horizontal wordmark (PNG with transparency)."}
    except club.BrandConfigError as e:
        # configured-but-broken is a repair job, not an empty state
        brand = {"status": "fail", "label": "Your brand on the clips",
                 "detail": str(e), "fix": "Re-save your marks from this page."}
    checks["brand"] = brand

    n = con.execute("SELECT COUNT(*) AS n FROM clips").fetchone()["n"]
    checks["library"] = {
        "status": "ok", "label": "Library",
        "detail": f"{n} {'clip' if n == 1 else 'clips'} in the library" if n
                  else "empty — ingest your first event when setup is done"}
    doctor_config = {k: v for k, v in vals.items() if v is not None}
    if originals_dest:
        doctor_config["originals_dest"] = originals_dest
    return {"first_run": _first_run(con),
            "operator_ready": setup["ready"],
            "copy_ready": setup["copy_ready"],
            "config": doctor_config,
            "checks": checks}


def caption_drafts(con, event: str, platform: str) -> list[dict]:
    """Per-pick caption drafts for an event, operator edits overlaid."""
    club = captions.load_club()
    rows = con.execute(
        """SELECT c.id, c.label FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE (?1 = '' OR s.event_name = ?1)
             AND (SELECT decision FROM reviews WHERE clip_id = c.id
                  ORDER BY decided_at DESC LIMIT 1) = 'pick'
           ORDER BY c.label""", (event,)).fetchall()
    out = []
    for r in rows:
        d = captions.draft_for_clip(con, r["id"], platform, club)
        saved = con.execute(
            """SELECT text, updated_at, status, status_note FROM captions
               WHERE clip_id = ? AND platform = ?""",
            (r["id"], platform)).fetchone()
        text = saved["text"] if saved else d["text"]
        out.append({**d, "label": r["label"], "draft": d["text"],
                    "text": text,
                    "edited": bool(saved),
                    "edited_at": saved["updated_at"] if saved else None,
                    # F13: saved status (generated drafts have none) + a live
                    # lint of what's on screen — a blocklist entry added after
                    # an approval surfaces here, not silently at export
                    "status": saved["status"] if saved else None,
                    "status_note": saved["status_note"] if saved else None,
                    "flags": copy_gate.lint(text)})
    return out


def render_running() -> bool:
    return _render_proc is not None and _render_proc.poll() is None


def render_status(event: str | None = None) -> dict:
    status = {"rendering": render_running(), "last": None}
    if event:
        sidecar = RENDER_DIR / event / "reel.json"
    else:
        sidecars = sorted(
            RENDER_DIR.glob("**/reel.json"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        ) if RENDER_DIR.is_dir() else []
        sidecar = sidecars[0] if sidecars else RENDER_DIR / "reel.json"
    reel = sidecar.with_name("reel.mp4")
    if sidecar.exists() and reel.exists() and not status["rendering"]:
        meta = json.loads(sidecar.read_text())
        probe = ffprobe(reel)
        try:
            media_rel = reel.resolve().relative_to(APP_ROOT.resolve())
        except ValueError:
            media_rel = reel.resolve().relative_to(RESOURCE_ROOT.resolve())
        status["last"] = {"clips": [c["label"] for c in meta["clips"]],
                          "duration_s": probe["duration_s"],
                          "event": meta.get("event"),
                          "url": "/media/" + urllib.parse.quote(
                              str(media_rel), safe="/"
                          )}
    return status


def _artifact_job(con: sqlite3.Connection, event: str, job_type: str):
    return con.execute(
        """SELECT id, args, finished_at FROM jobs
           WHERE event = ? AND type = ? AND status = 'done'
           ORDER BY id DESC LIMIT 1""",
        (event, job_type),
    ).fetchone()


def _artifact_bytes(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    if not path.is_dir():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def _artifact_manifest_matches(sidecar: dict, job_args: dict, key: str) -> bool:
    """A local file is the recorded job's artifact only when provenance agrees."""
    expected = job_args.get(key)
    return isinstance(expected, dict) and sidecar.get("job_manifest") == expected


def deliver_state(con: sqlite3.Connection, event: str) -> dict:
    """Durable Deliver state backed by Review, jobs, and real local sidecars.

    A completed job alone is not an artifact and a stray file alone is not a
    recorded completion. Generated files exposes only their intersection.
    """
    exclusions = [
        dict(row)
        for row in con.execute(
            """SELECT oe.output_type, c.label, oe.excluded_at
               FROM output_exclusions oe
               JOIN clips c ON c.id = oe.clip_id
               WHERE oe.event_name = ?
               ORDER BY oe.output_type, c.label""",
            (event,),
        )
    ]
    artifacts = []

    album_job = _artifact_job(con, event, "deliver_album")
    album_dir = DATA_DIR / "deliver" / event / "album"
    album_sidecar = album_dir / "manifest.json"
    if album_job and album_sidecar.is_file():
        try:
            manifest = json.loads(album_sidecar.read_text())
        except (OSError, json.JSONDecodeError):
            manifest = {}
        args = json.loads(album_job["args"] or "{}")
        entries = manifest.get("clips") or []
        members_exist = bool(entries) and all(
            isinstance(entry.get("file"), str)
            and (album_dir / entry["file"]).is_file()
            for entry in entries
        )
        if members_exist and _artifact_manifest_matches(manifest, args, "manifest"):
            artifacts.append({
                "id": "reviewed",
                "kind": "MP4 set",
                "name": (
                    (manifest.get("settings") or {}).get("delivery_name")
                    or args.get("delivery_name")
                    or f"{event} reviewed clips"
                ),
                "count": len(entries),
                "duration_s": round(sum(
                    float((entry.get("qa") or {}).get("duration_s")
                          or entry.get("duration_s") or 0)
                    for entry in entries
                ), 2),
                "size_bytes": _artifact_bytes(album_dir),
                "completed_at": album_job["finished_at"],
                "sidecar": True,
                "reveal": "reviewed",
            })

    reel_job = _artifact_job(con, event, "render_reel")
    reel_dir = RENDER_DIR / event
    reel_sidecar = reel_dir / "reel.json"
    reel_file = reel_dir / "reel.mp4"
    if reel_job and reel_sidecar.is_file() and reel_file.is_file():
        try:
            reel_meta = json.loads(reel_sidecar.read_text())
        except (OSError, json.JSONDecodeError):
            reel_meta = {}
        reel_args = json.loads(reel_job["args"] or "{}")
        reel_valid = (
            reel_meta.get("event") == event
            and bool(reel_meta.get("clips"))
            and _artifact_manifest_matches(reel_meta, reel_args, "manifest")
        )
        if reel_valid:
            artifacts.append({
                "id": "highlights",
                "kind": "MP4",
                "name": reel_args.get("reel_name") or f"{event} highlight reel",
                "count": len(reel_meta.get("clips") or []),
                "duration_s": float(
                    (reel_meta.get("qa") or {}).get("duration_s") or 0
                ),
                "size_bytes": reel_file.stat().st_size,
                "completed_at": reel_job["finished_at"],
                "sidecar": True,
                "reveal": "highlights",
                "url": "/media/" + urllib.parse.quote(
                    str(reel_file.resolve().relative_to(APP_ROOT.resolve())),
                    safe="/",
                ),
            })

    report_job = _artifact_job(con, event, "delivery_report")
    report_file = DATA_DIR / "reports" / f"{event}.html"
    report_sidecar = report_file.with_suffix(".json")
    report_sidecar_valid = False
    if report_sidecar.is_file():
        try:
            report_meta = json.loads(report_sidecar.read_text())
            report_sidecar_valid = (
                report_meta.get("event") == event
                and report_meta.get("artifact") == report_file.name
                and _artifact_manifest_matches(
                    report_meta,
                    json.loads(report_job["args"] or "{}") if report_job else {},
                    "report_manifest",
                )
            )
        except (OSError, json.JSONDecodeError):
            report_sidecar_valid = False
    if report_job and report_file.is_file() and report_sidecar_valid:
        report_args = json.loads(report_job["args"] or "{}")
        artifacts.append({
            "id": "report",
            "kind": "HTML",
            "name": report_args.get("title") or f"{event} event report",
            "count": 1,
            "duration_s": None,
            "size_bytes": report_file.stat().st_size + report_sidecar.stat().st_size,
            "completed_at": report_job["finished_at"],
            "sidecar": True,
            "reveal": "report",
            "url": "/media/" + urllib.parse.quote(
                str(report_file.resolve().relative_to(APP_ROOT.resolve())),
                safe="/",
            ),
        })

    return {"event": event, "exclusions": exclusions, "artifacts": artifacts}


def _handoff_root(job: sqlite3.Row | dict) -> Path | None:
    try:
        args = json.loads(job["args"] or "{}")
        manifest = args.get("manifest")
        if isinstance(manifest, dict) and manifest.get("final_path"):
            root = Path(str(manifest["final_path"])).expanduser()
            if not root.is_absolute():
                return None
            return root
        destination = str(args.get("destination") or "").strip()
        if not destination:
            destination = str(operator_value("workbench_dest"))
        name = handoff_package._safe_name(
            str(args.get("package_name") or f"{job['event']} editor handoff")
        )
    except (json.JSONDecodeError, KeyError, ValueError, OperatorConfigError):
        return None
    return Path(destination).expanduser() / name


def _completed_handoff(
    con: sqlite3.Connection,
    event: str,
    *,
    package_id: str | None = None,
    mode: str | None = None,
    manifest_digest: str | None = None,
    verify_media_hashes: bool = False,
) -> tuple[dict, Path, dict] | None:
    """Resolve only a completed package bound to its exact supervised job."""
    for candidate in con.execute(
        """SELECT * FROM jobs
           WHERE type = 'handoff_package' AND event = ? AND status = 'done'
           ORDER BY id DESC""",
        (event,),
    ):
        try:
            candidate_args = json.loads(candidate["args"] or "{}")
            expected = handoff_package._validated_manifest(
                candidate_args.get("manifest") or {}
            )
        except (json.JSONDecodeError, ValueError):
            continue
        if package_id is not None and expected["package_id"] != package_id:
            continue
        if mode is not None and expected["mode"] != mode:
            continue
        if (
            manifest_digest is not None
            and expected["manifest_digest"] != manifest_digest
        ):
            continue
        root = _handoff_root(candidate)
        if root is None or str(root) != str(expected["final_path"]):
            continue
        try:
            completed = handoff_package.validate_completed_package(
                root,
                expected,
                verify_media_hashes=verify_media_hashes,
            )
        except (OSError, ValueError):
            continue
        return dict(candidate), root, completed
    return None


def handoff_state(con: sqlite3.Connection, event: str) -> dict:
    """Exact, read-only state for the approved target-aware Handoff workspace."""
    rows = con.execute(
        """SELECT c.id, c.label, c.proxy_path, s.path AS source_path,
                  (SELECT decision FROM reviews
                   WHERE clip_id = c.id AND queue = 'reel'
                   ORDER BY id DESC LIMIT 1) AS decision,
                  (SELECT decided_at FROM reviews
                   WHERE clip_id = c.id AND queue = 'reel'
                   ORDER BY id DESC LIMIT 1) AS decided_at
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE s.event_name = ? AND c.origin = 'operator-trigger'
           ORDER BY c.label""",
        (event,),
    ).fetchall()
    counts = {"keep": 0, "highlight": 0, "reject": 0, "undecided": 0}
    media = []
    latest_decision = ""
    source_bytes = 0
    unavailable = []
    measured_sources: set[str] = set()
    for row in rows:
        decision = row["decision"]
        key = "highlight" if decision == "pick" else decision
        if key not in counts:
            key = "undecided"
        counts[key] += 1
        latest_decision = max(latest_decision, str(row["decided_at"] or ""))
        if decision in {"keep", "pick"}:
            source = resolve_stored_path(row["source_path"])
            source_key = str(source.resolve(strict=False))
            if source_key not in measured_sources:
                measured_sources.add(source_key)
                if source.is_file():
                    source_bytes += source.stat().st_size
                else:
                    unavailable.append(row["label"])
            media.append({
                "label": row["label"],
                "decision": "Highlight" if decision == "pick" else "Keep",
                "proxy": row["proxy_path"],
            })

    tag_rows = con.execute(
        """SELECT e.payload FROM events e
           JOIN clips c ON c.id = e.clip_id
           JOIN sources s ON s.id = c.source_id
           JOIN reviews r ON r.id = (
             SELECT MAX(id) FROM reviews
             WHERE clip_id = c.id AND queue = 'reel'
           )
           WHERE s.event_name = ? AND e.type = 'action_tag'
             AND e.provenance LIKE 'mine_rationales%'
             AND r.decision IN ('keep', 'pick')""",
        (event,),
    ).fetchall()
    tag_counts: dict[str, int] = {}
    for row in tag_rows:
        try:
            tag = json.loads(row["payload"] or "{}").get("tag")
        except json.JSONDecodeError:
            tag = None
        if tag:
            tag_counts[str(tag)] = tag_counts.get(str(tag), 0) + 1

    matches = handoff_package.match_map(con, event)
    included_labels = {item["label"] for item in media}
    match_groups = (
        sorted({matches[label] for label in included_labels})
        if matches else []
    )

    job = con.execute(
        """SELECT * FROM jobs WHERE type = 'handoff_package' AND event = ?
           ORDER BY id DESC LIMIT 1""",
        (event,),
    ).fetchone()
    job_doc = dict(job) if job else None
    job_args = {}
    if job_doc:
        try:
            job_args = json.loads(job_doc.get("args") or "{}")
        except json.JSONDecodeError:
            job_args = {}
        job_doc["args_doc"] = job_args

    completed = _completed_handoff(con, event)
    if completed:
        completed_job, root, manifest = completed
    else:
        completed_job = root = manifest = None

    current_snapshot = handoff_package.snapshot_hash(con, event)
    package_snapshot = (
        handoff_package.snapshot_hash(
            con,
            event,
            mode=manifest["mode"],
            organization=manifest["organization"],
            interchange_version=manifest["interchange_version"],
            builder_version=manifest["builder_version"],
        )
        if manifest else current_snapshot
    )
    state = "ready"
    if counts["undecided"]:
        state = "incomplete"
    if job:
        if job["status"] in {"queued", "running"}:
            state = "building"
        elif job["status"] in {"failed", "partial", "cancelled", "orphaned"}:
            state = "failed"
        elif job["status"] == "done" and manifest:
            manifest_snapshot = manifest.get("snapshot_hash")
            stale = (
                manifest_snapshot != package_snapshot
                if manifest_snapshot
                else bool(latest_decision and latest_decision > str(job["finished_at"] or ""))
            )
            state = "stale" if stale else "complete"
    elif manifest:
        manifest_snapshot = manifest.get("snapshot_hash")
        completed_at = str((completed_job or {}).get("finished_at") or "")
        stale = (
            manifest_snapshot != package_snapshot
            if manifest_snapshot
            else bool(latest_decision and latest_decision > completed_at)
        )
        state = "stale" if stale else "complete"
    return {
        "contract": "desktop-handoff-v1",
        "event": event,
        "total": len(rows),
        "reviewed": len(rows) - counts["undecided"],
        "counts": counts,
        "media_count": counts["keep"] + counts["highlight"],
        "decision_rows": len(rows) - counts["undecided"],
        "source_bytes": source_bytes,
        "unavailable_sources": unavailable,
        "confirmed_tags": tag_counts,
        "match_groups": match_groups,
        "preview": media[:8],
        "configured_destination": (
            str(operator_value("workbench_dest"))
            if _operator_setup_state()["ready"] else ""
        ),
        "state": state,
        "job": job_doc,
        "package_root": str(root) if root and manifest else None,
        "completed_job": completed_job,
        "manifest": manifest,
        "snapshot_hash": current_snapshot,
    }


def queue_reel(con: sqlite3.Connection) -> list[dict]:
    clips = [dict(r) for r in con.execute(
        """SELECT c.*, s.event_name, s.shot_date,
                  s.captured_at, s.lens,
                  s.width AS source_width, s.height AS source_height
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE c.origin = 'operator-trigger'
           ORDER BY """ + CAPTURE_ORDER_SQL)]
    for c in clips:
        c["features"] = {}
        for f in con.execute("SELECT name, value, provenance FROM features WHERE clip_id = ?",
                             (c["id"],)):
            c["features"].setdefault(f["provenance"], {})[f["name"]] = f["value"]
        c["events"] = []
        for e in con.execute(
                """SELECT type, start_s, end_s, payload FROM events
                   WHERE clip_id = ? AND type IN ('post_window', 'play_end', 'apex',
                                                  'match_boundary', 'moment')
                   ORDER BY id""", (c["id"],)):
            ev = dict(e)
            try:
                ev["payload"] = json.loads(ev["payload"]) if ev["payload"] else None
            except json.JSONDecodeError:
                pass
            c["events"].append(ev)
        latest = latest_review_record(con, c["id"], "reel")
        c["review"] = current_review(latest)
        c["review_rationale"] = latest["rationale"] if latest else None
        c["adjustment"] = clip_adjustment(con, c["id"])
        c["role"] = latest_role(con, c["id"])
        c["rights"] = latest_rights(con, c["id"])
        # slim history for membership-drift detection (decision as-of render time
        # vs now — latest-vs-previous is wrong for flip+revert sequences)
        c["review_history"] = [
            {"decision": r["decision"], "decided_at": r["decided_at"]}
            for r in con.execute(
                "SELECT decision, decided_at FROM reviews WHERE clip_id = ? "
                "AND queue = 'reel' ORDER BY id", (c["id"],))]
        c["tags"] = clip_tags(con, c["id"])
    return clips


def refresh_poster(clip: sqlite3.Row, time_s: float) -> None:
    """Replace one proxy poster with the current operator-marked moment."""
    proxy = resolve_stored_path(clip["proxy_path"])
    if not proxy.is_file():
        raise FileNotFoundError(f"proxy is unavailable: {proxy}")
    relative = proxy.resolve().relative_to((DATA_DIR / "proxies").resolve())
    poster = (DATA_DIR / "thumbs" / relative).with_suffix(".jpg")
    if not make_thumbs.write_poster(proxy, poster, time_s - clip["start_s"]):
        raise OSError("ffmpeg could not write the poster")


def refresh_clip_poster(con: sqlite3.Connection, clip_id: int) -> None:
    """Rewrite a clip's poster from the rule make_thumbs uses (current moment,
    else 20% into the trim). Best effort: callers have already
    committed the operator's change, and a missing proxy or failed ffmpeg run
    must not undo it."""
    clip = con.execute(
        "SELECT id, start_s, proxy_path FROM clips WHERE id = ?", (clip_id,)
    ).fetchone()
    if not clip or not clip["proxy_path"]:
        return
    try:
        proxy = resolve_stored_path(clip["proxy_path"])
        relative = proxy.resolve().relative_to((DATA_DIR / "proxies").resolve())
        poster = (DATA_DIR / "thumbs" / relative).with_suffix(".jpg")
        make_thumbs.write_poster(proxy, poster, make_thumbs.poster_time(con, proxy))
    except Exception:  # noqa: BLE001 — the poster is a derived convenience
        return


class MomentError(RuntimeError):
    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


def record_moment(con: sqlite3.Connection, label: str, time_s: float) -> dict:
    clip = con.execute(
        """SELECT c.id, c.source_id, c.start_s, c.end_s, c.proxy_path
           FROM clips c WHERE c.label = ?""",
        (label,),
    ).fetchone()
    if not clip:
        raise MomentError("unknown clip", 404)
    # Validate against the clip as decided (trim), not the original span:
    # resolve_window only honours moments inside the trim, so accepting one
    # outside it would show a mark the reel silently ignores.
    trim_start, trim_end = clip_bounds(con, clip["id"])
    if not trim_start < time_s < trim_end:
        raise MomentError("moment must be inside this clip's current trim", 409)
    previous_review = latest_review_record(con, clip["id"], "reel")
    decision_changed = not previous_review or previous_review["decision"] != "pick"
    if decision_changed:
        con.execute(
            """INSERT INTO reviews (clip_id, queue, decision, rationale,
                                    adjusted_start_s, adjusted_end_s)
               VALUES (?, 'reel', 'pick', ?, ?, ?)""",
            (clip["id"],
             previous_review["rationale"] if previous_review else None,
             previous_review["adjusted_start_s"] if previous_review else None,
             previous_review["adjusted_end_s"] if previous_review else None),
        )
    cur = con.execute(
        """INSERT INTO events
             (source_id, clip_id, type, start_s, end_s, provenance)
           VALUES (?, ?, 'moment', ?, ?, 'operator')""",
        (clip["source_id"], clip["id"], time_s, time_s),
    )
    # Commit the mark before touching ffmpeg: the moment is the operator's
    # editorial record and outlives the media. Holding the write lock through
    # a poster render would block a running ingest, and any failure after
    # this point must not lose the mark. The poster is a derived convenience.
    con.commit()
    poster = "refreshed"
    if not clip["proxy_path"]:
        poster = "unavailable"
    else:
        try:
            refresh_poster(clip, time_s)
        except Exception:  # noqa: BLE001 — a poster is never worth a lost mark
            poster = "unavailable"
    latest = latest_review_record(con, clip["id"], "reel")
    return {
        "moment": {
            "id": cur.lastrowid, "start_s": time_s, "end_s": time_s,
            "provenance": "operator", "poster": poster,
        },
        "decision_changed": decision_changed,
        "review": current_review(latest),
        "review_rationale": latest["rationale"] if latest else None,
    }


def queue_rally(con: sqlite3.Connection) -> list[dict]:
    clips = [dict(r) for r in con.execute(
        """SELECT c.*, s.path AS source_path, s.duration_s AS source_duration_s
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE c.origin = 'exp1b-segmenter' ORDER BY c.start_s""")]
    for c in clips:
        c["review"] = latest_review(con, c["id"], "rally")
    return clips


def clip_tags(con, clip_id: int) -> list[dict]:
    """Operator-authored action tags for a clip; detector rows remain history."""
    tags, seen = [], set()
    for e in con.execute(
            "SELECT payload, provenance FROM events WHERE clip_id = ? AND type = 'action_tag'",
            (clip_id,)):
        try:
            p = json.loads(e["payload"]) if e["payload"] else {}
        except json.JSONDecodeError:
            continue
        if not p.get("tag") or not e["provenance"].startswith("mine_rationales"):
            continue
        if p["tag"] in seen:
            continue
        seen.add(p["tag"])
        tags.append({"tag": p["tag"], "source": "operator", "provenance": e["provenance"]})
    return tags


def latest_role(con, clip_id: int) -> str | None:
    """Latest editorial role (F11) — append-only table, newest row wins."""
    r = con.execute(
        "SELECT role FROM editorial_roles WHERE clip_id = ? ORDER BY id DESC LIMIT 1",
        (clip_id,)).fetchone()
    return r["role"] if r else None


def latest_rights(con, clip_id: int) -> dict | None:
    """Latest rights facts (F12) — append-only table, newest row wins."""
    r = con.execute(
        """SELECT footage_credit, rights_status, decided_at FROM clip_rights
           WHERE clip_id = ? ORDER BY id DESC LIMIT 1""", (clip_id,)).fetchone()
    return dict(r) if r else None


def latest_review_record(con, clip_id: int, queue: str) -> dict | None:
    r = con.execute(
        """SELECT id, decision, rationale, adjusted_start_s, adjusted_end_s, decided_at
           FROM reviews WHERE clip_id = ? AND queue = ? ORDER BY id DESC LIMIT 1""",
        (clip_id, queue)).fetchone()
    return dict(r) if r else None


def current_review(record: dict | None) -> dict | None:
    # Decision 0041: an explicit append-only restoration row clears the current
    # editorial state without deleting any earlier operator decision. Its
    # rationale can still remain available to Review as operator-authored clip
    # context without putting the clip back into an output collection.
    return None if not record or record["decision"] == "undecided" else record


def latest_review(con, clip_id: int, queue: str) -> dict | None:
    return current_review(latest_review_record(con, clip_id, queue))


def clip_adjustment(con, clip_id: int) -> dict | None:
    """Current bounded nondestructive trim and light correction for one clip."""
    r = con.execute(
        """SELECT trim_start_s, trim_end_s, exposure, temperature, saturation,
                  contrast, updated_at
           FROM clip_adjustments WHERE clip_id = ?""", (clip_id,)).fetchone()
    return dict(r) if r else None


class Handler(BaseHTTPRequestHandler):
    db_path: Path = DB_DEFAULT

    def log_message(self, fmt, *args):  # quiet
        pass

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; "
            f"script-src 'self' {INLINE_SCRIPT_CSP}; style-src 'self' 'unsafe-inline'; "
            "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
            "form-action 'self'",
        )
        super().end_headers()

    def _json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            return  # browser cancelled a stale media/API request; normal on redraw

    def _trusted_browser_request(self) -> bool:
        """Reject DNS rebinding and browser cross-site requests.

        Loopback-only binding prevents network access, but without this guard a
        page open in the operator's browser could still submit simple POSTs to
        the local service. Requests without browser origin metadata remain
        available to local diagnostics and tests.
        """
        raw_host = self.headers.get("Host", "")
        host = raw_host.rsplit(":", 1)[0].strip("[]").casefold()
        if host not in {"127.0.0.1", "localhost", "::1"}:
            self._json({"error": "untrusted host"}, 403)
            return False
        if self.headers.get("Sec-Fetch-Site", "").casefold() == "cross-site":
            self._json({"error": "cross-site browser request refused"}, 403)
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urllib.parse.urlsplit(origin)
            origin_host = (parsed.hostname or "").casefold()
            if parsed.scheme not in {"http", "https"} or origin_host != host:
                self._json({"error": "cross-origin browser request refused"}, 403)
                return False
        return True

    def do_GET(self):
        if not self._trusted_browser_request():
            return
        path = self.path.split("?")[0]
        con = connect(self.db_path)
        try:
            if path in PAGES:
                page = PAGES[path]
                if page == "app.html" and _first_run(con):
                    page = "setup.html"   # fresh machine lands in setup, not an empty console
                body = page_text(page).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/queue/reel":
                self._json(queue_reel(con))
            elif path == "/api/queue/rally":
                self._json(queue_rally(con))
            elif path == "/api/render/status":
                q = urllib.parse.parse_qs(self.path.partition("?")[2])
                self._json(render_status((q.get("event") or [None])[0]))
            elif path == "/api/jobs":
                self._json(jobs.list_jobs(con))
            elif path == "/api/deliver/state":
                q = urllib.parse.parse_qs(self.path.partition("?")[2])
                event = (q.get("event") or [""])[0]
                known = con.execute(
                    "SELECT 1 FROM sources WHERE event_name = ? LIMIT 1",
                    (event,),
                ).fetchone()
                if not event or not known:
                    self._json({"error": "unknown event"}, 404)
                else:
                    self._json(deliver_state(con, event))
            elif path == "/api/handoff/state":
                q = urllib.parse.parse_qs(self.path.partition("?")[2])
                event = (q.get("event") or [""])[0]
                known = con.execute(
                    "SELECT 1 FROM sources WHERE event_name = ? LIMIT 1",
                    (event,),
                ).fetchone()
                if not event or not known:
                    self._json({"error": "unknown event"}, 404)
                else:
                    self._json(handoff_state(con, event))
            elif path == "/api/captions":
                # R6: drafts regenerate from substrate facts every call; a saved
                # operator edit overlays the draft (and is flagged, so the UI can
                # show which captions are the operator's words vs the drafter's).
                q = urllib.parse.parse_qs(self.path.partition("?")[2])
                event = (q.get("event") or [""])[0]
                platform = (q.get("platform") or ["instagram"])[0]
                if platform not in captions.PLATFORMS:
                    self._json({"error": f"unknown platform {platform}"}, 400)
                else:
                    self._json(caption_drafts(con, event, platform))
            elif (m := re.match(r"^/api/jobs/(\d+)/log$", path)):
                self._json({"log": jobs.log_tail(self.db_path, int(m.group(1)))})
            elif path == "/api/export/clipmap":
                # F10 (decisions/0009): the decided substrate rendered to the
                # interchange contract. format=json returns the edit plan;
                # default is the 25-column CSV as a download.
                q = urllib.parse.parse_qs(self.path.partition("?")[2])
                event = (q.get("event") or [""])[0]
                rows = export_clipmap.export_rows(con, event) if event else []
                if not rows:
                    self._json({"error": f"no reviewed clips for event '{event}'"}, 404)
                elif (q.get("format") or ["csv"])[0] == "json":
                    self._json(export_clipmap.to_edit_plan(rows, event))
                else:
                    body = export_clipmap.to_csv(rows).encode()
                    name = f"{event}-clip-map-v{export_clipmap.CONTRACT_VERSION}.csv"
                    self.send_response(200)
                    self.send_header("Content-Type", "text/csv; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{name}"')
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
            elif path == "/api/worth":
                # F14: the lapsed-item list, derived from decisions + delivery
                # jobs (nothing stored but the operator's verdicts).
                q = urllib.parse.parse_qs(self.path.partition("?")[2])
                ev = (q.get("event") or [""])[0] or None
                self._json({"items": queue_worth.queue(con, ev),
                            "health": queue_worth.health(con, ev),
                            "windows": freshness_windows()})
            elif path == "/api/policy":
                # F16: how old the platform-policy claims are. Read-only —
                # re-checking is a human fetch that edits the ledger's dates.
                self._json(policy_ledger.status())
            elif path == "/api/export/timeline":
                body = json.dumps(export_document(con), indent=1).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header(
                    "Content-Disposition",
                    'attachment; filename="film-room-data-export.json"',
                )
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/lifecycle":
                if not RELEASE_PROFILE:
                    self._json({"error": "backup, restore, event removal, and exit are available in the packaged release profile"}, 403)
                else:
                    active = con.execute(
                        "SELECT COUNT(*) AS n FROM jobs WHERE status IN ('queued','running')"
                    ).fetchone()["n"]
                    try:
                        destination = str(operator_value("workbench_dest"))
                    except OperatorConfigError:
                        destination = None
                    self._json({
                        "backup": {
                            "includes": "database, decisions, captions, job history, settings, brand path configuration, and readable JSON",
                            "excludes": "source footage, brand PNG files, rebuildable proxies, thumbnails, renders, handoff links, and logs",
                        },
                        "restore": {
                            "confirmation": "RESTORE",
                            "moves_current_state_to_rollback_backup": True,
                            "restart_required": True,
                        },
                        "exit": {
                            "confirmation": CONFIRM_WIPE,
                            "package_destination": destination,
                            "keeps": "operator-selected source footage and finished-work folders",
                            "deletes": f"{APP_NAME} database, configuration, proxies, thumbnails, renders, logs, and recovery copies",
                            "restart_required": True,
                        },
                        "remove_event": {
                            "confirmation_prefix": lifecycle.REMOVE_EVENT_CONFIRMATION_PREFIX,
                            "events": lifecycle.library_events(con),
                            "keeps": "source footage, finished work, proxies, thumbnails, renders, handoff links, and logs",
                            "recovery_backup": True,
                            "refresh_required": True,
                        },
                        "active_jobs": active,
                    })
            elif path == "/api/backup":
                if not RELEASE_PROFILE:
                    self._json({"error": "backup is available in the packaged release profile"}, 403)
                else:
                    try:
                        body = lifecycle.create_backup(
                            self.db_path, OPERATOR_CONFIG, BRAND_CONFIG
                        )
                    except lifecycle.LifecycleError as error:
                        self._json({"error": str(error)}, 409)
                    else:
                        name = lifecycle.backup_filename()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/zip")
                        self.send_header("Content-Disposition", f'attachment; filename="{name}"')
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
            elif path == "/api/doctor":
                self._json(_doctor(con))
            elif path == "/api/setup/operator":
                self._json(_operator_setup_state())
            elif path == "/api/selections":
                # D2 (grammar delta 3): named, reusable Library facet states.
                # Append-only, so every save is returned — most recent first,
                # letting the UI show only the latest per name if it wants to.
                rows = con.execute(
                    """SELECT id, name, facets, created_at FROM selections
                       ORDER BY id DESC""").fetchall()
                self._json([{**dict(r), "facets": json.loads(r["facets"])} for r in rows])
            elif path.startswith("/media/"):
                self._media(path[len("/media/"):])
            elif path == "/ui.css":
                # D1: the component layer (type scale, spacing, .btn/card/
                # chip/input/toast) — imports the desktop token scheme below
                self._static_css(HERE / "ui.css")
            elif path == "/review-v2.css":
                self._static_css(HERE / "review-v2.css")
            elif path == "/ingest-v2.css":
                self._static_css(HERE / "ingest-v2.css")
            elif path == "/deliver-v2.css":
                self._static_css(HERE / "deliver-v2.css")
            elif path == "/handoff-v2.css":
                self._static_css(HERE / "handoff-v2.css")
            elif path == "/shell-v2.css":
                self._static_css(HERE / "shell-v2.css")
            elif path == "/deliver-v2.js":
                self._static_js(HERE / "deliver-v2.js")
            elif path == "/handoff-v2.js":
                self._static_js(HERE / "handoff-v2.js")
            elif path == "/tokens/desktop.css":
                # packages/design-tokens: the G1-picked OKLCH scheme, GENERATED
                # by scripts/build-css.mjs — no build step in pipeline/*.html,
                # so this route is the desktop console's only import path
                staged = HERE / "tokens" / "desktop.css"
                canonical = (
                    RESOURCE_ROOT / "packages" / "design-tokens" / "css" / "desktop.css"
                )
                self._static_css(staged if staged.is_file() else canonical)
            else:
                self._json({"error": "not found"}, 404)
        finally:
            con.close()

    def do_POST(self):
        if not self._trusted_browser_request():
            return
        path = self.path.split("?")[0]
        # Restore, event removal, and exit must not race a decision, setting,
        # caption, job launch, render launch, or other state change. Grade
        # preview and reveal are the only POST routes that do not mutate Film
        # Room state.
        if path in {
            "/api/grade/frame",
            "/api/reveal", "/api/handoff/prepare"
        }:
            return self._do_POST_trusted()
        with STATE_CHANGE_LOCK:
            return self._do_POST_trusted()

    def _do_POST_trusted(self):
        if self.path.split("?")[0] == "/api/handoff/prepare":
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > 64 * 1024:
                return self._json({"error": "invalid Handoff preparation request"}, 413)
            try:
                payload = json.loads(self.rfile.read(length))
            except json.JSONDecodeError as error:
                return self._json({"error": f"bad request: {error}"}, 400)
            prepared = {
                "event": str(payload.get("event") or ""),
                "mode": str(payload.get("mode") or "local"),
                "destination": str(payload.get("destination") or ""),
                "package_name": str(payload.get("package_name") or ""),
                "include_highlights": payload.get("include_highlights") is not False,
                "include_matches": payload.get("include_matches") is not False,
                "include_tags": payload.get("include_tags") is not False,
            }
            errors = jobs._handoff_package_pre(prepared, self.db_path)
            if errors:
                return self._json({"preconditions": errors}, 409)
            manifest = prepared["manifest"]
            return self._json({
                "package_id": manifest["package_id"],
                "manifest_digest": manifest["manifest_digest"],
                "final_path": manifest["final_path"],
                "destination_parent": manifest["destination_parent"],
                "mode": manifest["mode"],
                "required_copy_bytes": manifest.get("required_copy_bytes", 0),
                "available_bytes": manifest.get(
                    "available_bytes_at_activation"
                ),
                "counts": manifest["counts"],
            })
        if self.path.split("?")[0] == "/api/restore":
            if not RELEASE_PROFILE:
                return self._json(
                    {"error": "restore is available in the packaged release profile"}, 403
                )
            if self.headers.get("X-Film-Room-Confirmation") != "RESTORE":
                return self._json({"error": "type RESTORE to confirm"}, 400)
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > lifecycle.MAX_ARCHIVE_BYTES:
                return self._json({"error": "backup is empty or exceeds 512 MB"}, 413)
            con = connect(self.db_path)
            try:
                active = con.execute(
                    "SELECT COUNT(*) AS n FROM jobs WHERE status IN ('queued','running')"
                ).fetchone()["n"]
            finally:
                con.close()
            if active or render_running():
                return self._json(
                    {"error": "wait for queued and running work to finish or cancel it before restoring"},
                    409,
                )
            try:
                result = lifecycle.restore_backup(
                    self.rfile.read(length), app_root=APP_ROOT, db_path=self.db_path,
                    config_dir=CONFIG_DIR, data_dir=DATA_DIR,
                    operator_config=OPERATOR_CONFIG, brand_config=BRAND_CONFIG,
                )
                reset_operator_cache()
                return self._json(result)
            except lifecycle.LifecycleError as error:
                return self._json(
                    {"error": str(error), "state_unchanged": error.state_unchanged}, 400
                )
            except OSError as error:
                return self._json(
                    {"error": f"restore could not replace local state: {error}",
                     "state_unchanged": True}, 500
                )
        if self.path.split("?")[0] == "/api/lifecycle/remove-event":
            if not RELEASE_PROFILE:
                return self._json(
                    {"error": "event removal is available in the packaged release profile"},
                    403,
                )
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > 64 * 1024:
                return self._json({"error": "invalid event-removal request"}, 413)
            try:
                payload = json.loads(self.rfile.read(length))
            except json.JSONDecodeError as error:
                return self._json({"error": f"bad request: {error}"}, 400)
            event = payload.get("event")
            if not isinstance(event, str):
                return self._json({"error": "choose a Library event to remove"}, 400)
            try:
                confirmation = lifecycle.event_removal_confirmation(event)
            except lifecycle.LifecycleError as error:
                return self._json({"error": str(error)}, 400)
            if payload.get("confirmation") != confirmation:
                return self._json(
                    {"error": f"type {confirmation} to confirm"}, 400
                )
            if render_running():
                return self._json(
                    {"error": "wait for rendering to finish before removing a Library event"},
                    409,
                )
            try:
                result = lifecycle.remove_event_from_library(
                    event=event, app_root=APP_ROOT, db_path=self.db_path,
                    config_dir=CONFIG_DIR, data_dir=DATA_DIR,
                    operator_config=OPERATOR_CONFIG, brand_config=BRAND_CONFIG,
                )
                return self._json(result)
            except lifecycle.LifecycleError as error:
                return self._json({"error": str(error)}, 409)
            except OSError as error:
                return self._json(
                    {"error": f"event removal could not update the local library: {error}"},
                    500,
                )
        if self.path.split("?")[0] == "/api/exit":
            if not RELEASE_PROFILE:
                return self._json(
                    {"error": "local-data exit is available in the packaged release profile"},
                    403,
                )
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
            except json.JSONDecodeError as error:
                return self._json({"error": f"bad request: {error}"}, 400)
            if payload.get("confirmation") != CONFIRM_WIPE:
                return self._json(
                    {"error": f"type {CONFIRM_WIPE} to confirm"}, 400
                )
            con = connect(self.db_path)
            try:
                active = con.execute(
                    "SELECT COUNT(*) AS n FROM jobs WHERE status IN ('queued','running')"
                ).fetchone()["n"]
            finally:
                con.close()
            if active or render_running():
                return self._json(
                    {"error": "wait for queued and running work to finish or cancel it before deleting local data"},
                    409,
                )
            try:
                destination = Path(str(operator_value("workbench_dest")))
                result = lifecycle.exit_package_and_clear(
                    app_root=APP_ROOT, db_path=self.db_path,
                    config_dir=CONFIG_DIR, data_dir=DATA_DIR,
                    operator_config=OPERATOR_CONFIG, brand_config=BRAND_CONFIG,
                    destination=destination,
                )
                reset_operator_cache()
                return self._json(result)
            except (lifecycle.LifecycleError, OperatorConfigError) as error:
                return self._json({"error": str(error)}, 409)
            except OSError as error:
                return self._json(
                    {"error": f"exit package or local-data deletion failed: {error}"}, 500
                )
        if self.path.split("?")[0] == "/api/sample/install":
            con = connect(self.db_path)
            try:
                return self._json(install_sample(con))
            except (FileNotFoundError, OSError, subprocess.SubprocessError) as e:
                return self._json({"error": str(e)}, 503)
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/setup/operator":
            # First-run wizard save. Values land in CONFIG_DIR/operator.json —
            # the same file the CLI contract reads; the wizard is just the UI
            # for it (prescription item 2, serves J6-day-one).
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
            except json.JSONDecodeError as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            mount = str(payload.get("archive_mount_base") or "").strip()
            dest = str(payload.get("workbench_dest") or "").strip()
            originals = str(payload.get("originals_dest") or "").strip()
            globs = payload.get("raw_globs") or []
            if isinstance(globs, str):
                globs = [g.strip() for g in globs.split(",") if g.strip()]
            if not (mount and dest and globs):
                return self._json(
                    {"error": "all three values are needed: archive folder, "
                              "finished-work folder, camera file pattern"}, 400)
            if not all(isinstance(item, str) and item.strip() for item in globs):
                return self._json(
                    {"error": "camera file patterns must be non-empty text"}, 400)
            globs = [item.strip() for item in globs]
            if not all(_valid_raw_glob(item) for item in globs):
                return self._json(
                    {"error": "camera file patterns must match filenames in "
                              "the selected folder, not another folder"}, 400)
            if any("\x00" in value or "\n" in value or "\r" in value
                   for value in (mount, dest, originals, *globs)):
                return self._json(
                    {"error": "setup values cannot contain control characters"}, 400)
            if not (Path(mount).expanduser().is_absolute()
                    and Path(dest).expanduser().is_absolute()):
                return self._json(
                    {"error": "archive and finished-work folders must be "
                              "absolute paths chosen on this Mac"}, 400)
            if originals and not Path(originals).expanduser().is_absolute():
                return self._json(
                    {"error": "the verified-originals folder must be an "
                              "absolute path chosen on this Mac"}, 400)
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            saved = {
                "archive_mount_base": mount,
                "workbench_dest": dest,
                "raw_globs": globs,
            }
            if originals:
                saved["originals_dest"] = originals
            elif "originals_dest" not in payload and OPERATOR_CONFIG.exists():
                try:
                    previous = json.loads(OPERATOR_CONFIG.read_text())
                    previous_originals = previous.get("originals_dest")
                    if isinstance(previous_originals, str) and previous_originals.strip():
                        saved["originals_dest"] = previous_originals.strip()
                except (json.JSONDecodeError, OSError, AttributeError):
                    pass
            encoded = json.dumps(saved, indent=2) + "\n"
            pending = OPERATOR_CONFIG.with_name(".operator.json.pending")
            try:
                pending.write_text(encoded)
                os.replace(pending, OPERATOR_CONFIG)
            except OSError as error:
                try:
                    pending.unlink(missing_ok=True)
                except OSError:
                    pass
                return self._json(
                    {"error": f"{APP_NAME} could not save setup: {error}. "
                              "Your previous setup is unchanged."}, 500)
            reset_operator_cache()
            con = connect(self.db_path)
            try:
                return self._json(_doctor(con))
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/setup/brand":
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
            except json.JSONDecodeError as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            chosen = {k: str(payload.get(k) or "").strip() for k in club.ROLES}
            if not all(chosen.values()):
                return self._json(
                    {"error": "both marks are needed: the club's vertical "
                              "watermark and your horizontal wordmark "
                              "(or skip for now)"}, 400)
            # I-2: COPY the marks into the app rather than remembering where
            # they were. Renders hash-pin these files into every manifest, so a
            # path into somebody else's repo means a cleanup over there can
            # silently change the provenance of work already delivered.
            try:
                stored = club.install_all(chosen)
            except (FileNotFoundError, ValueError, OSError) as e:
                return self._json({"error": f"could not use that file: {e}"}, 400)
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            club.BRAND_CONFIG.write_text(json.dumps(stored, indent=2) + "\n")
            con = connect(self.db_path)
            try:
                return self._json(_doctor(con))
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/reveal":
            # Handoff (P5): hand a clip to the operator's craft tools. The
            # path always comes from the substrate (sources.path), never the
            # client — local server, but no free-path shelling.
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                app = payload.get("app", "finder")
            except json.JSONDecodeError as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            if payload.get("handoff_package") is not None:
                event = str(payload.get("event") or "")
                package_id = str(payload.get("package_id") or "")
                mode = str(payload.get("mode") or "")
                manifest_digest = str(payload.get("manifest_digest") or "")
                if not all((event, package_id, mode, manifest_digest)):
                    return self._json(
                        {
                            "error": (
                                "Handoff reveal requires event, package_id, "
                                "mode, and manifest_digest"
                            )
                        },
                        400,
                    )
                con = connect(self.db_path)
                try:
                    known = con.execute(
                        "SELECT 1 FROM sources WHERE event_name = ? LIMIT 1",
                        (event,),
                    ).fetchone()
                    completed = (
                        _completed_handoff(
                            con,
                            event,
                            package_id=package_id,
                            mode=mode,
                            manifest_digest=manifest_digest,
                            verify_media_hashes=True,
                        )
                        if known else None
                    )
                finally:
                    con.close()
                if not known:
                    return self._json({"error": "unknown event"}, 404)
                if not completed:
                    return self._json(
                        {
                            "error": (
                                "that completed Handoff package is unavailable "
                                "or no longer matches its recorded manifest"
                            )
                        },
                        404,
                    )
                target = completed[1]
            elif payload.get("artifact") is not None:
                event = str(payload.get("event") or "")
                con = connect(self.db_path)
                try:
                    known = con.execute(
                        "SELECT 1 FROM sources WHERE event_name = ? LIMIT 1",
                        (event,),
                    ).fetchone()
                    state = deliver_state(con, event) if known else None
                finally:
                    con.close()
                if not known:
                    return self._json({"error": "unknown event"}, 404)
                artifact = payload.get("artifact")
                recorded = {item["id"] for item in state["artifacts"]}
                if artifact == "outputs":
                    artifact = next(
                        (kind for kind in ("reviewed", "highlights", "report")
                         if kind in recorded),
                        None,
                    )
                if artifact not in recorded:
                    return self._json(
                        {"error": "recorded completed artifact is unavailable"}, 404
                    )
                targets = {
                    "reviewed": DATA_DIR / "deliver" / event / "album",
                    "highlights": RENDER_DIR / event / "reel.mp4",
                    "report": DATA_DIR / "reports" / f"{event}.html",
                }
                target = targets.get(artifact)
                if target is None:
                    return self._json({"error": "unknown artifact"}, 400)
                resolved_data = DATA_DIR.resolve()
                if not target.resolve().is_relative_to(resolved_data):
                    return self._json({"error": "artifact path left local output root"}, 400)
            elif payload.get("subdir") is not None:
                # workbench folder (pools / by-match / all-keeps): constrained
                # to the tree workbench.py builds
                if not re.fullmatch(r"[0-9]{2}-[a-z-]+(/[A-Za-z0-9_-]+)?",
                                    payload["subdir"]):
                    return self._json({"error": "bad subdir"}, 400)
                try:
                    wb = Path(operator_value("workbench_dest")).expanduser()
                except OperatorConfigError as e:
                    return self._json({"error": str(e)}, 500)
                target = wb / payload.get("event", "") / payload["subdir"]
            else:
                label = payload.get("label")
                con = connect(self.db_path)
                try:
                    row = con.execute(
                        """SELECT s.path FROM clips c JOIN sources s ON s.id = c.source_id
                           WHERE c.label = ?""", (label,)).fetchone()
                finally:
                    con.close()
                if not row:
                    return self._json({"error": "unknown clip"}, 404)
                target = resolve_stored_path(row["path"])
            if not target.exists():
                return self._json({"error": f"file not on disk: {target}"}, 404)
            if app != "finder":
                return self._json({"error": "only file-manager handoff is configured"}, 400)
            ok, err = reveal_in_file_manager(target)
            return self._json({"ok": ok, **({"error": err} if not ok else {})})
        if self.path.split("?")[0] == "/api/deliver/exclusions":
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                event = str(payload["event"])
                output_type = str(payload["output_type"])
                label = str(payload["label"])
                excluded = bool(payload["excluded"])
            except (json.JSONDecodeError, KeyError, TypeError) as error:
                return self._json({"error": f"bad request: {error}"}, 400)
            if output_type not in {"reviewed", "highlights"}:
                return self._json({"error": "output does not support exclusions"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute(
                    """SELECT c.id,
                              (SELECT decision FROM reviews
                               WHERE clip_id = c.id AND queue = 'reel'
                               ORDER BY id DESC LIMIT 1) AS decision
                       FROM clips c JOIN sources s ON s.id = c.source_id
                       WHERE c.label = ? AND s.event_name = ?""",
                    (label, event),
                ).fetchone()
                if not row:
                    return self._json({"error": "clip is not in this event"}, 404)
                allowed = (
                    row["decision"] in {"keep", "pick"}
                    if output_type == "reviewed"
                    else row["decision"] == "pick"
                )
                if excluded and not allowed:
                    return self._json(
                        {"error": "clip is not a member of this output"}, 409
                    )
                if excluded:
                    con.execute(
                        """INSERT INTO output_exclusions
                             (event_name, output_type, clip_id)
                           VALUES (?, ?, ?)
                           ON CONFLICT(event_name, output_type, clip_id)
                           DO UPDATE SET excluded_at = datetime('now')""",
                        (event, output_type, row["id"]),
                    )
                else:
                    con.execute(
                        """DELETE FROM output_exclusions
                           WHERE event_name = ? AND output_type = ? AND clip_id = ?""",
                        (event, output_type, row["id"]),
                    )
                con.commit()
                return self._json({
                    "ok": True,
                    "event": event,
                    "output_type": output_type,
                    "label": label,
                    "excluded": excluded,
                })
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/grade/frame":
            # R8 truth frame: ffmpeg renders one proxy frame through the SAME
            # grade chain the batch uses — the CSS preview approximates, this
            # is the accuracy mechanism.
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label = payload["label"]
                t = float(payload.get("t", 1.0))
                p = {k: float(payload.get(k, d)) for k, d in
                     (("exposure", 0.0), ("temperature", 6500),
                      ("saturation", 1.0), ("contrast", 1.0))}
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute("SELECT proxy_path FROM clips WHERE label = ?",
                                  (label,)).fetchone()
            finally:
                con.close()
            if not row or not row["proxy_path"]:
                return self._json({"error": "no proxy for clip"}, 404)
            src = resolve_stored_path(row["proxy_path"])
            if not src.is_file():
                return self._json({"error": f"source clip not found: {src}"}, 404)
            try:
                probe = ffprobe(src)
                t = truth_frame_time(t, probe["duration_s"], probe.get("fps") or 30)
            except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
                return self._json({"error": f"could not inspect source clip: {error}"}, 500)
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                out = Path(tf.name)
            try:
                r = subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(src),
                     "-frames:v", "1", "-vf", grade_chain(p).rstrip(","),
                     str(out)], capture_output=True, text=True)
                if r.returncode != 0 or not out.stat().st_size:
                    return self._json({"error": r.stderr.strip()[:300] or "no frame"}, 500)
                body = out.read_bytes()
            finally:
                out.unlink(missing_ok=True)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.split("?")[0] == "/api/captions":
            # Save the operator's edit / adjudicate its copy status (F13).
            # Nothing here publishes — the text lands in the substrate for the
            # operator to copy out (R6: drafts only). Gate rules: any text
            # CHANGE resets status to draft (approval binds to the exact words
            # approved; a no-op save keeps it); approving lints first, and a
            # blocked phrase needs an override rationale, which is recorded.
            # The gate flags — it never rewrites.
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label, platform = payload["label"], payload["platform"]
                text = str(payload.get("text", ""))
                approve = bool(payload.get("approve"))
                override = str(payload.get("override_rationale") or "").strip()
            except (json.JSONDecodeError, KeyError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            if platform not in captions.PLATFORMS:
                return self._json({"error": f"unknown platform {platform}"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute("SELECT id FROM clips WHERE label = ?", (label,)).fetchone()
                if not row:
                    return self._json({"error": "unknown clip"}, 404)
                if not text.strip():
                    # Empty save = revert to the generated draft (any approval
                    # belonged to the deleted words and goes with them).
                    con.execute("DELETE FROM captions WHERE clip_id = ? AND platform = ?",
                                (row["id"], platform))
                    con.commit()
                    return self._json({"ok": True, "status": None, "flags": []})
                flags = copy_gate.lint(text)
                if approve and flags and not override:
                    return self._json(
                        {"ok": False, "flags": flags,
                         "error": "blocked copy present — approving anyway "
                                  "needs an override rationale (recorded)"}, 409)
                existing = con.execute(
                    """SELECT text, status, status_note FROM captions
                       WHERE clip_id = ? AND platform = ?""",
                    (row["id"], platform)).fetchone()
                if approve:
                    status, note = "approved", (override if flags else None)
                elif existing and existing["text"] == text:
                    # no-op save (focus in/out): the status it earned stands
                    status, note = existing["status"], existing["status_note"]
                else:
                    status, note = "draft", None
                con.execute(
                    "INSERT INTO captions (clip_id, platform, text, status, status_note)"
                    " VALUES (?, ?, ?, ?, ?)"
                    " ON CONFLICT(clip_id, platform) DO UPDATE SET"
                    " text = excluded.text, status = excluded.status,"
                    " status_note = excluded.status_note, updated_at = datetime('now')",
                    (row["id"], platform, text, status, note))
                con.commit()
                return self._json({"ok": True, "status": status, "flags": flags,
                                   "status_note": note})
            finally:
                con.close()
        if (m := re.match(r"^/api/jobs/(\d+)/retry$", self.path.split("?")[0])):
            result = jobs.retry(self.db_path, int(m.group(1)))
            return self._json(result, 409 if "preconditions" in result else 200)
        if (m := re.match(r"^/api/jobs/(\d+)/cancel$", self.path.split("?")[0])):
            result = jobs.cancel(self.db_path, int(m.group(1)))
            return self._json(result, 409 if "error" in result else 200)
        if self.path.split("?")[0] == "/api/jobs":
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                jtype, jargs = payload["type"], payload.get("args", {})
            except (json.JSONDecodeError, KeyError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            setup = _operator_setup_state()
            if jtype in ("analyze", "copy_analyze") and not setup["ready"]:
                return self._json({
                    "setup_required": True,
                    "preconditions": [
                        f"Finish {APP_NAME} setup before preparing footage: choose the "
                        "archive and finished-work folders, confirm the camera "
                        "file pattern, and save."
                    ],
                }, 409)
            if jtype == "copy_analyze" and not setup["copy_ready"]:
                return self._json({
                    "setup_required": True,
                    "copy_setup_required": True,
                    "preconditions": [
                        "Choose a verified-originals folder in Settings before "
                        "copying from a removable card."
                    ],
                }, 409)
            result = jobs.launch(self.db_path, jtype, jargs)
            return self._json(result, 409 if "preconditions" in result else 200)
        if self.path.split("?")[0] == "/api/selections":
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                name = payload["name"].strip()
                facets = payload.get("facets", {})
                if not name:
                    raise ValueError("name is empty")
                if not isinstance(facets, dict):
                    raise ValueError("facets must be an object")
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            con = connect(self.db_path)
            try:
                cur = con.execute(
                    "INSERT INTO selections (name, facets) VALUES (?, ?)",
                    (name, json.dumps(facets)))
                con.commit()
                row = con.execute(
                    "SELECT id, name, facets, created_at FROM selections WHERE id = ?",
                    (cur.lastrowid,)).fetchone()
                return self._json({"ok": True,
                                   "selection": {**dict(row), "facets": json.loads(row["facets"])}})
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/match":
            # toggle "a new match starts at this clip" (append-only; latest wins)
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label = payload["label"]
            except (json.JSONDecodeError, KeyError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute(
                    "SELECT id, source_id FROM clips WHERE label = ?", (label,)).fetchone()
                if not row:
                    return self._json({"error": "unknown clip"}, 404)
                if "match" in payload:
                    # explicit assignment: "from here it's match N" (0 = between
                    # matches). Always ON — supersedes prior marks, never toggles.
                    body = {"on": True, "match": int(payload["match"])}
                else:
                    last = con.execute(
                        """SELECT payload FROM events WHERE clip_id = ? AND type = 'match_boundary'
                           ORDER BY id DESC LIMIT 1""", (row["id"],)).fetchone()
                    body = {"on": not (last and json.loads(last["payload"]).get("on"))}
                con.execute(
                    """INSERT INTO events (source_id, clip_id, type, start_s, payload, provenance)
                       VALUES (?, ?, 'match_boundary', 0.0, ?, 'operator-review-ui')""",
                    (row["source_id"], row["id"], json.dumps(body)))
                con.commit()
                return self._json({"ok": True, **body})
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/moment":
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label = str(payload["label"])
                time_s = float(payload["time_s"])
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
                return self._json({"error": f"bad moment request: {error}"}, 400)
            con = connect(self.db_path)
            try:
                result = record_moment(con, label, time_s)
                return self._json({"ok": True, **result})
            except MomentError as error:
                con.rollback()
                return self._json({"error": str(error)}, error.status)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                con.rollback()
                return self._json({"error": f"moment was not saved: {error}"}, 503)
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/role":
            # F11: editorial role, append-only latest-wins (corrections are new
            # rows, same audit shape as reviews). Vocabulary is taxonomy-
            # validated here — the substrate column deliberately has no CHECK
            # (open list that grows from operator use, never ML).
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label, role = payload["label"], payload["role"]
            except (json.JSONDecodeError, KeyError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            if role not in taxonomy.EDITORIAL_ROLES:
                return self._json(
                    {"error": f"unknown role {role!r} — vocabulary is "
                              f"taxonomy.EDITORIAL_ROLES"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute("SELECT id FROM clips WHERE label = ?",
                                  (label,)).fetchone()
                if not row:
                    return self._json({"error": "unknown clip"}, 404)
                con.execute("INSERT INTO editorial_roles (clip_id, role) VALUES (?, ?)",
                            (row["id"], role))
                con.commit()
                return self._json({"ok": True, "role": role})
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/rights":
            # F12: rights facts, append-only latest-wins. A bare {label} applies
            # the club default (config/club-profile.json rights_defaults) — the
            # one-keystroke "operator shot it" confirm; explicit fields override.
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label = payload["label"]
            except (json.JSONDecodeError, KeyError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            d = rights_defaults()
            status = payload.get("rights_status", d["rights_status"])
            # The credit default only rides with the default status (the
            # "operator shot it" confirm). An explicit different status with no
            # explicit credit gets blank — never the operator's name guessed
            # onto footage we just recorded as not (or maybe not) ours.
            if "footage_credit" in payload:
                credit = str(payload["footage_credit"] or "")
            elif status == d["rights_status"]:
                credit = d["footage_credit"]
            else:
                credit = ""
            if status not in taxonomy.RIGHTS_STATUSES:
                return self._json(
                    {"error": f"unknown rights_status {status!r} — vocabulary "
                              f"is taxonomy.RIGHTS_STATUSES"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute("SELECT id FROM clips WHERE label = ?",
                                  (label,)).fetchone()
                if not row:
                    return self._json({"error": "unknown clip"}, 404)
                con.execute(
                    "INSERT INTO clip_rights (clip_id, footage_credit, rights_status)"
                    " VALUES (?, ?, ?)", (row["id"], credit, status))
                con.commit()
                return self._json({"ok": True,
                                   "rights": latest_rights(con, row["id"])})
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/worth":
            # F14: a worth verdict on a lapsed item. Append-only latest-wins.
            # 'retire' takes the item out of the queue for good, so its reason
            # is required at every layer — here, in queue_worth.record, and in
            # the schema CHECK.
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label = payload["label"]
                verdict = payload["verdict"]
            except (json.JSONDecodeError, KeyError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute("SELECT id FROM clips WHERE label = ?",
                                  (label,)).fetchone()
                if not row:
                    return self._json({"error": "unknown clip"}, 404)
                try:
                    queue_worth.record(
                        con, row["id"], payload.get("destination", "social"),
                        verdict, str(payload.get("rationale") or ""),
                        payload.get("window_days"))
                except ValueError as e:
                    return self._json({"error": str(e)}, 400)
                item = next((i for i in queue_worth.queue(con)
                             if i["clip_id"] == row["id"]), None)
                return self._json({"ok": True, "item": item,
                                   "health": queue_worth.health(con)})
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/adjustment":
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length))
                label = str(payload["label"])
            except (json.JSONDecodeError, KeyError, TypeError) as e:
                return self._json({"error": f"bad request: {e}"}, 400)
            con = connect(self.db_path)
            try:
                row = con.execute(
                    "SELECT id, start_s, end_s FROM clips WHERE label = ?",
                    (label,),
                ).fetchone()
                if not row:
                    return self._json({"error": "unknown clip"}, 404)
                bounds_before = clip_bounds(con, row["id"])
                if payload.get("reset") is True:
                    con.execute("DELETE FROM clip_adjustments WHERE clip_id = ?",
                                (row["id"],))
                    con.commit()
                    if clip_bounds(con, row["id"]) != bounds_before:
                        refresh_clip_poster(con, row["id"])
                    return self._json({"ok": True, "adjustment": None})
                try:
                    values = {
                        "trim_start_s": float(payload.get("trim_start_s", row["start_s"])),
                        "trim_end_s": float(payload.get("trim_end_s", row["end_s"])),
                        "exposure": float(payload.get("exposure", 0.0)),
                        "temperature": float(payload.get("temperature", 6500)),
                        "saturation": float(payload.get("saturation", 1.0)),
                        "contrast": float(payload.get("contrast", 1.0)),
                    }
                except (TypeError, ValueError) as e:
                    return self._json({"error": f"adjustments must be numbers: {e}"}, 400)
                if not (row["start_s"] <= values["trim_start_s"]
                        < values["trim_end_s"] <= row["end_s"]):
                    return self._json(
                        {"error": "trim must stay inside the source clip and leave "
                                  "a positive duration"}, 400)
                limits = {
                    "exposure": (-2.0, 2.0),
                    "temperature": (3000, 10000),
                    "saturation": (0.5, 1.5),
                    "contrast": (0.5, 1.5),
                }
                for key, (minimum, maximum) in limits.items():
                    if not minimum <= values[key] <= maximum:
                        return self._json(
                            {"error": f"{key} must be between {minimum:g} and "
                                      f"{maximum:g}"}, 400)
                con.execute(
                    """INSERT INTO clip_adjustments
                         (clip_id, trim_start_s, trim_end_s, exposure, temperature,
                          saturation, contrast, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
                       ON CONFLICT(clip_id) DO UPDATE SET
                         trim_start_s=excluded.trim_start_s,
                         trim_end_s=excluded.trim_end_s,
                         exposure=excluded.exposure,
                         temperature=excluded.temperature,
                         saturation=excluded.saturation,
                         contrast=excluded.contrast,
                         updated_at=datetime('now')""",
                    (row["id"], values["trim_start_s"], values["trim_end_s"],
                     values["exposure"], values["temperature"],
                     values["saturation"], values["contrast"]),
                )
                con.commit()
                # A new trim can change which moment counts, so the poster
                # follows it; the saved trim never depends on the poster.
                # Color-only saves leave the bounds alone and skip ffmpeg.
                if clip_bounds(con, row["id"]) != bounds_before:
                    refresh_clip_poster(con, row["id"])
                return self._json(
                    {"ok": True,
                     "adjustment": clip_adjustment(con, row["id"])})
            finally:
                con.close()
        if self.path.split("?")[0] == "/api/render":
            global _render_proc
            if render_running():
                return self._json({"error": "render already in progress"}, 409)
            RENDER_DIR.mkdir(parents=True, exist_ok=True)
            _render_proc = subprocess.Popen(
                [sys.executable, str(HERE / "filmroom.py"), "--db", str(self.db_path),
                 "render-reel"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return self._json({"ok": True, "rendering": True})
        if self.path.split("?")[0] != "/api/review":
            return self._json({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length))
            assert payload["queue"] in taxonomy.QUEUES
            assert payload["decision"] in taxonomy.DECISIONS
            assert not (
                payload["decision"] == "undecided" and payload["queue"] != "reel"
            )
        except (json.JSONDecodeError, KeyError, AssertionError) as e:
            return self._json({"error": f"bad request: {e}"}, 400)
        con = connect(self.db_path)
        try:
            row = con.execute("SELECT id FROM clips WHERE label = ?",
                              (payload.get("label"),)).fetchone()
            if not row:
                return self._json({"error": "unknown clip"}, 404)
            con.execute(
                """INSERT INTO reviews (clip_id, queue, decision, rationale,
                                        adjusted_start_s, adjusted_end_s)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (row["id"], payload["queue"], payload["decision"],
                 payload.get("rationale"), payload.get("adjusted_start_s"),
                 payload.get("adjusted_end_s")))
            con.commit()
            latest = latest_review_record(con, row["id"], payload["queue"])
            self._json({
                "ok": True,
                "review": current_review(latest),
                "review_rationale": latest["rationale"] if latest else None,
            })
        finally:
            con.close()

    def _static_css(self, target: Path):
        if not target.is_file():
            return self._json({"error": "not found"}, 404)
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _static_js(self, target: Path):
        if not target.is_file():
            return self._json({"error": "not found"}, 404)
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _media(self, rel_path: str):
        stored = urllib.parse.unquote(rel_path)
        target = resolve_stored_path(stored)
        inside_owned_root = (
            target.is_relative_to(APP_ROOT.resolve())
            or target.is_relative_to(RESOURCE_ROOT.resolve())
        )
        # External media is allowed only when this exact canonical path came
        # from the substrate. A URL can never become an arbitrary file reader.
        db_authorized = False
        if target.is_absolute() and not inside_owned_root:
            con = connect(self.db_path)
            try:
                row = con.execute(
                    """SELECT 1 FROM sources WHERE path = ?
                       UNION SELECT 1 FROM clips WHERE proxy_path = ? LIMIT 1""",
                    (stored, stored),
                ).fetchone()
                db_authorized = row is not None
            finally:
                con.close()
        if not (inside_owned_root or db_authorized) or not target.is_file():
            return self._json({"error": "not found"}, 404)
        size = target.stat().st_size
        ctype = {".mp4": "video/mp4", ".mov": "video/mp4", ".jpg": "image/jpeg",
                 ".jpeg": "image/jpeg", ".png": "image/png"}.get(
            target.suffix.lower(), "application/octet-stream")
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        start, end = 0, size - 1
        status = 200
        if m and (m.group(1) or m.group(2)):
            status = 206
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:  # suffix range: last N bytes
                start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with target.open("rb") as fh:
            fh.seek(start)
            remaining = end - start + 1
            while remaining > 0:
                chunk = fh.read(min(CHUNK, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return  # player aborted the range; normal during seeking
                remaining -= len(chunk)


def write_shell_ready_marker() -> None:
    """Prove this exact child bound its port before the native shell opens it."""
    ready_file = os.environ.get("FILMROOM_READY_FILE")
    token = os.environ.get("FILMROOM_READY_TOKEN")
    if not ready_file and not token:
        return
    if not ready_file or not token:
        raise RuntimeError(
            "FILMROOM_READY_FILE and FILMROOM_READY_TOKEN must be set together"
        )
    target = Path(ready_file)
    if not target.is_absolute() or not target.name.startswith("service-ready-"):
        raise RuntimeError("FILMROOM_READY_FILE must be an absolute service-ready-* path")
    target.parent.mkdir(parents=True, exist_ok=True)
    staged = target.with_name(f"{target.name}.tmp")
    staged.write_text(token, encoding="utf-8")
    os.replace(staged, target)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    args = ap.parse_args()
    Handler.db_path = args.db
    con = open_database(args.db)  # fresh DB or atomic migration with recovery copy
    con.close()
    jobs.ensure(args.db)
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    write_shell_ready_marker()
    print(f"film-room review queue: http://127.0.0.1:{args.port}/  (db: {args.db})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
