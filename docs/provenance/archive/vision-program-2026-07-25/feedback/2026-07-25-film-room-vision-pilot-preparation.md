# Film Room Vision pilot preparation receipt

Evidence type: synthetic tooling and local-data preparation; no human labels,
model result, product parity, or readiness receipt

Date: 2026-07-25

Branch: `codex/film-room-vision-engine`

Starting revision: `381b534bb70084515a9b85dbdf2862d85a5e03f3`

## Operator authorization

The operator approved the annotation interaction prototype and directed the
Film Room Vision replacement plan to continue.

This authorization permits private local dataset preparation and tooling. It
does not convert any synthetic observation into a human annotation and does
not authorize a production cutover.

## Private local dataset

Location, ignored and not committed:

`data/vision-pilot-v1`

Preparation result:

| Measure | Result |
| --- | ---: |
| Available analyzed clips | 485 |
| Source events | 3 |
| Selected train frames | 432 |
| Selected validation frames | 216 |
| Selected test frames | 216 |
| Total frames | 864 |
| Annotation revisions | all 0 |
| Annotation status | 864 unreviewed |
| Human objects | 0 |
| Integrity errors | 0 |
| Training-export eligible | no |
| Production-cutover eligible | no |

Private manifest SHA-256:

`bdb83b1be47a3773a8fc8caac88e16a2565a931107a56ce85c455d13f475c9f9`

The new tracked dataset records contain redacted event aliases, the plan, and
the schema—not frames, private paths, annotations, model weights, or the local
event-name mapping used by the generated manifest.

## Operational reviewer proof

A disposable copy of the private dataset was served on loopback. Browser
automation exercised the same visible controls a human uses:

1. loaded all 864 manifest records while rendering only a 60-frame queue page;
2. loaded a 720×1280 private frame;
3. drew one human `person` box;
4. completed both required review checks;
5. saved the annotation atomically and observed the work queue move from 864 to
   863;
6. opened a separate verification server under a different actor;
7. observed exactly the one `annotated` frame;
8. independently verified it; and
9. observed `1 of 864 independently verified` on the disposable copy.

The real dataset was not changed by this browser proof.

The encounter also found and corrected:

- verifier mode initially requesting the annotation queue before learning its
  role;
- times above one minute rendering as `00:62.50`;
- mobile layout scrolling away from the current frame into the queue; and
- an unbounded 864-thumbnail request burst.

After correction, verifier mode showed one expected frame, a time of
`01:02.50`, and the independent-verification action. A 380 CSS-pixel mobile
viewport stayed at scroll position 0 with the current frame visible. Browser
console errors and warnings were empty.

## Security and integrity boundary

Automated checks prove:

- loopback-only host binding and request Host validation;
- same-origin mutation enforcement;
- a restrictive content security policy;
- dataset-root path containment;
- atomic JSON writes;
- optimistic annotation revisions;
- independent annotator/verifier identities;
- required source, small-person, and lookalike checks;
- rejection of invalid boxes and unreviewed suggestions;
- event-separated split counts and image hashes;
- Create ML and COCO exports contain train/validation only; and
- the common evaluator cannot turn a metric report into a model-selection or
  production-cutover claim.

## Honest next gate

Human annotation is the active dependency. Training is deliberately blocked
until the train and validation labels are independently verified, and the
locked test remains unavailable to model fitting or tuning.
