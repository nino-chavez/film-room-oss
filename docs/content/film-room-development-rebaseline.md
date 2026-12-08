# Film Room development rebaseline

Status: active execution plan, amended 2026-09-25.
Authority: `docs/product-baseline.md` and Decision 0070; Decisions 0050–0058
and 0060–0061 are historical provenance.

> **2026-09-25 status note.** Decision 0070 retired local vision analysis and
> the Vision program. The Vision workstream, model-training path, calibration
> campaign, and related execution sections below are historical evidence, not
> current work. Review opens in capture order and the operator marks the moment.

This is the current continuation map after the desktop, beta-site, Vision, and
Windows work were split across sessions and branches. It replaces branch names,
old Blueprint cursors, and historical D/F-series plans as the answer to “what
is next?”

## Outcome

Ship one local-first Film Room desktop application whose operator can:

1. add owned local footage;
2. review every clip in capture order;
3. personally review and decide every clip;
4. apply bounded, nondestructive trim and correction;
5. generate local deliverables and an honest editor package; and
6. run the same supported product on macOS and Windows.

**Historical — superseded by Decision 0070:** the internal model program existed
to improve observations and ordering without becoming the editor.

## Current ledger

| Workstream | Confirmed current state | Next material gate |
| --- | --- | --- |
| Desktop app | The current macOS DMG is the Cutting Board notice-repair rebuild from source `b97eec6`: Developer ID signed, notarized, and stapled, recorded by the [2026-08-12 signed receipt](../provenance/receipts/macos-signed-notarized-cutting-board-notice-repair-2026-08-12.json). No build of the Decision 0070 candidate has been signed or published. | Clean-account install, accessibility, real-media/output/editor encounters, and support disposition remain open. |
| Beta site | The public-alpha downloads (Mac from `b97eec6`, Windows unchanged from `ee46629`) are bound by the [2026-08-12 publication receipt](../provenance/receipts/cutting-board-notice-repair-publication-2026-08-12.json); Decision 0068 made the page public without changing its alpha status. | Tester install/native receipts remain open; no Windows code has run. |
| Vision engine | Historical — superseded by Decision 0070; retained mechanisms and receipts explain the retired program. | No Vision-program gate remains. |
| Private dataset | Historical Vision research provenance; no future local analysis, annotation, or model training is authorized by this plan. | No second-reviewer, annotation, or training gate remains. |
| Vision Lab | Historical Vision research provenance; the hosted campaign is closed by Decision 0070. | No campaign gate remains. |
| Trained weights | None owned, accepted, useful, or retained; none will be produced under Decision 0070. | No training gate remains. |
| Windows | Current unsigned x64 companion is bound to source `ee46629` by the [2026-08-10 Windows receipt](../provenance/receipts/windows-unsigned-w2-2026-08-10.json); no Windows code has run. No Windows build of the Decision 0070 candidate exists. | Native execution, compatibility disposition, signing, and supported distribution remain later gates. |

## Execution order

### 1. Stabilize the recovered Vision program *(historical — superseded by Decision 0070)*

- Keep the approved desktop checkpoint as the base.
- Keep historical Vision decisions in one archive namespace.
- Make `npm run vision:v2:check` the front door.
- Make root `pytest` collect the repository test suite rather than vendored or
  generated trees.
- Run desktop build/type/copy checks and the Windows structural contract after
  integration.

Exit: one committed branch with no decision-number collision and a green
mechanical ledger.

### 2. Close generated trainer mechanisms — mechanically closed for the bounded fixtures

Define a versioned checkpoint package containing only reviewed, bounded state:

- model and optimizer state in an explicitly selected safe representation;
- exact source, environment, patch, fixture/dataset, configuration, and score
  policy identity;
- epoch, global step, scheduler state, sampler cursor, prefetched-batch
  boundary, resize/no-augmentation state, and all required RNG states;
- atomic publication and no-overwrite behavior; and
- readable failure/recovery receipts.

Prove a freshly started split run is equivalent to an uninterrupted generated
fixture run. Do not call this a real-data training result.

Exit: closed for the exact generated-data epoch boundary by Decision 0051 and
`research/vision-models/yolox-safe-checkpoint-recovery-v2.json`, bound to
implementation revision `131adf5789a666eb0eb530663b427d7a13f43c9f`.
Fresh-process CPU and MPS uninterrupted-versus-split equivalence, fail-closed
corruption handling, and atomic no-overwrite publication are supported within
that contract. Arbitrary mid-epoch, multi-worker, Windows-native, and real-data
recovery remain open.

Decision 0052 and
`research/vision-models/yolox-lifecycle-transitions-v2.json` additionally
prove the generated Mosaic/L1 transition, its eager-prefetch crossover, and
one fixed-choice device-local resize. Decision 0053 and
`research/vision-models/yolox-ema-recovery-v2.json` prove exact
uninterrupted-versus-split EMA parameter, buffer, update-event, optimizer, and
RNG equivalence in six fresh CPU/MPS processes. Decision 0054 and
`research/vision-models/yolox-evaluator-conformance-v2.json` prove generated
CPU/MPS evaluator transport, postprocessing/NMS, inverse resize, and the
predeclared synthetic COCO oracle. The current hash chain is
`research/vision-models/yolox-training-mechanism-index-v2.json`.

These passes are mechanism evidence only. They do not evaluate learned
weights, measure model quality, emit an authorized real-data trainer
configuration, accept a starting checkpoint, or close any human, locked-test,
Windows-native, selection, or cutover gate.

Decision 0056 and
`research/vision-models/yolox-pretraining-freeze-v2.json` add a separate,
fail-closed publication boundary. Generated fixtures prove exact policy,
source/mechanism/dependency, detector-arm, and synthetic-budget validation;
byte-identical fresh-process receipts; and atomic concurrent no-overwrite
publication. The current implementation intentionally accepts synthetic
budget evidence only. The tracked policy leaves the real starting-point
decision, numeric search/product budget, installed environment, private
detector arm, and actual Film Room freeze receipt open. A generated receipt is
not a runtime-budget choice, an expansion of the existing model-training
scope, training-execution readiness, a model-quality result, or candidate
promotion.

Decision 0060 and
`research/vision-models/yolox-training-environment-execution-v2.json`
separately close the exact disposable Darwin-arm64 environment-execution gate
for the frozen Decision 0056 lock. The receipt binds harness revision
`0b62a34e6b665139ec26bc720997cae3589a0248`, exact input and lock bytes, three
fresh CPU processes, three fresh MPS processes, uninterrupted-versus-split
state equivalence, corruption rejection, and atomic no-overwrite checkpoint
publication. It retains no checkpoint or weights and does not authorize a
private detector arm, an actual training freeze, real training, evaluation,
candidate selection, Windows execution, or cutover.

### 3. Validate incremental local feedback

- Prototype one restrained Inspect entry for order feedback and exact-frame
  observation correction.
- Keep editorial usefulness, Review decisions, and Vision corrections in
  visibly different paths.
- Save only to synthetic in-memory state in the prototype, and show the future
  local-only save and package consequences explicitly.
- Prove the complete click-through, failure recovery, package inspection, and
  responsive containment mechanically.
- Obtain an operator disposition on the exact candidate before production
  contracts or implementation.

Exit: the fingerprinted synthetic candidate is approved, revised, or rejected
by the operator. Mechanical checks alone do not satisfy this exit.

Current disposition: after the exact generated candidate was opened and the
gate was named, the operator instructed the product session to continue with
“next.” Decision
[0058](../../decisions/0058-local-analysis-feedback-production-contract.md)
records that direction without claiming operator comprehension or preference.
The bounded production slice now uses input-bound analysis identities, atomic
local SQLite records, a durable package intent, and an explicit verified
no-overwrite ZIP with fresh-process recovery. It does not create geometry,
ground truth, a transfer, or a human-calibration receipt.

### 4. Accumulate and close the human calibration gate

- Retain the operator's completed 30-frame hosted seat. Do not ask for a repeat.
- The operator chooses one genuinely different person for a new active seat.
- That person completes the same 30-frame task without seeing the first labels.
- Close blind review only after both active seats are complete.
- Compute comparison, complete separate adjudication where required, and
  promote the exact resolved snapshot into a new local no-overwrite workspace.
- Freeze worked examples and record the explicit human calibration approval.
- Product-use corrections may accumulate as a separate candidate pool, but
  they do not replace the frozen representative calibration workspace. An
  error-only sample is not representative.

Exit: calibration is human-approved and machine-bound to the exact resolution
snapshot. Synthetic or agent attempts cannot satisfy it.

### 5. Complete the annotation campaign

- Annotate and independently verify train/validation frames.
- Complete the blinded subset and adjudications.
- Keep the locked test semantically closed.
- Compile IAA, ball-density, uniform-control, and readiness receipts.

Exit: every training/validation frame has a canonical human resolution, IAA
and sampling gates pass, and the operator explicitly marks the campaign ready.

### 6. Train and select

- Export one hash-bound private COCO dataset.
- Obtain the separate human/operator disposition for the starting point,
  candidate/checkpoint rights, exact dependencies, seeds, search limits,
  representative event, packaged wall clock, memory, model size, and package
  growth.
- Extend the Decision 0056 boundary only through separately reviewed authority,
  then bind the ignored detector arm and exact external budget bytes into one
  ignored no-overwrite `TRAINING-FREEZE.json`. Revalidate its exact hashes
  immediately before any future trainer import or invocation.
- Run identical five-run candidate comparisons on validation only.
- Select one pipeline with a human receipt.
- Open the selected-candidate and incumbent-comparator locked-test slots once,
  only after evaluation authorization is explicit.

Exit: one human-selected, provenance-complete, reproducible candidate with
explicit rights and intended-distribution disposition plus honest quality and
uncertainty evidence. This is still not app cutover.

### 7. Integrate in shadow

- Convert the selected detector to the macOS runtime.
- Decide and implement the Windows runtime for the same observation contract.
- Verify decoded parity, person/ball/pose behavior, product feature
  availability, queue overlap, action tags, empty-state behavior, interruption,
  wall time, memory, and package size.
- Keep the incumbent available until the exact packaged shadow gate passes.

Exit: a bounded product decision may authorize cutover.

### 8. Rebuild and validate both desktop platforms

**Historical — superseded by Decision 0070:** the W2 cross-build and structural sub-gate was closed only for the
candidate bound by
`docs/provenance/receipts/windows-unsigned-w2-2026-08-02.json`. The current
signed macOS receipt binds source `e032fb9`, while that W2 receipt binds
`5b19767`; they are no longer same-source artifacts. This does not close the
Windows-native encounter, clean-account macOS install, support, compatibility,
license, or supported-redistribution gates. Decision 0055 still governs only
the older exact unsigned files already on the beta page. Decision 0063 binds
the August 10 macOS candidate and public preview while withholding replacement
artifact publication.

- Preserve the exact macOS and Windows receipts without claiming they share a
  source revision; rebuild Windows from current source before restoring that
  claim.
- Execute real footage, output, editor-package, recovery, accessibility, and
  supported-window encounters.
- Resolve the packaged-dependency license boundary before transferring the new
  Windows candidate to a hosted runner or replacing either public download.
- Run the native Windows install, launch, sidecar, workflow, recovery,
  uninstall, and performance walk before Windows signing.
- Update Help, compatibility, known issues, release notes, and beta-site claims
  from exact artifacts and distinguish test availability from verified support.
- Publish replacements only through new hash-bound keys with absence,
  no-overwrite, authenticated readback, public full-byte readback, and exact
  Pages-deployment receipts.

Exit: exact same-revision platform artifacts have completed their native gates
and are reviewable for supported beta redistribution. The earlier Decision
0055 test downloads do not satisfy this exit.

## Continuous-work rule

Continue through mechanical, reversible work without stopping for routine
status checkpoints. Pause only when the next action requires:

- a human annotation, approval, or subjective product encounter;
- a new authorization scope, private-data transfer, or locked-test opening;
- a Windows machine or another external environment;
- a reviewed license disposition, new third-party transfer, Windows host, or
  replacement-distribution authority beyond Decision 0059; or
- a material product choice not already governed by the baseline.

Each pause must name the exact completed revision, evidence, unresolved choice,
and safe next command. “Tests passed” is never represented as human approval.
