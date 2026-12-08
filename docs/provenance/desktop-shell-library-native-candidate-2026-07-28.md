# Desktop shell and Library native review candidate

Status: built, bundle-verified, and open for operator review on 2026-07-28.
This record is implementation and native mechanical evidence. It is not an
operator production approval, a human native-feel or accessibility receipt, a
signed distribution artifact, or a release-readiness claim.

## Authority and bounded scope

The candidate implements the exact Desktop shell and Desktop Library designs
approved for a native review candidate in Decision
[0047](../../decisions/0047-desktop-shell-library-native-review-candidate.md).
It composes the existing real Ingest, Review, Deliver, Handoff, Activity,
Settings, and Help behavior behind the approved shared shell.

The change covers:

- four ordered workflow destinations: Ingest, Review, Deliver, and Handoff;
- Library as a separate all-events reference workspace;
- the graphite, restrained-amber, native-type visual roles;
- working-event scope and exceptional-scope labels;
- labelled Keys, Settings, Help, and ambient Activity access;
- Library search, facets, aspect-aware results, read-only preview, saved
  searches, missing-media state, and explicit **Open in Review** consequence;
  and
- staged and bundled delivery of the shared shell and current workflow assets.

It does not adopt the unapproved Activity, Settings, or Help prototype
interiors, implement the approved Handoff redesign, rename the saved-selection
storage/API substrate, or change source, decision, adjustment, job, output, or
configuration persistence.

## Exact implementation candidate

The checkout contained earlier operator work before this implementation, so a
commit does not identify the candidate. These SHA-256 fingerprints bind its
primary source and shell contracts:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `074a458e6fb791f5ee7d211e93c99610f5bc19d42896ce98f3d03953237ee27a` |
| `pipeline/shell-v2.css` | `2eba83c58140247f7dc2e995c9b627bb8fdd1cc2b5750c4fccd1e30feaf5cff0` |
| `pipeline/serve.py` | `4baaad4bd440c02e353407e8e9848093b2e301762b2848c4249e8a7a3d3596e6` |
| `packages/design-tokens/tokens.json` | `48632708e9cf4660473fcb29677078eccc46f9e0427a8de6d53cd82addb4aa46` |
| `packages/design-tokens/css/desktop.css` | `21a7f8670b8f4c18bb7816d89eb35d6632a6f74954ce30b587e26b94810a6731` |
| `apps/shell/release-profile.yml` | `9133d0a7397666fbe1a19e3b64b266d828f41d44a70cf68e54f6885b199078b8` |
| `apps/shell/src-tauri/src/main.rs` | `3832520f279e3dcaf82f1ec7c87cf2b4b8a72f29cd6ae7c60ff66c33d30c975f` |
| `apps/shell/src-tauri/tauri.conf.json` | `7ac801cca7c114a600da1c256db9b258b26069c6214c11ac64fa7e02fb692119` |
| `tests/smoke.spec.mjs` | `d84db2820efd050438a245254f3c3d926f5e31612191ac4673d4fc2cafa33254` |

Release staging intentionally transforms `pipeline/app.html` by removing
pilot-only blocks and setting the release-profile switch. The staged and
bundled bytes agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged transformed `app.html` | `b2d1ef87ca202e70eb6e173a40a597d52daf3446005dd59bedbb8e14722339bc` |
| Bundled transformed `app.html` | `b2d1ef87ca202e70eb6e173a40a597d52daf3446005dd59bedbb8e14722339bc` |
| Staged and bundled `shell-v2.css` | `2eba83c58140247f7dc2e995c9b627bb8fdd1cc2b5750c4fccd1e30feaf5cff0` |
| Staged and bundled `tokens/desktop.css` | `21a7f8670b8f4c18bb7816d89eb35d6632a6f74954ce30b587e26b94810a6731` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |
| Release build manifest | `81369229dbc10c5bcfa01942eae4ab42f3bad27d198258b178f8b40519a32752` |

## Verification obtained

The following checks passed on 2026-07-28:

| Check | Result | Bounded support |
| --- | --- | --- |
| `npx playwright test tests/smoke.spec.mjs --workers=1` | 13 passed | Integrated Ingest, Review, Deliver, Handoff, Library, Activity, event scope, focus, and token paths |
| Focused shell/Library Playwright run | 3 passed | Shell hierarchy, read-only Library selection, preview, filtering, saving, and reapplying a search |
| `python3 tests/test_release_profile.py` | release profile and runtime passed | Exact 41-file stage, six allowed jobs, and staged runtime |
| `cargo test --manifest-path apps/shell/src-tauri/Cargo.toml` | 4 passed | Native resource, minimum-window, and zoom-step contracts |
| Desktop Review, Ingest, Deliver, and IA contract scripts | passed | Existing workflow and persistence boundaries remain present |
| `npm run release:build` | bundle verification passed | Unsigned macOS `.app` contains the exact transformed 41-file pipeline and pinned sidecars |
| `git diff --check` | passed | Patch whitespace integrity |

`tests/test_visual_system.py` passed its current source contracts and release
stage, then correctly failed the historical visual-evidence binding: 53 old
artifact hashes and three old revision receipts do not describe this
candidate. Those screenshots and receipts remain historical evidence and must
be recaptured for this exact revision before they can support a new visual
bundle. Their manifest was not re-hashed or rewritten to imply an encounter
that did not happen.

## Native review encounter

The exact unsigned `Film Room.app` was launched against a disposable test root
under the system temporary directory. The isolated database contains 99
portrait clips in `Native Editor Audit` plus one clip in `Second Event`.
Existing operator data, configuration, decisions, rationale, trims,
corrections, jobs, and outputs are not referenced by this run.

The native macOS accessibility surface confirmed that:

- the app opened the real Ingest workspace with an enabled native folder
  chooser and ready local preparation setup;
- Review changed the working event to `Native Editor Audit`;
- the populated Review board showed 2 of 99 reviewed and selected the next
  undecided portrait clip;
- playback, Inspect, Keep, Highlight, Reject, rationale, event progress,
  grouping, order, and keyboard-reference controls were present; and
- the packaged app remained open on Review for operator inspection.

The exact native dimension receipt is
[`receipts/desktop-shell-library-native-window-dimensions-2026-07-28.json`](receipts/desktop-shell-library-native-window-dimensions-2026-07-28.json).
It records a 2.0 macOS scale factor and an observed 1800×1064 logical window.
It is dimension evidence only, not proof of layout quality, comprehension,
native feel, zoom behavior, or accessibility.

## Remaining gates

The operator must inspect and dispose this exact native candidate. Open gates
remain:

1. production adoption of the shared shell and Library;
2. the exact production Ingest and Deliver encounters;
3. separate dispositions for the Activity, Settings, and Help interiors;
4. a normative Handoff implementation contract and authorization;
5. human review at 800×600 and 200 percent zoom;
6. assistive-technology and other accessibility encounters; and
7. signed distribution, cold install, lifecycle, and release readiness.

No mechanical, agent, synthetic, or bundled-app result closes those human or
release gates.

## Post-encounter revision

The operator's first packaged encounter exposed shell and Ingest spacing,
control-alignment, task-header, and wrapping defects in this exact candidate.
The original fingerprints above remain the historical identity of that first
encounter. The corrected, rebuilt candidate and its still-open disposition are
recorded separately in the
[Desktop shell and Ingest layout revision](desktop-shell-ingest-layout-revision-2026-07-28.md).
