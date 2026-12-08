# Decision 0050 — rebaseline Film Room Vision and the Windows continuation

Status: accepted for bounded integration and continued development on
2026-07-28. Human annotation, model selection, product cutover, Windows
execution approval, and release approval remain separate gates.

Current desktop base:
`8f29e1f` (`checkpoint: preserve desktop rebuild and beta site`)

## Context

The Film Room-owned vision program continued on a branch that diverged before
the approved Desktop Review, shared shell, native utilities, and beta-site
rebuild. That branch contains useful annotation, dataset, evaluator, model
probe, and CPU/MPS trainer work. It also uses Decision numbers 0042–0056 for a
different product history and carries an obsolete desktop surface.

Merging that branch would silently roll the product back and collide with the
current Desktop decisions. Losing it would discard the most advanced owned
model work. The Windows source and build path also still exist, but the large
ignored vendor tree and unsigned installer are not present in this checkout.
The last Windows installer predates the current desktop and remains
execution-unverified on Windows.

## Product boundary

Film Room will own a narrow, local observation engine that can report:

- person rectangles and confidence;
- volleyball rectangles and confidence;
- the pose evidence required by explicitly retained product features; and
- engine, model, coordinate-system, frame, and artifact provenance.

The engine supplies observations to Film Room's feature and attention-ordering
logic. It does not decide Keep, Highlight, or Reject; learn editorial taste;
identify athletes; coach players; or make a publication decision. The operator
remains the author of every editorial decision.

The replacement must not copy or convert Ultralytics source, configuration,
serialization, or bundled weights. Historical Ultralytics output may remain a
labelled comparator, never ground truth. Permissive source licensing does not
settle checkpoint, pretraining-data, dataset, final-weight, or distribution
rights.

## Integration decision

1. The approved desktop and beta-site checkpoint remains the integration base.
2. Restore only the isolated Vision implementation, tests, annotation
   prototypes, dataset contracts, and model receipts from the divergent
   branch.
3. Preserve the old Vision Decisions 0042–0056 verbatim under
   `docs/provenance/archive/vision-program-2026-07-25/`. Their decision numbers
   are historical within that archive and do not compete with current
   Decisions 0042–0050.
4. Decision 0050 is the current authority for continuing Film Room Vision.
   Historical probe tests may cite the archived decisions that defined their
   exact mechanism boundary.
5. Keep private footage, extracted frames, human labels, authorization
   records, exported datasets, and trained artifacts outside Git or beneath
   existing ignored local paths.
6. Keep the Vision Lab as a local internal annotation and adjudication tool.
   It is not a production Film Room workflow screen, a beta feature, or a
   substitute for human evidence.
7. Keep the current macOS application functional until a replacement engine
   passes the observation, behavior, performance, package, and operator gates.
   Removing the incumbent earlier would turn Analyze into a broken or
   materially weaker product.

## Current evidence

### Data and human workflow

The private v2 corpus exists locally:

- 1,008 frames total;
- 576 train, 216 validation, and 216 locked-test frames;
- three assigned training event aliases, one validation event alias, and one
  locked-test event alias;
- zero canonical human resolutions across the 1,008-frame campaign; and
- a 30-frame second calibration workspace with one sealed primary attempt
  awaiting blind verification and 29 unreviewed frames.

The private authorization record allows local analysis, human annotation, and
model training. Validation/test evaluation and derived-weight distribution are
undecided. Third-party transfer is denied. Those scopes are independent:
training authorization does not authorize locked-test access, model
distribution, upload, or transfer.

The manifest remains `campaign_ready: false`,
`calibration_complete: false`, `blind_iaa_passed: false`,
`uniform_control_complete: false`, and
`production_cutover_eligible: false`. Source availability must not be reported
as completed annotation or training readiness.

### Candidate mechanisms

- Apple Vision human rectangles were disconfirmed for the small, crowded court
  subjects Film Room needs. Apple body pose remains only a candidate provider.
- D-FINE-N random-initialized synthetic CPU inference passed, but its tested
  upstream deploy graph contradicted the direct Core ML conversion path.
- YOLOX-Tiny random-initialized raw Core ML graph save, reload, repeated CPU
  prediction, and numerical parity passed as a narrow mechanism proof.
- The exact YOLOX-Tiny model, loss, assignment, and single-device Trainer path
  was ported and exercised on CPU and Apple MPS with fallback disabled.
- The production-like YOLOX COCO loader and augmentation path completed eight
  random-initialized Trainer steps over two epochs on a four-image generated
  fixture on CPU and MPS.
- No real footage entered those trainer probes. No useful training run,
  accepted checkpoint, retained trained weights, decoded detector parity,
  quality result, runtime model, or production cutover exists.

There are currently zero eligible detector candidates under the frozen
provenance and human-evidence rules.

## Continuation sequence

Mechanical engineering and human evidence proceed as two explicit lanes.

### Mechanical lane

1. Integrate and run the complete Vision v2 mechanism suite from the current
   desktop base.
2. Add a safe, hash-bound checkpoint and fresh-process resume contract. Prove
   uninterrupted versus split-run equivalence on a generated fixture before
   claiming recovery.
3. Exercise random resize, no-augmentation/L1 transition, evaluation wiring,
   interruption, and bounded failure recovery without private data.
4. Freeze the exact training environment, runtime budget, candidate
   provenance, and export boundary before a real training run.
5. Convert a trained selected candidate to the production runtime and prove
   decoded output and product-feature parity before app integration.

### Human/data lane

1. Review the Vision Lab against the actual calibration task and approve or
   revise the ontology and worked-example protocol.
2. Complete two independent calibration attempts and adjudication for all 30
   frames.
3. Record the human calibration approval, then complete the v2 annotation and
   blind-verification campaign.
4. Compile IAA, ball-density, uniform-control, and locked-test-readiness
   evidence. An agent may compute metrics; only the authorized humans may
   supply human attempts, independence, calibration approval, or model
   selection.
5. Export train/validation data and run the frozen candidate comparison.
   Locked test remains closed until evaluation authorization and the
   hash-bound selection receipt exist.

The lanes join only after both are complete. A trainer that runs does not make
unreviewed labels usable, and completed labels do not make an unproven trainer
or checkpoint eligible.

## Windows continuation

The Windows port is preserved, not deleted. The repository retains the
cross-build scripts, Tauri Windows configuration, structural verifier, and
W3 execution checklist. The ignored Windows Python/FFmpeg vendor tree and
unsigned NSIS installer are reproducible artifacts rather than source and are
currently absent.

Do not restore the old installer to the beta site as if it represented the
current app. Rebuild Windows after the current desktop source and analysis
runtime boundary are integrated:

1. regenerate and structurally verify the Windows vendor/runtime inputs;
2. cross-build a current unsigned NSIS candidate;
3. run the full native W3 install, launch, folder picker, analysis, Review,
   Deliver, Handoff, recovery, uninstall, and performance walk on Windows;
4. update compatibility and beta-site copy from that exact result; and
5. sign only after the unsigned native walk passes.

The eventual owned detector must have an explicit Windows runtime decision.
A macOS Core ML cutover alone does not complete Windows.

## What this decision does not approve

This decision does not approve:

- any human annotation attempt or independence claim;
- locked validation/test use beyond the private authorization record;
- any public checkpoint, pretrained-data lineage, or final weight;
- a useful or selected model;
- replacement of the production analysis engine;
- inclusion of Vision Lab in the desktop product;
- Windows execution behavior;
- beta distribution, signing, or release readiness; or
- any editorial automation.

## Rollback

Rollback may remove the current integration commit while preserving the
desktop checkpoint and the archived Vision history. It must not delete private
operator data or reinterpret the absence of a generated artifact as evidence
that the source program never existed.
