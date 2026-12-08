# Decision 0054 — prove generated YOLOX evaluator conformance

Date: 2026-07-29
Status: accepted as the generated-data-only mechanical continuation of
Decision 0053. Human evidence, private data, real training, candidate
selection, Windows execution, and product cutover remain separate gates.
Repository base: `05eb906831611b249bd57335a6794ba8f470d160`

## Context

Decision 0053 proved exact EMA execution and safe recovery but deliberately
did not construct the evaluator. The pinned YOLOX `COCOEvaluator` hardcodes
CUDA tensor classes and CUDA statistics, writes predictions through an
unmanaged temporary JSON file, and cannot therefore represent Film Room's
local CPU/MPS boundary honestly.

Film Room already has a separate application evaluator for real Vision v2
campaigns. This decision concerns only the pinned YOLOX training evaluator:
can its validation loader, device transfer, raw-output postprocessing/NMS,
COCO prediction transport, and standard COCO evaluation execute correctly on
generated data?

## Decision

1. Continue from exact Decision 0053 and pin its receipt. Reapply the exact
   cumulative source ports only inside disposable extracted source.
2. Apply one independently reviewable evaluator-file port. It must:
   derive the model device and accept only CPU or MPS; move validation inputs
   there as float32; create statistics without a CUDA tensor constructor; and repair the
   existing JSON roundtrip so its file descriptor closes and its file is
   always removed from a worker-owned disposable directory. Reject
   distributed, half, TensorRT-checkpoint, CUDA, decoder, and testdev paths in
   the probe rather than expanding this patch.
3. Build two procedural, non-photographic 208×208 validation images with exact
   COCO person and volleyball boxes, then evaluate them at 416×416 to exercise
   inverse scaling. Use the production `COCODataset`, `ValTransform`,
   sequential sampler, zero-worker unpinned data loader, `COCOEvaluator`,
   `postprocess`, class-aware torchvision NMS, prediction conversion, JSON
   roundtrip, and standard pycocotools COCOeval path.
4. Use a deterministic device-local oracle module that emits raw YOLOX
   predictions for the generated boxes plus overlapping and below-threshold
   distractors. This tests filtering, NMS, category transport, inverse resize,
   and metric plumbing without pretending to test learned weights.
5. Run two fresh processes on CPU and one fresh process on MPS with CPU
   fallback disabled. Require exact repeated CPU prediction bytes, exact
   CPU/MPS semantic prediction equality, native input/raw/postprocessed tensor
   devices, two retained detections per image, both exact category IDs,
   worker-owned temporary-file cleanup, and the predeclared perfect generated
   COCO oracle result.
   Use one loader batch so timing is intentionally unobserved; do not compare
   CPU/MPS latency or make a performance claim.
6. Keep all source, images, annotations, predictions, and evaluator objects
   under disposable temporary roots. Forbid network, ambient checkpoint
   loading, source/testdev output, real paths, real footage, real labels,
   retained weights, and candidate or cutover claims.

## Meaning of a pass

A pass supports only full-precision, single-device evaluator mechanics for
the pinned generated boundary on CPU and MPS. A perfect AP value is expected
because the oracle emits the fixture's exact boxes. It is synthetic evaluator
conformance, not model quality, validation performance, generalization,
production parity, or evidence that YOLOX should be selected.

This decision does not evaluate the EMA or working model produced by training.
It does not authorize real validation/test access, locked-test use, training,
checkpoint retention, AMP, distributed evaluation, TensorRT, testdev output,
performance benchmarking, packaging, selection, or product cutover.

## Remaining gates

The six private-data/training authorizations, final label policy, calibration,
blind IAA, adjudication, a third independent training-side event, real
training, five-run comparison, locked validation/test governance, model-card
evidence, and product parity remain open human or later product gates. `jpo`
remains locked test data and `event-05` remains only a candidate training
event. No real footage or label is accessed here.

## Rollback

Mechanical rollback removes this decision, the temporary-source evaluator
patch, probe, tests, script entries, and generated receipt. It does not rewrite
Decision 0053 or its evidence and does not alter Film Room runtime or release
bytes.
