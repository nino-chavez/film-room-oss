# Desktop Help redesign brief

Status: working brief for a bounded prototype. The operator asked to continue
through the screen sequence and defer review until the end. Production Help is
unchanged, and no Desktop Help composition is approved.

Authority:

- [`../../docs/product-baseline.md`](../../docs/product-baseline.md);
- [`../../docs/design-system/interaction-contract.md`](../../docs/design-system/interaction-contract.md);
- [`../../docs/design-system/component-state-catalog.md`](../../docs/design-system/component-state-catalog.md);
- [`../../docs/launch/privacy-and-data.md`](../../docs/launch/privacy-and-data.md);
- [`../../docs/launch/support-policy.md`](../../docs/launch/support-policy.md);
- Decisions
  [`0018`](../../decisions/0018-look-and-feel-closure.md),
  [`0021`](../../decisions/0021-exact-package-readiness-closure.md), and
  [`0023`](../../decisions/0023-assisted-beta-launch-kit.md); and
- current Help, lifecycle APIs, exact-package tests, and release documents as
  capability and truthfulness evidence rather than the design foundation.

## Job

Help the operator answer a concrete Film Room question, recover from a problem,
or safely manage local Film Room state without turning Help into a manual,
support portal, or settings dashboard.

Within five seconds, the operator should know:

1. how to search or choose a task;
2. whether Help was opened from a specific workspace;
3. that reading guidance changes nothing;
4. when the next action returns to Activity, Settings, or the originating
   screen; and
5. that restore and local-data exit are deliberately separate,
   high-consequence operations.

## Information architecture

Help is one task-first local guide with eight topics:

1. Start & move through Film Room;
2. Review & Inspect controls;
3. Deliver or editor handoff;
4. Find clips across events;
5. Fix interrupted work;
6. Files, privacy & sharing;
7. Compatibility & beta limits; and
8. Data & recovery.

Search filters these topics and opens the first result with Enter. A contextual
entry from a workspace selects its relevant topic and preserves a visible
return.

Help does not contain:

- editorial controls, manifests, or job launchers;
- machine configuration fields;
- raw logs as the first explanation of a failure;
- a fabricated support address or response promise;
- source-footage upload;
- cloud-account or hosted-library controls; or
- restore and exit controls mixed into ordinary instructional prose.

## Guidance contract

- Use current product terms: Add footage, Review, Inspect, Deliver, Handoff,
  Library, Activity, and Settings.
- Review keys must match the approved Desktop Review contract; removed Grid /
  Detail shortcuts do not return.
- Analysis is attention guidance, never an editorial verdict or operator
  rationale.
- Problems route first to their owning workspace. Activity owns durable work
  records and logs; Settings owns local paths and Machine check.
- Support copy states the current truth: the closed beta has no dedicated
  support channel or response commitment. Invitation-channel contact is best
  effort only.
- Operators inspect diagnostics before sharing them. Help never sends logs,
  backups, exports, or source footage.

## Data & recovery

Data & recovery begins with lower-consequence actions:

1. **Readable data export** — local library tables and non-secret
   configuration; no source footage.
2. **Restorable backup** — checksummed database, decisions, captions, job
   history, settings, optional brand-path configuration, and readable JSON.

Restore and exit are separate task views.

### Restore

- Names that current library and Settings will be replaced.
- Blocks while queued or running work exists.
- Requires a selected `.filmroom-backup.zip` and the exact phrase `RESTORE`.
- Validates size, paths, inventory, hashes, JSON, SQLite integrity, and required
  tables before replacement.
- Keeps a pre-restore rollback backup.
- Does not change source footage or finished-work files.
- Requires Film Room to quit and reopen after success.
- A failure says whether current state is confirmed unchanged.

### Remove Film Room data from this Mac

- Requires a configured finished-work destination outside app data.
- Blocks while queued or running work exists.
- Names the exit-package destination, preserved external files, and exact
  app-owned state that will be removed.
- Requires the phrase `DELETE LOCAL FILM ROOM DATA`.
- Writes and verifies the restorable exit package before deletion.
- Never targets source footage, archive contents, brand PNGs, finished-work
  files, or the exit package.
- Requires quit after success.
- An uncertain failure says not to retry immediately.

## Keyboard behavior

- Standard Tab, Shift-Tab, text editing, copy, paste, selection, and undo stay
  conventional.
- `Command-?` / `Control-?` opens Help from the native menu.
- `/` focuses Search Help outside text fields.
- `Enter` opens the first search result when results are available.
- Escape clears search, returns from a lifecycle subtask, or closes a
  confirmation dialog and restores focus.
- Destructive commands never have a bare single-key shortcut.

## Responsive constraints

- At 1440×900, a bounded topic rail and one reading-width article sit in a
  centered workspace.
- At 800×600, topic navigation remains available without squeezing the article
  below readable width.
- At a 720×450 effective viewport for 200 percent zoom, search, current topic,
  content, confirmation, and return remain reachable in one vertical path
  without page-level horizontal overflow.

## Prototype acceptance

The prototype must demonstrate:

1. task-first Help home;
2. contextual Review entry and return;
3. search results and no-results recovery;
4. current Review / Inspect keyboard reference;
5. Activity and Settings recovery routing;
6. truthful privacy, sharing, compatibility, and support boundaries;
7. readable export and backup consequences;
8. backup success and failure;
9. restore prerequisites, typed confirmation, invalid archive, active-work
   block, success, and focus;
10. exit scope, typed confirmation, package failure, success, and focus;
11. confirmation cancellation and focus restoration;
12. no destructive bare-key command; and
13. 1440×900, 800×600, and 200 percent reflow.

Synthetic checks may challenge containment and state transitions. Operator
review is intentionally deferred and remains the only approval gate.
