# Decision 0051 — prove safe epoch-boundary YOLOX recovery

Date: 2026-07-29
Status: accepted as the bounded mechanical continuation authorized by Decision
0050. Human evidence, real-data training, model selection, product cutover,
Windows execution, and release approval remain separate gates.
Repository base: `55c0a9ec89b29672979d00a5f1fcef9edd11e81f`

## Context

Decision 0050 restored the exact production-like COCO loader, augmentation
path, and two-epoch generated-data Trainer receipt onto the current
desktop base. The historical mechanism deliberately rejected the pinned
upstream checkpoint path. That path uses broad Torch serialization and does
not bind the states needed to show that a new process resumes the same job.

This tranche answers one narrower question: can Film Room save one safe,
complete epoch-boundary recovery bundle, load it in a fresh process, and
produce the same remaining synthetic Trainer trace as an uninterrupted run?
It does not authorize or perform real training.

## Decision

1. Continue from the exact Decision 0050 source, ports, environment, generated
   four-image COCO fixture, configuration, and retained synthetic receipt.
2. Do not invoke upstream `torch.save`, `torch.load`, `save_checkpoint`, or
   `resume_train` for recovery. Define a Film Room bundle containing canonical
   JSON and numeric `.npy` tensors loaded with `allow_pickle=False`.
3. Pin and traverse every path component through directory descriptors with
   no-follow semantics. Write into a new sibling temporary directory, fsync
   its files and directories, and publish the complete directory with the
   platform's true no-replace rename primitive. Reject both a pre-existing
   destination and one created during publication. A partial temporary
   directory is never a resumable checkpoint.
4. Reject symlinked ancestors, symlinks, non-regular entries, extra or missing
   paths, duplicate records, noncanonical JSON, object arrays, unsafe types,
   excessive size/count/depth, digest mismatch, schema mismatch, identity
   mismatch, and an externally supplied bundle-content digest mismatch before
   restoring state. Preflight declared cumulative tensor bytes before reading
   any tensor payload, then enforce the running limit before retaining it.
5. Bind the exact repository base, harness, YOLOX source revision/archive/file
   map, cumulative port hashes, environment input/lock, fixture content map,
   configuration, frozen score policy, device, epoch/iteration/global step,
   optimizer/scheduler position, sampler cursor, prefetched batch,
   resize/multiscale state, and no-augmentation/mosaic/mixup/L1 state.
6. Store model and optimizer state plus Python, NumPy, Torch CPU, and MPS RNG
   state. Restore RNG only after model, optimizer, loader, sampler, and
   prefetcher construction. Require the optimizer learning rate to equal the
   pinned scheduler at the restored global step.
7. Support exactly one boundary: four completed steps at the end of epoch one,
   with epoch two next. Capture the already-materialized fifth batch and set
   the resumed infinite sampler to the following cursor. Arbitrary mid-epoch
   and multi-worker recovery remain unsupported.
8. Run every phase in a fresh subprocess with `PYTHONPATH` and `PYTHONHOME`
   removed. Require every direct runtime dependency to resolve beneath the
   exact locked environment. Require the concatenated CPU split trace, saved
   versus loaded complete checkpoint state, and final model state including
   buffers, optimizer state, RNG state, and combined training state to equal
   the uninterrupted CPU oracle exactly. Exercise the same boundary on MPS
   with CPU fallback disabled; do not convert a device contradiction into a
   CPU result.
9. Prove pre-existing and publication-race destinations cannot be overwritten,
   failed publication leaves no resumable partial bundle, and corruption,
   unexpected-entry, identity, and external-digest failures are fail-closed.
   Delete the disposable bundle with its parent temporary directory after the
   probe. Retain no checkpoint or weights.
10. Keep network, ambient checkpoint loading, cache, output, logging, EMA,
    evaluation, AMP, distributed execution, random resize, and no-augmentation
    transitions forbidden.

## Meaning of a pass

A pass supports only Film Room's pickle-free, exact-identity,
descriptor-pinned, single-process, single-worker, epoch-boundary recovery
mechanism on the generated Decision 0050 fixture. CPU support requires exact
fresh-process uninterrupted/split trace, complete checkpoint, model-buffer,
optimizer, RNG, and combined-state equivalence. MPS evidence remains a
distinct device result.

This is not evidence that the upstream checkpoint format is safe, that
arbitrary interruption recovery works, that a checkpoint is portable across
versions or machines, that real training has occurred, or that useful weights
exist. It establishes no quality, Core ML, package, pose-provider, selection,
or product-cutover claim.

## Remaining gates

All private-data authorization, calibration, blind-independence, annotation,
adjudication, evaluation, and model-selection gates remain exactly as stated
in Decision 0050. Locked-test data remains closed.

Mid-epoch and multi-worker recovery, random resize, no-augmentation/L1,
OOM handling, EMA, evaluation, AMP, distributed execution, decoded MPS
inference, real training, five-seed comparison, locked-test opening,
trained-weight Core ML parity, package integration, pose replacement, and
cutover remain open. Windows-safe publication and native recovery execution
also remain unproven; this mechanism may not be promoted into the Windows
runtime without a Windows-specific no-replace publication decision and native
evidence.

## Rollback

Mechanical rollback removes this decision, the exact recovery port, safe
bundle module, probe, test, script entry, and receipt. The probe's checkpoint,
fixture, extracted source, model, optimizer, and weights exist only under
disposable temporary roots.
