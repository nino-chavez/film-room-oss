# Decision 0053 — prove exact YOLOX EMA recovery

Date: 2026-07-29
Status: accepted as the generated-data-only mechanical continuation of
Decision 0052. Human evidence, private data, real training, candidate
selection, Windows execution, and product cutover remain separate gates.
Repository base: `b57cb43028da4de21a92985e907d87d8a80d2e91`

## Context

Decision 0051 proved safe fresh-process recovery for the exact generated-data
Trainer boundary without model exponential moving average (EMA). Decision
0052 separately proved the late Mosaic-control/L1 and fixed-choice resize
paths and corrected the live Mosaic scale to `(0.5,1.5)`.

The pinned Trainer enables `ModelEMA` in production. EMA owns a second full
model state, including parameters and buffers, plus an update counter that
changes the decay schedule. Restoring only the working model, optimizer, and
RNG would silently produce a different evaluation model after interruption.

## Decision

1. Continue from exact Decision 0052 and apply all cumulative source ports,
   but keep the D0052 lifecycle probe inactive. Use the smaller Decision 0051
   two-epoch, four-step-per-epoch recovery configuration so EMA recovery has
   one attributable variable.
2. Derive and assert the exact live YOLOX-Tiny experiment and wrapped dataset,
   including `mosaic_scale=(0.5,1.5)`. Run generated data only with
   `ema=true`, `no_aug_epochs=0`, zero data-loader workers (main-process
   loading), no random resize, no evaluator, no cache, no AMP, and no
   distributed execution.
3. Use the pinned `ModelEMA` decay base `0.9998`. Require its update counter
   to equal the global completed-step count: 0–7 before uninterrupted steps,
   4 at the epoch-one checkpoint and restored step-five boundary, and 8 after
   the final step.
4. Extend the safe checkpoint state with the complete EMA model
   `state_dict`, including buffers, and the integer EMA update count. Bind
   `ema=true`, decay, checkpoint/final counts, corrected Mosaic scale, exact
   cumulative ports, fixture, environment, device, progress, and source in
   the checkpoint identity.
5. Restore the working model and optimizer before loader construction, allow
   the Trainer to construct its device-local EMA model, then strictly load
   the saved EMA state and update count during the existing post-loader
   finalize callback. Validate scheduler and prefetched-batch identity and
   restore RNG last.
6. Run uninterrupted, split-save, and split-resume phases in three fresh
   processes per device. Require CPU concatenated trace, checkpoint versus
   loaded model/optimizer/EMA/RNG/full state, and final
   model/optimizer/EMA/RNG/combined state to match the uninterrupted oracle
   exactly. Require the same exact recovery predicates on MPS with CPU
   fallback disabled.
7. Require strict EMA state loading with no missing or unexpected keys, a
   nonzero buffer count, the exact update count, finite training losses and
   gradients, and parameter updates at every trained step.
8. Reuse the fail-closed Decision 0051 checkpoint format and corruption
   probes. Continue to forbid upstream pickle checkpoints, output, logging,
   network, ambient checkpoint loading, cache, evaluator/AP, decoded
   inference, real paths or footage, retained checkpoints or weights, quality
   measurement, selection, and cutover.

## Meaning of a pass

A pass supports only exact EMA execution and pickle-free EMA-aware
epoch-boundary recovery for the pinned, generated, single-process,
zero-data-loader-worker configuration on CPU and MPS. It proves that the
complete EMA model state, including buffers, and its update counter survive a
fresh-process interruption without changing the remaining bounded result.

It does not extend recovery to the Decision 0052 resize or late
Mosaic-control/L1 configuration. It does not prove arbitrary mid-epoch or
multi-worker recovery, evaluator conformance, AP, useful weights, real-data
training, quality, packaging, model selection, or product cutover.

## Remaining gates

Decision 0054 should separately port evaluator device and prediction
transport and use a generated validation oracle. Any AP there is synthetic
evaluator conformance, never model quality.

The six private-data and training authorizations, label policy, calibration,
blind IAA, adjudication, and a third independent training-side event remain
human gates. `jpo` remains locked test data and `event-05` remains only a
candidate training event. No real footage or real label has been accessed.

## Rollback

Mechanical rollback removes this decision, EMA-aware probe, test, script
entries, and receipt. It does not remove or rewrite Decisions 0051/0052 or
their historical receipts. Every generated fixture, extracted source, safe
checkpoint, model, optimizer, EMA model, and weight exists only under
disposable temporary roots.
