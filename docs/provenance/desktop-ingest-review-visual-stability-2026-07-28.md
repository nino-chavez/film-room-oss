# Desktop Ingest and Review visual-stability revision

Status: rebuilt exact native review candidate, 2026-07-28. This revision
responds to operator-observed defects after approval of the preceding in-shell
Inspect candidate. It is not operator approval of this rebuilt candidate, a
native accessibility receipt, signed distribution, or a release-readiness
claim.

## Authority and findings

Decision
[0044](../../decisions/0044-desktop-ingest-source-preparation.md) and the
[Desktop Ingest implementation contract](../content/desktop-ingest-implementation-contract.md)
continue to govern Add footage. Decision
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md) and
the
[Desktop Review implementation contract](../content/desktop-review-implementation-contract.md)
continue to govern the direct Review loop.

After approving the exact
[in-shell Inspect revision](desktop-review-in-shell-inspect-2026-07-28.md),
the operator reported:

- Ingest retained a document-style page header inconsistent with the compact
  operational hierarchy of the integrated desktop workspaces; and
- selecting a Review card replaced its representative poster with a different
  decoded video frame and changed the size or spacing inside the card.

After inspecting the first compact-header correction, the operator clarified
that the task header's band must expand across the page like the other
workspaces. Only its inner content should share the preparation surface's
bounded width. The first correction incorrectly constrained the entire band to
that width.

Inspection confirmed both defects. Review mounted an image while unselected
but replaced it with a video on selection. The selected rationale input also
made its row one pixel taller. The selection border itself was not the source
of the measured movement, but the revised treatment is explicitly paint-only
so it cannot participate in geometry.

## Bounded correction

The rebuilt candidate:

- converts Ingest to the shared full-width compact task band: current task and
  event, immediate instruction, and next consequence;
- keeps the band background and divider full width beneath the global shell
  while aligning its bounded inner grid to the preparation surface;
- removes the old document-style header allocation without changing source,
  event, transfer, preparation, recovery, or Review-entry behavior;
- reduces accidental selector specificity in the shared shell so screen-owned
  compact spacing can apply predictably;
- keeps the same representative poster mounted before and after Review
  selection;
- keeps live video behind that poster until the operator explicitly plays or
  shuttles;
- fixes rationale and keyboard-hint box geometry so card, media, metadata,
  rationale, and action dimensions remain identical across selection;
- renders the amber selection treatment as an inset paint effect; and
- collapses simultaneous poster and proxy failures to one named missing-media
  state.

## Exact revised candidate

The checkout was already dirty, so a commit does not identify this candidate.
These SHA-256 fingerprints bind the revised source, contracts, and regression
checks:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `4fa31902e5573000600527d2f7e7a2c72b2b0738b12e7d47d53d720727003735` |
| `pipeline/shell-v2.css` | `e8a2e957b6284e72e1fa893f71b2132f48fb346e2ecda40dd3c6e40644c426c5` |
| `pipeline/ingest-v2.css` | `62f1531d938cdaf37100cd1625dd31cf1c6d0cf12bf032151d1617fc89cdc7c6` |
| `pipeline/review-v2.css` | `c56b0229e92b9cc6886f5bb6488b2681c0772f843fc88e1c1e8a659a9f9e6e9e` |
| `docs/content/desktop-ingest-implementation-contract.md` | `2ca245feb040aad9a12ea733afc8853ed0fcd79ac1414a19f8286d6392acd73b` |
| `docs/content/desktop-review-implementation-contract.md` | `3cd5e6a70b623ba4b1d3a87e44a1f51a06b2c242bac281a2f9c9037e9afc485b` |
| `tests/capture_native_ingest_entry.cjs` | `44c4e284c3449f0940df6bc815d041482cbc5410631b1397cb8a25d5b0d91925` |
| `tests/capture_desktop_ingest_production.cjs` | `940530c50e715d83801bd6cd3ce0aa490fd3f24fe97327bf8ebcf8bb06e89ae8` |
| `tests/capture_native_editor_workspace.cjs` | `6ff4770c8cab902282f20b12ea549943570eb4f8ab9ca80bace542c5ff1de5dc` |
| `tests/test_desktop_ingest_contract.py` | `7c245354046dd8ec37f66c6776bd14dfa1f81180ddd7eb4c9241607873ca5e09` |
| `tests/test_native_editor_contract.py` | `21a8b07e5eda66d9756a82f39b338b68587ea9061c0b1b2cd358a602908fb216` |
| `tests/smoke.spec.mjs` | `9a4de4a00a3bc095b216c3a17bc16bc8c3f8eed01e95ae25b93724369198326d` |

Release staging transforms `pipeline/app.html`. The staged and bundled
revision agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged and bundled transformed `app.html` | `02c05e8fc81017891225954d6824a10c17f02eef39a0b8591cf00e43e2094750` |
| Staged and bundled `shell-v2.css` | `e8a2e957b6284e72e1fa893f71b2132f48fb346e2ecda40dd3c6e40644c426c5` |
| Staged and bundled `ingest-v2.css` | `62f1531d938cdaf37100cd1625dd31cf1c6d0cf12bf032151d1617fc89cdc7c6` |
| Staged and bundled `review-v2.css` | `c56b0229e92b9cc6886f5bb6488b2681c0772f843fc88e1c1e8a659a9f9e6e9e` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |

## Verification obtained

| Check | Result | Bounded support |
| --- | --- | --- |
| `python3 tests/run_native_ingest_entry.py` | passed | Native picker success and recovery; full-width task band with surface-aligned inner grid; source/event behavior; 1440×900, 800×600, and 720×450 containment |
| `python3 tests/run_native_editor_workspace.py` | passed | Poster identity across selection; zero subpixel geometry change in card, media, metadata, rationale, and actions; explicit playback handoff; single missing-media state; full Review and Inspect loop |
| `python3 tests/test_desktop_ingest_contract.py` | passed | Source safety, copy verification, and full-width-band source contract |
| `python3 tests/test_native_editor_contract.py` | passed | Review substrate, persistence, poster/playback separation, and paint-only selection contract |
| `python3 -m pytest tests/test_ia_implementation.py tests/test_desktop_review_contract.py -q` | 11 passed | Current IA, Review substrate, append-only Undecided, and shell/Inspect separation |
| `npx playwright test tests/smoke.spec.mjs --workers=1` | 13 passed | Integrated shell and workflow destinations after the cascade correction |
| `python3 tests/test_release_profile.py` | passed | Exact 41-file staged release and runtime |
| `cargo test --manifest-path apps/shell/src-tauri/Cargo.toml` | 4 passed | Native resource, minimum-window, and zoom contracts |
| `npm run release:build` | passed | Unsigned macOS bundle contains the exact staged revision |
| JavaScript parse and `git diff --check` | passed | Basic source and patch integrity |

The 720×450 check remains the established effective-width proxy for a
1440×900 surface at 200 percent content zoom. It is not a human 200 percent
inspection.

## Native encounter boundary

The rebuilt unsigned app launched against the isolated 99-clip portrait
fixture and remains open for operator inspection. The agent inspected the
native window through the macOS accessibility and screenshot runtime: the task
band and divider spanned the workspace beneath the global shell, and the
band's inner content aligned with the bounded preparation surface. This is an
agent observation, not operator approval, a VoiceOver encounter, or a formal
accessibility receipt. The deterministic packaged-browser encounters passed,
and no real or fixture editorial decision was changed during this revision.

Operator disposition of this exact candidate, human 800×600 and 200 percent
inspection, the previously recorded native accessibility-tree limitation,
signed distribution, cold-install evidence, and release approval remain open.

## Subsequent integrated candidate

The [Desktop integrated unsigned candidate](desktop-integrated-unsigned-candidate-2026-07-28.md)
now records the current whole-app source, release-stage, app, and DMG identity.
The hashes above remain the historical identity of the candidate inspected
here. The observed finding, bounded correction, negative evidence, and
regression requirements remain active; this link changes artifact currentness
only and grants no new operator, accessibility, real-media/editor,
distribution, or release approval.
