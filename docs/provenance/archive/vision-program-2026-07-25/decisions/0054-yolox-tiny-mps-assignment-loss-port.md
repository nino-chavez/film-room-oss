# Decision 0054 — test YOLOX-Tiny MPS assignment and IOU-loss type ports

Date: 2026-07-25
Status: accepted for `codex/film-room-yolox-mps-assignment-loss-port`
Repository base: `1a144de9253b4b3e73242142b59ef235dc4637d2`

## Context

Decision 0053 proved that changing only the exact training-grid conversion is
necessary but insufficient: CPU retained its stable oracle, while MPS reached
another pinned-source `torch.mps.FloatTensor` type-string failure. The exact
training control flow next enters `bboxes_iou`, and later `IOUloss`; both use
the same unsupported `.type(tl.type())` idiom.

This tranche adds only those assignment and IOU-loss type conversions on top
of the preserved one-line grid port. It does not port the upstream Trainer.

## Decision

1. Validate the exact source archive, complete content map, audited files, and
   the preserved one-line contradiction receipt before any temporary edit.
2. Reapply the exact hash-pinned grid patch from Decision 0053.
3. Require exact original and patched SHA-256 values for
   `yolox/utils/boxes.py` and `yolox/models/losses.py`. Apply one replacement
   per file inside the disposable extracted tree:
   `.type(tl.type())` becomes `.type_as(tl)`.
4. Bind the two additional changes to one tracked, independently applicable
   patch artifact with an embedded SHA-256.
5. Require a fresh process, reject MPS CPU fallback before Torch import, and
   verify the executed YOLOX package, head, boxes, losses, and experiment
   modules all resolve under the current exact extracted root.
6. Run one CPU optimizer step and require its stable CPU oracle fields to match
   the preserved one-line-port receipt exactly.
7. Run the same synthetic step on MPS. Require finite losses and gradients and
   an observed trainable-parameter change for support; retain any runtime or
   invariant failure as a contradiction.
8. Keep the same exact environment, guards, two classes, fixed targets, and
   random initialization. Use no private footage and retain no weights.
9. Decoded MPS inference remains untested. Do not invoke the upstream Trainer,
   data loader, augmentation, scheduler, EMA, evaluator, or checkpoint path.
10. Preserve all cumulative authorization, data, human-calibration,
    evaluation, distribution, Core ML, pose-provider, and product-cutover
    gates from Decisions 0044, 0047, and 0050–0053.

## Meaning of a pass

A pass proves only that the three explicit device/dtype conversions preserve
the frozen CPU mechanism oracle and let one synthetic model/loss/optimizer step
complete on MPS without CPU fallback.

It does not port the upstream Trainer, create useful weights, measure detector
quality, authorize data, validate decoded inference, select a model, replace
Ultralytics, or change Film Room.

## Observed exact-harness result

Harness `e14317209c5d512b2a3149b7a7e5de002ff8b323` verified and
executed the exact three temporary conversions. The stable CPU oracle fields
remained identical to the preserved one-line-port receipt. MPS completed the
synthetic step with finite losses and gradients, `220` of `240`
gradient-bearing parameters nonzero, and a changed post-step parameter digest.
MPS CPU fallback was disabled before Torch import.

This satisfies only the MPS model/loss/optimizer-step mechanism boundary.
CPU/MPS numerical outputs are not claimed byte-identical, and no numerical
cross-device tolerance was approved or measured. The exact receipt is
`research/vision-models/yolox-mps-assignment-loss-port-v2.json`.

## Remaining gates

Even after a pass, the full Trainer still hardcodes CUDA device selection,
CUDA AMP/scaling, CUDA distributed wrapping, and CUDA cache behavior; random
resize also allocates with `.cuda()`. Those sites require a separate audited
Trainer design. All Decision 0052 human/data/training/evaluation/distribution
gates remain cumulative.

## Rollback

Mechanical rollback removes this decision, two-line patch, probe, tests, and
synthetic receipt. The probe creates or retains no environment or weights.
Extracted source, model, and optimizer disappear when the process exits; the
separately created external environment/cache requires explicit operator
cleanup.
