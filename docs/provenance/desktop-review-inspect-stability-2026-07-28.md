# Desktop Review Inspect interaction stability

Status: rebuilt exact native candidate, 2026-07-28. This record responds to the
operator-requested audit and correction of the detailed Review workspace. It
is implementation and agent-inspection evidence, not operator approval of this
revision, a comprehensive accessibility receipt, signed distribution, or
release readiness.

## Authority and observed problems

Decision
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md),
the
[Desktop Review implementation contract](../content/desktop-review-implementation-contract.md),
and the operator-approved in-shell Inspect composition remain authoritative.
The preceding
[Review selection-stability revision](desktop-review-selection-scroll-stability-2026-07-28.md)
fixed movement in the primary Review board. A separate Inspect audit then
found five residual implementation defects:

1. At 800×600 and a 720×450 effective 200-percent viewport, the portrait frame
   consumed the workspace height and left the timeline or transport below the
   visible region.
2. The timecode shared the transport row and was ellipsized by the five
   playback controls.
3. Previous and Next replaced all seven Nearby nodes even when six clips
   overlapped the prior window.
4. Escape rebuilt the hidden Review grid before returning to it, reintroducing
   avoidable poster repaint and scroll-anchor risk.
5. Opening Trim & Color called `scrollIntoView`, moving the Clip Work panel
   away from the operator's current context.

Portrait-to-portrait clip movement did not change the measured outer shell,
header, workspace, media, or Clip Work rectangles. The correction therefore
preserves that approved composition instead of replacing it.

## Bounded correction

The rebuilt candidate:

- separates compact media height from the width needed by timeline and
  transport controls, keeping a usable portrait frame plus timeline, complete
  timecode, and transport visible at 800×600 and 720×450;
- gives the complete current-time and duration readout its own unsqueezed row;
- reconciles Nearby buttons by clip label, preserving overlapping DOM nodes
  while updating their current state and order;
- records clips touched during Inspect and synchronizes only their mounted
  Review-card details, rationale, and decisions on Escape, without rebuilding
  cards or posters;
- preserves the Review-pane scroll position and returns focus to the selected
  mounted card; and
- opens Trim & Color in place without automatically scrolling Clip Work or
  moving the media workspace.

No source, decision, rationale, adjustment, output, event, job, configuration,
or schema contract changed.

## Exact revised candidate

The checkout was already dirty, so a commit does not identify this candidate.
These SHA-256 fingerprints bind the corrected source, contract, and regression
checks:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `110e8e13d13048f749e67e36952992a63107362e65e88d19dcafb75f03ebfacc` |
| `pipeline/review-v2.css` | `bf0b14bb2c87728365fa8dc2e03e62f23ae0bbbb44479f712d022f9e9702e214` |
| `docs/content/desktop-review-implementation-contract.md` | `be42dad96fa4fd48738c4859821b454ae0f2b0524998708d7fcc2827c61e4b73` |
| `tests/capture_native_editor_workspace.cjs` | `49e05fbcec1053ceebc05dea0bce5a063d7e62df1e4ccaa3b1a574d9fa776ad2` |
| `tests/test_native_editor_contract.py` | `c35dfd772036ddaffdc4fbbaa077371f663732afda3a55a0894a3dc9e50dbed4` |

Release staging transforms `pipeline/app.html`. The staged and bundled
resources agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged and bundled transformed `app.html` | `c1adb4cdd82ce0c8ee882aaeb39b119d28136b4c8f712b6275204a5bfc126aea` |
| Staged and bundled `review-v2.css` | `bf0b14bb2c87728365fa8dc2e03e62f23ae0bbbb44479f712d022f9e9702e214` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |

## Verification obtained

| Check | Result | Bounded support |
| --- | --- | --- |
| `python3 tests/run_native_editor_workspace.py` | passed | Complete Review and Inspect loop; clip movement preserves measured Inspect geometry and overlapping Nearby nodes; Escape preserves mounted Review card and poster; complete timecode fits; Trim & Color preserves Clip Work scroll; media, timeline, timecode, and transport remain visible at 800×600 and 720×450 |
| `python3 tests/test_native_editor_contract.py` | passed | Keyed Nearby reconciliation, no Review rebuild on Inspect close, no disclosure `scrollIntoView`, and compact/timecode source contracts |
| `python3 -m pytest -q tests` | 38 passed | Full scoped Python contract suite |
| `cargo test --manifest-path apps/shell/src-tauri/Cargo.toml` | 4 passed | Native resources and exact zoom bounds |
| `npm run release:build` | passed | Unsigned macOS app rebuilt; bundle verifier found the exact 41 staged pipeline files |
| `git diff --check` | passed | Patch whitespace integrity |
| Native Tauri encounter | inspected | Next changed `EDITOR-002` to `EDITOR-003` without moving the shell, Inspect columns, media, timeline, transport, or Clip Work; full timecode stayed visible; Trim & Color opened in place with current clip and decisions still at the top; Review returned to the selected card and Inspect reopened |

Native screenshots from the isolated encounter:

- `/var/folders/qm/r8v65ln91bv8_pl0c3x3pwnc0000gn/T/com.openai.sky.CUAService/Film Room Screenshot 2026-07-28 at 12.00.32 PM.jpeg`
- `/var/folders/qm/r8v65ln91bv8_pl0c3x3pwnc0000gn/T/com.openai.sky.CUAService/Film Room Screenshot 2026-07-28 at 12.00.50 PM.jpeg`
- `/var/folders/qm/r8v65ln91bv8_pl0c3x3pwnc0000gn/T/com.openai.sky.CUAService/Film Room Screenshot 2026-07-28 at 12.00.59 PM.jpeg`
- `/var/folders/qm/r8v65ln91bv8_pl0c3x3pwnc0000gn/T/com.openai.sky.CUAService/Film Room Screenshot 2026-07-28 at 12.01.11 PM.jpeg`
- `/var/folders/qm/r8v65ln91bv8_pl0c3x3pwnc0000gn/T/com.openai.sky.CUAService/Film Room Screenshot 2026-07-28 at 12.01.29 PM.jpeg`

The native encounter used the disposable `Native Editor Audit` test library.
No editorial decision, rationale, trim, correction, or source file was
changed.

## Remaining boundary

Operator disposition of this exact revision, human inspection at 800×600 and
200 percent zoom, a comprehensive native accessibility encounter,
representative real-media review, signed distribution, and release approval
remain open.

## Subsequent integrated candidate

The [Desktop integrated unsigned candidate](desktop-integrated-unsigned-candidate-2026-07-28.md)
now records the current whole-app source, release-stage, app, and DMG identity.
The hashes above remain the historical identity of the candidate inspected
here. The observed finding, bounded correction, negative evidence, and
regression requirements remain active; this link changes artifact currentness
only and grants no new operator, accessibility, real-media/editor,
distribution, or release approval.
