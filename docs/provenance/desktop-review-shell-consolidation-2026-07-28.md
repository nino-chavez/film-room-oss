# Desktop Review shell consolidation

Status: rebuilt exact native review candidate, 2026-07-28. This revision
responds to an operator-observed production-encounter finding. It is not an
operator approval of the revised shell composition, a human accessibility
receipt, or a release-readiness claim.

## Authority and finding

Decision
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md)
continues to govern the operator-approved Review board and Inspect behavior.
Decision
[0047](../../decisions/0047-desktop-shell-library-native-review-candidate.md)
continues to govern the shared shell, event scope, utilities, and visual
direction. This revision reconciles their composition in the native encounter;
it does not reopen the Review interaction model or introduce another product
surface.

During the packaged native encounter, the operator reported that the global
navigation, page navigation, and controls appeared cramped and that the `FR`
identity appeared twice. Inspection confirmed that Review had accumulated two
competing shell layers:

- the global shell already owned product identity, workflow destination, event
  scope, keyboard reference, Settings, and Help;
- a Review-local toolbar repeated the `FR` mark, section name, and event
  selector;
- a second Review-local keyboard legend repeated the global contextual Keys
  action; and
- selected clip, current task, progress, keyboard help, order, and grouping
  were compressed into several adjacent thin rows.

The defect was one of information ownership and hierarchy, not only pixel
spacing. Both the global shell and the Review-local toolbar were behaving like
primary navigation.

## Revised composition

The rebuilt candidate:

- retains one `FR` identity in the global shell;
- retains one event selector in the global shell;
- uses the global **Keys** action to open the complete Review-specific keyboard
  reference;
- removes the redundant Review-local toolbar and keyboard legend;
- combines selected clip, current consequence, and progress into one Review
  task strip;
- keeps suggested/capture order and grouping attached to the Review board;
- restores the removed toolbar height to the footage workspace; and
- preserves the approved playable cards, decision controls, optional
  rationale, Inspect entry, progress semantics, and keyboard loop.

At narrower widths the task strip reflows before its content is removed. At
the established 720×450 effective-zoom proxy, the instruction moves below the
clip and progress instead of competing for one horizontal line.

## Exact revised candidate

The checkout was already dirty, so a commit does not identify this candidate.
These SHA-256 fingerprints bind the revised source and regression checks:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `5a130ecf0cc0fcfbf78bd80cdcdda4f82c38ede53d787fe178f6db4bb9d48fb7` |
| `pipeline/shell-v2.css` | `22ab94ca3fdcee0e1f89c8a73dea390ab03407665059f82cecad23bb17d12797` |
| `pipeline/review-v2.css` | `cb0bc5f9a8f9d8fb8dd198ea29153d6d5f5cda24705e8608fcfc8319ea596196` |
| `tests/capture_native_editor_workspace.cjs` | `1431bfe66394f9d7254f3398312b7785b25c6a572559c35338d0b2554fade739` |
| `tests/smoke.spec.mjs` | `9a4de4a00a3bc095b216c3a17bc16bc8c3f8eed01e95ae25b93724369198326d` |

Release staging transforms `pipeline/app.html` as documented by the native
candidate. The staged and bundled revision agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged and bundled transformed `app.html` | `5d6290a73408e822cc1b3d87b8d702c759afc340e9aeeac84d329222c82e2217` |
| Staged and bundled `shell-v2.css` | `22ab94ca3fdcee0e1f89c8a73dea390ab03407665059f82cecad23bb17d12797` |
| Staged and bundled `review-v2.css` | `cb0bc5f9a8f9d8fb8dd198ea29153d6d5f5cda24705e8608fcfc8319ea596196` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |

## Verification obtained

The following checks passed against the revised candidate:

| Check | Result | Bounded support |
| --- | --- | --- |
| `python3 tests/test_desktop_review_contract.py` | passed | Review source and layout contracts |
| `python3 tests/run_native_editor_workspace.py` | passed | Release-stage Review and Inspect behavior, global event ownership, single product identity, grouping/order, keyboard, persistence, trim/color, failure, missing media, and containment at 1440×900, 800×600, and 720×450 |
| `npx playwright test tests/smoke.spec.mjs --workers=1` | 13 passed | Integrated shell, Ingest, Review, Deliver, Handoff, Library, Activity, focus, event, and token paths |
| `python3 tests/test_release_profile.py` | passed | Exact 41-file staged release and runtime |
| `npm run release:build` | passed | Unsigned macOS bundle contains the staged revision |
| JavaScript parse and `git diff --check` | passed | Basic source integrity |

The 720×450 check is the established effective-width proxy for a 1440×900
surface at 200 percent content zoom. It is not an actual human inspection at
200 percent, and the automated geometry checks are not an accessibility
receipt.

## Encounter boundary

The exact unsigned native app is open against an isolated test root containing
synthetic portrait fixtures. The encounter did not change real media,
decisions, rationale, trims, corrections, outputs, or operator configuration.

The operator has observed the pre-revision defect but has not yet disposed the
rebuilt exact candidate. Production adoption of the consolidated shell, human
800×600 and 200 percent inspection, assistive-technology review, signed
distribution, and release approval remain open.

## Subsequent Inspect integration

The single global identity, event, and Keys ownership established here remains
current. The exact whole-app candidate above was subsequently superseded when
the operator observed that modal Inspect still covered the global shell. The
newer in-shell composition, explicit viewer fullscreen, exact bundle identity,
verification, native encounter, and accessibility-tree limitation are recorded
in the
[Desktop Review in-shell Inspect revision](desktop-review-in-shell-inspect-2026-07-28.md).
