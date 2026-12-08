# Decision 0044 — harden Film Room Vision before human annotation

Status: accepted on 2026-07-25 for synthetic design, implementation, and
tooling shakedown; no human campaign, model training, or product cutover is
authorized by this decision

Date: 2026-07-25

Parent revision:
`59c3014887798bcd37b238b0f2970c6b80a94ba4`

## Why this decision exists

Decision 0043 produced a useful local annotation scaffold and an untouched
864-frame candidate pool. A pinned Claude Opus 5 review and three independent
agent reviews agreed that the pool must not enter full human annotation under
schema v1. Several deferred decisions would otherwise force relabeling:

- the incumbent detects every qualifying person, while the v1 wording could
  exclude coaches, spectators, and bystanders;
- minimum-size, ignore, crowd, truncation, and ball-uncertainty rules were not
  defined;
- verification reused the annotator's boxes and checkmarks instead of
  collecting an independent attempt;
- pose and ball-lookalike evidence required by the cutover gates had no label
  representation;
- one source-use assertion conflated local analysis, annotation, training,
  evaluation, and derived-weight distribution rights; and
- the 139-instance calculation ignored clip and event clustering.

The review also found concrete tooling defects: a crafted `unreviewed`
submission could bypass required checks, the evaluator defaulted to the locked
test, incomplete prediction files were silently scored, the training exporter
could copy private frames into a tracked path, and the declared bakeoff lacked
comparable score-threshold and provenance policies.

These are synthetic findings, not human annotation evidence or product
readiness receipts.

## Annotation ontology v2

Film Room will box every resolvable real human that meets the policy minimum,
not only players and officials. Each person carries context metadata:

- `participant-or-official`;
- `other-person`; or
- `uncertain`.

The union preserves the incumbent COCO-person behavior used by person count,
largest-subject selection, isolation, convergence, and camera tags. Context
metadata permits a later participant-only product decision without relabeling.

Person boxes use visible pixels, never an inferred full body. The provisional
minimum is 8 pixels wide and 32 pixels high in the extracted frame. Occluded or
truncated people are labeled when their visible extent meets that minimum and
is identifiable. Smaller, inseparable, or ambiguous people enter a class-
specific ignore region.

Only the actual game volleyball receives a volleyball box. Its provisional
minimum is a distinguishable 6-pixel visible diameter. Printed balls, lights,
clothing, signs, bottles, and other round objects are localized as lookalikes.
Ball state is exactly `present`, `absent`, or `uncertain`; unanswered is a
draft state and cannot be submitted.

Post-play pose evidence is linked to a person box and records visible shoulder
and wrist points plus evaluability. Raised-wrist agreement is derived from
those points. This keeps the pose task separate from detector training while
preventing a second pass over the frames.

`research/vision-dataset/ontology-v2.md` is the labeling guide. Its thresholds
remain provisional until the disposable calibration exercise is reviewed.

## Sealed, append-only application attempts

One annotation file contains sealed, append-only-through-the-application
attempts rather than a single mutable answer:

1. a primary annotator submits a sealed attempt with fresh attestations;
2. blind-IAA frames expose the source and frozen policy—but no prior labels,
   counts, notes, or checkmarks—to the second annotator;
3. deterministic comparison records raw matches and disagreements;
4. an adjudicator authors a third resolution when policy thresholds are not
   met; and
5. reopening starts a new round with a reason and preserves all superseded
   history.

Actor identifiers remain self-asserted local identities. The software can
prove distinct identifiers and payload separation, not that two different
people operated them. Real independence remains a human acceptance gate.
The local JSON history is structurally revalidated and stored comparisons are
recomputed, but the file is not cryptographically immutable against a person
who can rewrite the entire private dataset and its local receipts.

Every verifier starts from an empty canvas. Non-IAA verification is not
prefilled from the primary answer. Blind-subset selection uses a private salt,
and membership is withheld from the primary UI until the primary attempt is
sealed. These mechanics reduce study bias; they do not create identity or
access control beyond the local operator boundary.

## Authorization boundary

Authorization belongs to a private dataset-level record, not an annotation
checkbox. It separates:

- local analysis;
- human annotation;
- model training;
- validation/test evaluation;
- third-party transfer; and
- bundling or distributing derived weights.

Preparation requires local-analysis and human-annotation scopes. Training
export additionally requires model-training scope. Test evaluation requires
evaluation scope. Distribution remains blocked until derived-weight
distribution is explicitly allowed.

The tracked repository contains only the authorization schema and a
non-authorizing example. No agent may infer or grant the operator's rights.

## Calibration and sampling

Before the full campaign:

1. two humans independently label 30 disposable calibration frames—10 per
   phase and 10 per event—from exactly three training-side events, selected
   outside the 180-frame blind-IAA subset. Validation and test events are
   categorically ineligible for calibration. The current one-train-event pilot
   therefore remains blocked until two additional training-side events exist;
2. disagreements are reconciled into frozen worked examples;
   a computed 30-frame resolution snapshot is hash-bound into the separate
   human calibration approval;
3. a ball-only density census covers validation candidates only, is exactly
   recomputed from the current canonical annotations before training export,
   and never parses test annotations before reservation. It is required
   descriptive evidence for experimental export, not a synthetic substitute
   for the later human decision that freezes the positive-instance target.
   The eventual test density is descriptive evidence from the consumed test
   run, never a reason to expand and retry the holdout; and
4. 72 uniformly selected, incumbent-independent frames are added to each
   evaluation event so the product-critical challenge sample can be reported
   separately from an unbiased control.

The production campaign contains 180 blind frames: 60 per split and 20 per
phase. The pre-selection blind-agreement gate computes only the 120 train and
validation frames. The 60 locked-test blind annotations remain structurally
sealed but are never read by calibration, training export, validation
evaluation, IAA compilation, or a rejected test request; they become readable
only after the selected slot is reserved. Thresholds are provisional until
calibration. No agent-generated attempt may count as a human attempt or satisfy
this gate.

The independence-based `n=139` number is retired as a confidence claim. Pilot
uncertainty will use fixed-seed cluster bootstrap resampling by clip. Event-
then-clip resampling becomes possible only after additional independent
holdout events exist. No event-level generalization interval is valid with
one event per evaluation split.

## Evaluation and bakeoff

Evaluation defaults to validation and rejects missing or unknown frames.
Locked-test access is explicit, receipt-producing, and one-time for a frozen
selected-candidate or incumbent-comparator slot. A hash-bound human selection
receipt fixes the exact engine, inference configuration, validation report,
annotation-campaign readiness snapshot, and canonical private ledger before
test annotations are opened. Raw predictions bind the manifest, model,
inference configuration, and score policy.

Both test slots bind the same canonical pristine ledger. A validated hash
chain permits the candidate and incumbent to run sequentially without a
post-result selection receipt. The ledger reserves a slot immediately before
label semantics are opened. Only one slot may be in flight. Before
publication, a
durable `publishing` transition records the evaluator-computed report hash;
no-overwrite publication must match that intent before completion. Failures
before intent are recorded as `failed-after-open`. After an abrupt exit, only
the same selection, predictions, slot, and report path may resume the tail
`reserved` or `publishing` use; a resumed publishing report must reproduce the
durable expected hash. An already-published report can be finalized without
reading labels again only when its bytes match that durable intent. Every
ledger transition fsyncs the file and parent directory.
This is an application-level guard,
not an external anti-rollback primitive: a filesystem-authorized operator can
restore earlier local bytes. A governance claim requiring rollback resistance
therefore needs a separately authorized remote or append-only anchor.

AP50 is score-ranked, IoU-only, and uses 101-point interpolation; the
product-specific tiny-ball center-distance exception is reported only in the
operating-point metrics. Ignore regions neutralize only predictions left
unmatched after valid truth matching. Reports bind exact prediction bytes and
the full annotation snapshot.

Aggregate blind IAA is executable. The compiler writes exact annotation,
attempt, policy, and metric evidence but always leaves human independence and
the training gate false. A separate hash-bound human approval is required.
Calibration, uniform-control sampling, and ball-density census each have an
explicit tool or receipt boundary; none can be satisfied by changing a boolean
alone. The census permits bounded experimental training export only after its
full semantics reproduce from current validation labels. Model eligibility and
cutover remain blocked until a human reviews the census and freezes the
positive-instance target in a later scoped decision.

Validation reports score sweeps, operating points, class and phase metrics,
pixel-size strata, no-ball and lookalike false positives, and uncertainty with
the contributing instance, frame, clip, and event counts. Tiny-ball reporting
includes center-distance behavior because IoU alone is unstable.

The primary comparison is the best legally deployable pipeline, not a
misleading transfer-learning-versus-random-initialization architecture test.
Each candidate may use a separately reviewed checkpoint. Candidates without
an eligible checkpoint are marked ineligible. The same train/validation data,
search budget, and exactly five independent runs apply to each candidate.
Only the selected validation pipeline and incumbent comparator read test.

Create ML, D-FINE-N, and YOLOX-Tiny remain candidates. No candidate is selected
by this decision.

## Synthetic-confidence boundary

Agents may implement, test, and adversarially inspect:

- schema and state transitions;
- blind payload separation;
- sealed application-level attempts and structurally checked audit history;
- authorization scope enforcement;
- keyboard, navigation, undo, and responsive layouts;
- private-output containment;
- evaluator completeness and locked-test mechanics; and
- disposable fixtures and synthetic role encounters.

The checked-in `npm run vision:v2:check` command is the single executable
mechanism gate. It includes a rendered browser encounter for A/B adjudication,
partial pose evidence, keyboard creation/movement/resizing, draft reset, and
mobile read-only behavior. Passing it is synthetic product evidence only.

Agents may not self-issue:

- footage rights;
- a real human annotation or independent-verification receipt;
- comprehension, fatigue, or touch-precision evidence;
- final ontology/minimum/IAA approval;
- real positive-ball prevalence;
- model quality or product parity; or
- any readiness, packaging, distribution, or cutover outcome.

The operator's next required review occurs only after the v2 prototype,
behavioral tests, synthetic role encounters, and independent challenge reviews
are complete.
