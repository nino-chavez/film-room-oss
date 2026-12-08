#!/usr/bin/env python3
"""Prove schema upgrade, failed-migration rollback, and pre-migration restore."""

from __future__ import annotations

import hashlib
import sqlite3
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import filmroom  # noqa: E402


FIXTURE = ROOT / "tests/fixtures/schema-v0.sql"
CURRENT_SCHEMA = ROOT / "pipeline/schema.sql"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_fixture(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    try:
        con.executescript(FIXTURE.read_text(encoding="utf-8"))
        con.commit()
    finally:
        con.close()


def version(path: Path) -> int:
    con = sqlite3.connect(path)
    try:
        return con.execute("PRAGMA user_version").fetchone()[0]
    finally:
        con.close()


def assert_legacy_state(con: sqlite3.Connection) -> None:
    assert con.execute("SELECT event_name FROM sources").fetchone()[0] == "Legacy Event"
    assert con.execute("SELECT label FROM clips").fetchone()[0] == "LEGACY-0001"
    assert con.execute("SELECT rationale FROM reviews").fetchone()[0] == (
        "legacy editorial decision"
    )
    assert con.execute("SELECT jersey_text FROM team_sightings").fetchone()[0] == "07"


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-upgrade-") as td:
        root = Path(td)

        # A database created from the canonical current schema must not be
        # mistaken for an upgrade candidate or produce a recovery copy.
        current = root / "current/data/filmroom.db"
        current.parent.mkdir(parents=True, exist_ok=True)
        current_con = filmroom.connect(current)
        try:
            current_con.executescript(CURRENT_SCHEMA.read_text(encoding="utf-8"))
            current_con.commit()
            assert current_con.execute("PRAGMA user_version").fetchone()[0] == (
                filmroom.SCHEMA_VERSION
            )
            assert filmroom._migration_required(current_con) is False
        finally:
            current_con.close()
        reopened = filmroom.open_database(current)
        reopened.close()
        assert not (current.parent / "recovery").exists()

        # Successful legacy upgrade preserves state and leaves one older DB copy.
        db = root / "success/data/filmroom.db"
        write_fixture(db)
        con = filmroom.open_database(db)
        try:
            assert con.execute("PRAGMA user_version").fetchone()[0] == filmroom.SCHEMA_VERSION
            assert_legacy_state(con)
            cols = {row[1] for row in con.execute("PRAGMA table_info(team_sightings)")}
            assert "corpus_cluster" in cols
            reviews = con.execute(
                "SELECT sql FROM sqlite_master WHERE name='reviews'"
            ).fetchone()[0]
            events = con.execute(
                "SELECT sql FROM sqlite_master WHERE name='events'"
            ).fetchone()[0]
            assert "'undecided'" in reviews and "'match_boundary'" in events
            con.execute(
                "INSERT INTO reviews (clip_id,queue,decision) VALUES (1,'reel','keep')"
            )
            con.execute(
                "INSERT INTO reviews (clip_id,queue,decision) "
                "VALUES (1,'reel','undecided')"
            )
            con.execute(
                "INSERT INTO events (source_id,clip_id,type,start_s,provenance) "
                "VALUES (1,1,'match_boundary',7,'upgrade-test@v1')"
            )
            con.commit()
        finally:
            con.close()
        backups = list((db.parent / "recovery").glob("pre-migration-v0-*.db"))
        assert len(backups) == 1 and version(backups[0]) == 0
        backup_con = sqlite3.connect(backups[0])
        try:
            assert_legacy_state(backup_con)
        finally:
            backup_con.close()

        # Restore the older database atomically while preserving the migrated one.
        displaced = filmroom.restore_pre_migration_database(db, backups[0])
        assert displaced.is_file() and version(displaced) == filmroom.SCHEMA_VERSION
        assert version(db) == 0
        restored = sqlite3.connect(db)
        try:
            assert_legacy_state(restored)
        finally:
            restored.close()

        # A failure after schema writes rolls the transaction back byte-for-byte.
        failed = root / "failed/data/filmroom.db"
        write_fixture(failed)
        before = digest(failed)
        original = filmroom._apply_schema_migrations

        def injected_failure(con: sqlite3.Connection) -> None:
            original(con)
            con.execute("UPDATE reviews SET rationale='must roll back'")
            raise RuntimeError("injected migration failure")

        filmroom._apply_schema_migrations = injected_failure
        try:
            try:
                filmroom.open_database(failed)
            except filmroom.MigrationError as error:
                assert "original transaction was rolled back" in str(error)
                assert "Recovery copy:" in str(error)
            else:
                raise AssertionError("injected migration failure unexpectedly succeeded")
        finally:
            filmroom._apply_schema_migrations = original
        assert digest(failed) == before and version(failed) == 0
        failed_backups = list((failed.parent / "recovery").glob("pre-migration-v0-*.db"))
        assert len(failed_backups) == 1 and version(failed_backups[0]) == 0
        failed_backup = sqlite3.connect(failed_backups[0])
        try:
            assert_legacy_state(failed_backup)
            assert failed_backup.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        finally:
            failed_backup.close()

        # A future database is refused without being modified or backed up.
        future = root / "future/data/filmroom.db"
        write_fixture(future)
        future_con = sqlite3.connect(future)
        future_con.execute("PRAGMA user_version=99")
        future_con.commit()
        future_con.close()
        future_before = digest(future)
        try:
            filmroom.open_database(future)
        except filmroom.MigrationError as error:
            assert f"newer than this {filmroom.APP_NAME} build" in str(error)
        else:
            raise AssertionError("future database unexpectedly opened")
        assert digest(future) == future_before
        assert not (future.parent / "recovery").exists()

    print("schema upgrade and rollback: PASS")


if __name__ == "__main__":
    main()
