# Decision 0043 — run an event-separated Film Room Vision annotation pilot

Status: accepted by the operator on 2026-07-25 for private local annotation;
training, model selection, production integration, and Ultralytics removal remain
conditional

Date: 2026-07-25

Parent product/research revision:
`381b534bb70084515a9b85dbdf2862d85a5e03f3`

## Decision

The approved annotation interaction prototype becomes a functional,
loopback-only human annotation and independent-verification workflow. The first
fixed pilot contains 864 frames from the three currently analyzed events:

| Split | Event boundary | Selected clips | Frames | Use |
| --- | --- | ---: | ---: | --- |
| train | one whole event | 144 | 432 | fitting |
| validation | one different whole event | 72 | 216 | architecture and hyperparameter selection |
| test | one third whole event | 72 | 216 | one locked final comparison |

No clip or adjacent frame crosses event splits. Each selected clip supplies:

- an apex frame for action, subjects, and likely volleyball coverage;
- a near-play-end frame for airborne-ball and active-person coverage; and
- a post-play frame for no-ball negatives, lookalikes, people after play, and
  pose review.

Historical Ultralytics measurements may spread the sample across duration,
person-count, subject-size, ball-size, and fallback strata. They are comparator
metadata only. Annotation records begin with zero objects, and the server
refuses to save a machine suggestion as a human label.

## Sample-size boundary

The locked evaluation target is approximately 90% recall with a 95% confidence
interval no wider than ±5 percentage points. The normal approximation requires
139 positive examples per evaluated class:

`ceil(1.96² × 0.90 × 0.10 / 0.05²) = 139`

Two ball-rich frames across 72 clips yield 144 candidate positive frames per
evaluation event. Human labels decide the true count. If either validation or
test contains fewer than 139 independently verified person or volleyball
instances, the corpus expands. The gate does not shrink.

This calculation supports an architecture-selection pilot. Three events are
not enough to claim broad venue, camera, season, or operator generalization.
Production cutover requires additional independently captured indoor and
outdoor holdout events after the first bakeoff identifies the failure modes.

## Human workflow

Annotation and verification are distinct roles:

1. An authorized annotator draws or corrects every person and volleyball box,
   checks small/background people and ball lookalikes, and saves the frame as
   `annotated`.
2. A second human starts the reviewer in verification mode under a distinct
   actor identifier, rechecks the frame, and marks it `verified` or
   `needs-adjudication`.
3. The server refuses self-verification, missing checks, stale annotation
   revisions, invalid normalized boxes, nonhuman suggestions, non-loopback
   hosts, and cross-origin writes.

Optimistic annotation revisions prevent a second reviewer from silently
overwriting a newer record. All writes are atomic and remain in the ignored
local dataset root. No product database is touched.

The server proves distinct actor identifiers, not real-world identity. Staffing
the second review with a different person remains an operator responsibility.

## Trainer-neutral bakeoff

One independently verified dataset exports into:

- Apple Create ML object-detector folders with pixel center coordinates;
- COCO train/validation data for D-FINE-N; and
- the same COCO train/validation data for YOLOX-Tiny.

The training exporter has no test-export path. The common evaluator alone reads
verified validation or test labels and reports class precision/recall, recall
by normalized object size, and false positives on no-volleyball frames.

Create ML is the native baseline. D-FINE-N and YOLOX-Tiny remain candidates,
not dependencies. Each third-party source revision, checkpoint, pretraining
dataset, license, training configuration, intermediate format, conversion tool,
and final weight hash must be recorded before it is used. Random initialization
is the default until a starting checkpoint passes that review.

No numerical winner threshold is frozen yet. Decision 0042 requires measuring
the human ground truth and historical comparator before fixing those gates.
Candidates are selected on validation behavior, never on test results.

## Current boundary

The private dataset is prepared locally at 864 unreviewed frames. It has no
human objects and is not eligible for training, model selection, product
integration, distribution, or production cutover.

Ultralytics remains the working product path while humans annotate and verify
the pilot. Removing it now would still break or materially weaken Analyze.

## Primary references

- Apple object-detector data source:
  <https://developer.apple.com/documentation/createml/building-an-object-detector-data-source>
- Apple Create ML object-detector training:
  <https://developer.apple.com/videos/play/wwdc2019/424/>
- D-FINE custom COCO training and ONNX export:
  <https://github.com/Peterande/D-FINE>
- YOLOX custom COCO training:
  <https://github.com/Megvii-BaseDetection/YOLOX/blob/main/docs/train_custom_data.md>
