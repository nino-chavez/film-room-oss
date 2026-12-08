# Desktop analysis-feedback implementation evidence

Status: mechanically implemented and verified with generated data on macOS,
2026-08-02, under Decision
[0058](../../decisions/0058-local-analysis-feedback-production-contract.md).

This record proves a bounded local feedback and package-recovery mechanism. It
does not prove that a report is correct, create ground truth, approve a human
annotation, establish model quality, authorize training import, transfer data,
prove Windows-native behavior, sign or notarize an application, publish new
beta bytes, or establish release readiness.

## What was implemented

Desktop Review now places **Analysis feedback** after **Why this clip is here**
without changing Review decisions, rationale, trims, color, playback, or clip
selection. The optional local-only entry supports:

- order feedback for the currently visible ungrouped **Suggested** order;
- an exact-frame, category-level observation problem report; and
- an explicit local ZIP containing selected pending correction candidates.

Order feedback stores the event membership, ranking values and provenance,
derank tags, Highlight state, comparator, UTF-8-byte label tie-break, exact
ordered clip IDs, displayed labels, and one-based position. The browser sends
what it displayed. The server independently reconstructs the same snapshot and
fails closed if the order or position changed.

An exact-frame report stores the re-decoded PNG bytes inside the same SQLite
transaction as the clip, source time, decoded frame index and time, dimensions,
source/frame hashes, event-local clip identity, complete analysis identity,
selected category-level problem values, note, request hash, and idempotent
attempt UUID. It never fabricates detector boxes or pose geometry. The allowed
problem values remain `person-missed`, `volleyball-missed-or-misplaced`, and
`pose-not-usable`.

New analysis identities bind the feature engine name, semantic version and
source hash; model roles, filenames and hashes; original-source and analyzed-
proxy hashes; clip bounds; proxy-generation contract; Python, NumPy and
PyTorch runtime versions; device; and sampling values. Existing observations
without that identity remain unavailable for frame reports. Re-running current
analysis cannot silently attach a new identity to existing feature or event
observations.

Schema version 6 keeps these records separate from Review and analysis:

- `analysis_identities`;
- `analysis_order_feedback`;
- `analysis_corrections`;
- `analysis_feedback_package_intents`;
- `analysis_feedback_packages`; and
- `analysis_feedback_package_items`.

The package contains only `corrections.json`, exact PNG stills, and
`manifest.json`. It excludes source video, Review decisions and rationale,
order feedback, unrelated media, validation or locked-test data, and any
automatic transfer. Creation marks included candidates as locally packaged;
it does not share or import them.

## Exact source candidate

The base Git revision alone does not identify the verified working-tree
candidate. Base revision: `b4ab5d0d3d238d88778d7d55011e344e1a2ea2a1`. The following SHA-256
fingerprints identify the material implementation, authority, and proof files
that were verified:

| File | SHA-256 |
| --- | --- |
| `apps/shell/release-profile.yml` | `d4cf273c93ef37ff8e42edd9c80376bb25cba65b48c2eeed3efa6efdf7ba3bf4` |
| `decisions/0058-local-analysis-feedback-production-contract.md` | `9b0f582ef5825280321783eadf323f8406fbaee65e1bd7333f91e4cf02ba0260` |
| `docs/content/desktop-analysis-feedback-implementation-contract.md` | `4d4f4dcc51273e2609e2a3fcc5bf81a94b428c4cb637af776488cf048883b9e2` |
| `pipeline/analysis_feedback.py` | `9de28d48cfd5e9d06b1fc844fe74107ab98b4678da50230e7608b5fdb5d26a40` |
| `pipeline/app.html` | `ca9343fdcc5d421db9cea49d83a5284aabdb5c34bd2bbcd538f7fdd955deb442` |
| `pipeline/review-v2.css` | `c1f0e1909d4c2dc69192da4294e9b239dc38dabe67a8977a3c9809ac3204b773` |
| `pipeline/schema.sql` | `58ffe35afbc24251e57d2f20d5243d508f83c0f7cac945915e65dea8d4fb1d68` |
| `pipeline/serve.py` | `30c6a7e9eba2f1bc49b634eb14a66496d07a9695ff4ccce41b2304de1f3366df` |
| `pipeline/filmroom.py` | `075a931aab1030127326a89ecd38dfeb47f0094ccd611f7ed9d8ba810ab653b6` |
| `pipeline/lifecycle.py` | `f4b74b41046eeb0252f1dbbd0c8aac2852f1ac0250e8414b39aa6bb8749b703b` |
| `pipeline/extract/features.py` | `363bd7787e36a32602674d88f9646f37aa3d4f9ca34fcde0ce86ccab5e47bb7d` |
| `pipeline/extract/score.py` | `49b258461119ed9dd6843e9d368d9a98f229c84b22f3a27167da4926bc61ebe4` |
| `tests/test_analysis_feedback.py` | `e25ef493ae99301802aad487ea48e9f48a7ef2f929a83a0008dca6973874bc6d` |
| `tests/capture_native_editor_workspace.cjs` | `5511a77f4ced66776c1632aa6801fbd60b8346765023c8b78aed49102921e774` |
| `tests/run_native_editor_workspace.py` | `347f1540a65acd07a71798ce5d71559dd2ab612ef117834e5386db16586072bd` |

## Fresh-process and no-overwrite recovery proof

All inputs in this section were generated test fixtures. No private footage,
operator analysis, human annotations, calibration records, or locked-test data
were read or changed.

| Scenario | Mechanical result |
| --- | --- |
| Uninterrupted versus split run | Two databases copied from the same generated seed used the same correction attempt, durable package request, selection, and timestamp. One fresh process completed normally. A second fresh process published the ZIP and called `os._exit(87)` before recording package membership. A third process, with a different PID and newly submitted UI UUID, reused the durable request and completed recovery. The normal and resumed ZIP bytes, whole-package SHA-256, and manifest SHA-256 were equal. |
| Crash residue | The killed process left one final ZIP and one hidden pending hard link to the same inode. Recovery accepted only the independently reconstructed canonical bytes, removed only that verified same-inode pending link, and left one intent, one package row, one membership row, one final ZIP, and no pending link. |
| Simultaneous fresh processes | Two processes began with different request UUIDs and crossed a shared gate together. SQLite `BEGIN IMMEDIATE` serialization made both converge on one retained request, path, hash, ZIP, intent, package row, and membership row, with no pending link. |
| Existing conflicting destination | Publication used an exclusive pending file, file `fsync`, atomic hard-link creation, and directory `fsync`. A pre-existing final path with different bytes was refused and preserved; no package row was recorded. |
| Self-declared forged ZIP | The test added a video member, rewrote the manifest to declare it, and supplied a complete internally correct member inventory with byte counts and SHA-256 values. Recovery ignored those self-declarations, reconstructed the expected ZIP from SQLite, rejected the whole-file mismatch, preserved the forged bytes, recorded no package or membership row, and left the correction ready. |
| Save and retry | Generated frame-save failure wrote no correction. An exact retry retained one attempt UUID and created one row. Reusing the UUID for changed content was refused. Stale preview hashes were also refused. |

These results support recovery claims only for this local generated-data package
contract on the current host. They are not a hardware-failure durability test,
a Windows-native result, or evidence that the saved candidate is useful.

## Generated Review encounter

The staged Review encounter exercised a populated clip with an existing Keep
decision, rationale, review bounds, trim/color values, and playhead. It proved:

- order, frame-report, and package dialogs fit at 800×600 and 720×450;
- pending, failure, retry, and success states keep the same attempt/request UUID;
- success regions announce status and receive programmatic heading focus;
- exact-frame loading exposes busy state;
- the package preflight shows full frame and analysis hashes;
- order feedback is disabled outside ungrouped Suggested order; and
- every feedback and package path preserves the existing Review decision,
  rationale, bounds, adjustments, selected clip, and playhead.

This is generated browser evidence. It is not a human usability,
keyboard-only, assistive-technology, or native-Windows encounter.

## Packaged macOS candidate

`npm run release:build` staged and verified the declared pipeline inside an
unsigned local macOS application. It did not produce or publish a new DMG.

| Artifact | Exact result |
| --- | --- |
| Release-stage pipeline | 45 files, 13,970,908 bytes; tree SHA-256 `a391d4e839008ce9732ba28cbab075cab736d7137183f9f16d37ac329f2e0095` |
| Bundled pipeline | Byte-for-byte equal to release stage; same 45 files, bytes, and tree SHA-256 |
| Unsigned app tree | 28,166 files, 1,289,112,515 bytes; tree SHA-256 `a2d6762e205ce7080ae23fb2e2f5d9de98cd02102726acbe40e237d316061ae3` |
| Release build manifest | Source and bundled SHA-256 `5cbe30b47cf81d0f0394dbdc02f23bcf50eca049f3fd7d01645076ddc2e4cf16` |
| Native executable | 11,241,168 bytes; SHA-256 `23f3b82ae38bc6df071d186d384674edfdee8a6671279612d59035a75ef8bf33` |
| Bundled `analysis_feedback.py` | SHA-256 `9de28d48cfd5e9d06b1fc844fe74107ab98b4678da50230e7608b5fdb5d26a40` |
| Bundled transformed `app.html` | SHA-256 `5c6ff2e0b853d659196f4095c7b8bd5d2782d706748d9a3c417988cf13d75e59` |

The source and bundled `app.html` hashes differ only because the declared
release-profile transform removes pilot blocks and enables release behavior.
The native executable hash is unchanged; this candidate changes packaged
Python, HTML, CSS, schema, and test-governed resources.

## Mechanical verification

| Command | Result |
| --- | --- |
| `python3 -m pytest tests/test_analysis_feedback.py -q` | PASS — 14 tests |
| `python3 tests/run_native_editor_workspace.py` | PASS — schema-6 generated browser encounter and schema-4 recovery copy |
| `npm run vision:v2:check` | PASS |
| `bash scripts/release-check.sh contracts` | PASS — 67 test files, 14 pytest-collectible files, 0 orphaned; all 18 gates dispatched |
| `npm run typecheck` | PASS — 0 hints |
| `npm run build` | PASS |
| `npm run copy:check` | PASS — 7 rendered files, 0 findings |
| `npm run launch:contract` | PASS — 10 lifecycle states owned and gated |
| `python3 tests/test_windows_port_contract.py` | PASS — structural contract only; native Windows encounter remains open |
| `npm run release:stage` | PASS — 45 files, 7 core jobs |
| `npm run release:build` | PASS — 45 bundled pipeline files |
| `cargo test --manifest-path apps/shell/src-tauri/Cargo.toml` | PASS — 4 tests |
| `git diff --check` | PASS |

Two independent read-only audits returned GO after the final fixes. One checked
that no private or production data, authorization scope, secret, public beta
artifact, approved desktop work, or archived Vision provenance was mutated.
The other challenged the recovery claims and required the internally
self-consistent forged-ZIP test before accepting them.

## Open gates

This implementation makes incremental operator feedback mechanically possible;
it does not convert ordinary app use into approved training data. A later
authorized process must still review candidates, create or verify any geometry,
record human provenance, and explicitly approve training import.

Human calibration, representative-data evaluation, model usefulness and
selection, production analysis cutover, remote submission/transfer, privacy and
retention policy for any future collection service, native Windows execution
and recovery, signed and notarized distribution, new beta-artifact publication,
support, compatibility, and release approval all remain open.
