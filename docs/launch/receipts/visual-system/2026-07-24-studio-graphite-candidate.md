# Studio Graphite workstation — exact candidate receipt

Date: 2026-07-24

Product revision:
`b37ce28df03d1ff51f5d5ae5200a7ce89f72a0d5`

Branch: `codex/film-room-native-workstation-implementation`

Artifact:
`apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

Evidence boundary: exact source, staged release, exact unsigned bundle,
disposable synthetic data, loopback package processes, and browser captures.
No native GUI was opened, no maintainer footage or Application Support data
was accessed, and this is not a signed-distribution, VoiceOver, or human
comprehension receipt.

## Adopted production direction

The operator approved the inspectable Studio Graphite prototype before product
implementation. The exact candidate applies that direction to production:

- compact application chrome and stable current-event context;
- flat adjacent panes with one-pixel separators instead of page-level card
  stacks;
- generated macOS system typography, tighter operational spacing, reduced
  radii, and saturated system-blue primary actions;
- Review **Grid** and **Detail** views over the same current event, selection,
  decisions, filters, and adjustments;
- a cross-event Library collection rail that remains distinct from the
  current-event Review Grid;
- contextual Practice-loop guidance only for `Film Room Sample`; and
- preserved Ingest, Deliver, Handoff, recovery, lifecycle, source-safety, and
  output contracts.

Grid selection survives the switch to Detail and back. Visible controls and
`Shift-G` / `Shift-D` switch views without taking the existing lowercase `g`
editorial command.

## Exact artifact

- unsigned executable SHA-256:
  `5e7f4fe28561732fd07f1b8c4f15f3e786407c3fe05d39c74d0fe2990552ac2c`
- release build manifest SHA-256:
  `854251f3d377dff822a6514f33c88714b25f79e4cf255459f44ec35e5120f631`
- unsigned application tree SHA-256:
  `3ca36577d7dc4046eb70f0afadd57f21e06b33503099ebaa3fb558e3a57e029d`
- bundled pipeline tree SHA-256:
  `381fdfce7f961ec2a5402991791ac099e594f74e7de43aa94a7b6748bc2e3283`

Tree digests are SHA-256 of a sorted relative-path/file-hash ledger. The bundle
contains 35 staged pipeline files and the pinned Python, FFmpeg, and FFprobe
payloads. The app is intentionally unsigned at this boundary.

## Verification

- complete Python suite excluding the manifest while captures were changing:
  26 passed;
- IA implementation suite: 8 passed;
- native editor, prototype, release-profile, runtime, startup, lifecycle,
  onboarding, analysis-guidance, dynamic-state, Windows-source, and package
  contracts: pass;
- staged Review Grid/Detail interaction at 1440×900 and 800×600: pass;
- selected-clip continuity and `Shift-G` / `Shift-D`: pass;
- lowercase `g` command preservation: pass;
- Library, Ingest, Deliver, Handoff, Help, Release Information, first-run,
  setup-recovery, and dynamic-state browser captures: pass;
- accessibility proxy: 147 named controls, zero unnamed controls, visible
  focus, and no horizontal page overflow;
- exact packaged child `/api/doctor`, analysis stack, empty jobs, and clean
  listener teardown: pass;
- exact package backup/restore lifecycle: pass;
- copy-on-write package startup diagnostics for Python, pipeline, FFmpeg, and
  FFprobe: pass; and
- exact-package queued/running/interrupted/resumed/done visual matrix: pass.

## Open human and distribution gates

- Open this exact app in its native window and compare Grid, Detail, Library,
  Ingest, Deliver, and Handoff with a real pointer/trackpad.
- Confirm uncoached discovery of Grid/Detail, Trim & Color, current-event
  scope, and the Deliver/Handoff boundary.
- Run VoiceOver against the exact candidate.
- Sign, notarize, staple, and cold-install a descendant with identical product
  bytes before normal distribution.
- Complete the real-event maintainer workflow and a cold second-operator
  workflow without terminal intervention.

No browser screenshot or package-process test closes those gates.
