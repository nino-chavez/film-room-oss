# Decision 0050 — Test YOLOX-Tiny raw inference graph Core ML feasibility

Date: 2026-07-25
Status: accepted for `codex/film-room-yolox-coreml-smoke`
Product base: `c264a83ca6c3516d55c1711e5ef0cd175f9c4919`

## Context

Decision 0049 contradicted direct Core ML conversion of the tested D-FINE-N
deployment graph. YOLOX-Tiny is the next active architecture in the frozen
detector bakeoff, but its pinned trainer is CUDA-only on this Apple Silicon
Mac. Before authorizing a trainer port, checkpoint, or dataset use, Film Room
can independently answer a narrower question: does the exact random-init
YOLOX-Tiny inference graph cross Apple's documented stable TorchScript-to-
Core-ML boundary at the architecture's upstream 416-pixel resolution?

The exact upstream TorchScript exporter sets
`model.head.decode_in_inference` from an opt-in flag whose default is false,
then traces the model directly. That state exposes one raw, undecoded tensor;
it excludes YOLOX grid decoding, confidence multiplication, box conversion,
thresholding, and NMS. The experiment therefore tests the upstream exporter
boundary without a Film Room wrapper or graph rewrite.

This is a synthetic mechanism proof. It is not a trained model, detector,
runtime benchmark, product implementation, or selection result.

## Decision

1. Verify the complete 161-file GitHub revision archive against a clean clone
   and `git archive` from exact YOLOX revision
   `6ddff4824372906469a7fae2dc3206c7aa4bbaee`. Hash all regular members
   directly from the archive. Validate but do not materialize its nine
   documentation symlinks. Materialize the complete `yolox/` and `exps/`
   trees plus the four separately audited external files: 70 regular files
   total. This avoids case-distinct demo-path collisions on the default macOS
   filesystem without misrepresenting the materialized source scope or
   weakening the full archive proof.
2. Build YOLOX-Tiny with the upstream `depth=0.33`, `width=0.375`,
   `416×416` test size, disabled mixup, and an explicit two-class head.
   Initialize randomly with seed `1103`; load no backbone or detector
   checkpoint and invoke no trainer.
3. Match the upstream TorchScript export setting
   `model.head.decode_in_inference=False`. Trace the exact model directly with
   strict `torch.jit.trace`, trace checking, and separate deterministic trace
   and parity inputs. Require exact eager-to-TorchScript equality for the raw
   `[1,3549,7]` float32 output.
4. Convert that TorchScript graph to an ML Program for macOS 12 with float32
   input/output, float32 compute precision, and CPU-only compute units. No
   wrapper, source edit, module fusion, activation replacement, custom
   operator, ONNX detour, output adapter, postprocessor, or graph rewrite is
   permitted.
5. Save the result only to a unique disposable `.mlpackage`, reload the saved
   package, and perform three CPU predictions on the independent synthetic
   input. Require exact output shape and type, finite values, repeated
   predictions with identical bytes, and eager-to-Core-ML parity with
   `atol=1e-5`, `rtol=1e-5`, and maximum absolute error no greater than
   `1e-5`.
6. Record the model protobuf's deterministic serialization hash, the raw
   weight payload hash, and parsed manifest semantics. Equivalent model
   protobuf map fields can serialize in different raw file order, and the
   generated manifest contains UUID keys; neither container's changing raw
   hash is a stable byte identity. Do not launder either into a reproducibility
   claim. Delete the disposable package after reload and parity proof.
7. Block network and checkpoint-loading APIs before importing YOLOX. Require
   the exact 25-distribution environment, hashed source archive, complete
   source content map, audited source files, frozen trainer preflight, and a
   clean committed harness revision.

## Meaning of a passing result

A pass proves only that exact random-init YOLOX-Tiny source at this raw
upstream export boundary can be captured, converted, saved, reloaded, and
executed by Core ML on this Mac with the predeclared numerical tolerance.
It reduces native-conversion risk relative to the tested D-FINE-N boundary.

A pass does not prove:

- checkpoint compatibility, license, provenance, or acceptance;
- that training is executable on this Mac;
- model quality, person or volleyball detection, calibration, or selection;
- decoded boxes, confidence semantics, NMS, or postprocessing parity;
- production preprocessing parity, including color order, letterboxing,
  padding value, input value range, dtype, and tensor layout;
- performance, memory, thermal behavior, supported-Mac coverage, Vision
  integration, package integration, or Film Room behavior;
- that YOLOX replaces Ultralytics, including the separately required pose
  provider.

The disposable package is evidence machinery, not a shippable model. YOLOX-
Tiny remains ineligible even if this experiment passes.

## Remaining advancement gates

- authorized CPU/MPS trainer port or separately authorized CUDA execution;
- exact training dependency lock and trainer configuration;
- accepted checkpoint and safe loading, or an authorized from-scratch plan;
- training-data and derived-weight distribution rights;
- human calibration, labeling, IAA, and locked evaluation data;
- trained-weight conversion at the frozen production resolution;
- frozen production preprocessing and trainer-to-Core-ML input parity;
- raw-output decoding, NMS, score, and product-behavior parity;
- frozen runtime, memory, model-size, thermal, and supported-Mac budgets;
- Vision, packaging, recovery, and full native application evidence;
- validation-only model selection followed by one locked test opening;
- a separately retained pose-provider plan before removing Ultralytics.

## Primary sources

- Apple PyTorch conversion workflow:
  https://apple.github.io/coremltools/docs-guides/source/convert-pytorch-workflow.html
- Apple conversion options and compute units:
  https://apple.github.io/coremltools/docs-guides/source/new-conversion-options.html
- Apple Core ML target formats:
  https://apple.github.io/coremltools/docs-guides/source/target-conversion-formats.html
- Core ML Tools 9.0 release:
  https://github.com/apple/coremltools/releases/tag/9.0
- Exact YOLOX source:
  https://github.com/Megvii-BaseDetection/YOLOX/tree/6ddff4824372906469a7fae2dc3206c7aa4bbaee

## Rollback

Mechanical rollback removes this decision, the YOLOX provenance record,
environment input and lock, probe, tests, disposable-package receipt, and
registry references. Disposable environments, extracted source, and the
temporary `.mlpackage` are not repository or product state.
