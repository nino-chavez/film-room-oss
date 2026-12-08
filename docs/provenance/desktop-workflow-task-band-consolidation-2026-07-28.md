# Desktop workflow task-band consolidation

Status: rebuilt exact native candidate, 2026-07-28. This record responds to an
operator-requested click-through of every ordered workflow step. It is not
operator approval of the correction, a comprehensive native accessibility
receipt, signed distribution, or release readiness.

## Authority and observed problem

Decision
[0047](../../decisions/0047-desktop-shell-library-native-review-candidate.md)
authorizes the shared shell and bounded native review candidate. Decisions
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md),
[0044](../../decisions/0044-desktop-ingest-source-preparation.md), and
[0045](../../decisions/0045-desktop-deliver-manifest-workspace.md) continue to
govern the approved Review, Ingest, and Deliver interiors. Decision
[0046](../../decisions/0046-desktop-handoff-approved-direction.md) remains
design-only authority for Handoff; this correction does not implement or
redesign the Handoff interior.

The operator requested a click-through of all workflow steps and identified
inconsistent header architecture, including width, alignment, copy use, and
intent. Inspection confirmed four separate compositions:

- Ingest used a full-width three-part band with screen-specific layout rules.
- populated Review used a separate task/progress strip and a different gutter.
- Deliver used a bounded page header with duplicated Review and Keys controls.
- populated Handoff hid its instruction and authority copy and moved current
  status into a separate scope row.

## Bounded correction

The corrected candidate:

- gives Ingest, Review, Deliver, and Handoff one full-width task band beneath
  the persistent global shell;
- uses the same responsive gutter and approximately 59-pixel desktop height in
  all four steps;
- keeps three stable semantic positions: current job and context, immediate
  instruction, and state or consequence;
- keeps Review's screen content dense while making its task-band geometry match
  the other steps;
- preserves the most useful consequence at compact effective width rather than
  preserving a state-category pill;
- moves Handoff staleness and rebuild status into the shared consequence
  position without changing Handoff actions or artifacts;
- removes Deliver's duplicate task-band **Open Review** and **Keys** buttons;
  incomplete-Review recovery remains beside its actual Deliver warning, and
  the global contextual Keys control opens Deliver's keyboard reference; and
- expands Ingest's source/event work surface with the same responsive page
  gutter instead of imposing a fixed 1520-pixel inner maximum.

## Verification obtained

`tests/capture_workflow_task_headers.cjs` clicked Ingest, Review, Deliver, and
Handoff against the source-backed local candidate and asserted:

- one current-job region, one instruction region, and one consequence region
  per visible task band;
- exact ordered workflow naming;
- full-viewport task-band width;
- identical inner left and right page gutters at 1440×900;
- a desktop band height between 59 and 60 pixels for all four steps;
- no duplicate Deliver-local Review or Keys task-band controls; and
- zero page-level horizontal overflow at 1440×900, 800×600, and 720×450, the
  established 1440×900-at-200-percent effective-width proxy.

The scripted browser encounter passed. Final screenshots were visually
inspected for alignment, wrapping, control ownership, and compact consequence
retention. This is synthetic implementation evidence, not a human approval or
native-window observation.

## Exact revised candidate

The checkout was already dirty, so a commit does not identify this candidate.
These SHA-256 fingerprints bind the revised source, contracts, and dedicated
regression check:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `3a0cf04563efcb8484b09ee25e1bad4512c462c8ccd4160191b2b134c11094ae` |
| `pipeline/shell-v2.css` | `b83544875577a089917d949d948754f8182e43902f11d08c655a5a7e52334e40` |
| `pipeline/ingest-v2.css` | `0f7ae49b224985881ea056f1596e0708a49bc116be6c11edfd0288b5398e38db` |
| `pipeline/review-v2.css` | `41e47c72f9a2e0669860b2ec33e9ede183a1e551eae593b517aae5be738335c4` |
| `pipeline/deliver-v2.css` | `d215f22f6a576a160aad4e139d29f0598a2052a1fcac05006a30994c69854f10` |
| `pipeline/deliver-v2.js` | `b36e32c373d9ebf138932d162a02acaf6b003c6f49ec1e90d7f0fc6537ba53f2` |
| `docs/content/desktop-ingest-implementation-contract.md` | `7337da329385803d7b29024a974edf13111581c831f91bb980ce30a7019a8c3d` |
| `docs/content/desktop-review-implementation-contract.md` | `7f3fd9ec2dcc8a2e0e335252b7b29e4926709ff89bef58a29bac3ccfdbf9fa6c` |
| `docs/content/desktop-deliver-implementation-contract.md` | `c918207c202be42ad3b1f29f464584de20d70264989f1f43dc1c280a01820724` |
| `docs/design-system/component-state-catalog.md` | `932650389a9ab8b421795739f2410b9fc57fa72805bfc9f7a9a7d1523c59f731` |
| `tests/capture_workflow_task_headers.cjs` | `0742e905a7c6f27ec23cb983b3f44f779ff8a63df8cc405faa7ef9206977a08a` |

Release staging transforms `pipeline/app.html`. The staged and bundled
revision agree:

| Artifact | SHA-256 |
| --- | --- |
| Staged and bundled transformed `app.html` | `8a121dc010ebe1c68699e2a395ac0196ba526f642e4be542e91ef291904569a1` |
| Staged and bundled `shell-v2.css` | `b83544875577a089917d949d948754f8182e43902f11d08c655a5a7e52334e40` |
| Bundled native executable | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |

## Exact staged and native verification

| Check | Result | Bounded support |
| --- | --- | --- |
| `npm run release:stage` | passed | exact 41-file, six-core-job release transform |
| `npm run release:build` | passed | unsigned macOS app rebuilt; bundle verifies the same 41 pipeline files |
| task-band click-through against staged service | passed | Ingest, Review, Deliver, and Handoff at 1440×900, 800×600, and 720×450; global Deliver Keys and contextual Open Review ownership verified |
| task-band click-through against bundled native service | passed | bundled resources expose the exact corrected geometry and interactions |
| native Tauri window click-through | inspected | all four workflow headers visually inspected in the running app against disposable `Native Editor Audit` data |
| native accessibility tree | populated in this encounter | Ingest and Review exposed ordered task, instruction, consequence, controls, and selected-clip state; not a comprehensive accessibility audit |
| `python3 -m pytest tests -q` | 38 passed | full Python contract suite, including isolated startup checks |
| `cargo test --manifest-path apps/shell/src-tauri/Cargo.toml` | 4 passed | native resources and exact 200-percent zoom bounds |
| `git diff --check` | passed | patch whitespace integrity |

## Launch incident and recovery boundary

The first native launch in this pass used `FILMROOM_APP_DATA_ROOT` rather than
the shell-owned `FILMROOM_NATIVE_TEST_ROOT`. The packaged shell therefore
opened its normal Application Support database, migrated schema 3 to schema 4,
and wrote the automatic recovery copy
`recovery/pre-migration-v3-20260728T161836Z-a629cb0f.db`. The process was
stopped immediately and no editorial action or job was triggered. The recovery
copy was preserved; no unrequested rollback or deletion was attempted. The
candidate was then relaunched with the correct disposable test root.

## Remaining boundary

Operator disposition, a comprehensive native accessibility pass,
representative real-media review, distribution, and release approval remain
open.

## Subsequent integrated candidate

The [Desktop integrated unsigned candidate](desktop-integrated-unsigned-candidate-2026-07-28.md)
now records the current whole-app source, release-stage, app, and DMG identity.
The hashes above remain the historical identity of the candidate inspected
here. The observed finding, bounded correction, negative evidence, and
regression requirements remain active; this link changes artifact currentness
only and grants no new operator, accessibility, real-media/editor,
distribution, or release approval.
