#!/usr/bin/env python3
"""film-room pipeline CLI — event-timeline substrate (DP-4).

Headless, local-first (ADR-0001). SQLite in, JSON out.

  python3 filmroom.py init
  python3 filmroom.py ingest-clips     # 14 per-play clips + Exp 2e features + operator picks
  python3 filmroom.py ingest-match     # continuous match + Exp 1b rally candidates
  python3 filmroom.py export           # portability seam: full JSON dump
  python3 filmroom.py stats

Defaults point at the initiative's real artifacts; every ingest is idempotent
(re-running updates nothing silently — unique keys skip existing rows).
"""
import argparse
import hashlib
import json
import re
import os
import sqlite3
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import sony_sidecar
import taxonomy
import analysis_feedback

# Public display name — the ONLY place the shipped product name is spelled.
# Every user-visible string in the pipeline and the served HTML derives from
# this; `film-room` stays the internal slug (repo, package, portal project,
# env-var prefix) and is deliberately NOT renamed with it. Changing this value
# renames the product everywhere a user can read it.
#
# Persisted state that a rename must not silently orphan is deliberately NOT
# derived from APP_NAME:
#   - the bundle identifier com.filmroom.shell, and the data paths under it
# serve.SAMPLE_EVENT was in this list until 2026-08-11. Decision 0067 phase 3
# moved it to f"{APP_NAME} Sample": the event name is rendered in the Library
# monitor line, so pinning it would brand every future install with the old
# name. An install predating the rename keeps its old sample as an ordinary
# event; see the comment on serve.SAMPLE_EVENT for the full cost.
# The mirror of this constant for the native shell is `productName` in
# apps/shell/src-tauri/tauri.conf.json plus APP_NAME in src-tauri/src/main.rs.
APP_NAME = "Cutting Board"

# Typed-confirmation phrase for the destructive local-data wipe. Derived so the
# prompt and the equality check can never drift apart across a rename.
CONFIRM_WIPE = f"DELETE LOCAL {APP_NAME.upper()} DATA"

RESOURCE_ROOT = Path(__file__).resolve().parent.parent
# Source mode keeps the historical repo layout. The packaged shell points this
# at the per-user app-data directory, leaving signed Resources immutable.
APP_ROOT = Path(os.environ.get("FILMROOM_APP_DATA_ROOT") or RESOURCE_ROOT).expanduser().resolve()
DATA_DIR = Path(os.environ.get("FILMROOM_DATA_DIR") or (APP_ROOT / "data")).expanduser().resolve()
ROOT = RESOURCE_ROOT  # compatibility alias for immutable code/fixture imports
DB_DEFAULT = Path(os.environ.get("FILMROOM_DB") or (DATA_DIR / "filmroom.db")).expanduser().resolve()
SCHEMA_VERSION = 7

EXP2E_FEATURES = ROOT / "experiments/exp2-vlm-ranking/derived/features-2e.json"
EXP2E_PROXIES = ROOT / "experiments/exp2-vlm-ranking/derived/proxies-2e"
SAMPLES_DIR = ROOT / "footage/samples"
MATCH_VIDEO = ROOT / "footage/matches/hs-match-set1.mp4"
EXP1B_SEGMENTS = ROOT / "experiments/exp1-rally-segmentation/derived/segments-exp1b.json"

# Machine-local config lives in the repo by default; the bundled app points
# this at its app-data dir (the .app's Resources are read-only once signed).
# Env override mirrors FILMROOM_DEVICE (extract/device.py).
CONFIG_DIR = Path(os.environ.get("FILMROOM_CONFIG_DIR") or (APP_ROOT / "config")).expanduser().resolve()
OPERATOR_CONFIG = CONFIG_DIR / "operator.json"
CLUB_PROFILE = CONFIG_DIR / "club-profile.json"
OPERATOR_KEYS = ("archive_mount_base", "workbench_dest", "raw_globs")
DEFAULT_RAW_GLOBS = ("*.MP4", "*.mp4")
_operator_cfg: dict | None = None


def reset_operator_cache() -> None:
    """Drop the cached operator config so the next operator_value() re-reads
    the file — serve.py's setup endpoint calls this after writing it."""
    global _operator_cfg
    _operator_cfg = None


class OperatorConfigError(Exception):
    """Raised at USE time, never import — CLI mains let it exit with the
    message; serve.py catches it and answers the request instead of dying."""


def operator_value(key: str):
    """Machine-local operator value (config/operator.json, gitignored).
    Same contract as deliver_album's brand config: a named file that fails
    with a fixable message, replacing constants that used to hardcode one
    operator's machine (portability audit items 3/5/8)."""
    global _operator_cfg
    if _operator_cfg is None:
        if not OPERATOR_CONFIG.exists():
            raise OperatorConfigError(
                f"{APP_NAME} setup is incomplete. Open Settings in {APP_NAME}, "
                "choose the archive and finished-work folders, confirm the "
                "camera file pattern, and save.")
        try:
            _operator_cfg = json.loads(OPERATOR_CONFIG.read_text())
        except json.JSONDecodeError as e:
            raise OperatorConfigError(
                f"{APP_NAME} could not read the saved setup. Open Settings and "
                f"save it again; the current file was left unchanged ({e}).")
        if not isinstance(_operator_cfg, dict):
            raise OperatorConfigError(
                f"{APP_NAME} could not read the saved setup. Open Settings and "
                "save it again; the current file was left unchanged.")
    if key not in _operator_cfg:
        raise OperatorConfigError(
            f"{APP_NAME} setup is incomplete. Open Settings in {APP_NAME}, "
            "choose the archive and finished-work folders, confirm the "
            "camera file pattern, and save.")
    return _operator_cfg[key]


def valid_raw_glob(value: object) -> bool:
    """Accept a filename-only glob, never a path traversal or recursive scan."""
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


def matching_raws(samples: Path, raw_globs=None) -> list[Path]:
    """Return unique, direct-child MP4s selected by the operator's patterns.

    The selected folder and filename patterns are the source-selection
    authority. Downstream stages operate on app-owned proxies and must not
    silently substitute a camera-brand prefix such as ``C*``.
    """
    samples = samples.expanduser().resolve()
    if raw_globs is not None and not isinstance(raw_globs, (list, tuple)):
        raise ValueError("camera file patterns must be a list of filename patterns")
    patterns = list(DEFAULT_RAW_GLOBS if raw_globs is None else raw_globs)
    if not samples.is_dir():
        raise ValueError(f"camera-card folder not found: {samples}")
    if not patterns or not all(valid_raw_glob(pattern) for pattern in patterns):
        raise ValueError(
            "camera file patterns must be non-empty filename patterns, not paths"
        )
    selected: dict[Path, Path] = {}
    for pattern in patterns:
        for path in samples.glob(pattern.strip()):
            if path.is_file() and path.parent.resolve() == samples and path.suffix.lower() == ".mp4":
                selected[path.resolve()] = path.resolve()
    raws = sorted(selected.values(), key=lambda path: (path.name.casefold(), path.name))
    labels: dict[str, Path] = {}
    for path in raws:
        key = path.stem.casefold()
        if key in labels:
            raise ValueError(
                f"two selected clips share the label {path.stem!r}: "
                f"{labels[key].name!r} and {path.name!r}; rename one before analysis"
            )
        labels[key] = path
    return raws


def club_profile() -> dict:
    """The club this install works for (config/club-profile.json). One reader —
    rights defaults, freshness windows, the delivery reports, the caption
    drafter and the brand marks all asked the same file the same question in
    four slightly different ways (I-2). Missing or unreadable is an empty
    profile, never an error: the console must boot unconfigured so the setup
    surface has somewhere to run."""
    if not CLUB_PROFILE.exists():
        return {}
    try:
        return json.loads(CLUB_PROFILE.read_text())
    except json.JSONDecodeError:
        return {}


def club_name() -> str:
    return str(club_profile().get("club_name") or "")


def rights_defaults() -> dict:
    """Club-default rights facts (F12): the common case is "operator shot it",
    so one keystroke in review confirms this default with zero typing. Falls
    back to the substrate's documented operator-owns-footage assumption
    (ADR-0007) with no credit text — blank, never guessed."""
    d = club_profile().get("rights_defaults") or {}
    status = d.get("rights_status")
    if status not in taxonomy.RIGHTS_STATUSES:
        status = "own"
    return {"footage_credit": str(d.get("footage_credit") or ""),
            "rights_status": status}


def freshness_windows() -> dict:
    """How long a decided-but-unshipped item stays fresh, in days, per
    destination (F14). Club-tunable in club-profile.json; the defaults below are
    a judgment, not a measurement — social clips lose their moment with the
    tournament that produced them, an album owed to a club shouldn't sit a month
    and a half. No number is inherited from a posting queue: Film Room never
    posts, so "past due to publish" and "nobody judged this" are different
    facts."""
    cfg = club_profile().get("freshness_windows") or {}
    out = {"social": 30, "album": 45}
    for dest in taxonomy.WORTH_DESTINATIONS:
        try:
            days = int(cfg[dest])
        except (KeyError, TypeError, ValueError):
            continue
        if days > 0:
            out[dest] = days
    return out


# Job types that mean THE CLUB RECEIVED SOMETHING — the only ones turnaround may
# be measured to. A workbench rerun is not a delivery; measuring to the latest
# job of any kind turns an undelivered event's footage age into a phantom
# turnaround (fixed in decision_aid.py 2026-07-20, report.py 2026-07-21).
DELIVERY_JOB_TYPES = ("album_publish", "delivery_report")


def done_jobs(con: sqlite3.Connection, event: str) -> dict:
    """Finished jobs for an event, latest per type, DRY RUNS EXCLUDED — a dry
    run proves the wiring, not the delivery, and must never read as something
    the club received. One definition, three readers (report, decision aid,
    queue-worth); they used to each carry their own and had already begun to
    disagree."""
    jobs = {}
    for r in con.execute(
            """SELECT type, finished_at, args FROM jobs
               WHERE event = ?1 AND status = 'done' ORDER BY finished_at""",
            (event,)):
        try:
            a = json.loads(r["args"])
        except json.JSONDecodeError:
            a = {}
        if a.get("dry_run"):
            continue
        jobs[r["type"]] = {"at": r["finished_at"], "args": a}
    return jobs


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    con.row_factory = sqlite3.Row
    return con


class MigrationError(RuntimeError):
    """Database migration refused or failed without consuming the recovery copy."""


def _normalized_sql(sql: str) -> str:
    """Stored DDL with formatting removed, so older schema.sql layouts compare equal."""
    text = re.sub(r"\s+", " ", sql.strip().rstrip(";"))
    return re.sub(r"\s*([(),])\s*", r"\1", text)


def _canonical_objects() -> dict[str, tuple[str, str]]:
    """name -> (table, normalized SQL) for every index and trigger schema.sql defines.

    Built by running schema.sql in a scratch database, so both sides of the
    comparison are SQLite's own stored text rather than a regex over the file.
    """
    scratch = sqlite3.connect(":memory:")
    try:
        scratch.executescript((Path(__file__).resolve().parent / "schema.sql").read_text())
        return {
            name.lower(): (table.lower(), _normalized_sql(sql))
            for name, table, sql in scratch.execute(
                """SELECT name, tbl_name, sql FROM sqlite_master
                   WHERE type IN ('index', 'trigger') AND sql IS NOT NULL""")
        }
    finally:
        scratch.close()


def _refuse_unknown_dependents(con: sqlite3.Connection, table: str) -> None:
    """Stop a rebuild when anything outside schema.sql hangs off `table`.

    The rebuild renames the table, recreates it from schema.sql, copies rows,
    and drops the old one. An index or trigger schema.sql does not define would
    be dropped with it, one that shares a canonical name but not its definition
    would be silently replaced, and a foreign key into the table would be
    rewritten to point at the dropped copy. None exists in the canonical
    schema, so refusing costs nothing there and turns silent loss into a stated
    stop; open_database has already written the recovery copy by this point.
    """
    canonical = _canonical_objects()
    unknown, altered = [], []
    for row in con.execute(
            """SELECT name, sql FROM sqlite_master
               WHERE tbl_name = ? AND type IN ('index', 'trigger')
                 AND name NOT LIKE 'sqlite_autoindex_%'""", (table,)):
        known = canonical.get(row["name"].lower())
        if known is None:
            unknown.append(row["name"])
        elif known != (table.lower(), _normalized_sql(row["sql"] or "")):
            altered.append(row["name"])
    referrers = sorted({
        other["name"]
        for other in con.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
        if other["name"] != table
        for key in con.execute(f"PRAGMA foreign_key_list('{other['name']}')")
        if key["table"] == table
    })
    if unknown or altered or referrers:
        detail = "; ".join(filter(None, (
            f"objects not in schema.sql: {', '.join(unknown)}" if unknown else "",
            f"objects that differ from schema.sql: {', '.join(altered)}" if altered else "",
            f"tables referencing it: {', '.join(referrers)}" if referrers else "",
        )))
        raise MigrationError(
            f"the {table} table cannot be rebuilt safely ({detail}); nothing was changed")


def _execute_schema(con: sqlite3.Connection) -> None:
    """Execute schema.sql statement-by-statement inside the caller's transaction."""
    pending = ""
    for line in (Path(__file__).resolve().parent / "schema.sql").read_text().splitlines():
        pending += line + "\n"
        if sqlite3.complete_statement(pending):
            statement = pending.strip()
            pending = ""
            if statement:
                con.execute(statement)
    if pending.strip():
        raise MigrationError("schema.sql ends with an incomplete statement")


def _apply_schema_migrations(con: sqlite3.Connection) -> None:
    _execute_schema(con)
    # forward migrations for DBs created before a column existed (CREATE TABLE
    # IF NOT EXISTS never alters); reviews make the DB non-throwaway
    cols = {r["name"] for r in con.execute("PRAGMA table_info(team_sightings)")}
    if "corpus_cluster" not in cols:
        con.execute("ALTER TABLE team_sightings ADD COLUMN corpus_cluster TEXT")
    cols = {r["name"] for r in con.execute("PRAGMA table_info(sources)")}
    for col, decl in (("captured_at", "TEXT"), ("camera_body", "TEXT"),
                      ("lens", "TEXT"), ("capture_fps", "REAL"),
                      ("capture_timecode", "TEXT")):
        if col not in cols:
            # F17: capture facts arrive from the camera sidecar. Existing rows
            # stay NULL until an ingest or `backfill-capture` reads the card —
            # nothing is inferred from what the pipeline already has.
            con.execute(f"ALTER TABLE sources ADD COLUMN {col} {decl}")
    cols = {r["name"] for r in con.execute("PRAGMA table_info(captions)")}
    if "status" not in cols:
        # F13 copy gate: pre-gate captions are honest drafts, never presumed
        # approved — the default IS the correct backfill.
        con.execute("ALTER TABLE captions ADD COLUMN status TEXT NOT NULL "
                    "DEFAULT 'draft' CHECK (status IN ('draft', 'approved'))")
        con.execute("ALTER TABLE captions ADD COLUMN status_note TEXT")
    # CHECK constraints are baked at CREATE TABLE; rebuild a table when its
    # vocabulary grows (reviews 2026-07-27: +'undecided'; events 2026-07-19:
    # +'match_boundary')
    for table, marker in (("reviews", "'undecided'"), ("events", "'moment'")):
        ddl = con.execute("SELECT sql FROM sqlite_master WHERE name=?", (table,)).fetchone()
        if ddl and marker not in ddl["sql"]:
            _refuse_unknown_dependents(con, table)
            con.execute(f"ALTER TABLE {table} RENAME TO {table}_migr")
            _execute_schema(con)
            con.execute(f"INSERT INTO {table} SELECT * FROM {table}_migr")
            con.execute(f"DROP TABLE {table}_migr")
    # A renamed table takes its indexes with it, so the CREATE INDEX IF NOT
    # EXISTS inside the loop found the name taken, and dropping the old table
    # dropped the index. Run the schema once more so a rebuilt table is
    # indexed in this init, not the next one (measured on jpo, 2026-09-24).
    _execute_schema(con)
    con.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    check_taxonomy_drift(con)


def init_db(con: sqlite3.Connection) -> None:
    """Create or atomically migrate a connected database to this schema."""
    version = con.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        raise MigrationError(
            f"database schema version {version} is newer than this {APP_NAME} "
            f"build supports ({SCHEMA_VERSION}); reinstall the newer app"
        )
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        _apply_schema_migrations(con)
        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise MigrationError(f"database integrity check failed: {integrity}")
        con.commit()
    except Exception:
        con.rollback()
        raise


def _has_user_tables(con: sqlite3.Connection) -> bool:
    return con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
    ).fetchone() is not None


def _migration_required(con: sqlite3.Connection) -> bool:
    if not _has_user_tables(con):
        return False
    if con.execute("PRAGMA user_version").fetchone()[0] < SCHEMA_VERSION:
        return True
    sightings = {r["name"] for r in con.execute("PRAGMA table_info(team_sightings)")}
    ddls = {
        row["name"]: row["sql"] or ""
        for row in con.execute(
            "SELECT name,sql FROM sqlite_master WHERE type='table' "
            "AND name IN ('events','reviews')"
        )
    }
    return (
        "corpus_cluster" not in sightings
        or "'moment'" not in ddls.get("events", "")
        or "'undecided'" not in ddls.get("reviews", "")
    )


def _database_backup(con: sqlite3.Connection, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    target = sqlite3.connect(destination)
    try:
        con.backup(target)
        target.execute("PRAGMA wal_checkpoint(FULL)")
    finally:
        target.close()


def open_database(db_path: Path) -> sqlite3.Connection:
    """Open current state, preserving a pre-migration DB before any schema write."""
    db_path = db_path.expanduser().resolve()
    con = connect(db_path)
    version = con.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        con.close()
        raise MigrationError(
            f"database schema version {version} is newer than this {APP_NAME} "
            f"build supports ({SCHEMA_VERSION}); reinstall the newer app"
        )
    backup = None
    if _migration_required(con):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = db_path.parent / "recovery" / (
            f"pre-migration-v{version}-{stamp}-{uuid.uuid4().hex[:8]}.db"
        )
        _database_backup(con, backup)
    try:
        init_db(con)
    except Exception as error:
        con.close()
        recovery = f" Recovery copy: {backup}." if backup else ""
        raise MigrationError(
            f"database migration stopped; the original transaction was rolled back."
            f"{recovery} Error: {error}"
        ) from error
    if backup:
        print(f"database migrated to schema {SCHEMA_VERSION}; recovery copy: {backup}",
              file=sys.stderr)
    return con


def restore_pre_migration_database(db_path: Path, backup_path: Path) -> Path:
    """Validate a pre-migration DB, preserve current state, then atomically restore it."""
    db_path = db_path.expanduser().resolve()
    backup_path = backup_path.expanduser().resolve()
    if not db_path.is_file() or not backup_path.is_file() or db_path == backup_path:
        raise MigrationError("rollback requires distinct existing database and backup files")
    source = sqlite3.connect(f"file:{backup_path}?mode=ro", uri=True)
    try:
        if source.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise MigrationError("pre-migration backup failed its integrity check")
        backup_version = source.execute("PRAGMA user_version").fetchone()[0]
        if backup_version >= SCHEMA_VERSION:
            raise MigrationError("selected database is not an older pre-migration backup")
    finally:
        source.close()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    displaced = db_path.parent / "recovery" / (
        f"pre-rollback-current-{stamp}-{uuid.uuid4().hex[:8]}.db"
    )
    current = connect(db_path)
    try:
        _database_backup(current, displaced)
    finally:
        current.close()

    temp = db_path.parent / f".{db_path.name}.rollback-{uuid.uuid4().hex}.tmp"
    source = sqlite3.connect(f"file:{backup_path}?mode=ro", uri=True)
    target = sqlite3.connect(temp)
    try:
        source.backup(target)
        if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise MigrationError("rollback copy failed its final integrity check")
    finally:
        target.close()
        source.close()
    temp.replace(db_path)
    return displaced


def check_taxonomy_drift(con: sqlite3.Connection) -> None:
    """Hard-fail if schema.sql's CHECK lists drift from taxonomy.py (the source)."""
    ddl = {r["name"]: r["sql"] for r in con.execute(
        "SELECT name, sql FROM sqlite_master WHERE type = 'table'")}
    expected = [("events", taxonomy.EVENT_TYPES),
                ("reviews", taxonomy.QUEUES),
                ("reviews", taxonomy.DECISIONS),
                ("clip_rights", taxonomy.RIGHTS_STATUSES),
                ("captions", taxonomy.CAPTION_STATUSES),
                ("worth_reviews", taxonomy.WORTH_DESTINATIONS),
                ("worth_reviews", taxonomy.WORTH_VERDICTS)]
    for table, vocab in expected:
        missing = [t for t in vocab if f"'{t}'" not in ddl.get(table, "")]
        if missing:
            sys.exit(f"taxonomy drift: {table} CHECK is missing {missing} — "
                     f"schema.sql must match taxonomy.py")


def content_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def ffprobe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,avg_frame_rate:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    st = j["streams"][0]
    num, den = st["avg_frame_rate"].split("/")
    return {"width": st["width"], "height": st["height"],
            "fps": round(int(num) / int(den), 3) if int(den) else None,
            "duration_s": round(float(j["format"]["duration"]), 2)}


def stored_path(p: Path) -> str:
    """Portable DB representation: app-owned paths are APP_ROOT-relative;
    operator-selected external paths remain absolute."""
    try:
        return str(p.resolve().relative_to(APP_ROOT.resolve()))
    except ValueError:
        return str(p.resolve())


def fill_capture(con, source_id: int, facts: dict) -> int:
    """Write capture facts onto a source row, filling BLANKS ONLY. Re-running
    an ingest or a backfill never overwrites what is already recorded: these
    are immutable facts about a moment that already happened, so a second
    reading that disagrees is a bug to look at, not a value to clobber.
    Returns the number of columns actually filled."""
    row = con.execute(
        f"SELECT {', '.join(sony_sidecar.FIELDS)} FROM sources WHERE id = ?",
        (source_id,)).fetchone()
    fill = {k: v for k, v in facts.items()
            if v is not None and row[k] is None}
    if fill:
        sets = ", ".join(f"{k} = :{k}" for k in fill)
        con.execute(f"UPDATE sources SET {sets} WHERE id = :id",
                    {**fill, "id": source_id})
    return len(fill)


def resolve_stored_path(value: str | Path) -> Path:
    """Resolve a DB path using the same root under which it was stored."""
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (APP_ROOT / path).resolve()


def reveal_in_file_manager(target: Path) -> tuple[bool, str]:
    """Open the platform file manager at target — select the file, or open
    the directory (serve.py handoff + report.py --open; ADR-0010 W1).
    Returns (ok, error-message)."""
    target = Path(target)
    if sys.platform == "win32":
        try:
            if target.is_dir():
                os.startfile(target)
            else:
                # /select, must reach explorer as one argv element; explorer
                # exits 1 even on success, so spawn failure is the only signal
                subprocess.run(["explorer", f"/select,{target}"], capture_output=True)
        except OSError as e:
            return False, str(e)
        return True, ""
    if sys.platform == "darwin":
        cmd = ["open", str(target)] if target.is_dir() else ["open", "-R", str(target)]
    else:
        # no portable select-in-manager on Linux; open the containing directory
        cmd = ["xdg-open", str(target if target.is_dir() else target.parent)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as e:
        return False, str(e)
    return r.returncode == 0, (r.stderr.strip() if r.returncode else "")


# Historical call sites and DB rows call this `rel`; keep the name while the
# storage contract is made explicit above.
rel = stored_path


def upsert_source(con, path: Path, mode: str, **meta) -> int:
    existing = con.execute("SELECT id FROM sources WHERE path = ?", (rel(path),)).fetchone()
    if existing:
        # F17: a re-ingest is the second chance to read the camera sidecar —
        # the archive copy is MP4-only, so the card dump is the only place
        # these facts exist and they must be picked up whenever it is in reach.
        fill_capture(con, existing["id"], sony_sidecar.read_for(path))
        return existing["id"]
    digest = content_hash(path)
    dupe = con.execute("SELECT id, path FROM sources WHERE content_hash = ?", (digest,)).fetchone()
    if dupe:
        print(f"  {path.name}: identical content already ingested as {dupe['path']} — reusing",
              file=sys.stderr)
        return dupe["id"]
    probe = ffprobe(path)
    capture = sony_sidecar.read_for(path)
    con.execute(
        """INSERT INTO sources (path, content_hash, mode, duration_s, width, height, fps,
                                shot_date, venue, event_name,
                                captured_at, camera_body, lens, capture_fps,
                                capture_timecode)
           VALUES (:path, :hash, :mode, :duration_s, :width, :height, :fps,
                   :shot_date, :venue, :event_name,
                   :captured_at, :camera_body, :lens, :capture_fps,
                   :capture_timecode)""",
        {"path": rel(path), "hash": digest, "mode": mode, **probe,
         "shot_date": meta.get("shot_date"), "venue": meta.get("venue"),
         "event_name": meta.get("event_name"), **capture})
    return con.execute("SELECT id FROM sources WHERE path = ?", (rel(path),)).fetchone()["id"]


def upsert_clip(con, source_id: int, label: str, start_s: float, end_s: float,
                origin: str, proxy: Path | None) -> int:
    existing = con.execute("SELECT id, source_id FROM clips WHERE label = ?",
                           (label,)).fetchone()
    if existing:
        if existing["source_id"] != source_id:
            raise SystemExit(
                f"label collision: {label} already ingested from a different source "
                f"(clip id {existing['id']}). Camera counter wrapped? Rename the new "
                f"files (e.g. C{label[1:]}b) before ingest — refusing to merge silently.")
        return existing["id"]
    con.execute(
        """INSERT INTO clips (source_id, label, start_s, end_s, origin, proxy_path)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (source_id, label, start_s, end_s, origin, rel(proxy) if proxy else None))
    return con.execute("SELECT id FROM clips WHERE label = ?", (label,)).fetchone()["id"]


def ingest_clips(con, samples: Path, features_json: Path | None, proxies: Path,
                 picks_json: Path | None,
                 shot_date: str | None = None, venue: str | None = None,
                 event_name: str | None = None,
                 raw_globs=None) -> None:
    records = json.loads(features_json.read_text()) if features_json else []
    by_label = {r["clip"]: r for r in records}
    n_featured = 0
    n_bare = 0
    try:
        videos = matching_raws(samples, raw_globs)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    for mp4 in videos:
        label = mp4.stem
        src_id = upsert_source(con, mp4, "per-play", shot_date=shot_date,
                               venue=venue, event_name=event_name)
        proxy = proxies / f"{label}.mp4"
        rec = by_label.get(label)
        dur = (rec.get("duration_s") if rec else None) or ffprobe(mp4)["duration_s"]
        clip_id = upsert_clip(con, src_id, label, 0.0, dur, "operator-trigger",
                              proxy if proxy.exists() else None)
        if not rec:
            print(f"  {label}: no Exp 2e record — clip ingested bare", file=sys.stderr)
            n_bare += 1
            continue
        identity = rec.get("analysis_identity")
        if identity is not None:
            try:
                if not isinstance(identity, dict):
                    raise analysis_feedback.FeedbackError(
                        "analysis identity has an unsupported shape"
                    )
                identity = json.loads(json.dumps(identity))
                input_identity = identity.get("input")
                if not isinstance(input_identity, dict):
                    raise analysis_feedback.FeedbackError(
                        "analysis input identity is incomplete"
                    )
                if not proxy.is_file():
                    raise analysis_feedback.FeedbackError(
                        "the analyzed proxy is unavailable for identity verification"
                    )
                proxy_sha = content_hash(proxy)
                if (
                    input_identity.get("proxy_sha256") != proxy_sha
                    or input_identity.get("proxy_name") != proxy.name
                ):
                    raise analysis_feedback.FeedbackError(
                        "the analyzed proxy does not match its recorded identity"
                    )
                source_sha = content_hash(mp4)
                recorded_source = input_identity.get("source_sha256")
                if recorded_source not in (None, source_sha):
                    raise analysis_feedback.FeedbackError(
                        "the source does not match its recorded analysis identity"
                    )
                try:
                    identity_end = float(input_identity.get("clip_end_s"))
                except (TypeError, ValueError) as error:
                    raise analysis_feedback.FeedbackError(
                        "the analyzed proxy bounds are invalid"
                    ) from error
                if (
                    input_identity.get("clip_start_s") != 0
                    or abs(identity_end - float(dur)) > 0.001
                ):
                    raise analysis_feedback.FeedbackError(
                        "the analyzed proxy bounds do not match the ingested clip"
                    )
                input_identity["source_sha256"] = source_sha
                analysis_feedback.record_analysis_identity(con, clip_id, identity)
            except analysis_feedback.FeedbackError as error:
                raise SystemExit(
                    f"{label}: invalid analysis identity: {error}"
                ) from error
        if "equal_weights" not in rec:
            print(
                f"  {label}: analysis identity retained, no score — clip ingested bare",
                file=sys.stderr,
            )
            n_bare += 1
            continue
        feat_prov = taxonomy.provenance("exp2e_features.py")
        score_prov = taxonomy.provenance("exp2e_score.py", "equal-weights")
        for name, value in rec["features"].items():
            con.execute("""INSERT INTO features (clip_id, name, value, provenance)
                           VALUES (?, ?, ?, ?)
                           ON CONFLICT(clip_id, name, provenance) DO NOTHING""",
                        (clip_id, name, value, feat_prov))
        ew = rec["equal_weights"]
        for name in ("beauty", "story", "final", "rank", "beauty_rank", "story_rank"):
            con.execute("""INSERT INTO features (clip_id, name, value, provenance)
                           VALUES (?, ?, ?, ?)
                           ON CONFLICT(clip_id, name, provenance) DO NOTHING""",
                        (clip_id, f"score_{name}" if name in ("beauty", "story", "final") else name,
                         ew[name], score_prov))
        have_events = con.execute(
            "SELECT 1 FROM events WHERE clip_id = ? LIMIT 1", (clip_id,)).fetchone()
        if not have_events:
            for t in rec["apex_times_s"]:
                con.execute("""INSERT INTO events (source_id, clip_id, type, start_s, provenance)
                               VALUES (?, ?, 'apex', ?, ?)""",
                            (src_id, clip_id, t, feat_prov))
            p0, p1 = rec["post_window_s"]
            con.execute("""INSERT INTO events (source_id, clip_id, type, start_s, end_s, payload, provenance)
                           VALUES (?, ?, 'post_window', ?, ?, ?, ?)""",
                        (src_id, clip_id, p0, p1, json.dumps({
                            "fallback_last25pct": rec["post_fallback_last25pct"],
                            "celebration_energy": rec["features"]["celebration_energy"],
                            "group_convergence": rec["features"]["group_convergence"]}), feat_prov))
            con.execute("""INSERT INTO events (source_id, clip_id, type, start_s, payload, provenance)
                           VALUES (?, ?, 'play_end', ?, ?, ?)""",
                        (src_id, clip_id, rec["play_end_s"],
                         json.dumps({"method": rec["play_end_method"]}), feat_prov))
        n_featured += 1
    # picks seeding is an operator's personal history, not part of ingest
    # (portability audit item 7: CUT) — only runs when --picks names a file
    n_picks = 0
    if picks_json is not None:
        picks = json.loads(picks_json.read_text())
        n_picks = len(picks["picks"])
        for p in picks["picks"]:
            row = con.execute("SELECT id FROM clips WHERE label = ?", (p["label"],)).fetchone()
            if not row:
                print(f"  pick {p['label']}: clip not found, skipped", file=sys.stderr)
                continue
            exists = con.execute("SELECT 1 FROM reviews WHERE clip_id = ? AND queue = ?",
                                 (row["id"], picks["queue"])).fetchone()
            if not exists:
                con.execute("""INSERT INTO reviews (clip_id, queue, decision, rationale)
                               VALUES (?, ?, ?, ?)""",
                            (row["id"], picks["queue"], p["decision"], p["rationale"]))
    con.commit()
    print(f"ingest-clips: {n_featured} clips with retained Exp 2e features, "
          f"{n_bare} clips ingested without analysis, {n_picks} operator picks seeded")


def ingest_match(con, video: Path, segments_json: Path) -> None:
    seg = json.loads(segments_json.read_text())
    src_id = upsert_source(con, video, "continuous", venue="indoor gym",
                           event_name="hs-match-set1")
    n = 0
    for start, end in seg["rallies"]:
        if end - start < 1.0:
            print(f"  degenerate span {start}-{end} skipped (segmenter artifact)",
                  file=sys.stderr)
            continue
        label = f"rally-{int(start):04d}"
        clip_id = upsert_clip(con, src_id, label, start, end, "exp1b-segmenter", None)
        exists = con.execute(
            "SELECT 1 FROM events WHERE clip_id = ? AND type = 'rally_candidate'",
            (clip_id,)).fetchone()
        if not exists:
            con.execute("""INSERT INTO events (source_id, clip_id, type, start_s, end_s, payload, provenance)
                           VALUES (?, ?, 'rally_candidate', ?, ?, ?, ?)""",
                        (src_id, clip_id, start, end,
                         json.dumps({"evidence": seg["_meta"]["evidence"]}),
                         taxonomy.provenance("exp1b_segment.py")))
            n += 1
    con.commit()
    print(f"ingest-match: {seg['_meta']['n_rallies']} rally candidates ({n} new) "
          f"from {video.name} ({seg['_meta']['video_s']:.0f}s)")


def export_document(con) -> dict:
    """Return the readable, versioned portability document.

    Source media stays where the operator put it; this captures the library,
    analysis, decisions, captions, job history, and non-secret configuration
    needed to understand or migrate the product state.
    """
    tables = {}
    for table in ("sources", "clips", "events", "features", "teams", "clip_teams",
                  "team_sightings", "reviews", "editorial_roles", "clip_rights",
                  "captions", "output_exclusions", "worth_reviews",
                  "analysis_identities", "analysis_order_feedback",
                  "analysis_corrections", "analysis_feedback_packages",
                  "analysis_feedback_package_intents",
                  "analysis_feedback_package_items", "selections", "jobs"):
        rows = [dict(r) for r in con.execute(f"SELECT * FROM {table}")]
        for r in rows:
            if table == "analysis_corrections":
                frame = bytes(r.pop("frame_png"))
                r["frame_png"] = {
                    "stored_in_database": True,
                    "bytes": len(frame),
                    "sha256": hashlib.sha256(frame).hexdigest(),
                }
            if isinstance(r.get("payload"), str):
                try:
                    r["payload"] = json.loads(r["payload"])
                except (json.JSONDecodeError, TypeError):
                    pass
        tables[table] = rows
    config = {}
    for name, path in (("operator", OPERATOR_CONFIG),
                       ("brand", CONFIG_DIR / "brand-assets.json")):
        if path.is_file():
            try:
                config[name] = json.loads(path.read_text())
            except json.JSONDecodeError:
                config[name] = {"error": "configuration file is not valid JSON"}
    return {
        "_meta": {
            "format": "film-room-portable-export",
            "version": 1,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "source_media_included": False,
            "source_media_note": (
                "Sources remain at the paths listed in tables.sources; this export "
                "contains metadata, decisions, captions, and configuration."
            ),
        },
        "config": config,
        "tables": tables,
    }


def export(con, out: Path) -> None:
    dump = export_document(con)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dump, indent=1))
    counts = ", ".join(f"{t}={len(v)}" for t, v in dump["tables"].items())
    print(f"exported {out} ({counts})")


def ingest_sightings(con, sightings_json: Path, corpus: str | None = None) -> None:
    """Detector-written team sightings (ADR-0002 two-layer identity).

    Input: Exp-3-shaped JSON — {_meta, corpora: {name: {clips: [{clip_label,
    sightings: [...]}]}}}. Sightings are staging data; resolution to a team
    entity is the operator's move (resolve-team). `corpus` selects one corpus
    (Exp 3 verdict: match=GO, grass=NO-GO — don't ingest a measured negative).
    Display color prefers hex_lit (exposure-corrected): the gym corpus is
    underexposed, so raw hex misleads a resolution surface.
    Idempotent per (clip, provenance): existing sightings are never rewritten.
    """
    data = json.loads(sightings_json.read_text())
    prov = data.get("_meta", {}).get("provenance") or taxonomy.provenance(sightings_json.stem)
    corpora = data.get("corpora") or {"default": {"clips": data.get("clips", [])}}
    n_rows, n_skipped = 0, 0
    for cname, corp in corpora.items():
        if corpus and cname != corpus:
            continue
        for rec in corp.get("clips", []):
            label = rec.get("clip_label") or rec.get("clip")
            row = con.execute("SELECT id FROM clips WHERE label = ?", (label,)).fetchone()
            if not row:
                print(f"  {label}: no such clip in timeline — skipped", file=sys.stderr)
                continue
            if con.execute("SELECT 1 FROM team_sightings WHERE clip_id = ? AND provenance = ?",
                           (row["id"], prov)).fetchone():
                n_skipped += 1
                continue
            for s in rec.get("sightings", []):
                color = s.get("team_color_name") or "unknown"
                display_hex = s.get("hex_lit") or s.get("team_color_hex")
                if display_hex:
                    color = f"{color} ({display_hex})"
                con.execute("""INSERT INTO team_sightings
                               (clip_id, team_color, jersey_text, confidence,
                                corpus_cluster, provenance)
                               VALUES (?, ?, ?, ?, ?, ?)""",
                            (row["id"], color, s.get("jersey_text"), s.get("confidence"),
                             s.get("corpus_cluster"), prov))
                n_rows += 1
    con.commit()
    print(f"ingest-sightings: {n_rows} sightings ({n_skipped} clips already ingested) "
          f"provenance={prov}" + (f" corpus={corpus}" if corpus else ""))


def resolve_team(con, color_pattern: str | None, team_name: str,
                 cluster: str | None = None) -> None:
    """Operator-only: resolve sightings to a team, by corpus cluster or color.

    --cluster resolves a detector corpus-cluster id (e.g. M0) — one decision
    propagates to every clip carrying it (the Exp 3 payoff). --color falls back
    to substring match. Creates the team if needed, stamps resolved_team_id,
    and materializes clip_teams — after which team-clips answers the query.
    """
    if not (cluster or color_pattern):
        sys.exit("resolve-team: pass --cluster or --color")
    team = con.execute("SELECT id FROM teams WHERE name = ?", (team_name,)).fetchone()
    if team:
        team_id = team["id"]
    else:
        cur = con.execute("INSERT INTO teams (name, jersey_desc) VALUES (?, ?)",
                          (team_name, cluster or color_pattern))
        team_id = cur.lastrowid
    if cluster:
        matches = con.execute(
            """SELECT id, clip_id FROM team_sightings
               WHERE corpus_cluster = ? AND resolved_team_id IS NULL""",
            (cluster,)).fetchall()
    else:
        matches = con.execute(
            """SELECT id, clip_id FROM team_sightings
               WHERE team_color LIKE ? AND resolved_team_id IS NULL""",
            (f"%{color_pattern}%",)).fetchall()
    if not matches:
        sys.exit(f"resolve-team: no unresolved sightings match "
                 f"{'cluster ' + cluster if cluster else 'color ~ ' + repr(color_pattern)}")
    for m in matches:
        con.execute("UPDATE team_sightings SET resolved_team_id = ? WHERE id = ?",
                    (team_id, m["id"]))
        con.execute("INSERT OR IGNORE INTO clip_teams (clip_id, team_id) VALUES (?, ?)",
                    (m["clip_id"], team_id))
    con.commit()
    n_clips = con.execute("SELECT count(*) c FROM clip_teams WHERE team_id = ?",
                          (team_id,)).fetchone()["c"]
    print(f"resolve-team: '{team_name}' ← {len(matches)} sightings across {n_clips} clips")


def team_clips(con, team_name: str) -> None:
    rows = con.execute(
        """SELECT c.label, c.start_s, c.end_s, s.path AS source_path
           FROM clip_teams ct
           JOIN clips c ON c.id = ct.clip_id
           JOIN sources s ON s.id = c.source_id
           JOIN teams t ON t.id = ct.team_id
           WHERE t.name = ? ORDER BY s.path, c.start_s""", (team_name,)).fetchall()
    if not rows:
        sys.exit(f"team-clips: no clips resolved to team '{team_name}'")
    for r in rows:
        print(f"{r['label']:>12}  {r['start_s']:7.1f}-{r['end_s']:7.1f}  {r['source_path']}")
    print(f"-- {len(rows)} clips")


# Review's capture order, shared so the reel queue and a manifest-free render
# cannot disagree about what "in order" means (Decision 0070).
CAPTURE_ORDER_SQL = "s.captured_at, s.shot_date, c.source_id, c.start_s, c.label"

PRE_ROLL_S = 2.0
POST_ROLL_S = 2.5


def clip_bounds(con, clip_id: int):
    """The clip as DECIDED -> (start_s, end_s).

    The selected-clip Adjust inspector stores the current nondestructive trim
    in `clip_adjustments`. It wins over the earlier append-only Review trim
    representation, which remains the backward-compatible fallback. Both win
    over the detector's original span everywhere the clip is used.
    """
    c = con.execute("SELECT start_s, end_s FROM clips WHERE id = ?",
                    (clip_id,)).fetchone()
    a = con.execute(
        """SELECT trim_start_s, trim_end_s FROM clip_adjustments
           WHERE clip_id = ?""", (clip_id,)).fetchone()
    r = con.execute(
        """SELECT adjusted_start_s, adjusted_end_s FROM reviews
           WHERE clip_id = ? AND queue = 'reel' ORDER BY id DESC LIMIT 1""",
        (clip_id,)).fetchone()
    start = (a["trim_start_s"] if a and a["trim_start_s"] is not None
             else r["adjusted_start_s"] if r and r["adjusted_start_s"] is not None
             else c["start_s"])
    end = (a["trim_end_s"] if a and a["trim_end_s"] is not None
           else r["adjusted_end_s"] if r and r["adjusted_end_s"] is not None
           else c["end_s"])
    return start, end


def current_moment(con, clip_id: int) -> float | None:
    """The operator moment that counts for a clip, in source seconds, or None.

    One rule for every consumer (Decision 0070): the latest `moment` event
    strictly inside the clip as decided (`clip_bounds`). The reel window, the
    poster, and the Inspect timeline marker all apply it, so a trim saved after
    marking can never leave them pointing at different moments. Moments outside
    the trim stay in the append-only history; they simply do not count.
    """
    start_s, end_s = clip_bounds(con, clip_id)
    row = con.execute(
        """SELECT start_s FROM events
           WHERE clip_id = ? AND type = 'moment' AND start_s > ? AND start_s < ?
           ORDER BY id DESC LIMIT 1""", (clip_id, start_s, end_s)
    ).fetchone()
    return row["start_s"] if row else None


def resolve_window(con, clip_id: int):
    """Resolve the reel window -> (t0, t1, anchor).

    One implementation on purpose. `render_reel` cuts with this and the F10
    export publishes it, so the interchange contract cannot drift from what
    film-room actually renders — which it silently had: the export shipped the
    first apex by insertion id, unclamped, putting the window start before the
    clip on 72 of 138 jpo clips and violating the reference mapper's own
    `clip_in < moment_time < clip_out` rule on 8 of them.

    The clip's bounds are resolved here rather than passed in, deliberately:
    when each caller supplied its own, `render_reel` clamped to the raw span
    and the export clamped to the reviewer-adjusted one, so a shared anchor
    still produced two different windows for any trimmed clip. Taking the
    parameter away makes that class of drift unrepresentable.

    Decision 0070: the anchor is the operator's moment, the latest one
    strictly inside the trim (`current_moment`), and nothing else. The poster
    and the Inspect marker apply the same rule. Historical apex, play-end, and
    celebration rows from the retired analysis stay in the database as
    history but no longer shape a window. Both ends clamp to the clip: a
    window is a span of footage that exists, never an arithmetic result.
    Without a moment the window is the whole trimmed clip and the anchor is
    None, which the export publishes as a blank moment.
    """
    start_s, end_s = clip_bounds(con, clip_id)
    anchor = current_moment(con, clip_id)
    if anchor is None:
        return start_s, end_s, None
    t0 = max(start_s, anchor - PRE_ROLL_S)
    t1 = min(end_s, anchor + POST_ROLL_S)
    return t0, t1, anchor


def render_reel(con, out_dir: Path, speed: float, window: str,
                event: str | None = None,
                labels: list[str] | None = None,
                job_manifest: dict | None = None) -> None:
    """First renderer (DP-4): operator picks -> 9:16 slow-motion reel.

    The substrate does the cutting: each pick is windowed around the
    operator's moment ('apex' mode, a historical name; a pick with no moment
    inside its trim renders whole) or used whole ('full'). 120fps originals
    retimed by `speed` (default 4x -> 30fps-smooth slow motion). Silent output —
    slow-motion audio is noise; music lands in the edit that consumes this.
    Without a job manifest, picks render in capture order (Decision 0070: the
    retired analysis rank no longer orders anything). Sidecar JSON records
    exactly what rendered from which spans — same provenance discipline as the DB.
    """
    if job_manifest:
        manifest_labels = list(job_manifest.get("order") or [])
        if (
            job_manifest.get("output_type") != "highlights"
            or job_manifest.get("event") != event
            or manifest_labels != labels
        ):
            sys.exit("render-reel: queued job manifest does not match its arguments")
        picks = [
            {
                "id": item["clip_id"],
                "label": item["label"],
                "start_s": item["trim_start_s"],
                "end_s": item["trim_end_s"],
                "source_path": item["source_path"],
                "rank": None,
                "rationale": (item.get("decision_revision") or {}).get("rationale"),
                "render_window": item.get("render_window"),
                "adjustment": item.get("adjustment_revision"),
            }
            for item in job_manifest.get("clips") or []
        ]
    else:
        picks = None

    select = """SELECT c.id, c.label, c.start_s, c.end_s,
                       s.path AS source_path,
                       (SELECT value FROM features f WHERE f.clip_id = c.id
                          AND f.name = 'rank' LIMIT 1) AS rank,
                       (SELECT r2.rationale FROM reviews r2
                          WHERE r2.clip_id = c.id AND r2.queue = 'reel'
                          ORDER BY r2.id DESC LIMIT 1) AS rationale
                FROM clips c JOIN sources s ON s.id = c.source_id"""
    if picks is not None:
        pass
    elif labels:
        # Decision 0045: the job owns the immutable, operator-inspected order.
        # Once launched, a later Review change affects the next manifest rather
        # than silently changing this render.
        qmarks = ",".join("?" * len(labels))
        rows = [dict(r) for r in con.execute(
            select + f""" WHERE (? IS NULL OR s.event_name = ?)
                           AND c.label IN ({qmarks})""",
            (event, event, *labels),
        )]
        by_label = {row["label"]: row for row in rows}
        missing = [label for label in labels if label not in by_label]
        if missing:
            sys.exit(
                "render-reel: manifest contains clips outside the recorded "
                f"event or library: {', '.join(missing)}"
            )
        picks = [by_label[label] for label in labels]
    else:
        picks = [dict(r) for r in con.execute(
            select + """
               WHERE c.id IN (SELECT clip_id FROM reviews r
                              WHERE r.queue = 'reel'
                              GROUP BY r.clip_id
                              HAVING (SELECT decision FROM reviews r3
                                      WHERE r3.clip_id = r.clip_id
                                        AND r3.queue = 'reel'
                                      ORDER BY r3.id DESC LIMIT 1) = 'pick')
                 AND (?1 IS NULL OR s.event_name = ?1)
               ORDER BY """ + CAPTURE_ORDER_SQL,
            (event,),
        )]
    if not picks:
        sys.exit("render-reel: no picked clips in the reel queue"
                 + (f" for event {event!r}" if event else ""))

    # Event-scoped jobs must not overwrite another event's recorded artifact.
    # The no-event CLI path remains at the historical location for backwards
    # compatibility with explicit all-library runs.
    out_dir = out_dir / event if event else out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / "_segments"
    tmp.mkdir(exist_ok=True)
    manifest, seg_files = [], []
    for i, p in enumerate(picks):
        # bounds come from the substrate's decided state, not the raw clip row:
        # a reviewer's trim is a decision and the reel must honour it
        if p.get("render_window"):
            t0 = float(p["render_window"]["start_s"])
            t1 = float(p["render_window"]["end_s"])
        else:
            t0, t1 = clip_bounds(con, p["id"])
            if window == "apex":
                t0, t1, _ = resolve_window(con, p["id"])
        seg = tmp / f"{i:02d}-{p['label']}.mp4"
        adjustment = p.get("adjustment")
        correction = ""
        if adjustment:
            correction = (
                f"exposure=exposure={float(adjustment['exposure']):.3f},"
                f"eq=saturation={float(adjustment['saturation']):.3f}:"
                f"contrast={float(adjustment['contrast']):.3f},"
                f"colortemperature=temperature="
                f"{int(float(adjustment['temperature']))},"
            )
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.2f}", "-to", f"{t1:.2f}",
               "-i", str(resolve_stored_path(p["source_path"])),
               "-vf", f"{correction}setpts={speed}*PTS,fps=30,"
                      f"scale=1080:1920:force_original_aspect_ratio=decrease,"
                      f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
               "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", str(seg)]
        subprocess.run(cmd, check=True)
        seg_files.append(seg)
        manifest.append({"order": i + 1, "label": p["label"], "rank": p["rank"],
                         "source": p["source_path"], "window_s": [round(t0, 2), round(t1, 2)],
                         "clip_correction": (
                             {
                                 key: adjustment[key]
                                 for key in ("exposure", "temperature",
                                             "saturation", "contrast")
                             }
                             if adjustment else None
                         ),
                         "rationale": p["rationale"]})
        print(f"  {i+1}/{len(picks)} {p['label']}: {t0:.1f}-{t1:.1f}s "
              f"-> {(t1-t0)*speed:.0f}s slowed", file=sys.stderr)

    concat_list = tmp / "concat.txt"
    concat_list.write_text("".join(f"file '{s.name}'\n" for s in seg_files))
    out = out_dir / "reel.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(concat_list), "-c", "copy", str(out)], check=True)
    # post-render gate: a wrong-size, empty, or unreadable concat must fail
    # here, not surface in the edit that consumes this
    try:
        probe = ffprobe(out)
        problems = []
        if (probe["width"], probe["height"]) != (1080, 1920):
            problems.append(f"frame {probe['width']}x{probe['height']} != 1080x1920")
        if not probe["duration_s"] or probe["duration_s"] <= 0:
            problems.append("zero duration")
    except (subprocess.CalledProcessError, OSError, KeyError, IndexError,
            ValueError) as e:
        problems = [f"unreadable output ({e.__class__.__name__}: {e})"]
    if problems:
        # leave no bad mp4 beside a stale sidecar describing an older render
        out.unlink(missing_ok=True)
        (out_dir / "reel.json").unlink(missing_ok=True)
        sys.exit(f"render-reel: output QA failed — " + "; ".join(problems)
                 + f" — removed {out.name} and stale reel.json")
    sidecar = {"rendered_at": None,
               "renderer": taxonomy.provenance("filmroom.py render-reel"),
               "event": event,
               "job_manifest": job_manifest,
               "speed": speed, "window": window,
               "qa": {"width": probe["width"], "height": probe["height"],
                      "duration_s": round(probe["duration_s"], 2)},
               "clips": manifest}
    (out_dir / "reel.json").write_text(json.dumps(sidecar, indent=1))
    print(f"render-reel: {out} — {probe['duration_s']:.1f}s, "
          f"{probe['width']}x{probe['height']} @ {probe['fps']}fps, "
          f"{len(picks)} picks ({'manifest' if job_manifest or labels else 'capture'} order)")


def stats(con) -> None:
    for table in ("sources", "clips", "events", "features", "teams", "reviews"):
        n = con.execute(f"SELECT count(*) c FROM {table}").fetchone()["c"]
        print(f"{table:>10}: {n}")
    for r in con.execute("""SELECT origin, count(*) c FROM clips GROUP BY origin"""):
        print(f"{'':>10}  clips[{r['origin']}] = {r['c']}")


def ingest_tags(con: sqlite3.Connection, fires_path: Path, prov_script: str,
                only: set[str] | None = None) -> None:
    """Ingest detector fires ({label: {detector: {fires, evidence}}}) as action_tag
    events. Idempotent per (clip, provenance): re-ingest replaces. `only` limits
    to detectors that earned a shipped verdict — pass everything and you also
    ingest the measured-as-failed ones (exp4-rung01-results.md)."""
    prov = taxonomy.provenance(prov_script)
    fires = json.loads(fires_path.read_text())
    n_ev = n_clips = 0
    for label, detectors in fires.items():
        row = con.execute("SELECT id, source_id, start_s, end_s FROM clips WHERE label = ?",
                          (label,)).fetchone()
        if not row:
            print(f"  skip {label}: no such clip")
            continue
        con.execute("DELETE FROM events WHERE clip_id = ? AND type = 'action_tag' AND provenance = ?",
                    (row["id"], prov))
        n_clips += 1
        for tag, d in detectors.items():
            if not d.get("fires") or (only and tag not in only):
                continue
            if tag not in taxonomy.ACTION_TAGS:
                raise SystemExit(f"detector tag '{tag}' not in taxonomy.ACTION_TAGS — "
                                 "vocabulary is single-source; fix the detector")
            payload = json.dumps({"tag": tag, "source": "detector",
                                  "evidence": d.get("evidence")})
            con.execute(
                "INSERT INTO events (source_id, clip_id, type, start_s, end_s, payload, provenance)"
                " VALUES (?, ?, 'action_tag', ?, ?, ?, ?)",
                (row["source_id"], row["id"], row["start_s"], row["end_s"], payload, prov))
            n_ev += 1
    con.commit()
    print(f"ingested {n_ev} detector action_tag events over {n_clips} clips ({prov})")


def backfill_rights(con: sqlite3.Connection, event: str) -> None:
    """Seed club-default rights facts (F12) for every clip of an event that has
    none — the one-command jpo backfill the feature plan's acceptance names.
    Clips with any rights row are left alone (their latest row already wins);
    re-running is a no-op."""
    d = rights_defaults()
    rows = con.execute(
        """SELECT c.id FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE s.event_name = ?
             AND NOT EXISTS (SELECT 1 FROM clip_rights r WHERE r.clip_id = c.id)
           ORDER BY c.label""", (event,)).fetchall()
    if not rows:
        total = con.execute(
            """SELECT COUNT(*) c FROM clips c JOIN sources s ON s.id = c.source_id
               WHERE s.event_name = ?""", (event,)).fetchone()["c"]
        if not total:
            sys.exit(f"backfill-rights: no clips for event {event!r}")
        print(f"backfill-rights: all {total} clips of {event} already have rights rows")
        return
    con.executemany(
        "INSERT INTO clip_rights (clip_id, footage_credit, rights_status) VALUES (?, ?, ?)",
        [(r["id"], d["footage_credit"], d["rights_status"]) for r in rows])
    con.commit()
    print(f"backfill-rights: {len(rows)} clips of {event} -> "
          f"{d['rights_status']}" + (f" ({d['footage_credit']})" if d["footage_credit"] else ""))


def backfill_capture(con: sqlite3.Connection, event: str, card: Path) -> None:
    """Read camera sidecars from a card dump and fill an already-ingested
    event's blank capture columns (F17).

    Why this exists as its own command rather than only at ingest: the
    operator's archive copy contains configured MP4s but not Sony XML sidecars,
    so for every event ingested before this feature the sidecars only exist
    back on the card dump — a different directory from the one `sources.path`
    points at. Matching is
    by CLIP LABEL (the camera's own file stem), which is what makes it safe to
    point at the card: a stem that no longer names a source in this event is
    reported, never guessed onto a neighbour."""
    sources = {Path(r["path"]).stem: r["id"] for r in con.execute(
        "SELECT id, path FROM sources WHERE event_name = ?", (event,))}
    if not sources:
        sys.exit(f"backfill-capture: no sources for event {event!r}")
    cards = sorted(card.expanduser().glob("*M01.XML"))
    if not cards:
        sys.exit(f"backfill-capture: no Sony sidecars in {card}")
    filled = matched = 0
    unknown = []
    for side in cards:
        stem = side.stem[:-3] if side.stem.endswith("M01") else side.stem
        sid = sources.get(stem)
        if sid is None:
            unknown.append(stem)
            continue
        matched += 1
        if fill_capture(con, sid, sony_sidecar.parse(side)):
            filled += 1
    con.commit()
    missing = [s for s in sources if s not in
               {(p.stem[:-3] if p.stem.endswith("M01") else p.stem) for p in cards}]
    print(f"backfill-capture: {filled} of {len(sources)} sources of {event} "
          f"filled ({matched} sidecars matched, {len(cards)} on the card)")
    if unknown:
        print(f"  {len(unknown)} sidecars name clips this event doesn't have: "
              f"{', '.join(unknown[:6])}{' …' if len(unknown) > 6 else ''}")
    if missing:
        print(f"  {len(missing)} sources have no sidecar on this card — they "
              f"keep blank capture columns: {', '.join(sorted(missing)[:6])}"
              f"{' …' if len(missing) > 6 else ''}")


def main():
    ap = argparse.ArgumentParser(prog="filmroom")
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    bc = sub.add_parser("backfill-capture",
                        help="read Sony sidecars from a card dump into an "
                             "already-ingested event's capture columns")
    bc.add_argument("--event", required=True)
    bc.add_argument("--from", dest="card", type=Path, required=True,
                    help="the card dump directory holding <label>M01.XML")
    c = sub.add_parser("ingest-clips")
    c.add_argument("--samples", type=Path, default=SAMPLES_DIR)
    c.add_argument("--features", type=Path,
                   help="historical analysis records to retain while ingesting")
    c.add_argument("--proxies", type=Path, default=EXP2E_PROXIES)
    c.add_argument("--picks", type=Path,
                   help="operator picks JSON to seed reviews from (personal "
                        "history — omitted by default)")
    c.add_argument("--event-name", help="stamped on new sources (existing rows skip)")
    c.add_argument("--venue")
    c.add_argument("--shot-date")
    c.add_argument("--raw-glob", dest="raw_globs", action="append",
                   help="filename-only MP4 pattern selected in Setup; repeatable")
    sr = sub.add_parser("select-raws",
                        help="print the direct-child MP4 files selected by filename patterns")
    sr.add_argument("--samples", type=Path, required=True)
    sr.add_argument("--raw-glob", dest="raw_globs", action="append",
                    help="filename-only MP4 pattern; repeatable")
    sr.add_argument("--print0", action="store_true",
                    help="NUL-terminate paths for shell-safe iteration")
    m = sub.add_parser("ingest-match")
    m.add_argument("--video", type=Path, default=MATCH_VIDEO)
    m.add_argument("--segments", type=Path, default=EXP1B_SEGMENTS)
    e = sub.add_parser("export")
    e.add_argument("--out", type=Path, default=DATA_DIR / "export" / "timeline.json")
    r = sub.add_parser("render-reel")
    r.add_argument("--out-dir", type=Path, default=DATA_DIR / "renders")
    r.add_argument("--speed", type=float, default=4.0)
    r.add_argument("--window", choices=("apex", "full"), default="apex")
    r.add_argument("--event", default=None,
                   help="scope to one event (S1: renders stop meaning 'all events')")
    r.add_argument(
        "--labels",
        help="comma-separated immutable manifest order; bypasses live Review membership",
    )
    r.add_argument(
        "--job-manifest",
        help="immutable Deliver manifest JSON captured before the job was queued",
    )
    si = sub.add_parser("ingest-sightings")
    si.add_argument("--sightings", type=Path, required=True)
    si.add_argument("--corpus", help="ingest only this corpus from the JSON (e.g. match)")
    rt = sub.add_parser("resolve-team")
    rt.add_argument("--color", help="substring of the sighting color to resolve")
    rt.add_argument("--cluster", help="corpus cluster id to resolve (e.g. M0) — preferred")
    rt.add_argument("--team", required=True, help="team name to create/attach")
    tc = sub.add_parser("team-clips")
    tc.add_argument("--team", required=True)
    it = sub.add_parser("ingest-tags")
    it.add_argument("--fires", type=Path, required=True,
                    help="detector fires JSON ({label: {detector: {fires, evidence}}})")
    it.add_argument("--script", default="exp4_detectors.py",
                    help="detector script name for provenance stamping")
    it.add_argument("--only", default="rally,camera_issues,service_error,too_short",
                    help="comma-list of detectors to ingest (default: the four with a "
                         "shipped Exp 4 verdict); pass '' for all")
    br = sub.add_parser("backfill-rights",
                        help="seed club-default rights facts (F12) for an "
                             "event's clips that have none")
    br.add_argument("--event", required=True)
    sub.add_parser("stats")
    args = ap.parse_args()

    if args.cmd == "select-raws":
        try:
            raws = matching_raws(args.samples, args.raw_globs)
        except ValueError as error:
            raise SystemExit(str(error)) from error
        separator = "\0" if args.print0 else "\n"
        if raws:
            sys.stdout.write(separator.join(map(str, raws)) + separator)
        return

    con = open_database(args.db)
    if args.cmd == "ingest-clips":
        ingest_clips(con, args.samples, args.features, args.proxies, args.picks,
                     args.shot_date, args.venue, args.event_name, args.raw_globs)
    elif args.cmd == "ingest-match":
        ingest_match(con, args.video, args.segments)
    elif args.cmd == "export":
        export(con, args.out)
    elif args.cmd == "render-reel":
        render_reel(
            con,
            args.out_dir,
            args.speed,
            args.window,
            args.event,
            [label for label in (args.labels or "").split(",") if label] or None,
            json.loads(args.job_manifest) if args.job_manifest else None,
        )
    elif args.cmd == "ingest-sightings":
        ingest_sightings(con, args.sightings, args.corpus)
    elif args.cmd == "resolve-team":
        resolve_team(con, args.color, args.team, args.cluster)
    elif args.cmd == "team-clips":
        team_clips(con, args.team)
    elif args.cmd == "ingest-tags":
        ingest_tags(con, args.fires, args.script,
                    set(filter(None, args.only.split(","))) or None)
    elif args.cmd == "backfill-rights":
        backfill_rights(con, args.event)
    elif args.cmd == "backfill-capture":
        backfill_capture(con, args.event, args.card)
    elif args.cmd == "stats":
        stats(con)
    elif args.cmd == "init":
        print(f"initialized {args.db}")


if __name__ == "__main__":
    main()
