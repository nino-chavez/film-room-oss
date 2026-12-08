# Desktop Handoff production implementation evidence

Status: mechanically implemented candidate, visually corrected, rebuilt, and
inspected in the packaged Tauri app on 2026-07-28. Decision
[0046](../../decisions/0046-desktop-handoff-approved-direction.md) supplies
operator-approved design authority. Decision
[0048](../../decisions/0048-desktop-handoff-production-implementation.md)
authorizes this bounded implementation under the normative
[Desktop Handoff implementation contract](../content/desktop-handoff-implementation-contract.md).

This record is not operator approval of the production encounter, a real-event
package receipt, a receiving-editor utility result, a second-Mac CapCut
result, a human accessibility result, distribution evidence, or release
readiness.

## Implemented boundary

The candidate replaces visit-triggered workbench reconstruction with an
explicit target-aware Handoff job:

- **Continue on this Mac** creates only symbolic links to the recorded source
  files plus versioned maps, organization membership, and a README.
- **Another editor** copies each unique recorded source once and verifies the
  copied bytes with SHA-256.
- Opening Handoff, changing targets, inspecting package items, and changing
  organization perform no package build, copy, export, repair, Reveal, upload,
  send, or editor launch.
- The exact package ID, final path, manifest digest, membership, destination,
  and portable-space consequence are prepared read-only before activation.
- The supervised job row owns an immutable manifest. Its worker receives only
  the job ID and expected digest, then consumes the manifest stored with that
  row rather than rereading live Review state.
- Keep and Highlight add media. Keep, Highlight, and Reject add decision-map
  rows. Undecided adds neither. Reject never adds media.
- Organization uses relative `members.csv` references into one `Media/`
  directory. Highlights, authoritative saved matches, and operator-confirmed
  tags do not duplicate media or change Review decisions.
- A hidden same-filesystem staging directory and machine-readable progress
  ledger precede atomic promotion to a collision-free versioned final folder.
  Prior completed packages are never overwritten.
- Handoff state and completion are scoped to the current target and package
  settings. A completed same-Mac package cannot make the portable target appear
  complete.
- Reveal accepts only the path bound to a recorded successful Handoff job.

The work does not add an editor project, timeline, upload, send, recipient
receipt, or external-editor launch claim.

## Exact source candidate

The checkout was already dirty, so a commit cannot identify this candidate.
These SHA-256 fingerprints identify the implementation inspected here:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `9bf1b0bf5a2b65918c742ab4e6f886e201acf8887062e1d11eb6163c1780af46` |
| `pipeline/handoff-v2.css` | `2d027248c2ea69e6ceeea85028fe3b95fde59405e4212f47d8493bb55827652e` |
| `pipeline/handoff-v2.js` | `44284c96398daedcb819f4e51518863fd6058a0611bf1b224be136b13373c5ef` |
| `pipeline/handoff_package.py` | `ee7a2bd0dbafa96a4d9c6859d39ea0c1dd8620d4bd94bf49afac4e38ba8b5eda` |
| `pipeline/jobs.py` | `9bccdda98715d498cf498f3289ff3f64bb2dc5fb5458dd2a57eb5d93f882fd3a` |
| `pipeline/serve.py` | `1497989ac03e0a349fc4e1b88c54f0a4ebe60ff594ca9c6e66de3955e687aec0` |
| `apps/shell/release-profile.yml` | `00ffe4fc7c16b1a327250c3a7d38dbb8698ddb75effd81334013b427c5eee463` |
| `tests/test_handoff_package.py` | `297874a8ad45a6d950c0c06fb350c58f13a105aff49d1d2ce86cbca0f6180046` |
| `tests/test_desktop_handoff_contract.py` | `bb0cfb0d9d63a6929e50bc686a82469b02911702ded266ae64249e566c58a4ea` |
| `tests/capture_native_handoff_workspace.cjs` | `4c57b61c0e99c898650575a1b1d57a7bf3841ea190a3ff81ebb4ad002afd400f` |
| `tests/run_native_handoff_workspace.py` | `74fa4fe5a1c5f15d6769f0b130a952f7125facbfd7d8443db8dc48eb06066826` |
| `docs/content/desktop-handoff-implementation-contract.md` | `3a6c17d1ad81498d6a94fbdcbbaa9e0e7ec01c853581baef491143901b629337` |
| `decisions/0048-desktop-handoff-production-implementation.md` | `9787f5f8c0867449127f1e9e3badb81931b371a9199dcc5fe7d96fdbbc79e038` |

## Exact packaged candidate

`npm run release:build` passed with 44 declared pipeline files and 7 core job
types. The packaged application inspected here is:

`apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

| Packaged file | SHA-256 |
| --- | --- |
| `Contents/MacOS/film-room-shell` | `57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b` |
| `Contents/Resources/pipeline/app.html` | `20be5803570d67554bfb6734c46610b96eb049081dbbdd7ec53c7d84c836135f` |
| `Contents/Resources/pipeline/handoff-v2.css` | `2d027248c2ea69e6ceeea85028fe3b95fde59405e4212f47d8493bb55827652e` |
| `Contents/Resources/pipeline/handoff-v2.js` | `44284c96398daedcb819f4e51518863fd6058a0611bf1b224be136b13373c5ef` |
| `Contents/Resources/pipeline/handoff_package.py` | `ee7a2bd0dbafa96a4d9c6859d39ea0c1dd8620d4bd94bf49afac4e38ba8b5eda` |
| `Contents/Resources/pipeline/jobs.py` | `6f05c695bc0ff1e1ed173afa9d6c6102b8d741c184cd93794fc6a7734983753e` |
| `Contents/Resources/pipeline/serve.py` | `d8913745824528abdc855ff0aef633898fe069937225fd1a21a193109bb12769` |

The stage process intentionally transforms `app.html`, `jobs.py`, and
`serve.py`; the unchanged Handoff CSS, JavaScript, and package builder match
their source hashes.

## Mechanical evidence

The following checks passed on 2026-07-28:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check pipeline/handoff-v2.js` and Python compile | passed | JavaScript and Python parse integrity |
| `python3 -m pytest -q tests/test_handoff_package.py tests/test_desktop_handoff_contract.py` | 14 passed | Target IA, membership, source authority, immutable manifest, supervised worker input, versioning, destination safety, portable verification, match and confirmed-tag organization, and preservation of a prior package |
| `python3 tests/run_native_handoff_workspace.py` | passed | Exact staged browser contract, no work on entry, both target consequences, visible nonzero package previews, resolved layout spacing, keyboard behavior, stale/running/failed/complete states, one completed-state action, exact final-path disclosure, target-scoped completion, and responsive panel ordering and containment |
| `python3 -m pytest -q tests` | 53 passed | Repository-owned backend, shell, native startup, Ingest, Review, Deliver, Library, Activity, Settings, Help, and Handoff regressions |
| `npm run release:build` | passed | Release profile, vendored runtime evidence, optimized native binary, application bundle, and 44-file bundle verification |
| scoped `git diff --check` | passed | Patch whitespace integrity |

The first unprivileged full-suite run produced 51 passes and two sandbox
permission failures when the native-startup tests attempted to bind temporary
localhost sockets. The same exact repository-owned suite passed 53/53 with
loopback permission. The permission result is not a product defect.

## Packaged Tauri encounter

The exact application bundle above was launched with a disposable application
root, synthetic event, synthetic media, database, finished-work folder, and
portable destination. Original user media, Review decisions, configuration,
and completed work were not changed.

Agent inspection of the native window confirmed:

- Handoff opened inside the shared shell and retained the current event.
- The package preview is visible in the primary center workspace; the package
  list, representative clips, and bounded utility column no longer collapse
  into an unspaced row or leave the center blank.
- The Handoff stylesheet uses the production token vocabulary. The prior
  undefined spacing, type, and color variables no longer invalidate layout
  declarations.
- Entry named 2 media references, 3 reviewed decision rows, 1 Reject row, and
  96 excluded Undecided clips without starting work.
- Before activation, the UI named final path
  `Native Editor Audit — editor handoff--20260728T202709Z-974908befd`.
- The explicit same-Mac action created package ID
  `20260728T202709Z-974908befd` with manifest digest
  `234a1d562e515b8af69f998d547792fb9540a92723a06cce8247ebaf30e15b03`.
- Job 1 completed 2/2 media entries and produced two symlinks, three reviewed
  map rows, one Highlight membership list, one Between-matches membership
  list, and one operator-confirmed-tag membership list.
- Switching to **Another editor** after the local build returned to a portable
  ready state and required a new destination; it did not inherit the local
  completion claim.
- Switching back restored the recorded local completion and the honest
  **Reveal package in Finder** action.
- Completion exposes that Reveal action once, names the recorded final package
  path and local completion time, and changes the task instruction from build
  setup to completed-package inspection.

The generated synthetic package files were fingerprinted:

| Package file | SHA-256 |
| --- | --- |
| `handoff-manifest.json` | `13d3e4413ec57f55e5e1c9b2016d3e528c4c34438c926d642a8109dd27e840b4` |
| `Native Editor Audit-clip-map-v1.2.csv` | `8f1cdfa97cfa48e7954737216792fbd1244787147eb83367a0bd2eecab939a6a` |
| `Native Editor Audit-edit-plan-v1.2.json` | `36e20454ec6c280ea6d2e2663bc6babfa6ac655f6ef83c6fad2aaab730a7f69e` |
| `README.txt` | `5d4c0832b40668e1dc1ef1d8ac17b4aa0933c9b92e86dd3e9debd5d38101583d` |

This was a synthetic, agent-operated native encounter. It supports mechanical
conformance and inspectability, not human approval or editor usefulness.

## Open contract and human gates

The candidate is ready for operator production inspection, but the normative
contract is not fully closed:

1. A real interrupted/partial/orphaned/cancelled portable job has not yet
   proved resumable reuse of verified staging files through a new linked audit
   row. The builder records a digest-bearing progress ledger and preserves
   staging on failure, but the complete retry/resume lifecycle remains to be
   implemented and exercised.
2. No representative real event has produced and inspected a reference and
   portable package under this candidate.
3. The required portable-package CapCut Desktop encounter on a second Mac
   without original-source access remains open.
4. Human accessibility, long-session ergonomics, and native-feel approval
   remain open.
5. Signed distribution, cold install, lifecycle, and release readiness remain
   outside this evidence.

The app is left open on the completed synthetic same-Mac package for operator
inspection. That availability is not itself an approval receipt.

## Subsequent integrated candidate

The [Desktop integrated unsigned candidate](desktop-integrated-unsigned-candidate-2026-07-28.md)
now records the current whole-app source, release-stage, app, and DMG identity.
The hashes above remain the historical identity of the candidate inspected
here. The observed finding, bounded correction, negative evidence, and
regression requirements remain active; this link changes artifact currentness
only and grants no new operator, accessibility, real-media/editor,
distribution, or release approval.

The integrated candidate also closes the earlier mechanical retry/resume gap:
digest-verified staging reuse, stale partial cleanup, and auditable new retry
rows linked to failed, partial, cancelled, or orphaned Handoff jobs are
implemented and exercised together by the current contract suite.
Representative real-event, receiving-editor, second-Mac, human accessibility,
signed-distribution, and release gates remain open.
