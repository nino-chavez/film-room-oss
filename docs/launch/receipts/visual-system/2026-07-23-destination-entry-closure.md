# Destination-entry package closure receipt

Date: 2026-07-23
Result: PASS; VS-040 closed
Product revision: `7f099b715f6a94430d1adf69ce79fdcf4c50fbc6`
Parent evidence boundary: `a67a9e8` preserves the exact `4a59e27` failure

## Exact artifact

- App:
  `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`
- Native executable SHA-256:
  `685f83728fda138f092999a1885a4517a5ff842b64ac736f3ffd38e637123b1b`
- Relative file-set SHA-256:
  `3519c427e17eea0690b3b76ee08f0533ca67422b42e1f38dfe12da355f67553c`
- Release build manifest SHA-256:
  `2b8ec6c866ed65259d1638292d9460b1d04fee251204cca9b7694c0a0db194db`
- Signature state: ad hoc/linker-signed; Developer ID, notarization, DMG,
  stapling, and Gatekeeper remain open.

## Repaired encounter

The exact package deliberately scrolled to the end of its current surface before
each destination change:

1. Pointer activation entered Publish.
2. Keyboard Enter entered Handoff.

Both encounters reset `window.scrollY` to zero before focus, placed the complete
task header below the sticky shell, and focused the destination heading. The
captured header includes the stage eyebrow, job heading, consequence, and
operator-authority boundary. Event selection, saved decisions, synthetic job
state, and recovery controls remained intact.

The corrected images are:

- `package-dynamic-publish-ready-1440x900.jpg`;
- `package-dynamic-publish-running-800x600.jpg`;
- `package-dynamic-publish-done-1440x900.jpg`;
- `package-dynamic-handoff-recovery-1440x900.jpg`;
- `package-dynamic-handoff-stale-1440x900.jpg`;
- `package-dynamic-handoff-rebuilding-800x600.jpg`; and
- `package-dynamic-handoff-exported-1440x900.jpg`.

The exact package matrix receipt is
`tests/visual/receipts/package-dynamic-work-state-matrix.json`, SHA-256
`288a880e8d4e1c59228f5d41ab03cf6a6967b9a754b5b53949f2cd1996cb7bff`.
It records product revision `7f099b7`, twelve captures, zero horizontal
overflow, and `deep_scroll_pointer_and_keyboard_destination_entry: true`.

## Regression matrix

The same exact app also repeated:

- unsigned packaged child doctor, empty jobs, and listener teardown;
- queued/running/interrupted/resumed/done Ingest;
- Publish ready/running/done;
- Handoff recovery/stale/rebuilding/export-started;
- backup, invalid-archive refusal, deliberate mutation, rollback, restore, and
  preservation of external source and existing finished work; and
- Python, pipeline, FFmpeg, and FFprobe startup fault diagnostics.

## Evidence boundary

This closes the known P1 destination-entry defect and retains the exact-package
machine gates. It does not prove VoiceOver speech, human comprehension,
real-footage throughput, founder completion, cold-operator completion, signed
distribution, compatibility performance/storage numbers, or support
availability.
