# Decision 0056 — exercise the production-like YOLOX COCO Trainer path

Date: 2026-07-26
Status: accepted for `codex/film-room-yolox-production-trainer-smoke`
Repository base: `f2c057f941ba325cac8a829f48076fec14397fdd`

## Context

Decision 0055 proved one exact random-initialized YOLOX-Tiny
`Trainer.train()` iteration on CPU and MPS. It deliberately substituted one
already-batched synthetic item and excluded the COCO dependency. That is useful
mechanism evidence, but it does not prove the production data path or repeated
Trainer behavior.

Film Room has two private source-event candidates available locally. Decision
0051 already inventoried them: `jpo` is reserved for test, and `event-05` is a
training candidate. Neither event is authorized for this tranche, and two
events do not satisfy the independent three-event calibration plan.

## Decision

1. Continue from exact Decision 0055 source, ports, environment provenance, and
   receipt. Add an exact hash-locked `pycocotools==2.0.11` environment rather
   than inheriting an ambient COCO implementation.
2. Before installing write guards, create a disposable synthetic COCO fixture
   containing exactly four generated, non-photographic PNGs under
   `images/train/` and one `annotations/instances_train.json`.
   Use COCO category IDs `1=person` and `2=volleyball`; require the loader to
   transform them to YOLOX class IDs `0` and `1`.
3. Invoke the actual pinned
   `Exp.get_data_loader → COCODataset → MosaicDetection → TrainTransform →
   InfiniteSampler → YoloBatchSampler → DataLoader → DataPrefetcher → Trainer`
   path. Do not monkeypatch, replace, or wrap `get_data_loader`.
4. Configure exact YOLOX-Tiny depth `0.33`, width `0.375`, input
   `416×416`, two classes, seed `1103`, batch size `1`, four iterations per
   epoch, and two epochs. Seed Python, NumPy, and Torch. Use zero data workers,
   disabled pinning, no cache, and the Film Room `images/train` path override.
5. Keep upstream mosaic, HSV, flip, affine, scale, shear, and translation
   behavior active. Keep mixup disabled by the pinned Tiny experiment.
   Record the exact augmentation configuration in the receipt.
6. Add a distinct `synthetic_coco_probe` Trainer boundary. It must import the
   real data package while sharing only the narrow single-device mechanics
   needed by Decision 0055. It must reject AMP, distributed execution,
   resume/checkpoint input, caching, occupy-memory, EMA, checkpoint history,
   evaluation, and external loggers.
7. Skip the no-augmentation transition, checkpoint lifecycle, evaluation, and
   random resize in this probe. The latter normally triggers after ten steps;
   this eight-step smoke does not claim it. Do not create an output directory,
   checkpoint, log, cache, model artifact, or retained weights.
8. Record every trained step’s epoch/iteration, input and target digests,
   observed internal class IDs, finite component losses and gradients,
   optimizer learning rates, and pre/post parameter digests. Require exactly
   one optimizer update per trained step and verify scheduler values against
   the pinned upstream scheduler.
9. Run the CPU path twice from freshly seeded model/data state and require an
   exact stable trace and final digest. Run the same structure on MPS with
   `PYTORCH_ENABLE_MPS_FALLBACK=0`; require finite loss/gradients, parameter
   updates, and zero source-level CPU assignment fallback attempts.
10. Block and count all network access, checkpoint loads, and file/directory
    writes during Trainer construction and execution. A guard violation is a
    hard probe failure, not a device contradiction. Verify every executed
    YOLOX data, Trainer, experiment, model, loss, and box module resolves below
    the exact disposable source root.
11. Hash the fixture by relative path and bytes, but retain neither fixture nor
    extracted source. Use the exact claims
    `synthetic_coco_fixture_created=true`,
    `real_dataset_created=false`,
    `synthetic_training_smoke_performed=true`, and
    `real_training_run_performed=false`.

## Meaning of a pass

A pass supports only deterministic construction of a generated COCO fixture
and production-like loader/augmentation plus eight random-initialized Trainer
steps on CPU and MPS. It closes the loader and short multi-epoch mechanism gap
that Decision 0055 left open.

It is not private-footage authorization, human annotation, useful model
training, model quality, event separation, candidate selection, Core ML
conversion, packaged inference, pose-provider replacement, or product cutover.
The eagerly preloading `DataPrefetcher` may materialize one batch beyond the
eight trained batches; the receipt distinguishes trained-step evidence from
loader materialization.

## Deferred recovery boundary

Checkpoint save/resume is Decision 0057, not part of this smoke. The pinned
upstream checkpoint path uses broad serialization and does not bind Python,
NumPy, Torch/MPS RNG, sampler cursor, prefetched batch, resize state, fixture,
configuration, source, scheduler, or global-step identity. A later recovery
decision must define a safe format and prove fresh-process uninterrupted versus
split-run equivalence before any resume claim is allowed.

## Remaining gates

The maintainer must still explicitly authorize the six footage/label/training
scopes, approve the label policy, complete calibration/IAA and adjudication,
and provide one more genuinely independent training event. `jpo` remains the
locked test event; `event-05` remains only a candidate training event.

Random resize, no-augmentation/L1 transition, AMP, distributed execution,
EMA, evaluation, checkpoint recovery, OOM behavior, decoded MPS inference,
real trained-weight Core ML parity, package integration, quality thresholds,
pose-provider replacement, and cutover remain open.

## Rollback

Mechanical rollback removes this decision, the exact COCO-probe patch and
environment, probe, test, script entry, and receipt. The probe retains no
fixture, source, output, checkpoint, model, optimizer, or trained weights.
