# Decision 0052 — probe YOLOX-Tiny local backward feasibility

Date: 2026-07-25
Status: accepted for `codex/film-room-yolox-local-backward-smoke`
Repository base: `46943a5027f9df6576cf2b4c8eb2dbce845b0345`

## Context

Decision 0050 proved that the exact random-init YOLOX-Tiny raw inference graph
can cross the stable TorchScript-to-Core-ML boundary. Decision 0051 then bound
the two available private events without authorizing their use. The pinned
YOLOX Trainer remains CUDA-only: it hardcodes CUDA devices and `.cuda()`
allocation. There is no honest third training-side event, operator-authored
rights record, human calibration, or accepted starting checkpoint.

A smaller technical question can be answered without crossing any of those
boundaries: can the exact two-class YOLOX-Tiny model and upstream loss perform
one synthetic optimizer step on this Apple Silicon Mac? This is a mechanism
test of forward, assignment, loss, backward, gradients, and parameter update.
It does not port the upstream Trainer.

## Decision

1. Reuse the exact YOLOX revision, full archive identity, audited source
   hashes, Python 3.12.11 macOS-arm64 environment, and 25-distribution lock
   already frozen by Decision 0050.
2. Build exact YOLOX-Tiny at depth `0.33`, width `0.375`, `416×416`, two
   classes in order `person, volleyball`, and disabled mixup. Use random
   initialization with seed `1103`; load no checkpoint.
3. Use one deterministic synthetic tensor and two fixed synthetic `cxcywh`
   targets, one for each class. Read no footage, label, event inventory, or
   private dataset.
4. Set upstream warmup epochs to zero solely so the upstream optimizer factory
   emits its declared nonzero per-image learning rate for the one-step
   mechanism probe. Preserve the upstream three-group SGD construction.
5. On CPU, run the complete step twice from identical initialization. Require
   exact equality of losses, gradient evidence, and pre/post-step parameter
   digests. Require finite positive total loss, finite nonzero gradients, and
   an observed trainable-parameter change.
6. Run the same single step on MPS when the exact PyTorch build and current Mac
   expose it. A supported result requires the same finite-gradient and
   parameter-update invariants. An unsupported operator or runtime failure is
   recorded as a contradiction, not silently moved to CPU. Reject inherited
   PyTorch CPU fallback before importing Torch and keep CPU fallback disabled.
7. Block network and checkpoint loaders before importing the exact source.
   Retain no model state, optimizer state, extracted source, environment, or
   trained weights. Execute durable evidence only from a clean committed
   harness revision.
8. Keep every downstream readiness claim false. This synthetic optimizer step
   does not authorize private footage, create a dataset, complete human
   annotation, invoke or port the upstream Trainer, measure detector quality,
   select a candidate, replace Ultralytics, or change Film Room.

## Meaning of the result

A CPU pass proves the exact YOLOX model/loss/optimizer mechanism can complete
one reproducible local synthetic update on CPU. An MPS pass proves the same
bounded mechanism can complete on MPS. Neither pass establishes that a full
trainer loop, data loader, augmentation pipeline, scheduler, EMA, evaluation,
checkpointing, or recovery works on that device.

This is not real training. It does not produce useful weights. It provides no
evidence about person or volleyball detection and does not measure detector
quality.
The CPU and MPS results remain separate device-mechanism observations.

## Observed exact-harness result

Harness `295cc2360b4f93512cf953d5e1d972b4185da627` ran in the exact
25-distribution environment with MPS CPU fallback disabled. CPU completed two
byte-reproducible steps with finite losses and gradients and identical
parameter updates. MPS contradicted at the pinned upstream tensor-type
conversion with `invalid type: 'torch.mps.FloatTensor'`. A separate isolated
tensor reproduction confirmed that exact PyTorch MPS type-string failure.

This is evidence for a small audited source-port requirement, not evidence
that MPS generally cannot train YOLOX and not authority to edit upstream source
silently. The receipt is
`research/vision-models/yolox-local-backward-feasibility-v2.json`.

## Remaining gates

This list is cumulative with Decisions 0044, 0047, 0050, and 0051; this
mechanism probe waives none of their gates:

- an operator-authored private authorization record explicitly resolving all
  six scopes: local analysis, human annotation, model training,
  validation/test evaluation, third-party transfer, and derived-weight
  distribution;
- a third independent training-side event and source identities for the
  historical train/validation assignments;
- human ontology calibration, annotation, blind IAA, and adjudication;
- an audited CPU/MPS Trainer port or separately authorized CUDA environment;
- an exact training dependency lock and executable trainer configuration;
- exact data-loader, augmentation, batch, epoch, worker, device, AMP,
  scheduler, EMA, checkpoint, recovery, and resource-budget decisions;
- accepted random-init or safe checkpoint starting point;
- five-seed train/validation comparison and one locked-test opening;
- trained-weight Core ML conversion, preprocessing, decode, NMS, and native
  runtime parity;
- a local pose-provider replacement before Ultralytics removal.

## Rollback

Mechanical rollback removes this decision, the local-backward probe, its
tests, script registry entries, and its synthetic receipt. The probe creates
no retained weights, environment, dataset, annotation, product runtime, or
release artifact.
