# Desktop Review in-shell Inspect revision

Status: rebuilt exact native review candidate, 2026-07-28. This revision
responds to an operator-observed shell-integration finding and an explicit
operator direction to complete the bounded correction. It is not an operator
approval of the rebuilt candidate, a VoiceOver receipt, signed distribution,
or a release-readiness claim.

## Authority and finding

Decision
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md)
continues to govern the operator-approved Review board, optional Inspect
workspace, media-first proportions, persistence, playback, decision, trim, and
correction behavior. Decision
[0047](../../decisions/0047-desktop-shell-library-native-review-candidate.md)
continues to govern product identity, workflow navigation, event scope,
utilities, and ambient Activity.

The approved Review implementation contract described Inspect as a
full-workspace disclosure. It predated the integrated global shell. In the
native candidate, Inspect was still implemented as a `100vw` by `100vh` modal
dialog with its own header. Opening it therefore covered the later global
shell and made Inspect appear to be a second application shell.

After comparing the behavior with established editor workspace and
viewer-fullscreen patterns, the operator directed the bounded correction to
proceed.

## Revised composition and behavior

The rebuilt candidate:

- keeps the single global Film Room identity, workflow destination, event
  selector, contextual **Keys**, Settings, Help, and ambient Activity visible
  in Inspect;
- replaces only the Review task strip and clip board with Inspect;
- converts the former modal header into a compact Review context bar with
  **Review**, clip identity, Previous, Next, current position, and remaining
  work;
- preserves the approved Nearby, height-led viewer, bounded Clip Work,
  rationale, decisions, explanation, grouping context, and Trim & Color
  allocation;
- keeps `Enter` to open Inspect and `Escape` to restore the same Review card,
  focus, and scroll position;
- adds `F` as an explicit viewer-only fullscreen toggle;
- limits fullscreen to the selected media, trim timeline, and transport; and
- returns fullscreen to Inspect rather than to Review.

The complete keyboard reference remains one global contextual action. It names
the `F` command only while displaying the complete Review/Inspect map.

## Exact revised candidate

The checkout was already dirty, so a commit does not identify this candidate.
These SHA-256 fingerprints bind the revised source, contract, and regression
checks:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `0df47cebea2381793c23e713fea32bd2d8fcac73574085580e709d41258cb1e0` |
| `pipeline/shell-v2.css` | `22ab94ca3fdcee0e1f89c8a73dea390ab03407665059f82cecad23bb17d12797` |
| `pipeline/review-v2.css` | `d16bd8bb8c40e7d26c93b7c19deb3f6c7908db6ea77db61bb0f7c187cd76c0b3` |
| `docs/content/desktop-review-implementation-contract.md` | `46be91293f60777d8062b1675e430ff6c1099cc46d19903fa092ed81f973d70e` |
| `tests/capture_native_editor_workspace.cjs` | `1235a5253899f21c4daecaf4e48e173a49f512d00e56f6c5edc38fe3b8e6bc4d` |
| `tests/smoke.spec.mjs` | `9a4de4a00a3bc095b216c3a17bc16bc8c3f8eed01e95ae25b93724369198326d` |
| `tests/test_native_editor_contract.py` | `302023160c49fa39f3afc67f0ee3671b65fe1bbed84cc72f2fb75f53e2f348eb` |
| `tests/test_ia_implementation.py` | `ca6f5993013a38e3cf4f7dbe5624f183f239e57ba05da502619b27f0f963bf50` |

Release staging transforms `pipeline/app.html`. The staged and bundled
revision agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged and bundled transformed `app.html` | `8b429d67557e160891457eef98495d36c1af1b23535f4c0885414599f5f9e5ce` |
| Staged and bundled `shell-v2.css` | `22ab94ca3fdcee0e1f89c8a73dea390ab03407665059f82cecad23bb17d12797` |
| Staged and bundled `review-v2.css` | `d16bd8bb8c40e7d26c93b7c19deb3f6c7908db6ea77db61bb0f7c187cd76c0b3` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |

## Verification obtained

| Check | Result | Bounded support |
| --- | --- | --- |
| `python3 tests/run_native_editor_workspace.py` | passed | In-shell Inspect, persistent global shell and event, contextual Keys focus return, viewer fullscreen round-trip, Enter/Escape, decisions, rationale, grouping/order, playback/shuttle, timeline trim, correction, failure/retry, missing media, and containment at 1440×900, 800×600, and 720×450 |
| `python3 tests/test_native_editor_contract.py` | passed | Source, persistence, output, adjustment, fullscreen separation, and release-profile contracts |
| `python3 -m pytest tests/test_ia_implementation.py tests/test_desktop_review_contract.py -q` | 11 passed | Current IA, Review substrate, append-only Undecided, and shell/Inspect separation |
| `npx playwright test tests/smoke.spec.mjs --workers=1` | 13 passed | Integrated shell, event, Ingest, Review, Deliver, Handoff, Library, Activity, focus, and token paths |
| `python3 tests/test_release_profile.py` | passed | Exact 41-file staged release and runtime |
| `npm run release:build` | passed | Unsigned macOS bundle contains the staged revision |
| JavaScript parse and `git diff --check` | passed | Basic source integrity |

The automated 720×450 encounter is the established effective-width proxy for
a 1440×900 surface at 200 percent content zoom. It is not a human 200 percent
inspection.

## Native encounter

The rebuilt unsigned app was opened against the isolated 99-clip portrait
fixture. Agent inspection confirmed:

- one persistent global shell above both Review and Inspect;
- the working event, Review destination, Keys, Settings, Help, and Activity
  remain visible in Inspect;
- portrait media remains the largest Inspect component;
- `F` opens a viewer containing only media, timeline, and transport;
- `F` returns to the same Inspect clip; and
- no real or fixture editorial decision was changed during the native
  encounter.

The macOS accessibility snapshot exposed an unresolved limitation: it reported
the persistent global shell but omitted the dynamically shown Inspect controls,
and the modal keyboard reference produced an empty web-content subtree.
Browser roles, focus return, and the complete keyboard loop pass, but that does
not answer VoiceOver behavior. Treat this as negative native accessibility
evidence requiring a dedicated human and instrumentation encounter before any
accessibility or release claim.

## Current boundary

At the time of this encounter, the exact native app remained open in Inspect
against the isolated fixture for operator review. Production adoption of this
shell integration, human 800×600 and 200 percent review, resolution of the
native accessibility-tree omission, signed distribution, cold-install
evidence, and release approval remained open.

## Operator disposition and subsequent revision

On 2026-07-28, after inspecting this exact native candidate, the operator said
“approved.” That approves the in-shell Inspect composition and viewer-only
fullscreen correction. It does not close the already recorded native
accessibility-tree, distribution, cold-install, or release gates.

The operator then reported two separate visual-stability findings: Ingest
retained an inconsistent document-style task header, and selecting a Review
card replaced its representative poster with a different decoded frame while
changing internal card geometry. The exact bounded correction, verification,
and newest open disposition are recorded in the
[Ingest and Review visual-stability revision](desktop-ingest-review-visual-stability-2026-07-28.md).
