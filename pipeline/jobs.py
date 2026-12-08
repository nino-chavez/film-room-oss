#!/usr/bin/env python3
"""Job system (P1, console-build-plan.md): the six proven CLI stages as
launchable, observable, cancellable subprocess jobs.

The runner owns subprocesses; the jobs TABLE is the state of record —
page reloads just re-read it (same pattern as render_status, generalized).
Each job runs in its own process group/tree so cancel() can take out the
whole pipeline, not just the direct child; if the server dies, the next
start marks any 'running'/'queued' rows 'orphaned' so the UI never
fabricates progress (U5: no invisible work, no fabricated state).

A job is a supervised invocation of a proven script, never a
reimplementation — the CLI stays the substrate of truth. Preconditions
are checked BEFORE a row exists and returned to the caller (surfaced,
not just thrown); runtime refusals (e.g. the ingest collision guard)
land as failed rows with the log attached.

'partial' is a first-class outcome, not success or failure: a pilot extension
may exit 0 while reporting per-file failures, leaving a resumable job state.
"""
import json
import os
import re
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

import report
import taxonomy
import handoff_package
from filmroom import (APP_NAME, APP_ROOT, DATA_DIR, ROOT, OperatorConfigError,
                      clip_bounds, club_name, connect, matching_raws,
                      operator_value, resolve_window)
from copy_verify import destination_for

LOG_DIR = DATA_DIR / "jobs"
# FILMROOM_PILOT_START
PHOTOGRAPHY = Path.home() / "Workspace/dev/apps/photography"
# FILMROOM_PILOT_END
STATUSES = ("queued", "running", "done", "partial", "failed", "cancelled", "orphaned")

JOBS_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id          INTEGER PRIMARY KEY,
  type        TEXT NOT NULL,
  event       TEXT,
  args        TEXT NOT NULL DEFAULT '{}',
  retry_of    INTEGER,
  status      TEXT NOT NULL DEFAULT 'queued'
              CHECK (status IN ('queued','running','done','partial','failed',
                                'cancelled','orphaned')),
  stage       TEXT,
  detail      TEXT,
  done_n      INTEGER,
  total_n     INTEGER,
  log_path    TEXT,
  created_at  TEXT NOT NULL DEFAULT (datetime('now')),
  started_at  TEXT,
  finished_at TEXT
);
"""

_procs: dict[int, subprocess.Popen] = {}
_starting: set[int] = set()
_cancelled: set[int] = set()
_lock = threading.Lock()

_WINDOWS = sys.platform == "win32"


def _spawn_kwargs() -> dict:
    """Every job owns its own process group so _kill_tree() can fell the
    whole pipeline (analyze.py -> ffmpeg/uv children). POSIX: new session +
    killpg. Windows: new process group + taskkill /T; CREATE_NO_WINDOW keeps
    per-stage consoles from flashing under the windowed shell."""
    if _WINDOWS:
        return {"creationflags": (subprocess.CREATE_NEW_PROCESS_GROUP
                                  | subprocess.CREATE_NO_WINDOW)}
    return {"start_new_session": True}


def _kill_tree(proc: subprocess.Popen) -> None:
    """TERM the job's whole tree, escalating to KILL after a 5s grace.
    Windows has no SIGTERM analog for console-less children — taskkill /T /F
    is the tree kill there, immediate by nature."""
    if _WINDOWS:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       capture_output=True)
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except ProcessLookupError:
        pass
    for _ in range(50):
        if proc.poll() is not None:
            break
        time.sleep(0.1)
    else:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass


def jcon(db_path: Path) -> sqlite3.Connection:
    con = connect(db_path)
    con.execute("PRAGMA busy_timeout = 5000")
    return con


def _ensure_columns(con: sqlite3.Connection) -> None:
    """Apply additive jobs migrations without changing any recorded state."""
    columns = {
        row["name"] for row in con.execute("PRAGMA table_info(jobs)")
    }
    if "retry_of" not in columns:
        con.execute("ALTER TABLE jobs ADD COLUMN retry_of INTEGER")


def ensure(db_path: Path) -> None:
    """Create the table; mark rows a dead server left behind."""
    con = jcon(db_path)
    try:
        con.executescript(JOBS_SCHEMA)
        _ensure_columns(con)
        con.execute(
            """UPDATE jobs SET status = 'orphaned', finished_at = datetime('now'),
                      detail = 'server restarted while this ran — state unknown; rerun'
               WHERE status IN ('queued', 'running')""")
        con.commit()
    finally:
        con.close()


# --- job types ---------------------------------------------------------------
# Each: argv(args, db) builder · cwd · stages (UI hint) · parse(line) -> row
# updates · preconditions(args, db) -> list of failure strings · outcome(rc,
# state) -> terminal status. args are plain JSON dicts from the API.

def _ffmpeg_has(*filters: str) -> bool:
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                             capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return all(f in out for f in filters)


# FILMROOM_PILOT_START
def _drive_running() -> bool:
    return subprocess.run(["pgrep", "-f", "Google Drive"],
                          capture_output=True).returncode == 0
# FILMROOM_PILOT_END


def _analyze_argv(a, db):
    globs = operator_value("raw_globs")
    if not isinstance(globs, list) or not all(isinstance(item, str) for item in globs):
        raise OperatorConfigError(
            f"{APP_NAME} setup has an invalid camera file pattern. "
            "Open Settings, confirm the patterns, and save."
        )
    return [
        sys.executable, str(ROOT / "pipeline" / "analyze.py"), _abspath(a["event_dir"]),
        a.get("event", ""), a.get("shot_date", ""), a.get("venue", ""), *globs,
    ]


def _analyze_pre(a, db):
    errs = []
    d = Path(_abspath(a.get("event_dir", "")))
    if not d.is_dir():
        errs.append(f"event dir not found: {d}")
    else:
        try:
            globs = operator_value("raw_globs")
            if not matching_raws(d, globs):
                errs.append(f"no raws matching {'/'.join(globs)} in {d}")
        except (OperatorConfigError, ValueError) as e:
            errs.append(str(e))
    con = jcon(db)
    try:
        gpu = con.execute(
            "SELECT id FROM jobs WHERE status = 'running' "
            "AND type IN ('analyze', 'copy_analyze')"
        ).fetchone()
    finally:
        con.close()
    if gpu:
        errs.append(f"ingest job #{gpu['id']} already running")
    return errs


def _copy_analyze_argv(a, db):
    globs = operator_value("raw_globs")
    originals_dest = operator_value("originals_dest")
    if not isinstance(globs, list) or not all(isinstance(item, str) for item in globs):
        raise OperatorConfigError(
            f"{APP_NAME} setup has an invalid camera file pattern. "
            "Open Settings, confirm the patterns, and save."
        )
    if not a.get("copy_destination"):
        base = destination_for(
            Path(_abspath(a["event_dir"])),
            Path(originals_dest),
            a["event"],
        )
        allocated = base
        suffix = 2
        while allocated.exists():
            allocated = base.with_name(f"{base.name} {suffix}")
            suffix += 1
        a["copy_destination"] = str(allocated)
    source = Path(_abspath(a["event_dir"])).expanduser().resolve()
    destination = Path(a["copy_destination"]).expanduser().resolve()
    raws = matching_raws(source, globs)
    remaining_bytes = sum(
        original.stat().st_size
        for original in raws
        if not (destination / original.name).is_file()
        or (destination / original.name).stat().st_size != original.stat().st_size
    )
    space_probe = destination
    while not space_probe.exists() and space_probe != space_probe.parent:
        space_probe = space_probe.parent
    a["copy_total_files"] = len(raws)
    a["copy_required_bytes"] = remaining_bytes
    a["copy_free_bytes_before"] = shutil.disk_usage(space_probe).free
    argv = [
        sys.executable,
        str(ROOT / "pipeline" / "copy_verify.py"),
        "--src", _abspath(a["event_dir"]),
        "--dest-root", str(Path(originals_dest).expanduser()),
        "--dest", a["copy_destination"],
        "--event", a["event"],
        "--shot-date", a.get("shot_date", ""),
        "--venue", a.get("venue", ""),
        "--analyze",
    ]
    for pattern in globs:
        argv += ["--raw-glob", pattern]
    return argv


def _copy_analyze_pre(a, db):
    try:
        originals_dest = Path(operator_value("originals_dest")).expanduser()
    except OperatorConfigError:
        return [
            "choose a verified-originals folder in Settings before copying "
            "from a removable card"
        ]
    if not originals_dest.is_absolute():
        return [
            "the verified-originals folder in Settings must be an absolute path"
        ]
    return _analyze_pre(a, db)


_STAGE_RE = re.compile(r"^== (?:\d[ab]?/\d )?(.+)$")


def _analyze_parse(line, state):
    m = _STAGE_RE.match(line)
    if m:
        return {"stage": m.group(1).split("(")[0].strip()}
    return {"detail": line}


_COUNT_RE = re.compile(r"^\s*\[(\d+)/(\d+)\]")


def _copy_analyze_parse(line, state):
    if line == "== Copy & verify":
        return {"stage": "copy & verify", "detail": "starting verified copy"}
    counted = _COUNT_RE.match(line)
    if counted:
        return {
            "stage": "copy & verify",
            "done_n": int(counted.group(1)),
            "total_n": int(counted.group(2)),
            "detail": line.strip(),
        }
    if re.search(r"verification failed|not enough free space|cannot be the selected source",
                 line, re.I):
        state["failure_detail"] = line.strip()
    return _analyze_parse(line, state)


def _count_parse(line, state):
    m = _COUNT_RE.match(line)
    if m:
        return {"done_n": int(m.group(1)), "total_n": int(m.group(2)), "detail": line.strip()}
    return {"detail": line}


def _handoff_package_argv(a, db, job_id=None):
    if a.get("manifest"):
        if job_id is not None:
            return [
                sys.executable,
                str(ROOT / "pipeline" / "handoff_package.py"),
                "--db", str(db),
                "--job-id", str(job_id),
                "--manifest-digest", a["manifest"]["manifest_digest"],
            ]
        return [
            sys.executable,
            str(ROOT / "pipeline" / "handoff_package.py"),
            "--job-manifest",
            json.dumps(a["manifest"], separators=(",", ":")),
        ]
    argv = [
        sys.executable,
        str(ROOT / "pipeline" / "handoff_package.py"),
        "--db", str(db),
        "--event", a["event"],
        "--mode", a.get("mode", "local"),
    ]
    if a.get("destination"):
        argv += ["--dest", a["destination"]]
    if a.get("package_name"):
        argv += ["--package-name", a["package_name"]]
    if a.get("include_highlights") is False:
        argv.append("--omit-highlights")
    if a.get("include_matches") is False:
        argv.append("--omit-matches")
    if a.get("include_tags") is False:
        argv.append("--omit-tags")
    return argv


def _handoff_package_pre(a, db):
    supplied_connection = isinstance(db, sqlite3.Connection)
    if a.get("retry_of") is not None:
        try:
            retry_of = int(a["retry_of"])
        except (TypeError, ValueError):
            return ["Handoff retry must name a prior job"]
        con = db if supplied_connection else jcon(db)
        try:
            prior = con.execute(
                """SELECT id, type, event, args, status FROM jobs
                   WHERE id = ?""",
                (retry_of,),
            ).fetchone()
        finally:
            if not supplied_connection:
                con.close()
        if not prior or prior["type"] != "handoff_package":
            return [f"Handoff job #{retry_of} is unavailable for retry"]
        if prior["status"] not in {"failed", "partial", "cancelled", "orphaned"}:
            return [
                f"Handoff job #{retry_of} is {prior['status']}; "
                "only interrupted or failed package work can resume"
            ]
        try:
            prior_args = json.loads(prior["args"] or "{}")
            manifest = handoff_package._validated_manifest(
                prior_args.get("manifest") or {}
            )
        except (json.JSONDecodeError, ValueError) as error:
            return [f"Handoff job #{retry_of} has no valid recovery manifest: {error}"]
        if Path(manifest["final_path"]).exists():
            return [
                "the recorded Handoff package is already complete; "
                "retry will not overwrite it"
            ]
        a.clear()
        a.update({
            "event": prior["event"] or manifest["event"],
            "mode": manifest["mode"],
            "destination": manifest["destination_parent"],
            "package_name": manifest["package_name"],
            "retry_of": retry_of,
            "manifest": manifest,
        })
        return []

    mode = a.get("mode", "local")
    if mode not in {"local", "portable"}:
        return ["handoff target must be same-Mac or portable"]
    destination = str(a.get("destination") or "").strip()
    if mode == "portable" and not destination:
        return ["choose a local folder or attached drive for the portable package"]
    if destination and not Path(destination).expanduser().is_absolute():
        return ["handoff destination must be an absolute local path"]
    if not destination:
        try:
            destination = str(Path(operator_value("workbench_dest")).expanduser())
        except OperatorConfigError as error:
            return [str(error)]
    destination_path = Path(destination).expanduser()
    try:
        manifest = handoff_package.prepare_manifest(
            db,
            event=str(a.get("event") or ""),
            mode=mode,
            destination=destination_path,
            package_name=str(
                a.get("package_name")
                or f"{a.get('event') or ''} editor handoff"
            ),
            include_highlights=a.get("include_highlights") is not False,
            include_matches=a.get("include_matches") is not False,
            include_tags=a.get("include_tags") is not False,
            package_id=(
                str(a["package_id"]) if a.get("package_id") else None
            ),
        )
    except (FileNotFoundError, OSError, ValueError) as error:
        return [str(error)]

    destination_resolved = destination_path.resolve(strict=False)
    source_parents = {
        Path(entry["resolved_path"]).parent.resolve(strict=False)
        for entry in manifest["media_entries"]
    }
    for source_parent in source_parents:
        if (
            destination_resolved == source_parent
            or source_parent in destination_resolved.parents
        ):
            return [
                "handoff destination cannot be a selected source folder or "
                "a folder inside one"
            ]
    if any(part.casefold().endswith(".app") for part in destination_resolved.parts):
        return ["handoff destination cannot be inside an application bundle"]

    existing = destination_resolved
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    if not existing.is_dir() or not os.access(existing, os.W_OK):
        return [f"handoff destination is not writable: {destination_path}"]
    if mode == "portable":
        required = sum({
            int(entry["source_id"]): int(entry["size_bytes"])
            for entry in manifest["media_entries"]
        }.values())
        available = shutil.disk_usage(existing).free
        if available < required:
            return [
                f"not enough free space for portable media: "
                f"{required} bytes required, {available} available"
            ]
        manifest["required_copy_bytes"] = required
        manifest["available_bytes_at_activation"] = available
        manifest["manifest_digest"] = handoff_package._manifest_digest(manifest)
    expected_digest = str(a.get("expected_manifest_digest") or "")
    if expected_digest and manifest["manifest_digest"] != expected_digest:
        return [
            "the inspected Handoff package changed before activation; "
            "inspect the current package again"
        ]
    a["destination"] = str(destination_path)
    a["manifest"] = manifest
    return []


def _handoff_package_parse(line, state):
    counted = _COUNT_RE.match(line)
    if counted:
        return {
            "stage": "package media",
            "done_n": int(counted.group(1)),
            "total_n": int(counted.group(2)),
            "detail": line.strip(),
        }
    return {"detail": line}


def _snapshot_output_manifest(a, db, output_type: str) -> list[str]:
    """Bind a Deliver job to the exact inspected input before it is queued."""
    labels = a.get("labels")
    if not isinstance(labels, list) or not labels or not all(
        isinstance(label, str) and label for label in labels
    ):
        return ["output manifest must contain at least one clip label"]
    if len(labels) != len(set(labels)):
        return ["output manifest contains a duplicate clip label"]
    event = str(a.get("event") or "")
    con = jcon(db)
    try:
        qmarks = ",".join("?" * len(labels))
        rows = con.execute(
            f"""SELECT c.id, c.label, c.start_s, c.end_s, c.proxy_path,
                       s.path AS source_path,
                       r.id AS review_id, r.decision, r.rationale, r.decided_at
                FROM clips c JOIN sources s ON s.id = c.source_id
                JOIN reviews r ON r.id = (
                  SELECT id FROM reviews
                  WHERE clip_id = c.id AND queue = 'reel'
                  ORDER BY id DESC LIMIT 1
                )
                WHERE s.event_name = ? AND c.label IN ({qmarks})""",
            (event, *labels),
        ).fetchall()
        by_label = {row["label"]: row for row in rows}
        missing = [label for label in labels if label not in by_label]
        if missing:
            return [
                "output manifest contains clips outside this event: "
                + ", ".join(missing)
            ]
        wanted = {"pick"} if output_type == "highlights" else {"keep", "pick"}
        wrong = [
            label for label in labels
            if by_label[label]["decision"] not in wanted
        ]
        if wrong:
            return [
                "output manifest no longer matches saved Review decisions: "
                + ", ".join(wrong)
            ]
        excluded = {
            row["label"]
            for row in con.execute(
                f"""SELECT c.label FROM output_exclusions oe
                    JOIN clips c ON c.id = oe.clip_id
                    WHERE oe.event_name = ? AND oe.output_type = ?
                      AND c.label IN ({qmarks})""",
                (event, output_type, *labels),
            )
        }
        if excluded:
            return [
                "output manifest includes saved exclusions: "
                + ", ".join(label for label in labels if label in excluded)
            ]
        clips = []
        for label in labels:
            row = by_label[label]
            trim_start, trim_end = clip_bounds(con, row["id"])
            adjustment = con.execute(
                """SELECT trim_start_s, trim_end_s, exposure, temperature,
                          saturation, contrast, updated_at
                   FROM clip_adjustments WHERE clip_id = ?""",
                (row["id"],),
            ).fetchone()
            item = {
                "clip_id": row["id"],
                "label": label,
                "source_path": row["source_path"],
                "proxy_path": row["proxy_path"],
                "decision_revision": {
                    "id": row["review_id"],
                    "decision": row["decision"],
                    "decided_at": row["decided_at"],
                    "rationale": row["rationale"],
                },
                "trim_start_s": trim_start,
                "trim_end_s": trim_end,
                "adjustment_revision": dict(adjustment) if adjustment else None,
            }
            if output_type == "highlights":
                start, end, anchor = resolve_window(con, row["id"])
                item["render_window"] = {
                    "start_s": start,
                    "end_s": end,
                    "anchor_s": anchor,
                }
            clips.append(item)
    finally:
        con.close()
    settings = {
        key: value
        for key, value in a.items()
        if key not in {"labels", "manifest", "clip_snapshot"}
    }
    a["manifest"] = {
        "version": 1,
        "output_type": output_type,
        "event": event,
        "renderer": taxonomy.provenance(
            "filmroom.py render-reel"
            if output_type == "highlights"
            else "deliver_album.py"
        ),
        "order": list(labels),
        "settings": settings,
        "clips": clips,
    }
    return []


def _derive_output_labels(a, db, output_type: str) -> None:
    """Compatibility entry: old callers still receive a bound manifest."""
    decisions = ("pick",) if output_type == "highlights" else ("keep", "pick")
    placeholders = ",".join("?" * len(decisions))
    con = jcon(db)
    try:
        rows = con.execute(
            f"""SELECT c.label, r.decided_at
                FROM clips c JOIN sources s ON s.id = c.source_id
                JOIN reviews r ON r.id = (
                  SELECT id FROM reviews
                  WHERE clip_id = c.id AND queue = 'reel'
                  ORDER BY id DESC LIMIT 1
                )
                WHERE s.event_name = ? AND r.decision IN ({placeholders})
                  AND NOT EXISTS (
                    SELECT 1 FROM output_exclusions oe
                    WHERE oe.event_name = s.event_name
                      AND oe.output_type = ? AND oe.clip_id = c.id
                  )
                ORDER BY r.decided_at, c.label""",
            (a.get("event", ""), *decisions, output_type),
        ).fetchall()
    finally:
        con.close()
    a["labels"] = [row["label"] for row in rows]


def _deliver_argv(a, db):
    argv = [sys.executable, str(ROOT / "pipeline" / "deliver_album.py"),
            "--db", str(db), "--event", a["event"], "--jobs", str(a.get("jobs", 4))]
    if a.get("grade_params"):            # reference mode (R8) wins over auto
        argv += ["--grade-params", json.dumps(a["grade_params"])]
    elif a.get("grade", True):
        argv.append("--grade")
    if a.get("stage_name"):
        argv += ["--stage-name", a["stage_name"]]
    if a.get("delivery_name"):
        argv += ["--delivery-name", a["delivery_name"]]
    if a.get("skip_qa"):        # the event-day escape hatch must exist where
        argv.append("--skip-qa")  # albums actually render — as jobs
    if a.get("labels"):
        # deliver_album takes ONE comma-joined value ("C1,C2"), not repeated args
        labs = a["labels"]
        argv += ["--labels", ",".join(labs) if isinstance(labs, list) else str(labs)]
    if a.get("force"):
        argv.append("--force")
    if a.get("manifest"):
        argv += ["--job-manifest", json.dumps(a["manifest"])]
    return argv


def _deliver_pre(a, db):
    errs = []
    if not _ffmpeg_has("vidstabdetect", "colortemperature"):
        errs.append("ffmpeg is missing vidstab/colortemperature filters")
    if not a.get("labels"):
        _derive_output_labels(a, db, "reviewed")
    if not a.get("labels"):
        errs.append(f"no keeps for event {a.get('event')!r} — triage first")
    else:
        errs += _snapshot_output_manifest(a, db, "reviewed")
    return errs


def _reel_argv(a, db):
    argv = [
        sys.executable,
        str(ROOT / "pipeline" / "filmroom.py"),
        "--db",
        str(db),
        "render-reel",
    ]
    if a.get("event"):
        argv += ["--event", a["event"]]
    if a.get("speed") is not None:
        argv += ["--speed", str(a["speed"])]
    if a.get("window"):
        argv += ["--window", str(a["window"])]
    if a.get("labels"):
        labels = a["labels"]
        argv += [
            "--labels",
            ",".join(labels) if isinstance(labels, list) else str(labels),
        ]
    if a.get("manifest"):
        argv += ["--job-manifest", json.dumps(a["manifest"])]
    return argv


def _reel_pre(a, db):
    if not a.get("labels"):
        _derive_output_labels(a, db, "highlights")
    if not a.get("labels"):
        return [f"no highlights for event {a.get('event')!r} — review first"]
    return _snapshot_output_manifest(a, db, "highlights")


def _report_pre(a, db):
    con = jcon(db)
    try:
        data = report.gather(con, a["event"])
    except SystemExit as error:
        return [str(error)]
    finally:
        con.close()
    for completed in (data.get("jobs") or {}).values():
        completed["args"] = {
            key: value
            for key, value in (completed.get("args") or {}).items()
            if key not in {"manifest", "report_manifest", "facts_snapshot"}
        }
    a["report_manifest"] = {
        "version": 1,
        "output_type": "report",
        "event": a["event"],
        "renderer": taxonomy.provenance("report.py"),
        "title": a.get("title") or a["event"],
        "club": club_name(),
        "facts": data,
    }
    return []


def _report_argv(a, db):
    return [
        sys.executable,
        str(ROOT / "pipeline" / "report.py"),
        "--db",
        str(db),
        "--event",
        a["event"],
        "--title",
        a.get("title") or a["event"],
        "--job-manifest",
        json.dumps(a["report_manifest"]),
    ]


def _ingest_parse(line, state):
    if "uploading" in line and "done (" in line:
        state["ok"] = state.get("ok", 0) + 1
        return {"done_n": state["ok"], "detail": line.strip()}
    if "FAILED" in line:
        state["fail"] = state.get("fail", 0) + 1
        return {"detail": line.strip()}
    return {"detail": line}


def _ingest_outcome(rc, state):
    if rc != 0:
        return "failed"
    return "partial" if state.get("fail") else "done"


def _abspath(p) -> str:
    """Relative args resolve against the repo root, never the server cwd."""
    p = Path(p)
    return str(p if p.is_absolute() else APP_ROOT / p)


# FILMROOM_PILOT_START
def _transfer_running(db, other_type: str) -> list[str]:
    """Drive copy and gallery upload serialize — running both starves the
    uplink (jpo 2026-07-19: 37 fetch-failures)."""
    con = jcon(db)
    try:
        row = con.execute("SELECT id FROM jobs WHERE status = 'running' AND type = ?",
                          (other_type,)).fetchone()
    finally:
        con.close()
    return ([f"{other_type} job #{row['id']} is running — transfers serialize "
             "(uplink contention, jpo 2026-07-19)"] if row else [])
# FILMROOM_PILOT_END


JOB_TYPES = {
    "analyze": dict(
        argv=_analyze_argv, cwd=ROOT,
        stages=["proxies", "features", "scoring", "ingest", "thumbs", "detector tags"],
        parse=_analyze_parse, pre=_analyze_pre,
    ),
    "copy_analyze": dict(
        argv=_copy_analyze_argv, cwd=ROOT,
        stages=["copy & verify", "proxies", "features", "scoring", "ingest",
                "thumbs", "detector tags"],
        parse=_copy_analyze_parse, pre=_copy_analyze_pre,
    ),
    "deliver_album": dict(
        argv=_deliver_argv, cwd=ROOT,
        stages=["render"], parse=_count_parse, pre=_deliver_pre,
    ),
# FILMROOM_PILOT_START
    "drive_copy": dict(
        argv=lambda a, db: [sys.executable, str(ROOT / "pipeline" / "drive_copy.py"),
                            "--db", str(db), "--event", a["event"], "--folder", a["folder"]]
                           + (["--mount-base", a["mount_base"]] if a.get("mount_base") else []),
        cwd=ROOT, stages=["copy"], parse=_count_parse,
        pre=lambda a, db: ([] if _drive_running() else
                           ["Google Drive app not running — mount would accept "
                            "writes and nothing would sync"])
                          + _transfer_running(db, "gallery_ingest"),
    ),
    "gallery_ingest": dict(
        argv=lambda a, db: ["npx", "tsx", "scripts/ingest-video-local.ts",
                            "--dir", _abspath(a["dir"]), "--album-key", a["album_key"],
                            "--album-name", a["album_name"], "--out", a["out"]]
                           + (["--dry-run"] if a.get("dry_run") else []),
        cwd=PHOTOGRAPHY, stages=["upload"], parse=_ingest_parse,
        pre=lambda a, db: ([f"upload dir not found: {_abspath(a.get('dir', ''))}"]
                           if not Path(_abspath(a.get("dir", ""))).is_dir() else [])
                          + _transfer_running(db, "drive_copy"),
        outcome=_ingest_outcome,
    ),
    "album_publish": dict(
        argv=lambda a, db: ["npx", "tsx", "scripts/publish-album.ts",
                            "--album-key", a["album_key"], "--scope", a.get("scope", "lpo")]
                           + (["--dry-run"] if a.get("dry_run") else [])
                           + (["--unpublish"] if a.get("unpublish") else []),
        cwd=PHOTOGRAPHY, stages=["flip"], parse=lambda l, s: {"detail": l},
        pre=lambda a, db: ([] if re.fullmatch(r"[a-zA-Z0-9]{5,8}", a.get("album_key", ""))
                           else [f"album key must be 5-8 alphanumerics: {a.get('album_key')!r}"]),
    ),
# FILMROOM_PILOT_END
    "render_reel": dict(
        argv=_reel_argv,
        cwd=ROOT, stages=["render"], parse=lambda l, s: {"detail": l},
        pre=_reel_pre,
    ),
    "workbench": dict(
        argv=lambda a, db: [sys.executable, str(ROOT / "pipeline" / "workbench.py"),
                            "--db", str(db), "--event", a["event"]],
        cwd=ROOT, stages=["link"], parse=lambda l, s: {"detail": l},
        pre=lambda a, db: [],
    ),
    "handoff_package": dict(
        argv=_handoff_package_argv,
        cwd=ROOT, stages=["prepare package"], parse=_handoff_package_parse,
        pre=_handoff_package_pre,
    ),
    "delivery_report": dict(
        argv=_report_argv,
        cwd=ROOT, stages=["render"], parse=lambda l, s: {"detail": l},
        pre=_report_pre,
    ),
# FILMROOM_PILOT_START
    "clean_local": dict(
        argv=lambda a, db: [sys.executable, str(ROOT / "pipeline" / "clean_local.py"),
                            "--db", str(db), "--event", a["event"],
                            "--drive-folder", a["drive_folder"],
                            "--stream-map", a["stream_map"]]
                           + (["--execute"] if a.get("execute") else []),
        cwd=ROOT, stages=["gates", "release"], parse=lambda l, s: {"detail": l},
        pre=lambda a, db: ([] if _drive_running() else
                           ["Google Drive app not running — gate would fail"]),
    ),
# FILMROOM_PILOT_END
}


# --- runner ------------------------------------------------------------------

def launch(db_path: Path, jtype: str, args: dict) -> dict:
    """Precondition-check, insert the row, spawn the supervised thread.
    Returns {"id": n} or {"preconditions": [...]} — the caller surfaces both."""
    jt = JOB_TYPES.get(jtype)
    if not jt:
        return {"preconditions": [f"unknown job type {jtype!r}"]}
    try:
        errs = [] if jtype == "handoff_package" else jt["pre"](args, db_path)
        argv = (
            None if jtype == "handoff_package"
            else jt["argv"](args, db_path)
        )
    except KeyError as e:
        return {"preconditions": [f"missing arg: {e}"]}
    except OperatorConfigError as e:
        return {"preconditions": [str(e)]}
    if errs:
        return {"preconditions": errs}
    con = jcon(db_path)
    try:
        _ensure_columns(con)
        con.commit()
        con.execute("BEGIN IMMEDIATE")
        if jtype == "handoff_package":
            try:
                errs = jt["pre"](args, con)
            except (KeyError, OperatorConfigError) as error:
                con.rollback()
                return {"preconditions": [str(error)]}
            if errs:
                con.rollback()
                return {"preconditions": errs}
        event_key = args.get("event") or args.get("folder") or args.get("album_key")
        if jtype in {"deliver_album", "render_reel", "delivery_report", "handoff_package"}:
            active = con.execute(
                """SELECT id FROM jobs
                   WHERE type = ? AND event = ? AND status IN ('queued','running')
                   ORDER BY id DESC LIMIT 1""",
                (jtype, event_key),
            ).fetchone()
            if active:
                con.rollback()
                return {
                    "preconditions": [
                        f"{jtype} job #{active['id']} is already active for "
                        f"{event_key!r}"
                    ]
                }
        cur = con.execute(
            """INSERT INTO jobs (type, event, args, retry_of, status)
               VALUES (?, ?, ?, ?, 'queued')""",
            (
                jtype,
                event_key,
                json.dumps(args),
                int(args["retry_of"]) if args.get("retry_of") is not None else None,
            ),
        )
        job_id = cur.lastrowid
        con.commit()
    finally:
        con.close()
    if jtype == "handoff_package":
        argv = _handoff_package_argv(args, db_path, job_id)
    with _lock:
        _starting.add(job_id)
    threading.Thread(target=_run, args=(db_path, job_id, jtype, argv, jt),
                     daemon=True, name=f"job-{job_id}").start()
    return {"id": job_id}


def retry(db_path: Path, job_id: int) -> dict:
    """Resume one recoverable Handoff package through a new auditable row."""
    return launch(db_path, "handoff_package", {"retry_of": int(job_id)})


def _update(db_path, job_id, **fields):
    con = jcon(db_path)
    try:
        con.execute(f"UPDATE jobs SET {', '.join(f'{k} = ?' for k in fields)} WHERE id = ?",
                    (*fields.values(), job_id))
        con.commit()
    finally:
        con.close()


def _run(db_path, job_id, jtype, argv, jt):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"{job_id}-{jtype}.log"
    env = {**os.environ, "FILMROOM_DB": str(db_path)}
    state: dict = {}
    with _lock:
        cancelled_before_start = job_id in _cancelled
        if cancelled_before_start:
            _cancelled.discard(job_id)
            _starting.discard(job_id)
    if cancelled_before_start:
        _update(
            db_path, job_id, status="cancelled",
            detail="cancelled before start — no work began",
            finished_at=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
        )
        return
    _update(db_path, job_id, status="running", log_path=str(log_path),
            started_at=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
            stage=(jt["stages"][0] if jt["stages"] else None))
    try:
        with log_path.open("w") as log:
            log.write(f"$ {shlex.join(str(x) for x in argv)}\n")
            proc = subprocess.Popen(
                [str(x) for x in argv], cwd=jt["cwd"], env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, **_spawn_kwargs())
            with _lock:
                _procs[job_id] = proc
                _starting.discard(job_id)
                cancel_on_start = job_id in _cancelled
            if cancel_on_start:
                _kill_tree(proc)
            last_flush = 0.0
            for line in proc.stdout:
                log.write(line)
                line = line.rstrip()
                if not line:
                    continue
                updates = jt["parse"](line, state) or {}
                # throttle detail-only writes; stage/count changes land at once
                now = time.monotonic()
                if "stage" in updates or "done_n" in updates or now - last_flush > 1.0:
                    last_flush = now
                    _update(db_path, job_id,
                            **{k: v for k, v in updates.items() if v is not None})
            rc = proc.wait()
    except OSError as e:
        with _lock:
            cancelled_during_spawn = job_id in _cancelled
            if cancelled_during_spawn:
                _cancelled.discard(job_id)
        _update(db_path, job_id,
                status="cancelled" if cancelled_during_spawn else "failed",
                detail=("cancelled before work began" if cancelled_during_spawn
                        else f"spawn failed: {e}"),
                finished_at=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
        return
    finally:
        with _lock:
            _procs.pop(job_id, None)
            _starting.discard(job_id)
    with _lock:
        was_cancelled = job_id in _cancelled
        if was_cancelled:
            _cancelled.discard(job_id)
    if was_cancelled:
        status = "cancelled"
    elif rc == 0:
        status = jt.get("outcome", lambda rc, s: "done")(rc, state)
    else:
        status = "failed"
    _update(
        db_path, job_id, status=status,
        finished_at=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
        **({
            "detail": state.get("failure_detail") or f"exit {rc} — see log"
        } if status == "failed" else {}),
    )


def cancel(db_path: Path, job_id: int) -> dict:
    con = jcon(db_path)
    try:
        row = con.execute("SELECT status FROM jobs WHERE id = ?", (job_id,)).fetchone()
    finally:
        con.close()
    if not row:
        return {"error": "job not found"}
    if row["status"] not in ("queued", "running"):
        return {"error": f"job is already {row['status']}"}

    with _lock:
        proc = _procs.get(job_id)
        starting = job_id in _starting
        if (proc and proc.poll() is None) or row["status"] == "queued" or starting:
            _cancelled.add(job_id)
        else:
            return {"error": "job is finishing; refresh its recorded state"}
    if not proc or proc.poll() is not None:
        # A queued worker has not acquired a process yet. Record cancellation
        # immediately; _run also consumes the marker so this remains correct if
        # the worker and request cross between the SELECT and this UPDATE.
        con = jcon(db_path)
        try:
            con.execute(
                """UPDATE jobs SET status = 'cancelled',
                          detail = 'cancelled before start — no work began',
                          finished_at = datetime('now')
                   WHERE id = ? AND status = 'queued'""",
                (job_id,),
            )
            con.commit()
        finally:
            con.close()
        return {"ok": True}
    _cancelled.add(job_id)
    _kill_tree(proc)
    return {"ok": True}


def list_jobs(con: sqlite3.Connection, limit: int = 30) -> list[dict]:
    rows = [dict(r) for r in con.execute(
        "SELECT * FROM jobs ORDER BY id DESC LIMIT ?", (limit,))]
    for r in rows:
        r["stages"] = JOB_TYPES.get(r["type"], {}).get("stages", [])
    return rows


def log_tail(db_path: Path, job_id: int, lines: int = 80) -> str:
    con = jcon(db_path)
    try:
        row = con.execute("SELECT log_path FROM jobs WHERE id = ?", (job_id,)).fetchone()
    finally:
        con.close()
    if not row or not row["log_path"] or not Path(row["log_path"]).exists():
        return ""
    return "\n".join(Path(row["log_path"]).read_text(errors="replace")
                     .splitlines()[-lines:])
