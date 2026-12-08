# Dynamic work-state closure receipt

Date: 2026-07-23
Result: PASS for exact release-transform browser transitions and supervised
synthetic job behavior
Base: `acbc2d024e875143b4afc0bc593615c490419535`
Branch: `codex/film-room-dynamic-state-closure`

## Product repairs observed

- Queued and running jobs disable duplicate launch and keep two-second polling.
- Ingest progress is scoped to the entered event and names a different active
  event instead of borrowing its stages.
- Button focus remains visible without freezing live Ingest or Publish state.
- Queued cancel records a terminal cancelled row before any process starts;
  running cancel terminates its supervised process group.
- Interrupted Ingest names preserved stages and offers **Resume analysis**.
- Publish distinguishes ready, queued/running, recoverable, and complete states
  without inventing an artifact path.
- Handoff distinguishes current saved-decision CSV data from the rebuildable
  folder tree, keeps an adjacent retry after failure, and acknowledges only that
  a browser download request started.

## Exact staged evidence

`tests/run_dynamic_state_visual.py` generated the exact release transformation,
created only disposable synthetic source paths and operator folders, patched the
five-job release runner with supervised synthetic children, and exercised:

- Ingest queued, running, done, interrupted, and resumed-running;
- Publish ready, running, and done;
- Handoff recovery, stale, rebuilding, and export-started; and
- Activity queued cancellation and live job visibility.

The twelve current images and their hashes are recorded in
`tests/visual/manifest.yml`; the machine-readable assertions and source hashes
are in `tests/visual/receipts/dynamic-work-state-matrix.json`. All audited
surfaces reported zero document-level horizontal overflow at 1440×900 and
800×600, and the encounter recorded no unexpected console problem.

`tests/test_dynamic_job_states.py` separately proved running → done, running
cancel, queued cancel with no child start, restart → orphaned, retry as a new
row, and preservation of prior terminal rows.

The exact unsigned bundle passed its inventory, corresponding-source, runtime,
and sidecar verifier. `tests/test_unsigned_package_process.py` then started the
vendored child from the bundle in a disposable profile, observed a healthy
first-run Doctor response and empty job ledger, terminated it, and proved the
dynamic listener was removed. The GUI was not opened.

Artifact:
`apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

- Executable SHA-256:
  `2f953c6bbd4eaa565366cd0665412e02ed30160d051ec40b5e06887408a55aa7`
- Deterministic sorted file-set content hash:
  `7f61a54dcaf607d144b4f650ecc9f29edaf4258fac88155f1e51c9b25e70ad18`
- Release build-manifest SHA-256:
  `2b8ec6c866ed65259d1638292d9460b1d04fee251204cca9b7694c0a0db194db`
- Bundle inventory: 28,093 files; 34 declared pipeline files.
- Signature: ad hoc/linker-signed; no Team Identifier. This is not a Developer
  ID, notarization, DMG, stapling, or Gatekeeper receipt. Strict deep bundle
  verification correctly remains unavailable because the linker signature does
  not seal packaged resources; the dedicated inventory/hash verifier passes.

## Evidence boundary

This closes the missing exact-stage dynamic browser matrix. It does not claim
native package rendering, real footage, founder success, VoiceOver, actual 200
percent zoom, signed installation, or human comprehension.

The native shell now has temporary-test-root-only numeric dimension
instrumentation, but no native dimension receipt is issued here because the GUI
was not opened. The exact package observation remains a separate authorization
and receipt.
