# Desktop shell and Ingest layout revision

Status: rebuilt exact native review candidate, 2026-07-28. This revision
responds to an operator-observed production-encounter finding. It is not an
operator approval of the revised candidate, a human accessibility receipt, or
a release-readiness claim.

## Authority and finding

Decision [0047](../../decisions/0047-desktop-shell-library-native-review-candidate.md)
continues to govern the shared shell and visual direction. Decision
[0044](../../decisions/0044-desktop-ingest-source-preparation.md) and the
[Desktop Ingest implementation contract](../content/desktop-ingest-implementation-contract.md)
continue to govern the Ingest task. This revision does not reopen either
composition or introduce a new visual direction.

During the packaged native encounter, the operator reported that:

- workflow-step numbers appeared superscripted relative to their labels;
- right-side toolbar controls did not share one height or alignment;
- the task header appeared to float separately from the work surface;
- the wide window left too much useful horizontal space idle; and
- alignment and wrapping were inconsistent inside the selected-source state.

Inspection confirmed each issue. A global Tauri-only `inline-flex` rule also
forced the source chooser's multi-line content into a competing horizontal row.
The selected-source state then repeated the large chooser even though the
chosen path and a compact **Choose…** action were already present.

## Revised composition

The revised candidate:

- aligns workflow numbers and labels on the same flex baseline;
- gives workflow, Library, scope, Keys, Settings, and Help controls a shared
  32-pixel toolbar rhythm;
- aligns the task header and work surface to the same left and right edges;
- lets Ingest use up to 1520 pixels while retaining bounded reading measures;
- keeps the source action vertical in the native app;
- removes the redundant large chooser after selection; and
- gives path, source-kind, consequence, and compact-state text explicit
  min-width, ellipsis, or wrap behavior according to their job.

The work surface is not stretched vertically merely to fill an empty window.
Ingest remains a finite preparation task, while its horizontal allocation now
scales with the available workspace.

## Exact revised candidate

The checkout was already dirty, so a commit does not identify this candidate.
These SHA-256 fingerprints bind the revised source and regression checks:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `074a458e6fb791f5ee7d211e93c99610f5bc19d42896ce98f3d03953237ee27a` |
| `pipeline/shell-v2.css` | `22ab94ca3fdcee0e1f89c8a73dea390ab03407665059f82cecad23bb17d12797` |
| `pipeline/ingest-v2.css` | `dd5eb60d7947b047d35bc950f2ae584ecd4a1ff6e9962559391399f99a6e1d9f` |
| `tests/test_desktop_ingest_contract.py` | `ce74936fa2ffb72820664b9d8b9d43d7a11266e06f940deed933da87212e2a9b` |
| `tests/capture_native_ingest_entry.cjs` | `5978607e06ade8b730720d48016f2e4f117430ba73f9b7ee48fb91391aeb08d9` |
| `tests/capture_desktop_ingest_production.cjs` | `8534b626f1ce61b2e0fa162aded01a472f02a6f339025113b30c55d989c18f13` |
| `tests/run_native_ingest_entry.py` | `a14d98e1c70f8c72913a472dd0185fab8bc2cb30f537cf1ae29b86ee401b112f` |
| `apps/shell/src-tauri/src/main.rs` | `3832520f279e3dcaf82f1ec7c87cf2b4b8a72f29cd6ae7c60ff66c33d30c975f` |

Release staging transforms `pipeline/app.html` as already documented by the
native candidate. The staged and bundled revision agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged and bundled transformed `app.html` | `b2d1ef87ca202e70eb6e173a40a597d52daf3446005dd59bedbb8e14722339bc` |
| Staged and bundled `shell-v2.css` | `22ab94ca3fdcee0e1f89c8a73dea390ab03407665059f82cecad23bb17d12797` |
| Staged and bundled `ingest-v2.css` | `dd5eb60d7947b047d35bc950f2ae584ecd4a1ff6e9962559391399f99a6e1d9f` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |

## Verification obtained

The following checks passed against the revised candidate:

| Check | Result | Bounded support |
| --- | --- | --- |
| `python3 tests/test_desktop_ingest_contract.py` | passed | Revised source and layout contracts |
| `python3 tests/run_native_ingest_entry.py` | passed | Native picker success and recovery; aligned shell geometry; consistent control height; selected-source state; 1440×900, 800×600, and 720×450 effective-width wrapping without horizontal overflow |
| `npx playwright test tests/smoke.spec.mjs --workers=1` | 13 passed | Integrated shell, Ingest, Review, Deliver, Handoff, Library, Activity, focus, and token paths |
| `cargo test --manifest-path apps/shell/src-tauri/Cargo.toml` | 4 passed | Native resources, minimum-window, and zoom-step contracts |
| `python3 tests/test_release_profile.py` | passed | Exact 41-file staged release and runtime |
| `npm run release:build` | passed | Unsigned macOS bundle contains the staged revision |

The 720×450 check is the established effective-width proxy for a 1440×900
surface at 200 percent content zoom. It is not an actual human inspection at
200 percent, and the automated text-bound checks are not an accessibility
receipt.

## Current boundary

The exact unsigned native app is open against a disposable test root for
operator inspection. The confirmed native folder-picker behavior is unchanged.
Production adoption of this revised encounter, human 800×600 and 200 percent
inspection, assistive-technology review, real-card transfer, signed
distribution, and release approval remain open.

## Subsequent Review-shell revision

The Ingest corrections and evidence in this record remain valid. The exact
whole-app candidate fingerprints above were subsequently superseded when the
operator's native Review encounter exposed duplicate shell ownership and a
repeated `FR` identity. The newer exact source, bundle identity, verification,
and still-open operator disposition are recorded in the
[Desktop Review shell consolidation](desktop-review-shell-consolidation-2026-07-28.md).
