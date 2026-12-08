# Decision 0048 — Execute one isolated D-FINE-N synthetic CPU smoke

Date: 2026-07-25
Status: accepted for `codex/film-room-dfine-synthetic-smoke`
Product base: `c264a83ca6c3516d55c1711e5ef0cd175f9c4919`

## Context

Decision 0047 proved the exact D-FINE-N and YOLOX-Tiny source surfaces but
executed neither. The next question is a compatibility question, not a model
quality question: can exact D-FINE-N source construct and complete an inference
forward pass on this Apple Silicon Mac without loading a checkpoint, accessing
footage, or reaching the network?

PyTorch's official previous-version matrix pairs macOS `torch==2.7.1` with
`torchvision==0.22.1`. Core ML Tools 9.0 declares support for PyTorch 2.7.
Those versions therefore form a conservative common boundary for this smoke.
Core ML conversion remains a separate later step; Apple's currently documented
stable path is direct conversion of a `torch.jit.trace` graph.

The exact upstream dependency list is not a lock. Film Room resolves it for
Python 3.12.11 and macOS arm64 into a wheel-only, version-and-hash lock using
`uv`, excluding artifacts newer than 2026-07-25. Installation is disposable
under `/private/tmp`; nothing is added to the app, release package, global
Python, or product runtime.

## Decision

1. Execute exactly one D-FINE-N model-construction, inference, and
   postprocessing pass on a `1×3×64×64` synthetic tensor, on CPU, with seed
   `1103`.
2. Use exact source revision
   `7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6`, Git tree
   `bbe955d3b73f7d8e4e0875571c0040788bd0a869`, and require the frozen
   revision-archive SHA-256 before safe extraction into a new disposable
   directory. Require the complete 150-file content map to match a local
   `git archive` of that exact revision; the GitHub archive and Git archive
   were recursively compared and had identical paths and bytes.
3. Set two classes in order `person, volleyball`, disable HGNetv2 pretrained
   loading, use random initialization, set no checkpoint, and reduce query
   count to ten only so the small synthetic input can test the mechanism.
4. Fail on any network connection or Torch Hub download. Block the checkpoint
   loaders exposed by PyTorch, TorchScript, Python pickle, and Safetensors
   before importing the exact source. Set Hugging Face and Transformers
   offline flags as defense in depth.
5. Do not invoke the trainer, create a dataset, read Film Room footage, train,
   evaluate detection quality, convert to Core ML, select a candidate, or
   change the shipped detector.
6. Keep YOLOX-Tiny out of executable proof. Its exact pinned trainer remains
   CUDA-only and requires a separately reviewed CPU/MPS port or authorized CUDA
   environment.
7. Execute the durable receipt only from a clean committed worktree and record
   that exact harness revision separately from the unchanged Film Room product
   base.
8. Require the active virtual environment's complete normalized distribution
   name/version map to match the hashed lock exactly before importing the model
   source.
9. Require Darwin arm64 at runtime. Build a fresh disposable environment only
   through the tracked `uv 0.9.21` construction script, with Python 3.12.11,
   `--require-hashes`, wheel-only installation, and no source builds. The lock
   contains the allowed distribution hashes; platform enforcement determines
   the compatible macOS arm64 artifacts.

## What this can prove

A passing receipt proves only that the exact D-FINE-N source and pinned
dependency environment can build a random-init two-class model and complete
one finite CPU inference/postprocessing path on this machine while the
in-process external-operation guards remain untriggered.

The upstream commit object contains a PGP signature, but this proof does not
authenticate its signing key or signature. GitHub publishes no independent
digest for generated revision archives. The full-tree comparison therefore
closes the executed-source coverage and revision/archive equivalence gap, but
does not create authenticated upstream-signature evidence or prove the source
safe.

It does not prove training works, MPS works, the model recognizes anything,
Core ML conversion works, the upstream or derived weights may be distributed,
or Film Room is ready to replace its current detector.

## Remaining advancement gates

- operator authorization for real footage and labeling rights;
- human calibration, resolution, density, and IAA gates from Decision 0044;
- two additional independent training-side events;
- representative runtime and resource budgets;
- a starting-point and safe checkpoint-loading decision;
- exact training hyperparameters and augmentation policy;
- a YOLOX CPU/MPS port or a separately authorized CUDA boundary;
- actual train/validation results across all five frozen seeds;
- locked-test governance;
- TorchScript capture, direct Core ML conversion, and parity evidence;
- upstream, dataset, checkpoint, and derived-weight distribution review.

## Primary sources

- PyTorch macOS 2.7.1 pairing:
  https://pytorch.org/get-started/previous-versions/
- Core ML Tools 9.0 PyTorch 2.7 support:
  https://github.com/apple/coremltools/releases/tag/9.0
- Apple's direct PyTorch conversion guidance:
  https://apple.github.io/coremltools/docs-guides/source/convert-pytorch.html
- Apple's stable TorchScript conversion workflow:
  https://apple.github.io/coremltools/docs-guides/source/convert-pytorch-workflow.html

## Rollback

Mechanical rollback removes this decision, the smoke harness and tests, the
environment input/lock, the synthetic receipt, and registry references. The
disposable environment and extracted source are not repository state. No
checkpoint, dataset, trained weight, Core ML model, product runtime, or shipped
detector exists to roll back.
