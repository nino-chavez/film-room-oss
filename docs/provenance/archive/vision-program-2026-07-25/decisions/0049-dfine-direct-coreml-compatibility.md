# Decision 0049 — Record D-FINE-N upstream deploy graph Core ML compatibility

Date: 2026-07-25
Status: accepted for `codex/film-room-dfine-coreml-smoke`
Product base: `c264a83ca6c3516d55c1711e5ef0cd175f9c4919`

## Context

Decision 0048 established one exact random-init D-FINE-N CPU forward and
postprocessing result. It did not test Apple's runtime path. Before Film Room
trains or accepts weights for this arm, we need to know whether exact upstream
source's own deployment graph crosses the documented PyTorch-to-Core ML
boundary without silently becoming a Film Room model fork.

Apple documents `torch.jit.trace` as the stable, recommended direct conversion
path and `torch.export` as a beta alternative. Core ML Tools 9.0 declares
PyTorch 2.7 support, and its installed runtime identifies `torch==2.7.0` as the
most recent exact version tested. Film Room therefore uses a new isolated lock
for Python 3.12.11, torch 2.7.0, torchvision 0.22.0, and coremltools 9.0 rather
than changing or relabeling the successful Decision 0048 environment.

This is a compatibility contradiction probe. It is not a model-quality result,
a conversion recipe, or a production-runtime implementation.

## Decision

1. Reconstruct the same reduced, two-class, random-init D-FINE-N graph from
   exact source revision
   `7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6`, then call the upstream
   `deploy()` path used by its exporter. Record that this upstream transform
   fuses, replaces, deletes, and slices modules to create the deployment graph;
   it is not an unmodified eager graph.
2. Use fixed `1×3×64×64` float32 synthetic inputs, ten queries, model seed
   `1103`, and distinct trace/check input seeds. Use one output-boundary adapter
   that returns the upstream dictionary's raw `pred_logits` and `pred_boxes` as
   an ordered tensor tuple accepted by tracing and conversion. It changes no
   tensor values or model operations.
3. Attempt Apple's stable path with strict `torch.jit.trace`, `check_trace`,
   and an independent check input. If capture succeeds, attempt an explicit
   ML Program conversion with a macOS 12 target, float32 inputs/outputs,
   float32 compute precision, and CPU-only compute units.
4. Separately attempt strict `torch.export` only to locate the documented beta
   path's boundary. Do not describe an export failure as a Core ML converter
   failure when the graph never reaches Core ML Tools.
5. No Film Room-authored model graph rewrite, source edit, monkey patch, custom
   operator, ONNX detour, frozen-package emission, or tolerance widening is
   allowed in this evidence tier. The upstream `deploy()` transform and the
   output-only tuple adapter are explicit parts of the tested boundary and must
   not be relabeled as an unadapted eager graph.
6. Block network and checkpoint loading, require the complete hashed
   environment, verify the exact 150-file source tree, and run only from a
   clean committed harness revision.
7. Emit no Core ML package when conversion fails. Preserve the exact
   contradiction and keep the candidate ineligible.

## Observed boundary

The exact TorchScript graph captures and agrees bit-for-bit with eager raw
outputs on the independent synthetic input. Core ML Tools then rejects an
`int` operation in the encoder self-attention graph with
`TypeError: only 0-dimensional arrays can be converted to Python scalars`.

The separate strict `torch.export` path fails earlier with a convolution
input-channel mismatch: a convolution expecting 21 channels is presented with
a 128-channel input. The receipt derives the weight/input shapes and channel
counts from the exception text; it does not attribute the failure to a source
file or method that the matched error line does not itself prove. This path
therefore never reaches Core ML conversion.

Exploratory work outside the durable receipt localized additional
shape-to-integer operations in decoder spatial-shape and deformable-attention
code after replacing the first attention primitive. That is enough to reject
the hypothesis that one isolated wrapper rename closes the boundary. Those
experiments are diagnostic only; they are not product evidence and are not
recorded as a passing adapted conversion.

## Meaning

Core ML compatibility for the exact-source D-FINE-N upstream deploy graph plus
the output-only tuple adapter is contradicted at this revision and toolchain.
This does not prove that every possible D-FINE graph representation fails. A
future arm may:

- propose a separately reviewed conversion adapter and prove eager-to-adapter
  equivalence before attempting Core ML parity;
- evaluate upstream ONNX as an independent oracle without assuming ONNX-to-
  Core-ML parity;
- investigate a newer exact D-FINE or Core ML Tools revision on a new receipt;
  or
- prefer another legally deployable architecture with a cleaner native path.

No Core ML package exists. No checkpoint, footage, training set, trainer, or
Vision request was used. The result does not measure default 640-pixel/300-
query behavior, trained-weight capture, detection accuracy, latency, memory,
energy, package integration, or compatibility across supported Macs.

D-FINE-N remains useful as a training/accuracy research arm, but the direct
conversion assumption is no longer an open unknown. It is a demonstrated
engineering cost and the candidate remains ineligible.

## Remaining advancement gates

- an authorized conversion-adapter decision or a new exact upstream toolchain;
- adapter/eager parity before any Core ML parity claim;
- accepted checkpoint and safe loading, or an authorized from-scratch training
  plan;
- training-data and derived-weight distribution rights;
- human calibration, labeling, IAA, and locked evaluation data;
- trained-model conversion at production resolution/query count;
- raw-output, postprocessing, and product-behavior parity;
- package, Vision, performance, memory, thermal, and supported-Mac evidence;
- a separately retained pose-provider plan before Ultralytics can be removed
  completely.

## Primary sources

- Apple PyTorch conversion workflow:
  https://apple.github.io/coremltools/docs-guides/source/convert-pytorch-workflow.html
- Apple conversion options and compute units:
  https://apple.github.io/coremltools/docs-guides/source/new-conversion-options.html
- Apple Core ML target formats:
  https://apple.github.io/coremltools/docs-guides/source/target-conversion-formats.html
- Core ML Tools 9.0 release:
  https://github.com/apple/coremltools/releases/tag/9.0
- Exact D-FINE source:
  https://github.com/Peterande/D-FINE/tree/7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6

## Rollback

Mechanical rollback removes this decision, the compatibility harness and
tests, the isolated environment input/lock, the contradiction receipt, and
its registry references. Disposable environments and extracted source are not
repository state. There is no Core ML artifact or product/runtime change to
roll back.
