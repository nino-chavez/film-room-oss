# Decision 0053 — test one hash-pinned YOLOX-Tiny MPS model/loss port

Date: 2026-07-25
Status: accepted for `codex/film-room-yolox-mps-model-port`
Repository base: `f1e098a821209b1cc6fcf02e4b6c6c884575ba35`

## Context

Decision 0052 preserved a clean exact-source result: the two-class YOLOX-Tiny
model completed two byte-reproducible synthetic optimizer steps on CPU, while
MPS contradicted with `invalid type: 'torch.mps.FloatTensor'`. An isolated
tensor reproduction confirmed that PyTorch 2.7.0 rejects the pinned upstream
pattern that converts a CPU grid by passing the string returned from
`mps_tensor.type()` back into `.type(...)`.

The pinned training head already uses `.type_as(xin[0])` for stride state. A
one-line temporary source port can apply the same device-and-dtype preserving
idiom to its grid. That is the smallest test of the diagnosed incompatibility.
It does not port the upstream Trainer.

## Decision

1. Start from the same exact 161-file YOLOX source archive and validate its
   complete content map plus audited trainer-preflight files before changing
   any disposable source byte.
2. Require the exact original `yolox/models/yolo_head.py` SHA-256, the tracked
   patch SHA-256, one exact original fragment, and the exact expected patched
   file SHA-256.
3. Apply the one-line temporary source port only inside the newly extracted
   disposable tree: change the training grid conversion from `.type(dtype)`
   to `.type_as(output)`. Never edit the archive or retain the extracted port.
4. Repeat one CPU synthetic optimizer step and require its stable CPU oracle
   fields to be byte-identical to the preserved unpatched receipt.
5. Repeat the same MPS optimizer step with PyTorch MPS CPU fallback rejected
   before Torch import. Require finite losses and gradients plus an observed
   parameter update for support; preserve any invariant or runtime failure as
   a contradiction.
6. Keep the same exact locked environment, network/checkpoint guards, random
   initialization, two fixed synthetic targets, and no private footage.
   Require a fresh process with no preloaded Torch or YOLOX modules, then
   verify the executed YOLOX package, head, and experiment module paths are
   under the current exact extracted source root.
7. Retain no weights. Do not invoke a data loader, augmentation, scheduler,
   EMA, evaluator, checkpoint path, or the upstream Trainer.
8. Decoded MPS inference remains untested: the exact upstream decode path
   has separate `.type(dtype)` uses and is outside this model/loss port.
9. Preserve all cumulative Decisions 0044, 0047, 0050, 0051, and 0052 gates.
   A pass proves neither full training nor model quality and authorizes no
   data, selection, product cutover, or Ultralytics removal.

## Meaning of a pass

A pass proves only that the exact one-line temporary source port preserves the
frozen CPU oracle and lets the model/loss/optimizer mechanism complete on MPS
without CPU fallback. It narrows the later audited Trainer port.

It does not port the upstream Trainer, test decoded MPS inference, produce a
useful detector, access any private event, measure quality, or create
distributable weights. There are no retained weights.

## Observed exact-harness result

Harness `700f3dae8a73aef2fabdab1c663c047f88fb61fa` verified and executed
the exact temporary port. Its stable CPU oracle fields remained byte-identical
to the unpatched receipt. MPS still contradicted with
`invalid type: 'torch.mps.FloatTensor'`.

This preserves the causal result: changing only the training-grid conversion
is necessary but insufficient. The next reachable assignment/loss path
contains the same unsupported type-string idiom in `yolox/utils/boxes.py`,
and `yolox/models/losses.py` contains another later occurrence. Neither is
silently included in this one-line patch. The receipt is
`research/vision-models/yolox-mps-model-port-v2.json`.

## Remaining gates

All remaining gates in Decision 0052 remain cumulative, including the six
operator authorization scopes, third training-side event, human calibration
and annotation, exact trainer configuration and dependency lock, complete
CPU/MPS Trainer port, five-seed evaluation, locked test, Core ML parity,
packaging, pose-provider replacement, and product cutover.

## Rollback

Mechanical rollback removes this decision, tracked patch, port probe, tests,
and synthetic receipt. The one-line temporary source port, environment, model,
and optimizer are not repository state. The extracted source, model, and
optimizer disappear when the probe exits; the probe creates or retains no
environment. Disposal of the separately created external environment and
cache remains an operator cleanup step.
