# Decision 0062 — make completed-event Library cleanup explicit and recoverable

Date: 2026-08-10

Status: accepted for bounded implementation after the operator requested that
the Library retain only the current `Club One` event once prior local work has been
edited and published. This decision changes retention behavior only through an
explicit operator action. It does not authorize automatic deletion, source
media deletion, output deletion, migration between local app-data roots, or a
release-readiness claim.

## Context

Library is an **All events** reference workspace under Decision 0047. That is
useful while an operator wants to find and reopen earlier work. It becomes
noise when a completed event should no longer be part of the active local
library.

The operator also found a separate native-app database still showing `jpo`
after the source-development database was cleaned to `Club One`. A screen refresh
can reload a page from its current local database. It cannot merge or replace a
different app-data store. Treating Refresh as cleanup would hide a destructive
state change behind a visual command.

## Decision

1. Library remains an **All events** workspace for every event that is still
   retained. It never prunes old events automatically.
2. **Settings → Data & recovery** adds a collapsed **Remove a completed event
   from Library** action. The operator chooses one event and types the exact
   phrase `REMOVE EVENT <event name>` before it becomes available.
3. The action is unavailable while a queued or running job, or a render, is
   active. It uses the packaged release app-data root only.
4. Before any records change, Film Room creates, validates, hashes, and writes
   a full restorable backup in its recovery folder. That backup preserves the
   database, decisions, settings, and readable export for Restore.
5. The transaction removes only the selected event's Library records and the
   associated clip records, decisions, annotations, event job history, and
   orphaned team records. A newer dependent table that Film Room does not know
   how to clean stops the transaction; it is not ignored.
6. The action does not delete source footage, finished work, proxies,
   thumbnails, renders, handoff links, or logs. Disk-space reclamation remains
   a separate, future, explicitly scoped decision.
7. The success message directs the operator to **Help → Refresh Film Room**.
   Refresh redraws the current app-data store; replacing one local app-data
   store with another remains the existing explicit Restore flow.

## Consequences

An operator can keep the current event focused without losing a recovery path
or accidentally deleting footage. A completed event's local generated files
may remain on disk after its Library rows are removed. That is intentional:
this action changes Library retention, not media retention.

The native `jpo` library and the cleaned `Club One` development database remain
separate until an operator explicitly restores or migrates a chosen backup.
The cleanup action should first be installed in a new native candidate before
it can operate on that app's data.

## Verification boundary

Disposable release-profile tests prove typed confirmation, active-work
blocking, full-backup validation, transactional selected-event removal,
unknown-dependent-table refusal, foreign-key integrity, and preservation of
source and generated-media sentinels. They do not prove a real operator's
recovery experience, production native encounter, or release readiness.

## Rollback

Restore the recovery backup through **Settings → Data & recovery**. Removing
this UI or endpoint in a later build must not delete the backup, rewrite the
remaining Library, or affect source footage or finished work.
