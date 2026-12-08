# Desktop Review production implementation evidence

Status: mechanically verified, operator-approved production Review candidate
with a passing audit-only native Tauri inspection, 2026-07-27. The operator
approval covers the production UI and interaction loop; the native check is
agent evidence. Neither certifies accessibility, distribution, or release
readiness.

## Authority and scope

This candidate implements the exact prototype approved in Decision
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md)
against the
[Desktop Review implementation contract](../content/desktop-review-implementation-contract.md).

The bounded change covers the direct Review board, optional Inspect,
event-scoped selection and progress, playback and shuttle, operator decisions
and rationale, stored grouping context, timeline trim markers, bounded
correction, keyboard reference, and their existing local persistence. It does
not redesign Ingest, Hosted Review, Public Entry, Library, Deliver, Handoff,
analysis, packaging, or distribution.

## Exact implementation candidate

The checkout was dirty before this migration, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the reviewed runtime and its
primary contracts:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `45c6dce35b59b31873936bad1fde665149b508e2bd4c70eccdcb06dbb10e5b4c` |
| `pipeline/review-v2.css` | `16ba9b4e656a107e0e6c0b2e49eb43cbdfccbcf0771c284a7a832277fa5cfc03` |
| `pipeline/serve.py` | `afb39362296480187d1a78cd888dd131154e73eb660231f9641d934fdb43efba` |
| `apps/shell/release-profile.yml` | `94e2be7bc76c50a81d7364fd8d5c2be14a0505692a314ff52d938a8d8a57de13` |
| `apps/shell/scripts/build-audit-app.sh` | `31da735836f73bc7ebfa1b39d476d3a05866941a118989152e60efd6313228c6` |
| `apps/shell/scripts/verify-audit-bundle.py` | `201fc26f3b83229566577cd35ab7cf7181da6e7eb94b267b6f94c40daeb0dae6` |
| `tests/capture_native_editor_workspace.cjs` | `056942bbc77a61bab4f55e5d209e06194e0b6efffb67a6ebec6d1d66bea0c1a8` |
| `tests/run_native_editor_workspace.py` | `f91bcd8ebd96d8294c3eac5d55488dfa4dcd7faed3699dec59f32e413456fb94` |
| `tests/test_native_editor_contract.py` | `bac54f507c176f0a1f3d6bcaea6b4846dc5957ca51dd7bcbae73a23b60e35438` |
| `tests/smoke.spec.mjs` | `0f7280cf13b1ec957f13ff233753bb9de0c17d35eec3e8bac2dd6fef533a90c1` |

## Evidence obtained

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `python3 tests/run_native_editor_workspace.py` | release profile passed with 36 files and 5 core jobs; Desktop Review v2 browser contract passed | Exact release-stage Review loop, direct decisions, rationale, undo, grouping and order continuity, Inspect, playback and shuttle, timeline I/O, adjustment persistence, failure and retry, missing media, all-decided state, event switch, focus return, and containment at 1440×900, 800×600, and 720×450 |
| `npx playwright test tests/smoke.spec.mjs --workers=1` | 15 passed | Navigation and shared event integration across Review, Deliver, Handoff, Library, Ingest, and Activity |
| `python3 tests/test_native_editor_contract.py` | passed | Runtime, output, adjustment, source-safety, and release-profile source contracts |
| `python3 -m pytest tests/test_desktop_review_contract.py tests/test_ia_implementation.py tests/test_visual_system.py -q` | 11 passed | Append-only Undecided, rationale/output separation, current IA, and visual-system contracts |
| `python3 tests/test_release_profile.py` | release profile and release runtime passed | `review-v2.css` is present and served by the exact pipeline staged for the Tauri shell |
| `bash apps/shell/scripts/build-audit-app.sh` | audit bundle verify passed with no Developer ID signature, sample omitted, and 36 staged pipeline files | A non-distributable native diagnostic app contains the current transformed Review source, required terminology, vendored runtime, and sidecars |
| JavaScript parse, Python compile, and `git diff --check` | passed | Basic source integrity |

The browser and native checks exposed and corrected six implementation
defects:

- Inspect initially focused **Back**, causing the first `Space` press to leave
  Inspect instead of playing.
- closing the keyboard reference did not synchronously return focus to the
  current clip;
- stale landscape source dimensions overrode portrait proxy and thumbnail
  geometry; and
- repeated missing-media errors could obscure a later successful decision
  confirmation.
- the audit-only native builder omitted `docs/terminology.md`, so the current
  shell correctly refused to start; and
- new Review failure copy spelled the product name directly instead of using
  the existing runtime token, which failed rename and CSP regression checks.

These are agent-observed implementation findings. Their automated regression
checks do not substitute for operator judgment.

The product-name repair changes the source fingerprint above but not the
operator-visible words or behavior in the approved encounter:
`{{APP_NAME}}` resolves to the same displayed “Film Room” string. The native
audit repair changes only the diagnostic bundle harness.

## Operator production approval

After inspecting the live production Review encounter, the operator stated:
“the new review redesign is approved for production. next.”

That approval applies to the direct Review board, optional Inspect workspace,
timeline-based trim markers, controls, and keyboard loop implemented by the
fingerprinted source above. It closes the production-encounter gate that was
left open by the prototype approval. It does not claim that the operator
inspected a packaged Tauri window, used assistive technology, approved another
product surface, or approved a distributable release.

## Native Tauri inspection

The current source was transformed into the repository's explicit
`Film Room Audit.app` on 2026-07-27. This app is sample-omitting, unsigned,
audit-only, and forbidden as release evidence.

Exact audit identifiers:

| Artifact | SHA-256 |
| --- | --- |
| Audit executable | `c6ea09bf2e6d263f69630de7d2e56272b9495baac279caf67d6955e32a08a33c` |
| Audit build manifest | `ea516a44c632b4d18494753dd538785047df45cbe4db8530bf678422eba98ba5` |
| Bundled transformed `app.html` | `d9319922d7a05595f26217d17f323641c3c997ae5d4588d29bc2e15c3abde3a5` |
| Bundled `review-v2.css` | `16ba9b4e656a107e0e6c0b2e49eb43cbdfccbcf0771c284a7a832277fa5cfc03` |
| Bundled transformed `serve.py` | `b419c953a376092eac7e3cd279a59871b91e1ddb43833f9ef4690925c19865ba` |

The audit app ran against a disposable database copy and read-only links to
the local `jpo` review media. No decision, rationale, trim, correction, source
file, or operator configuration in the original profile was changed.

Agent inspection through the native macOS accessibility and window surface
confirmed:

- a 1440×900 logical Tauri window at 100 percent showed the five-column,
  aspect-aware Review board with event, progress, order, grouping, selection,
  footage, rationale, and decisions visible;
- the shell applied exact 200 percent content zoom and Review reflowed to two
  large cards without page-level horizontal overflow;
- Inspect remained media-first at 200 percent; its rationale, decisions,
  consequence, grouping context, analysis explanation, and Trim & Color
  disclosure remained reachable through vertical scrolling;
- the expanded correction controls stayed within the viewport;
- `Escape` returned to the same C2351 card; and
- `Space` started and stopped selected-clip playback.

The exact native dimension and zoom command receipts are retained at
[`receipts/desktop-review-native-window-dimensions-2026-07-27.json`](receipts/desktop-review-native-window-dimensions-2026-07-27.json)
and
[`receipts/desktop-review-native-window-zoom-2026-07-27.json`](receipts/desktop-review-native-window-zoom-2026-07-27.json).
No screenshot was retained because this encounter used private event footage.
This is agent-observed native mechanical and visual evidence, not a human
native-feel or assistive-technology receipt.

## Remaining gates

The source and exact release-stage candidate are mechanically conformant, and
the production Review encounter is operator-approved. The bounded native Tauri
inspection above also passes. The following remain open:

1. VoiceOver, high-contrast, and any other human accessibility encounter
   required by the release plan;
2. a human native-feel observation if one is required beyond the operator's
   production UI approval; and
3. signed distribution, cold-install, and broader release evidence.

No signed package, distribution artifact, or release-readiness claim is made
here.

## Subsequent shell composition

The operator-approved Review and Inspect behavior recorded here remains
authoritative. During the later shared-shell native encounter, the operator
identified duplicate product identity, event scope, and keyboard ownership
around that workspace. The resulting composition-only revision removes the
redundant Review-local shell without changing the approved Review loop. Its
exact source, bundle identity, regression evidence, and still-open operator
disposition are recorded in the
[Desktop Review shell consolidation](desktop-review-shell-consolidation-2026-07-28.md).
