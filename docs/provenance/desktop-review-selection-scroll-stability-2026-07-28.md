# Desktop Review selection and scroll stability

Status: rebuilt exact native candidate, 2026-07-28. This record responds to an
operator-observed residual jump while moving between clips in the Review grid.
It is not operator approval of this correction, a comprehensive native
accessibility receipt, signed distribution, or release readiness.

## Authority and observed problem

Decision
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md),
the
[Desktop Review implementation contract](../content/desktop-review-implementation-contract.md),
and the approved direct Review-board composition remain authoritative. The
preceding
[visual-stability revision](desktop-ingest-review-visual-stability-2026-07-28.md)
correctly preserved poster identity and card dimensions. The operator then
reported a smaller remaining screen jump during keyboard selection movement.

Inspection found a separate cause. Every selection change still replaced the
entire Review grid with new DOM nodes and then called browser
`scrollIntoView`. Although the replacement card dimensions were equal, native
WebKit could re-anchor the scroll area and repaint every poster during the
rebuild. The effect was therefore not caused by the amber selection border or
by a remaining dimension change.

## Bounded correction

The rebuilt candidate:

- leaves the Review grid and every unaffected card mounted while selection
  moves;
- keeps the departing and arriving card nodes and posters mounted, changing
  only their selection-dependent video, transport, Inspect, rationale, and
  focus controls;
- preserves Review-pane horizontal and vertical scroll positions when the
  destination card is already visible;
- replaces document-level `scrollIntoView` with a Review-pane-only reveal that
  moves only when the destination is outside the pane's usable viewport;
- disables scroll anchoring inside the Review pane and reserves a stable
  scrollbar gutter; and
- preserves the existing off-screen arrow-navigation, poster/playback,
  decision, rationale, Inspect, grouping, and responsive contracts.

## Exact revised candidate

The checkout was already dirty, so a commit does not identify this candidate.
These SHA-256 fingerprints bind the corrected source, contract, and regression
checks:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `ad9e4e34e67173fadf72e2f0414c04759d96a7c22fbf668c5fd5de37625f2872` |
| `pipeline/review-v2.css` | `59e05827f5552f9cf32e84bd8ec395507017d59af7b90db996a329bf1861aef9` |
| `docs/content/desktop-review-implementation-contract.md` | `889f4e57fb2967c4f332ea1afdc43bc3f42c118cfba6940efeee7a5d7b4343db` |
| `tests/capture_native_editor_workspace.cjs` | `68147041c86aacf6052544a8644258e2bb972457b1cfa5f975bbde072b4135ae` |
| `tests/test_native_editor_contract.py` | `8fac8842e1fa0269e0ddcb9afe9a9f105f491b6201cf8daf6055470d18473d80` |

Release staging transforms `pipeline/app.html`. The staged and bundled
resources agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged and bundled transformed `app.html` | `8443587bcc511072ed89e080f6a2a223ae3f2f1ba8c0025378125404808a26e2` |
| Staged and bundled `review-v2.css` | `59e05827f5552f9cf32e84bd8ec395507017d59af7b90db996a329bf1861aef9` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |

## Verification obtained

| Check | Result | Bounded support |
| --- | --- | --- |
| `python3 tests/run_native_editor_workspace.py` | passed | Complete Review and Inspect loop; exact zero movement in document scroll, Review-pane scroll, shell, task band, heading, grid, and the first twelve card rectangles after selection and metadata settle; arriving and unaffected posters remain the same DOM nodes |
| `python3 tests/test_native_editor_contract.py` | passed | Review substrate plus incremental-selection, pane-only reveal, and scroll-anchor source contracts |
| `python3 -m pytest tests/test_desktop_review_contract.py tests/test_ia_implementation.py -q` | 11 passed | Current Review persistence and IA contracts |
| `python3 -m pytest tests -q` | 38 passed | Full Python contract suite |
| `cargo test --manifest-path apps/shell/src-tauri/Cargo.toml` | 4 passed | Native resources and exact zoom bounds |
| `npm run release:build` | passed | Unsigned macOS app rebuilt; bundle verifier found the exact 41 staged pipeline files |
| JavaScript parse and `git diff --check` | passed | Test syntax and patch whitespace integrity |
| Native Tauri keyboard encounter | inspected | Same-row Right movement showed no grid, shell, task-band, or poster jump after settling; Down revealed the next row inside the Review pane while the global shell and task band remained fixed |

The scripted and agent-inspected encounters are implementation evidence, not a
human approval or native-feel receipt. No Review decision, rationale, trim, or
correction was changed during the native encounter.

## Remaining boundary

Operator disposition of this exact correction, human 800×600 and 200 percent
inspection, a comprehensive native accessibility encounter, representative
real-media review, signed distribution, and release approval remain open.

## Subsequent integrated candidate

The [Desktop integrated unsigned candidate](desktop-integrated-unsigned-candidate-2026-07-28.md)
now records the current whole-app source, release-stage, app, and DMG identity.
The hashes above remain the historical identity of the candidate inspected
here. The observed finding, bounded correction, negative evidence, and
regression requirements remain active; this link changes artifact currentness
only and grants no new operator, accessibility, real-media/editor,
distribution, or release approval.
