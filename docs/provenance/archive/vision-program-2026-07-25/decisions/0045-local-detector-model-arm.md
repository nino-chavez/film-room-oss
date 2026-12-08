# Decision 0045 — Build ambiguity-safe local detector arms before training

Date: 2026-07-25
Status: accepted for `codex/film-room-vision-model-arm`
Product base: `31492ab574a68e2e1d568fbcce54935a3ec2da01`

## Context

Decision 0044 replaced Ultralytics with a local-only, human-gated detector
bakeoff but correctly left every model candidate ineligible. A current official
source review and exact local source inspection now establish:

- Apple Create ML can train an object detector locally and emit Core ML
  directly, but its officially documented input schema does not include native
  COCO or crowd/ignore semantics. Explicit validation data is required to
  preserve the frozen event split. Full Xcode is not installed on the current
  Mac, so this arm cannot yet be executed.
- D-FINE-N is a 4M-parameter Apache-2.0 source candidate with a first-party
  ONNX exporter. At exact source revision
  `7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6`, its COCO loader filters
  `iscrowd` annotations but retains their images. Its finest feature stride is
  16 and its final linked COCO log reports small-object AP 22.9, so it is an
  efficiency arm,
  not the presumed small-ball winner.
- D-FINE-S uses the same source and loader but has a finest feature stride of 8,
  reported COCO small-object AP of 29.1, and an official
  Objects365-to-custom transfer configuration. Objects365 includes Person at
  index 0 and Volleyball at index 239. The pinned upstream transfer helper
  still uses its COCO 80-class row map, so a tested `[0,239]` Film Room
  checkpoint-head mapping is required before this becomes an executable
  transfer arm. It is the stronger accuracy hypothesis, but its checkpoint and
  pretraining-data rights remain unreviewed.
- YOLOX-Tiny is a 5.06M-parameter Apache-2.0 source candidate with a
  first-party ONNX exporter. At exact source revision
  `6ddff4824372906469a7fae2dc3206c7aa4bbaee`, its COCO loader requests only
  non-crowd annotations while retaining their images.

For both open-source loader families, passing Film Room's current COCO export
through unchanged would turn uncertain-volleyball and ignore-region pixels
into implicit negative supervision. D-FINE custom mode also uses raw category
IDs as training labels, so Film Room's COCO IDs `1,2` must become contiguous
zero-based IDs `0,1`. Those are semantic defects, not tuning choices.

The official source-code licenses do not by themselves establish the license,
pretraining-data rights, or provenance of downloadable checkpoint binaries.
No checkpoint has been downloaded or accepted.

## Decision

1. Film Room remains local-only for footage, labels, training exports, native
   inference, and model evidence unless a later authorization explicitly
   permits third-party transfer.
2. D-FINE-N, D-FINE-S, and YOLOX-Tiny receive a shared, deterministic
   trainer-arm adapter. Any image containing a COCO crowd or ignore annotation
   is excluded in full. The adapter records the exact excluded frame IDs and
   reasons. It does not silently drop only the ambiguous annotation. It remaps
   D-FINE categories to `0=person, 1=volleyball` while preserving the
   loader-compatible YOLOX IDs.
3. The COCO exporter binds every emitted annotation file, image, and resolution
   ledger byte in `EXPORT-BOUNDARY.json` and prints that boundary's exact hash.
   The arm requires that out-of-band expected hash, rejects noncanonical or
   test-like paths, and refuses any missing, extra, symlinked, or hash-drifted
   artifact. A colocated boundary is not allowed to authenticate itself.
4. Candidate source revisions and license-file hashes are frozen in
   `research/vision-models/candidate-sources-v2.json`. This is a mechanical
   source-license record, not legal approval of checkpoints or final weights.
5. D-FINE-S with a future reviewed Objects365 starting point is the accuracy
   research hypothesis, D-FINE-N is the efficiency arm, and YOLOX-Tiny is the
   deployment-simplicity control. None is selected. No trainer configuration or
   checkpoint-head mapping is emitted. Create ML remains a native pilot
   candidate blocked on full Xcode and an executable, ambiguity-safe converter.
6. No trainer, framework, checkpoint, or remote model service is installed or
   invoked in this tranche. No training, evaluation, package integration, or
   product cutover is claimed.

## Kimi, Thinking Machines, and Hugging Face

- Kimi models exposed by Thinking Machines' Tinker are language or
  vision-language post-training bases, not compact object-detector runtimes.
  Tinker is a managed remote training API. It is therefore out of scope for
  the local detector and would require a separate third-party-transfer
  authorization.
- Thinking Machines may later help with language-agent or verifiable workflow
  research, and Tinker can export some trained checkpoints. It provides no
  evaluated compact detector or first-party Core ML/offline packaging path for
  Film Room's six-pixel bounding-box problem.
- Hugging Face is a registry and distribution mechanism, not a license or
  provenance guarantee. Any repository, model card, checkpoint, base model,
  dataset, and conversion must be reviewed individually. Private Film Room
  footage and labels must not be uploaded by default.

## Advancement gates

The next model experiment remains blocked until:

- a real operator authorizes the footage, records a decision for all six
  Decision 0044 scopes, and allows the scopes required for local training;
- two additional genuinely independent training-side events exist;
- human calibration, reconciliation, annotation, verification, adjudication,
  density-target review, and IAA approval are complete;
- representative-event wall time, peak memory, native model bytes, accelerator
  time, trial count, and exactly five run seeds are frozen;
- one exact starting checkpoint has a reviewed binary hash, license,
  pretraining-data record, and redistribution conclusion—or the experiment is
  explicitly frozen as random initialization;
- any D-FINE Objects365 transfer has an exact tested mapping from source
  Person/Volleyball rows into Film Room's two-class head;
- an exact trainer configuration binds class count, remapping, train/validation
  paths, dependencies, checkpoint mode, and compute settings;
- framework dependencies and the Core ML conversion path are pinned and
  conversion parity is demonstrated on a fixed validation-only set.

Until then, `eligible_candidate_count` remains zero and the product continues
to use no replacement detector.

## Primary sources

- Apple Create ML object detector data:
  https://developer.apple.com/documentation/createml/building-an-object-detector-data-source
- Apple Core ML:
  https://developer.apple.com/documentation/coreml
- Apple Xcode agreement:
  https://www.apple.com/legal/sla/docs/xcode.pdf
- D-FINE official repository:
  https://github.com/Peterande/D-FINE
- YOLOX official repository:
  https://github.com/Megvii-BaseDetection/YOLOX
- Apple Core ML Tools conversion guidance:
  https://apple.github.io/coremltools/docs-guides/source/faqs.html
- Thinking Machines Tinker:
  https://thinkingmachines.ai/tinker/
- Hugging Face model cards:
  https://huggingface.co/docs/hub/model-cards

## Rollback

Mechanical rollback removes this decision, the source registry, export artifact
hashes, and the trainer-arm adapter/tests. It does not remove or alter any
private dataset, trained model, checkpoint, product runtime, or Decision 0044
receipt because this tranche creates none of them.
