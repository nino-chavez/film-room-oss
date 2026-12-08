# Multi-review invitation recovery — 2026-07-29

## Evidence boundary

This receipt proves that the lost private invitation kit for the already
deployed, still-pristine calibration campaign was regenerated before any human
review began. It records an operational capability recovery only.

It does not revive archived Vision work as current product authority, prove a
human review outcome, authorize new footage or annotation use, change the
Desktop Review product, or establish model-training or production-cutover
readiness.

## Exact target and implementation

- Branch: `codex/film-room-multi-review-campaign`
- Recovery implementation:
  `1740103c65007389b25c40e6a0411c1b90bd7642`
- Worker: `film-room-vision-campaign`
- Origin: `https://film-room-vision-campaign.biq.workers.dev`
- D1 database: `film-room-vision-review`
- D1 database ID: `5d76d8e8-b7f6-4f16-80a0-dfa68a111f52`
- Campaign ID: `campaign-a803e2d628b24863a17fddb5cd477647`
- Dataset manifest SHA-256:
  `7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255`
- Authorization SHA-256:
  `e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096`
- Wrangler: repository-pinned and runtime-enforced `4.114.0`

The recovery command rejects a different Worker configuration, D1 identity,
campaign identity, manifest, authorization, frame count, seat topology,
authored state, or Wrangler version before mutation.

## Saved-before-mutation contract

Before the remote import began, the command generated all four replacement
capabilities locally and atomically published:

- `owner-dashboard.txt`;
- `reviewer-1.txt`, `reviewer-2.txt`, and `reviewer-3.txt`;
- `invites.json`;
- hash-only `recovery-apply.sql`; and
- hash-only `recovery-preflight.json`, written last.

The private directory is
`data/vision-review/court-calibration-panel-01/`, is gitignored and mode
`0700`, and every file is mode `0600`. Each file and directory entry was
fsynced before remote mutation. No raw capability was printed, committed, or
stored in D1.

The recovery SQL SHA-256 recorded by the private completion receipt is
`b98eb4f20d9f1d24e228699091e21d027718705314ba273d83bff6669c160a7a`.
That hash binds the saved retry plan without disclosing a capability.

## Atomic and recovery proof

The remote mutation used Wrangler's D1 file-import path, not row-local
`--command` queries. The import contained:

- a transaction-local pristine-state guard;
- an all-old or exact-all-new capability-state guard;
- one guarded owner update;
- one guarded three-seat reviewer update;
- four stable, idempotent system audit rows;
- an exact post-update guard; and
- no raw capability value.

The local real-schema fault suite proved:

- all four hashes and audit rows commit together;
- authored-state drift rolls back every recovery write;
- a mixed old/new hash state is rejected unchanged; and
- replaying the same all-new plan succeeds without duplicate audit rows.

The initial live process observed the complete old state, applied the import,
verified all four new capabilities, wrote the no-overwrite completion receipt,
and left all three seats invited and unopened. A separate fresh process then
ran `--resume true`, observed the complete new state, verified the same saved
plan and capabilities, skipped re-rotation, and did not overwrite the receipt.

## Live postconditions

- Active owner capabilities rotated in place: 1
- Reviewer capabilities rotated in place: 3
- New capabilities authenticated: 4
- Reviewer seats: 3, all `invited`, all unopened
- Frames: 30
- Reviewer drafts: 0
- Reviewer attempts: 0
- Reviewer feedback rows: 0
- Pairwise comparisons: 0
- Adjudications: 0
- Anonymous dataset access: `401`
- Human review claimed: no

Capability verification used non-authoring GET routes. Authentication may
increment operational rate-limit rows; it did not create authored review state.

## Verification

- Vision review Worker tests: 20 passed, including 9 recovery tests
- Vision review Worker syntax checks: passed
- Full branch pytest collection: 26 passed
- `npm run vision:v2:check`: passed
- Portal typecheck: 0 errors, 0 warnings, 0 hints
- Portal production build: passed
- Launch contract: passed
- Windows structural merge contract: passed and still leaves the native
  Windows encounter open
- Changed-file raw-token scan: no match
- `git diff --check`: passed

The archived campaign branch's repository-wide copy audit still reports the
pre-existing `pipeline/app.html` token `speed_status`. The recovery did not
touch that product surface, and this receipt does not relabel the warning as a
pass.

## Remaining human gate

The next human evidence begins only when the operator privately distributes one
reviewer file to each intended reviewer. Opening, completion, agreement,
adjudication, and usefulness remain unclaimed until people actually perform
those steps.
