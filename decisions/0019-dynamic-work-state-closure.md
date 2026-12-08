# Decision 0019 — make durable work state legible at its point of action

Status: accepted for the isolated dynamic-state closure candidate based on exact
product base `acbc2d024e875143b4afc0bc593615c490419535`.

## Context

The look-and-feel audit had complete static and seeded terminal-state coverage,
but the originating surfaces had not been exercised through real supervised
transitions. The first exact staged encounter found functional inconsistencies:

- Ingest displayed the newest analysis globally instead of the entered event,
  accepted duplicate activation while queued, and stopped redrawing while its
  initiating button retained focus.
- Publish treated only `running` as active, so a queued render could be launched
  twice, and its surface also stopped redrawing while a button retained focus.
- Activity offered Cancel for a queued job while the runner refused any job
  without an already-spawned process.
- Handoff conflated the current decision-derived CSV with a potentially stale
  folder tree, auto-retried failed builds into misleading “rebuilding” copy, and
  gave no adjacent retry or honest export acknowledgement.
- The native minimum was declared in source but had no scoped numeric
  instrumentation for an exact-package observation.

These were job-state and recovery defects. Static screenshot expansion without
repair would have documented the wrong product.

## Decision

1. `queued` and `running` are active everywhere. Both prevent duplicate launch
   and poll at the live interval.
2. Originating surfaces mirror the durable jobs table with explicit ready,
   queued, running, interrupted/recoverable, and done language. Activity remains
   the global record.
3. Ingest scopes progress to the entered event. A different active analysis is
   named and blocks launch without replacing the form.
4. Button focus never freezes progress. Redraw suppression applies only to
   editable fields whose value could be clobbered.
5. Queued cancellation is real: it records “cancelled before start,” starts no
   child process, and remains distinguishable from running-process termination.
   Invalid cancellation returns an HTTP conflict rather than a successful error
   document.
6. A retry creates a new job row. Failed, partial, cancelled, and orphaned rows
   and any completed work remain intact.
7. Handoff distinguishes two products of the same decisions:
   - the clip-map CSV is generated directly from current saved decisions;
   - the editor folder tree may be stale, queued, rebuilding, failed, or current.
   A failed tree requires an adjacent explicit retry. Export acknowledgement
   says the browser download was requested and never claims filesystem success.
8. Native dimension instrumentation exists only when
   `FILMROOM_NATIVE_TEST_ROOT` passes the existing scoped temporary-root guard.
   It records declared logical minimum, observed physical/logical size, and
   scale factor on launch and resize. It is not enabled for ordinary profiles.

## Evidence

- `tests/test_dynamic_job_states.py` uses disposable synthetic subprocesses to
  prove running → done, running cancellation, queued cancellation without
  process start, restart → orphaned, retry as a new row, and preserved history.
- `tests/run_dynamic_state_visual.py` drives the exact release transformation
  with disposable synthetic data and supervised workers.
- `tests/visual/receipts/dynamic-work-state-matrix.json` binds twelve current
  captures across Ingest, Publish, Handoff, and Activity at 1440×900 and 800×600.
- `tests/test_unsigned_package_process.py` starts the exact bundle's vendored
  child in a disposable profile, verifies Doctor and an empty job ledger, then
  proves listener teardown without opening the GUI.
- The browser receipt proves zero horizontal overflow and no unexpected console
  problems. It is not native-package, real-footage, assistive, founder, or human
  comprehension evidence.
- Runtime-path and visual-system contracts fail closed if the scoped native
  instrumentation or current manifest lineage disappears.

## Remaining gates

An authorized exact-package launch must still record initial and minimum native
dimensions. Actual 200 percent zoom, VoiceOver, signed/notarized installation,
one uninterrupted founder real-event workflow, and cold second-operator
comprehension remain open.

`blueprint-native.yml`, its receipt history, `main`, and the exact `acbc2d0`
Blueprint observation candidate are not changed or relabeled by this decision.

## Rollback

Revert this decision with the state banners, event scoping, polling guard,
queued-cancel runner behavior, Handoff distinction, native instrumentation,
focused tests, current dynamic captures, and manifest updates. Preserve all
earlier visual, founder, launch, and Blueprint evidence histories.
