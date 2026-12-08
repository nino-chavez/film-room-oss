# Filename-pattern repair — exact unsigned package receipt

Date: 2026-07-24

Product revision:
`0e1fa0a7a152e9cce8cd847e475ca498ceadf5bf`

Branch: `codex/film-room-filename-pattern-repair`

Artifact:
`apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

Evidence boundary: exact source, staged release, unsigned bundle, synthetic
MP4 fixtures, disposable app-data profiles, loopback child processes, and
browser captures. No native GUI was opened, no design partner's footage or
Application Support data was accessed, and this is not a signed-distribution or
human-workflow receipt.

## Field failure preserved

The separate beta field report records an older, exact-revision-unknown DMG
creating proxies for non-Sony filenames and then crashing on an empty scoring
corpus. That human failure remains historical evidence. It is not relabeled as
support for this candidate.

## Exact artifact

- unsigned executable SHA-256:
  `602e66dcdd6150e3acbe71109d8ee792472b9ad3439a35b803561a3464b1b2b2`
- release build manifest SHA-256:
  `d615fd9a3c56c0d2f372dc8dd6ae3fd28474243e001b05fb033822c3a5b1a773`
- bundled pipeline tree SHA-256:
  `f22bd10fe5e59d74f20e4e84115bdba8d712fa8af6a1793691616ee0d92e8727`
  (SHA-256 of the sorted relative-path/file-hash ledger)
- bundled `analyze.sh` SHA-256:
  `2cf8ad8ea6dc5d402faf44cb89bed178ef64714540fee4951408164a4a096d06`
- bundled `filmroom.py` SHA-256:
  `e2f652a468b254793b3dd7ec655ce7947c2baecf3a7144291488d218573190a6`
- bundled `extract/proxies.sh` SHA-256:
  `96bd63a2fc8b42b75218848aca207ebd16a36e675afe8a42b26c3afa41399997`
- bundled `extract/score.py` SHA-256:
  `0feddee68ca5a23a224716b9b271b913aeb62beb24d4599e4c0fb084338c3499`
- source and bundled analysis, selector, and scorer bytes compared equal.
- bundle verifier passed the exact 34-file release profile and pinned runtime.
- the bundle is intentionally unsigned at this boundary. Signing,
  notarization, stapling, Gatekeeper, and DMG replacement remain separate.

## Filename and recovery proof

`tests/test_filename_pattern_analysis.py --package` used synthetic
Pixel-shaped, attachment-export-shaped, and numeric MP4 filenames. It proved:

- saved/direct patterns select direct-child MP4 files without a `C*` override;
- overlapping patterns deduplicate and path-traversing patterns fail;
- arbitrary selected names become proxies in the exact bundle;
- an empty score corpus writes valid `[]` rather than calling `min([])`;
- those selected clips enter the exact bundled database as unranked, bare
  Review items; and
- every feature, track, detector, and thumbnail stage uses the app-owned event
  proxy set without a camera-brand prefix.

The final package regression also invoked the installed
`Contents/Resources/pipeline/analyze.sh` directly with no `FILMROOM_*`
environment variables and a disposable `HOME`. The bundled Python, FFmpeg,
real YOLO feature stage, empty-score path, database ingest, thumbnail creation,
tracking, detector output, and stats all completed for all three filenames.
The resulting `filmroom.db` was in the same Application Support root the
desktop shell opens.

That full rehearsal preserved two disproven intermediate candidates:

- `121f8b1` reached the new zero-score result but macOS Bash 3.2 rejected an
  optional empty database-argument array before ingest; and
- `98ac1f2` completed the stages but defaulted direct-command data one
  directory below the desktop library.

Exact `0e1fa0a` replaces both boundaries. Neither failed candidate is a
distribution artifact or evidence of a completed human workflow.

Existing app-owned proxies remain reusable and source MP4s remain external and
untouched. The affected operator should install a signed descendant with
identical product bytes, confirm Settings uses `*.MP4, *.mp4` or narrower
matching patterns, and rerun **Analyze footage** from the app.

## Broader verification

- release profile and first-run activation: pass
- operator-config onboarding and recovery: pass
- analysis guidance and native editor contracts: pass
- editing-window/interchange golden contract: pass
- rendered-data/CSP and runtime-path contracts: pass
- dynamic queued/running/done/interrupted/resumed package matrix: pass
- packaged `/api/doctor`, analysis-stack probe, empty jobs, and listener
  teardown: pass
- exact package backup/restore and startup-resource diagnostics: pass
- FFmpeg corresponding-source, vendor runtime, Rust format, and four Rust unit
  tests: pass
- current first-run and Setup recovery browser captures: pass
- visual manifest hashes and historical/current lineage: pass
- launch-information gate: still blocked only on the maintainer-designated
  support contact and schedule.

## Open human and distribution gates

- Sign/notarize/staple the replacement app/DMG before sharing it as a normal
  install.
- Replace or retire every older download that implies non-Sony support.
- Have the affected friend rerun the same event through playable Review, make
  at least one decision, and create one intended output without terminal
  intervention.
- Preserve separate VoiceOver, clean-account install, and cold second-operator
  receipts.
