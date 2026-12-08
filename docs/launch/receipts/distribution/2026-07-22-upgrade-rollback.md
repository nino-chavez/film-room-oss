# Schema upgrade and rollback receipt

Date: 2026-07-22
Result: local disposable-fixture gate pass
Release effect: second-release foundation implemented; exact prior-release receipt pending

## Contract exercised

- `PRAGMA user_version` names the schema generation; current version is 1.
- A legacy database is copied through SQLite's backup API before any migration
  write. The recovery copy remains at schema version 0 with the original source,
  clip, event, editorial rationale, and jersey-text values.
- Table creation/rebuild, vocabulary expansion, version advance, taxonomy drift,
  and integrity checking share one immediate transaction.
- An injected error after schema/data writes rolls the transaction back. The
  source database remains byte-for-byte unchanged and the separate recovery copy
  passes SQLite integrity plus semantic state checks.
- A schema version newer than the app supports is refused without modification
  or a misleading recovery copy.
- Reverse restore validates the older database, backs up the migrated current
  state, copies the selected pre-migration database to a temporary file, verifies
  it, and atomically replaces the active database.

## Evidence

- Prior fixture: `tests/fixtures/schema-v0.sql`
- Gate: `tests/test_upgrade_rollback.py`
- Runtime implementation: `pipeline/filmroom.py`
- Command: `scripts/release-check.sh upgrade-rollback`
- Result: `schema upgrade and rollback: PASS`

## Evidence boundary

This proves the migration mechanics against a deterministic prior-schema fixture
in disposable directories. It does not prove an upgrade of a shipped app, config
format compatibility, an installer update mechanism, or rollback on a clean Mac.
Before release 0.2 (or any second distributed build), repeat the gate against a
copy of the immediately prior shipped database and configuration and observe the
packaged app reopening both the migrated and restored states.
