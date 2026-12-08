# Decision 0047 — Freeze trainer preflight before emitting executable configs

Date: 2026-07-25
Status: accepted for `codex/film-room-detector-bakeoff-preflight`
Product base: `71ce12e6362b1a523ba19db04cde200ce83d7b04`

## Context

Decision 0046 established the byte identity of public checkpoint assets without
accepting or loading them. The next safe question is narrower than training:
what would the exact D-FINE-N and YOLOX-Tiny source revisions do if a future
operator generated a trainer configuration?

Official GitHub revision archives were downloaded to disposable storage and
inspected as source text only. No module was imported and no source, setup
script, framework, trainer, or checkpoint was executed. Exact audited file
hashes are recorded in `trainer-preflight-v2.json`.

The inspection found material fail-open upstream defaults:

- D-FINE-N's custom config inherits `HGNetv2.pretrained: True`. Constructing
  that model downloads `PPHGNetV2_B0_stage1.pth` if necessary and then loads it
  with unrestricted `torch.load`.
- D-FINE tuning and resume also use unrestricted `torch.load`; its custom
  dataset template still contains class count `777`, placeholder paths, large
  upstream batch defaults, and no Film Room runtime decision.
- YOLOX-Tiny inherits COCO class count `80` and COCO paths. Its provided custom
  example is YOLOX-S with placeholder class count `71`, not a Tiny experiment.
  The base loader also expects `train2017` and `val2017`, while Film Room's
  ambiguity-safe arm emits `images/train` and `images/val`; a reviewed dataset
  method override is therefore required. Fine-tuning and resume use
  unrestricted `torch.load`.
- Both upstream dependency surfaces are ranges or unpinned package names, not a
  reproducible environment lock. The machine's active Python is 3.14.6.
  PyYAML 6.0.3 and NumPy 2.4.0 are present, but the eight enumerated training
  and conversion packages in the preflight are absent. That partial global
  environment is not a compatible or isolated trainer environment. Full Xcode
  is still absent.

These are preflight findings, not model defects or training results.

## Decision

1. Continue only D-FINE-N and YOLOX-Tiny as active preflight candidates.
   D-FINE-S remains deferred pending its exact Objects365 head transfer; Create
   ML remains deferred pending full Xcode and Apple transfer-base review.
2. Pin the exact upstream files whose behavior controls dependencies, data
   paths, class count, automatic checkpoint retrieval, checkpoint loading,
   model shape, output location, and training entry.
3. A future D-FINE-N config must set two classes, preserve contiguous
   `0=person, 1=volleyball`, bind the ambiguity-safe train/validation export,
   set `HGNetv2.pretrained: False`, and omit tuning/resume until a separate
   checkpoint and safe-loading decision is accepted.
4. A future YOLOX-Tiny experiment must preserve Tiny's `0.33` depth, `0.375`
   width, `416×416` input/test size, and disabled mixup while setting two
   classes and binding its ambiguity-safe COCO paths through explicit dataset
   methods. COCO IDs remain `1,2`; YOLOX maps those to internal labels `0,1`.
   Its annotation arguments must be the bare filenames `instances_train.json`
   and `instances_val.json`, because the pinned loader prepends
   `<data_dir>/annotations/`. Checkpoint and resume remain absent.
5. The pinned YOLOX trainer is CUDA-only: it hardcodes `cuda:<rank>`, calls
   `torch.cuda.set_device`, and allocates resize state with `.cuda()`. A normal
   config cannot run it on this Apple Silicon Mac. It therefore also requires
   an audited CPU/MPS source port or a separately authorized CUDA environment.
6. Freeze exactly five candidate run seeds: `1103`, `2203`, `3301`, `4409`,
   and `5501`. This does not authorize a run. Test remains excluded from
   training and selection.
7. Do not emit a trainer config, invocation, dependency lock, environment,
   checkpoint loader, model, or result yet. No network access or third-party
   experiment logger is allowed in the eventual training boundary unless a
   later decision explicitly changes that policy.

## Advancement gates

Executable trainer configuration remains blocked on:

- real-footage and label-rights authorization plus the Decision 0044 human
  calibration, resolution, density, and IAA gates;
- two additional independent training-side events;
- a frozen representative-event runtime and resource budget;
- a reviewed starting-point decision: exact accepted checkpoint or explicit
  random initialization;
- a safe checkpoint-loading implementation if a checkpoint is accepted;
- exact Python and dependency locks proven on this Apple Silicon machine;
- an audited YOLOX CPU/MPS port or separate authorization for a CUDA training
  environment if YOLOX remains in the executable bakeoff;
- exact batch, epochs, worker, device, AMP, and augmentation decisions;
- a local-only smoke run on synthetic data before any real training export;
- Core ML conversion parity and final derived-weight distribution rights.

Until those gates pass, both candidates remain ineligible and Film Room
continues to ship no replacement detector.

## Primary sources

- D-FINE exact source:
  https://github.com/Peterande/D-FINE/tree/7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6
- D-FINE custom-data instructions:
  https://github.com/Peterande/D-FINE#custom-dataset
- YOLOX exact source:
  https://github.com/Megvii-BaseDetection/YOLOX/tree/6ddff4824372906469a7fae2dc3206c7aa4bbaee
- YOLOX custom-data instructions:
  https://github.com/Megvii-BaseDetection/YOLOX/blob/6ddff4824372906469a7fae2dc3206c7aa4bbaee/docs/train_custom_data.md
- PyTorch serialization safety:
  https://pytorch.org/docs/stable/notes/serialization.html

## Rollback

Mechanical rollback removes this decision, the trainer-preflight manifest,
source-surface verifier, tests, and registry references. It removes no
environment, checkpoint, config, dataset, trained weight, or product runtime
because this tranche creates none.
