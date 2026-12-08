# Decision 0055 — port one YOLOX-Tiny Trainer loop to CPU and MPS

Date: 2026-07-26
Status: accepted for `codex/film-room-yolox-mps-trainer-loop-port`
Repository base: `7af71e45cba64bd48598246d3b689723e637c5b7`

## Context

Decision 0054 proved one exact synthetic YOLOX-Tiny model, loss, backward, and
optimizer step on MPS after three device/type conversions. It deliberately did
not invoke the upstream `Trainer`. The pinned Trainer remains CUDA-specific in
device selection, prefetch, AMP, distributed setup, random resize, logging,
checkpointing, evaluation, and memory reporting.

The next honest boundary is not "training works." It is whether the real
single-process `Trainer.train()` control flow can perform one synthetic
iteration on CPU and MPS while every production service stays fail-closed.

## Decision

1. Start from the exact positive Decision 0054 source, environment, receipt,
   seeds, input, targets, model, optimizer, and no-fallback boundary.
2. Reapply the three exact model/loss ports only inside disposable extracted
   source.
3. Apply one hash-pinned patch to exact source bytes for:
   - explicit single-device selection in an isolated `synthetic_probe` mode;
   - an exact probe-only data-package import boundary so the mechanism
     environment does not pretend to contain the unapproved COCO dependency;
   - synchronous CPU/MPS prefetch while retaining the existing CUDA stream
     path outside that mode;
   - device-aware random-resize allocation and Trainer call plumbing;
   - lazy TensorBoard import so the exact locked environment needs no
     unapproved dependency;
   - device-neutral disabled autocast in assignment; and
   - CUDA cache clearing only for CUDA tensors.
4. The synthetic mode must reject AMP, distributed execution, resume or
   checkpoint input, cache, occupy-memory, EMA, checkpoint history, and all
   external loggers.
   Normal data-package imports remain unchanged when the exact probe flag is
   absent.
5. It must skip model-summary inference, evaluator creation, no-augmentation
   mutation, recursive experiment rendering, random resize execution,
   checkpoint save, and evaluation. It may not create the configured output
   directory.
6. Invoke the actual exact `yolox.core.Trainer.train` entry point for one epoch
   and one already-batched synthetic loader item on CPU and MPS.
   Observe the pre-step digest and learning rates from a required synthetic
   Trainer hook without pre-creating or replacing the optimizer.
7. Block and count file/directory/checkpoint writes during Trainer
   construction and execution. Continue to block network and checkpoint loads.
   Guard built-in, `io`, `pathlib`, OS-audited mutation, and Torch
   serialization paths. A guard violation is a hard probe failure and may not
   be converted into a device contradiction.
8. Require the stable CPU loss, gradient, and parameter-digest fields to match
   the Decision 0054 mechanism receipt. On MPS require finite loss/gradients and
   an observed parameter update with CPU fallback disabled.
9. Verify every imported Trainer, prefetch, experiment, model, loss, and box
   module resolves below the current exact extracted source root.
   Count the source-level CPU assignment fallback, forbid it in synthetic mode,
   and require exactly zero attempts on both CPU and MPS.
10. Retain no source tree, optimizer, model, output, or trained weights. Access
    no private footage, datasets, annotations, or checkpoints.

## Meaning of a pass

A pass supports only one random-initialized, single-device, full Trainer loop
iteration on CPU and MPS. It proves that the narrow control-flow port is real
and that the probe cannot silently emit production artifacts.

It does not validate a useful training run, multiple iterations or epochs,
data loading or augmentation, random-resize execution, AMP, distributed
training, OOM recovery, checkpoint resume/save, EMA, evaluation, decoded MPS
inference, model quality, candidate selection, or Film Room product cutover.

## Remaining gates

Before either available event may be used, the maintainer must explicitly
authorize footage and label use and approve the label policy. A subsequent
data-backed tranche needs controlled train/validation separation, multiple
iterations and epochs, checkpoint provenance and recovery, evaluation,
human-calibrated quality thresholds, and comparison against the existing
detector. AMP, distributed execution, and CUDA OOM fallback remain separate
engineering choices rather than implied parts of this MPS proof.
The first exact encounter also proved that real Trainer import otherwise
requires the absent `pycocotools` package; a data-backed run must add and lock
that dependency rather than inheriting this probe-only import boundary.
The second exact encounter stopped before model execution when rendering the
probe-injected loader method recursively traversed the experiment. The final
port therefore skips experiment rendering only in synthetic mode.
The third exact encounter completed CPU but exposed a harness distortion:
pre-creating the optimizer for observation changed the Trainer's post-step
bytes. The final observer executes inside `train_one_iter` after backward and
preserves the Trainer's native optimizer-creation order.

All authorization, data, IAA/adjudication, third-independent-event,
trained-weight Core ML parity, packaging, pose-provider replacement, and
product-cutover gates in Decisions 0044, 0047, and 0050–0054 remain cumulative
and unchanged. This mechanism result waives none of them.

## Rollback

Mechanical rollback removes this decision, the single-device patch, probe,
test, script entry, and synthetic receipt. The probe edits only disposable
exact source and retains no weights or output. The separately created locked
external environment/cache remains an operator-owned cleanup item.
