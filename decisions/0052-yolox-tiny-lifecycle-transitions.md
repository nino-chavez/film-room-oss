# Decision 0052 — prove exact YOLOX lifecycle transitions

Date: 2026-07-29
Status: accepted as the next generated-data-only mechanical continuation of
Decision 0051. Human evidence, private data, real training, candidate
selection, Windows execution, and product cutover remain separate gates.
Repository base: `45f7c5a08746b8ce2e45821a9c2a118831f79552`

## Context

Decision 0051 proved safe, fresh-process recovery for the bounded Decision
0050 configuration. Two lifecycle paths still had not executed: the late
training Mosaic/L1 transition and the production random-resize path.

Review also found an evidence defect. The Decision 0050 and 0051 receipts
authored `mosaic_scale=[0.1,2.0]`, but exact pinned
`exps/default/yolox_tiny.py` uses `(0.5,1.5)`. Neither earlier probe overrode
that value, so their training and recovery mechanisms really executed at
`(0.5,1.5)`, while their authored configuration identity was inaccurate.
Those receipts remain immutable historical evidence. This decision records
the contradiction append-only and derives the new configuration from the
live experiment and wrapped dataset.

## Decision

1. Continue from exact Decision 0051, including its source archive, locked
   environment, cumulative ports, and generated four-image COCO fixture.
2. Derive and assert the exact live YOLOX-Tiny experiment before applying the
   bounded probe overrides. In particular, require `mosaic_scale=(0.5,1.5)`
   and the source `random_size=(10,20)`. The probe then sets
   `random_size=(12,12)` so its single resize choice is deterministically
   `384×384`.
3. Run four epochs of four steps with `no_aug_epochs=1`, warmup disabled,
   EMA disabled, evaluation absent, zero data-loader workers (main-process
   loading), no cache, no AMP, and no distributed execution.
4. Execute the pinned epoch-three control transition: close the Mosaic batch
   sampler, enable head L1, and change the evaluation interval from 10 to 1.
   Suppress and record only the transition's `last_mosaic_epoch` checkpoint
   request. All output remains forbidden.
5. Instrument `MosaicDetection` at materialization time. The exact eager
   prefetch oracle is materializations 1–9 through the Mosaic/affine branch
   and 10–17 through the single-image branch. Step 9 is therefore a real
   Mosaic-plus-L1 hybrid: it was materialized before the epoch-three control
   transition. The mutable dataset flag observed during a trained step is not
   accepted as branch evidence.
6. Do not call the result “all augmentation disabled.” Closing Mosaic also
   removes Mosaic affine/mixup from later materializations, but the
   single-image transform retains HSV and probabilistic horizontal flip.
7. Execute exactly one device-local random resize after global step 10.
   Require steps 1–10 to enter the model at `416×416`; require steps 11–16 to
   arrive raw at `416×416`, then be interpolated to `384×384`, with target
   coordinates scaled exactly by `384/416`.
8. Require L1 disabled with exactly zero L1 loss on steps 1–8 and enabled with
   finite positive L1 loss on steps 9–16. Require every loss and gradient
   finite, every step to update parameters, and every learning rate to equal
   the pinned scheduler.
9. Run two CPU repetitions and one MPS repetition in three fresh processes.
   Require exact CPU fixture, materialization, preprocessing, lifecycle,
   trace, final model, optimizer, RNG, and combined-state equality. Require
   MPS to complete with the same categorical lifecycle and zero CPU
   assignment fallback; do not require CPU/MPS numeric digest equality.
10. Keep real paths and footage, network, checkpoint load/save, retained
    weights, EMA, evaluator/AP, decoded inference, model-quality measurement,
    candidate selection, and product cutover outside this decision.

## Meaning of a pass

A pass supports only the exact pinned Trainer's late Mosaic-control/L1
transition, its eager-prefetch crossover, and one fixed-choice device-local
multiscale resize on generated data on CPU and MPS. It also corrects the
historical authored Mosaic-scale identity without relabeling or rewriting the
earlier mechanism evidence.

A pass does not prove complete augmentation shutdown, stochastic multiscale
coverage, recovery under this lifecycle configuration, EMA, evaluator
conformance, AP or model quality, useful weights, real-data readiness,
packaging, selection, or cutover.

## Remaining gates

Decision 0053 should add EMA model state, buffers, and update count to
fresh-process recovery. Decision 0054 should separately port evaluator device
and prediction transport and use a generated validation oracle; any AP there
is synthetic evaluator conformance, never model quality.

The six private-data and training authorizations, label policy, calibration,
blind IAA, adjudication, and a third independent training-side event remain
human gates. `jpo` remains locked test data and `event-05` remains only a
candidate training event. No real footage or real label has been accessed.

## Rollback

Mechanical rollback removes this decision, the exact lifecycle observer port,
probe, test, script entries, and receipt. The generated fixture, extracted
source, model, optimizer, and weights exist only under fresh-process
disposable temporary roots.
