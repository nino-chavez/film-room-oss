#!/usr/bin/env python3
"""Backup, verified restore, and explicit local-data exit for the app.

The archive is intentionally small: it preserves the SQLite substrate and the
two machine-local configuration files. Source footage and rebuildable proxies,
renders, thumbnails, and logs remain outside it and are named in the manifest.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import sqlite3
import stat
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from filmroom import APP_NAME, RESOURCE_ROOT, connect, export_document


FORMAT = "film-room-backup"
VERSION = 1
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 1024 * 1024 * 1024
DB_NAME = "database/filmroom.db"
OPERATOR_NAME = "config/operator.json"
BRAND_NAME = "config/brand-assets.json"
EXPORT_NAME = "portable-export.json"
MANIFEST_NAME = "manifest.json"
KNOWN_FILES = {DB_NAME, OPERATOR_NAME, BRAND_NAME, EXPORT_NAME}
REMOVE_EVENT_CONFIRMATION_PREFIX = "REMOVE EVENT "


class LifecycleError(ValueError):
    """A backup/restore request that is unsafe, invalid, or incomplete."""

    def __init__(self, message: str, *, state_unchanged: bool = True):
        super().__init__(message)
        self.state_unchanged = state_unchanged


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp() -> str:
    return _now().strftime("%Y%m%dT%H%M%SZ")


def backup_filename() -> str:
    return f"film-room-backup-{_stamp()}.filmroom-backup.zip"


def event_removal_confirmation(event: object) -> str:
    """Return the exact phrase required to remove one Library event."""
    name = str(event or "").strip()
    if not name:
        raise LifecycleError("choose a Library event to remove")
    if len(name) > 255:
        raise LifecycleError("the selected Library event name is too long")
    return f"{REMOVE_EVENT_CONFIRMATION_PREFIX}{name}"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def library_events(con: sqlite3.Connection) -> list[dict]:
    """Return the event records that the Library can remove explicitly."""
    rows = con.execute(
        """SELECT s.event_name,
                  COUNT(DISTINCT s.id) AS sources,
                  COUNT(DISTINCT c.id) AS clips
           FROM sources s
           LEFT JOIN clips c ON c.source_id = s.id
           WHERE s.event_name IS NOT NULL AND TRIM(s.event_name) <> ''
           GROUP BY s.event_name
           ORDER BY s.event_name COLLATE NOCASE"""
    ).fetchall()
    return [dict(row) for row in rows]


def _table_names(con: sqlite3.Connection) -> set[str]:
    return {
        row["name"] for row in con.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }


def _quoted_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _event_sources_exist(con: sqlite3.Connection, event: str) -> bool:
    return con.execute(
        "SELECT EXISTS(SELECT 1 FROM sources WHERE event_name = ?)", (event,)
    ).fetchone()[0] == 1


def _event_counts(con: sqlite3.Connection, event: str) -> dict[str, int]:
    row = con.execute(
        """SELECT COUNT(DISTINCT s.id) AS sources,
                  COUNT(DISTINCT c.id) AS clips
           FROM sources s
           LEFT JOIN clips c ON c.source_id = s.id
           WHERE s.event_name = ?""",
        (event,),
    ).fetchone()
    return {"sources": row["sources"], "clips": row["clips"]}


def _event_clip_ids_sql() -> str:
    return """SELECT c.id
               FROM clips c JOIN sources s ON s.id = c.source_id
               WHERE s.event_name = ?"""


def _delete_event_records(con: sqlite3.Connection, event: str) -> None:
    """Delete the selected event's database records, never its media files.

    Tables added by a newer app build with a direct clip/source foreign key
    deliberately fail the transaction unless this routine knows how to remove
    their rows. That is safer than silently leaving a partial event behind.
    """
    tables = _table_names(con)
    known_clip_children = {
        "analysis_identities", "analysis_order_feedback", "analysis_corrections",
        "analysis_feedback_package_items", "captions", "clip_adjustments",
        "clip_recipes", "clip_rights", "clip_teams", "editorial_roles",
        "events", "features", "output_exclusions", "reviews",
        "team_sightings", "worth_reviews",
    }
    known_source_children = {"clips", "events"}
    known_event_scopes = {
        "analysis_corrections", "analysis_feedback_package_intents",
        "analysis_feedback_packages", "analysis_order_feedback", "jobs",
        "output_exclusions", "recipe_applications", "sources",
    }
    for table in tables:
        quoted_table = _quoted_identifier(table)
        for foreign_key in con.execute(f"PRAGMA foreign_key_list({quoted_table})"):
            parent = foreign_key[2]
            if parent == "clips" and table not in known_clip_children:
                raise LifecycleError(
                    f"this {APP_NAME} version cannot safely remove the event because "
                    f"{table} has clip records it does not yet know how to clean"
                )
            if parent == "sources" and table not in known_source_children:
                raise LifecycleError(
                    f"this {APP_NAME} version cannot safely remove the event because "
                    f"{table} has source records it does not yet know how to clean"
                )
        if table in known_event_scopes:
            continue
        columns = {
            row["name"] for row in con.execute(
                f"PRAGMA table_info({quoted_table})"
            )
        }
        for column in ("event_name", "event"):
            if column not in columns:
                continue
            quoted_column = _quoted_identifier(column)
            scoped = con.execute(
                f"SELECT EXISTS(SELECT 1 FROM {quoted_table} "
                f"WHERE {quoted_column} = ?)",
                (event,),
            ).fetchone()[0]
            if scoped:
                raise LifecycleError(
                    f"this {APP_NAME} version cannot safely remove the event because "
                    f"{table} has event records it does not yet know how to clean"
                )

    def delete_if_present(table: str, where: str, values: tuple = (event,)) -> None:
        if table in tables:
            con.execute(f"DELETE FROM {table} WHERE {where}", values)

    clip_ids = _event_clip_ids_sql()

    # The feedback package tables refer to correction and package rows, so
    # their membership must go before either parent is removed.
    delete_if_present(
        "analysis_feedback_package_items",
        "correction_id IN (SELECT id FROM analysis_corrections WHERE event_name = ?) "
        "OR package_row_id IN (SELECT id FROM analysis_feedback_packages "
        "WHERE event_name = ?)",
        (event, event),
    )
    delete_if_present("analysis_feedback_package_intents", "event_name = ?")
    delete_if_present("analysis_feedback_packages", "event_name = ?")
    delete_if_present("analysis_corrections", "event_name = ?")
    delete_if_present("analysis_order_feedback", "event_name = ?")

    # `recipe_*` is optional during a rolling desktop update. It is included
    # when present so a newer native database remains removable by this build.
    delete_if_present("recipe_applications", "event_name = ?")
    for table in (
        "captions", "clip_adjustments", "clip_recipes", "clip_rights",
        "clip_teams", "editorial_roles", "output_exclusions", "reviews",
        "team_sightings", "worth_reviews", "features",
    ):
        delete_if_present(table, f"clip_id IN ({clip_ids})")
    delete_if_present("analysis_identities", f"clip_id IN ({clip_ids})")
    delete_if_present(
        "events",
        "source_id IN (SELECT id FROM sources WHERE event_name = ?) "
        f"OR clip_id IN ({clip_ids})",
        (event, event),
    )
    delete_if_present("jobs", "event = ?")
    delete_if_present("clips", "source_id IN (SELECT id FROM sources WHERE event_name = ?)")
    delete_if_present("sources", "event_name = ?")

    if "teams" in tables:
        con.execute(
            """DELETE FROM teams
               WHERE NOT EXISTS (SELECT 1 FROM clip_teams WHERE team_id = teams.id)
                 AND NOT EXISTS (
                     SELECT 1 FROM team_sightings WHERE resolved_team_id = teams.id
                 )"""
        )


def _write_verified_recovery_backup(archive: bytes, recovery: Path,
                                    event: str) -> Path:
    """Write a backup once, verify its bytes, then make it visible atomically."""
    validate_backup(archive)
    recovery.mkdir(parents=True, exist_ok=True)
    event_digest = hashlib.sha256(event.encode("utf-8")).hexdigest()[:12]
    output = recovery / (
        f"before-event-removal-{event_digest}-{_stamp()}-"
        f"{uuid.uuid4().hex[:8]}.filmroom-backup.zip"
    )
    temp = recovery / f".{output.name}.partial"
    try:
        temp.write_bytes(archive)
        if _sha(temp.read_bytes()) != _sha(archive):
            raise LifecycleError("could not verify the recovery backup after writing it")
        os.replace(temp, output)
    finally:
        temp.unlink(missing_ok=True)
    return output


def _sqlite_snapshot(db_path: Path) -> bytes:
    if not db_path.is_file():
        raise LifecycleError(f"the {APP_NAME} database does not exist yet")
    with tempfile.TemporaryDirectory(prefix="filmroom-backup-") as td:
        snapshot = Path(td) / "filmroom.db"
        source = sqlite3.connect(db_path)
        target = sqlite3.connect(snapshot)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        return snapshot.read_bytes()


def create_backup(db_path: Path, operator_config: Path, brand_config: Path) -> bytes:
    """Return a checksummed, portable ZIP without copying source/media files."""
    db_bytes = _sqlite_snapshot(db_path)
    with tempfile.TemporaryDirectory(prefix="filmroom-export-") as td:
        snapshot = Path(td) / "filmroom.db"
        snapshot.write_bytes(db_bytes)
        con = connect(snapshot)
        try:
            portable = export_document(con)
        finally:
            con.close()
    portable["_meta"]["backup_note"] = (
        f"This readable export accompanies a {APP_NAME} backup. The database is "
        "the restorable state of record."
    )
    # export_document uses the running process's config globals. Replace that
    # section from the explicit backup targets so tests, migrations, and future
    # callers cannot accidentally export another profile's configuration.
    portable["config"] = {}
    files: dict[str, bytes] = {DB_NAME: db_bytes}
    for name, key, path in ((OPERATOR_NAME, "operator", operator_config),
                            (BRAND_NAME, "brand", brand_config)):
        if path.is_file():
            try:
                parsed = json.loads(path.read_text())
            except json.JSONDecodeError as error:
                raise LifecycleError(f"cannot back up invalid configuration: {path.name}: {error}")
            portable["config"][key] = parsed
            files[name] = (json.dumps(parsed, indent=2, sort_keys=True) + "\n").encode()
    files[EXPORT_NAME] = (json.dumps(portable, indent=2, sort_keys=True) + "\n").encode()

    manifest = {
        "format": FORMAT,
        "version": VERSION,
        "created_at": _now().isoformat(),
        "source_media_included": False,
        "includes": [
            "database, editorial decisions, captions, analysis-feedback stills, and job history",
            "operator storage and camera-pattern configuration when present",
            "brand path configuration when present",
            "readable portable JSON export",
        ],
        "excludes": [
            "source footage in operator-selected folders",
            "local analysis-feedback package files already created in finished work",
            "brand image files referenced by configuration",
            "rebuildable proxies, thumbnails, renders, handoff links, and logs",
        ],
        "files": [
            {"path": name, "bytes": len(data), "sha256": _sha(data)}
            for name, data in sorted(files.items())
        ],
        "table_counts": {
            table: len(rows) for table, rows in portable["tables"].items()
        },
    }
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(MANIFEST_NAME, json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    return output.getvalue()


def validate_backup(data: bytes) -> tuple[dict, dict[str, bytes]]:
    """Validate paths, hashes, configuration, and SQLite integrity before restore."""
    if not data or len(data) > MAX_ARCHIVE_BYTES:
        raise LifecycleError("backup is empty or larger than the 512 MB safety limit")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as error:
        raise LifecycleError(f"the selected file is not a valid {APP_NAME} backup") from error
    with archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if len(names) != len(set(names)):
            raise LifecycleError("backup contains duplicate paths")
        if MANIFEST_NAME not in names:
            raise LifecycleError("backup manifest is missing")
        if sum(info.file_size for info in infos) > MAX_UNCOMPRESSED_BYTES:
            raise LifecycleError("backup expands beyond the 1 GB safety limit")
        for info in infos:
            path = Path(info.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in info.filename:
                raise LifecycleError(f"unsafe backup path: {info.filename}")
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise LifecycleError(f"backup links are not allowed: {info.filename}")
        try:
            manifest = json.loads(archive.read(MANIFEST_NAME))
        except (KeyError, json.JSONDecodeError) as error:
            raise LifecycleError("backup manifest is not valid JSON") from error
        if manifest.get("format") != FORMAT or manifest.get("version") != VERSION:
            raise LifecycleError("backup format or version is not supported")
        records = manifest.get("files")
        if not isinstance(records, list):
            raise LifecycleError("backup manifest has no file inventory")
        recorded = {row.get("path"): row for row in records if isinstance(row, dict)}
        if len(recorded) != len(records) or not all(
            isinstance(path, str) and path for path in recorded
        ):
            raise LifecycleError("backup manifest contains duplicate or invalid file paths")
        if DB_NAME not in recorded or EXPORT_NAME not in recorded:
            raise LifecycleError("backup is missing its database or readable export")
        if set(recorded) - KNOWN_FILES:
            raise LifecycleError(f"backup asks {APP_NAME} to restore unknown files")
        if set(names) != set(recorded) | {MANIFEST_NAME}:
            raise LifecycleError("backup file inventory does not match its contents")
        payloads: dict[str, bytes] = {}
        for name, record in recorded.items():
            payload = archive.read(name)
            if record.get("bytes") != len(payload) or record.get("sha256") != _sha(payload):
                raise LifecycleError(f"backup integrity check failed for {name}")
            payloads[name] = payload

    for name in (OPERATOR_NAME, BRAND_NAME, EXPORT_NAME):
        if name in payloads:
            try:
                json.loads(payloads[name])
            except json.JSONDecodeError as error:
                raise LifecycleError(f"backup contains invalid JSON: {name}") from error
    with tempfile.TemporaryDirectory(prefix="filmroom-restore-check-") as td:
        db = Path(td) / "filmroom.db"
        db.write_bytes(payloads[DB_NAME])
        con = sqlite3.connect(db)
        try:
            integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
            tables = {row[0] for row in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
        finally:
            con.close()
        if integrity != "ok":
            raise LifecycleError(f"backup database integrity check failed: {integrity}")
        required = {"sources", "clips", "reviews", "events", "features", "jobs"}
        if not required.issubset(tables):
            raise LifecycleError(f"backup database is missing required {APP_NAME} tables")
    return manifest, payloads


def assert_release_scope(app_root: Path, db_path: Path, config_dir: Path,
                         data_dir: Path) -> None:
    """Refuse destructive lifecycle work outside a narrow packaged app-data root."""
    root = app_root.expanduser().resolve()
    forbidden = {Path("/").resolve(), Path.home().resolve(), RESOURCE_ROOT.resolve()}
    if root in forbidden or len(root.parts) < 4:
        raise LifecycleError(f"unsafe app-data root: {root}")
    for target in (db_path, config_dir, data_dir):
        if not target.expanduser().resolve().is_relative_to(root):
            raise LifecycleError(f"lifecycle target escapes app data: {target}")


def _install_payloads(payloads: dict[str, bytes], *, root: Path, db_path: Path,
                      config_dir: Path, operator_config: Path,
                      brand_config: Path) -> None:
    """Stage every file first, then atomically replace each known state file."""
    with tempfile.TemporaryDirectory(prefix="restore-", dir=root) as td:
        stage = Path(td)
        staged_db = stage / "filmroom.db"
        staged_db.write_bytes(payloads[DB_NAME])
        staged_config: dict[str, Path] = {}
        for name, target in ((OPERATOR_NAME, operator_config),
                             (BRAND_NAME, brand_config)):
            if name in payloads:
                staged = stage / target.name
                staged.write_bytes(payloads[name])
                staged_config[name] = staged

        db_path.parent.mkdir(parents=True, exist_ok=True)
        config_dir.mkdir(parents=True, exist_ok=True)
        os.replace(staged_db, db_path)
        for name, target in ((OPERATOR_NAME, operator_config),
                             (BRAND_NAME, brand_config)):
            if name in staged_config:
                os.replace(staged_config[name], target)
            elif target.exists():
                target.unlink()


def restore_backup(data: bytes, *, app_root: Path, db_path: Path,
                   config_dir: Path, data_dir: Path, operator_config: Path,
                   brand_config: Path) -> dict:
    """Replace each state file atomically and keep a pre-restore rollback ZIP."""
    assert_release_scope(app_root, db_path, config_dir, data_dir)
    manifest, payloads = validate_backup(data)
    root = app_root.resolve()
    recovery = root / "recovery"
    recovery.mkdir(parents=True, exist_ok=True)
    rollback = recovery / f"pre-restore-{_stamp()}-{uuid.uuid4().hex[:8]}.filmroom-backup.zip"
    rollback.write_bytes(create_backup(db_path, operator_config, brand_config))
    try:
        _install_payloads(
            payloads, root=root, db_path=db_path, config_dir=config_dir,
            operator_config=operator_config, brand_config=brand_config,
        )
    except OSError as error:
        try:
            _, rollback_payloads = validate_backup(rollback.read_bytes())
            _install_payloads(
                rollback_payloads, root=root, db_path=db_path, config_dir=config_dir,
                operator_config=operator_config, brand_config=brand_config,
            )
        except (LifecycleError, OSError) as rollback_error:
            raise LifecycleError(
                "restore stopped and automatic rollback also failed; do not continue "
                f"editing. The rollback file is {rollback}. Error: {rollback_error}",
                state_unchanged=False,
            ) from error
        raise LifecycleError(
            f"restore could not replace local state; the previous state was restored. "
            f"Rollback: {rollback}. Error: {error}"
        ) from error
    return {
        "ok": True,
        "restart_required": True,
        "rollback_backup": str(rollback),
        "restored_table_counts": manifest.get("table_counts", {}),
    }


def remove_event_from_library(*, event: object, app_root: Path, db_path: Path,
                              config_dir: Path, data_dir: Path,
                              operator_config: Path, brand_config: Path) -> dict:
    """Remove one completed event's Library records after a verified backup.

    This intentionally does not unlink source footage or rebuildable/generated
    files. It is a Library cleanup action, not a media-retention action.
    """
    assert_release_scope(app_root, db_path, config_dir, data_dir)
    confirmation = event_removal_confirmation(event)
    name = confirmation.removeprefix(REMOVE_EVENT_CONFIRMATION_PREFIX)
    root = app_root.resolve()

    con = connect(db_path)
    try:
        active = con.execute(
            "SELECT COUNT(*) AS n FROM jobs WHERE status IN ('queued', 'running')"
        ).fetchone()["n"]
        if active:
            raise LifecycleError(
                "wait for queued and running work to finish or cancel it before "
                "removing a Library event"
            )
        if not _event_sources_exist(con, name):
            raise LifecycleError("that Library event is no longer available to remove")
    finally:
        con.close()

    archive = create_backup(db_path, operator_config, brand_config)
    recovery_backup = _write_verified_recovery_backup(
        archive, root / "recovery", name
    )

    con = connect(db_path)
    try:
        con.execute("BEGIN IMMEDIATE")
        active = con.execute(
            "SELECT COUNT(*) AS n FROM jobs WHERE status IN ('queued', 'running')"
        ).fetchone()["n"]
        if active:
            raise LifecycleError(
                "work started while the recovery backup was being written; the "
                "Library is unchanged"
            )
        if not _event_sources_exist(con, name):
            raise LifecycleError("that Library event changed before it could be removed")
        removed = _event_counts(con, name)
        _delete_event_records(con, name)
        foreign_keys = con.execute("PRAGMA foreign_key_check").fetchall()
        if foreign_keys:
            raise LifecycleError(
                "Library cleanup failed its database relationship check; the "
                "Library is unchanged"
            )
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return {
        "ok": True,
        "event": name,
        "removed": removed,
        "recovery_backup": str(recovery_backup),
        "backup_sha256": _sha(archive),
        "refresh_required": True,
        "source_footage_unchanged": True,
        "finished_work_unchanged": True,
        "generated_media_unchanged": True,
    }


def exit_package_and_clear(*, app_root: Path, db_path: Path, config_dir: Path,
                           data_dir: Path, operator_config: Path,
                           brand_config: Path, destination: Path) -> dict:
    """Write the preservation archive outside app data, then clear known local state."""
    assert_release_scope(app_root, db_path, config_dir, data_dir)
    root = app_root.resolve()
    output_root = destination.expanduser().resolve()
    if output_root.is_relative_to(root):
        raise LifecycleError(f"the finished-work folder must be outside {APP_NAME} app data")
    archive = create_backup(db_path, operator_config, brand_config)
    export_dir = output_root / f"{APP_NAME} Exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    output = export_dir / f"film-room-exit-{_stamp()}-{uuid.uuid4().hex[:8]}.filmroom-backup.zip"
    temp = export_dir / f".{output.name}.partial"
    temp.write_bytes(archive)
    if _sha(temp.read_bytes()) != _sha(archive):
        temp.unlink(missing_ok=True)
        raise LifecycleError("could not verify the exit package after writing it")
    os.replace(temp, output)

    # Exact, known mutable targets only. Never recurse over app_root itself and
    # never touch operator-selected source or finished-work folders.
    if data_dir.exists():
        shutil.rmtree(data_dir)
    if db_path.exists():
        db_path.unlink()
    if config_dir.exists():
        shutil.rmtree(config_dir)
    recovery = root / "recovery"
    if recovery.exists():
        shutil.rmtree(recovery)
    (root / "startup-error.txt").unlink(missing_ok=True)
    return {
        "ok": True,
        "restart_required": True,
        "exit_package": str(output),
        "sha256": _sha(archive),
        "source_and_finished_work_unchanged": True,
    }
