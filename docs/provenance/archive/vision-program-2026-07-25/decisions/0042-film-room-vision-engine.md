# Decision 0042 — replace Ultralytics with a Film Room-owned vision engine

Status: accepted for an isolated clean migration by the operator on 2026-07-25;
production cutover remains conditional on the parity and package gates below

Date: 2026-07-25

Base:
`592ddc41c36c7792412d5ea33fbbddebee2c0584`

## Product decision

Film Room will replace Ultralytics rather than require an Ultralytics
Enterprise agreement or make the whole product AGPL-3.0.

This does not mean rebuilding a general-purpose model framework. Film Room
needs a narrow, versioned observation engine that reports:

- person rectangles and confidence;
- volleyball rectangles and confidence;
- the body joints needed for the raised-wrist celebration signal; and
- engine, model, coordinate-system, and source-frame provenance.

The existing feature, scoring, tagging, and editorial layers remain Film Room
product logic. They must consume this stable observation contract instead of
Ultralytics result objects.

## Clean migration boundary

The replacement may use:

- Apple Vision and Core ML system frameworks on macOS;
- Film Room-owned annotations made from footage whose use is authorized;
- Film Room-owned trained weights;
- OpenCV 4.5 or later under Apache-2.0;
- permissively licensed training code, including Apache-2.0 YOLOX or
  BSD-3-Clause TorchVision, after its exact source revision is recorded; and
- MIT-licensed ONNX Runtime if a Windows runtime later needs it.

The production replacement must not copy or convert:

- Ultralytics source code;
- the bundled `yolo11n.pt` or `yolo11n-pose.pt` weights;
- Ultralytics configuration, model serialization, or package internals; or
- unreviewed Ultralytics detections relabeled as ground truth.

Legacy detections may be used only as a separately identified comparator.
Ground-truth annotations require a human verification step and keep source,
annotator, review, split, and consent provenance.

Repository licenses do not automatically settle pretrained-weight or dataset
rights. A permissive implementation license is necessary but not sufficient;
every imported training source, starting checkpoint, dataset, and final model
must have its own recorded provenance.

## Architecture

### Stable observation contract

The engine boundary is JSON with normalized, top-left-origin coordinates:

```json
{
  "schema_version": 1,
  "engine": {
    "id": "film-room-vision",
    "version": "prototype",
    "platform": "macos"
  },
  "frames": [
    {
      "source": "frame.jpg",
      "width": 720,
      "height": 1280,
      "persons": [
        {"x": 0.1, "y": 0.2, "width": 0.2, "height": 0.5,
         "confidence": 0.92}
      ],
      "volleyballs": [],
      "poses": [
        {"confidence": 0.88, "joints": {"left_wrist": {
          "x": 0.2, "y": 0.3, "confidence": 0.81
        }}}
      ]
    }
  ]
}
```

All adapters validate this schema before downstream feature calculation. No
downstream module imports a detector SDK or assumes detector-native classes.

### macOS v1

The first shadow candidate uses:

- `VNDetectHumanRectanglesRequest` for person observations;
- `VNDetectHumanBodyPoseRequest` for pose observations; and
- a Film Room-trained Core ML object detector for `volleyball`.

Apple Vision is a hypothesis, not an accepted substitute. Film Room's subjects
can be small and crowded. The native prototype must measure its behavior on
the actual outdoor and indoor corpus. If it cannot meet the person or pose
gate, the Film Room detector becomes a two-class `person` + `volleyball`
model, and a separately proven permissive pose model replaces the body-pose
request.

### training and runtime

The dataset is a versioned manifest, not an untracked folder:

- frames are sampled across indoor/outdoor, bright/dim, near/far,
  occluded/clear, portrait/landscape, and no-ball negative cases;
- train, validation, and test splits are event-separated to prevent adjacent
  video frames leaking across splits;
- annotations record human author and verifier;
- raw media and private annotations remain outside Git;
- the repository stores manifests, checksums, label schema, model cards, and
  evaluation receipts; and
- model artifacts carry exact hashes and are reproducibly promoted.

Create ML is the preferred first trainer because the current product is a
macOS app and it produces a native Core ML model. An Apache-2.0 YOLOX or
BSD-licensed TorchVision training path may replace it if evaluation demands
more control. Training dependencies are never bundled merely because they
were used to create a model.

## Parity gates

Cutover is prohibited until a fixed, human-annotated, event-separated corpus
shows:

1. **People:** person recall and primary-subject selection meet the baseline
   needed by subject size, isolation, convergence, and camera tags, including
   the smallest accepted court subjects.
2. **Ball:** airborne-ball recall supports play-end detection and ball-area
   features across indoor and outdoor footage; false positives against lights,
   clothing, net tape, and field markings stay within the adjudicated budget.
3. **Pose:** raised-wrist decisions agree on the reviewed post-play frames, or
   the feature is explicitly retired with a new scoring decision rather than
   silently replaced with zero.
4. **Product behavior:** feature availability, scoreability, ranked-queue
   overlap, action-tag agreement, empty/no-detection recovery, and resumable
   analysis are compared on the same clips.
5. **Performance:** the exact packaged app completes the representative event
   within the declared local-analysis budget without UI starvation or runaway
   memory.
6. **Distribution:** no shipped file, dependency lock, package manifest,
   entitlement, help copy, doctor result, or legal notice contains or requires
   Ultralytics, Torch, TorchVision, or the two legacy `.pt` files.

Numerical thresholds will be frozen only after the ground-truth corpus and
current detector baseline are measured. Choosing thresholds from the
replacement's first result would move the goalposts.

The performance budget does not depend on label quality, but no representative
packaged-event measurement exists yet. It therefore remains explicitly open
and inactive rather than silently permissive. Before any candidate trains, the
operator must name the representative event and freeze wall-clock, peak-memory,
and native-model-size limits in the bakeoff record.

## Migration sequence

1. Freeze this decision and the observation schema.
2. Run the native person/pose prototype on a representative shadow sample.
3. Build the human annotation/review surface and event-separated dataset.
4. Train and evaluate the Film Room volleyball detector.
5. Route `features.py` and `tracks.py` through the validated adapter.
6. Run old and new engines in shadow on the fixed corpus.
7. Remove the legacy engine and rebuild the vendored runtime.
8. Run analysis, score, tag, package, launch, and operator gates on one exact
   candidate.

At no point does a synthetic comparison become human judgment or a launch
receipt.

## Current honest state

This decision authorizes the replacement program, not a readiness claim.
Ultralytics remains in the isolated branch until a replacement passes the
gates. Removing it earlier would turn Analyze into a broken or materially
weaker product.

Decision 0043 records the operator-approved annotation pilot. Its 864 private
local frames are prepared but remain entirely unreviewed, with zero human
objects. Trainer-neutral exports and a common evaluator exist, but training is
correctly blocked on human annotation and independent verification.

The first Apple Vision shadow run on 2026-07-25 used 36 fixed apex/post frames
across the existing bell-pepper-2026, jpo, and event-03 proxy corpus.
All 36 native requests completed. Body-pose observations appeared on 33
frames, but human rectangles appeared on only 29 and averaged 1.75 per frame.
The historical Ultralytics event-level person-count means for those selected
clips averaged 4.17; that is a directional comparator, not frame-level ground
truth. The smallest rectangle Apple returned was approximately 202 pixels
tall, confirming that the general request preferentially omitted the small
court subjects this product needs.

This disconfirms Apple human rectangles as Film Room's production person
provider. The owned detector must cover both `person` and `volleyball`. Apple
body pose remains a candidate until a human-annotated pose comparison proves
or disconfirms it. No ball provider exists yet, so this shadow result is
explicitly ineligible for cutover.

The v2 bakeoff currently has zero eligible arms under its own provenance rule.
Create ML lacks a reviewed semantics-preserving converter; D-FINE-N and
YOLOX-Tiny lack pinned source, checkpoint, pretraining-rights, loader, and
conversion records. The checked-in bakeoff is a dependency-ordered plan, not
evidence that three runnable candidates exist.

## Primary references

- Apple `MLObjectDetector`:
  <https://developer.apple.com/documentation/createml/mlobjectdetector>
- Apple body-pose detection:
  <https://developer.apple.com/documentation/vision/detecting-human-body-poses-in-images>
- Apple `VNCoreMLModel`:
  <https://developer.apple.com/documentation/vision/vncoremlmodel>
- YOLOX source and deployment support:
  <https://github.com/Megvii-BaseDetection/YOLOX>
- TorchVision license:
  <https://github.com/pytorch/vision/blob/main/LICENSE>
- OpenCV license:
  <https://github.com/opencv/opencv/blob/4.x/LICENSE>
- ONNX Runtime license:
  <https://github.com/microsoft/onnxruntime/blob/main/LICENSE>
