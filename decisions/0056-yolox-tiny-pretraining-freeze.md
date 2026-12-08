# Decision 0056 — define a fail-closed YOLOX pre-training freeze

Date: 2026-07-29
Status: accepted as a generated-data-only mechanical continuation of Decision
0050. This decision does not close an actual training freeze, install an
environment, expand private-data scopes, authorize evaluation, establish
training-execution readiness, accept a checkpoint, make a candidate eligible,
produce weights, or approve product cutover.
Repository base: `e0cfdcdd88efa94948c4fd920d8a98eaf3f791cf`

## Context

Decisions 0051–0054 prove bounded generated-data YOLOX trainer, safe
epoch-boundary recovery, lifecycle, EMA, and evaluator mechanics. They do not
join the future private detector arm, starting-point decision, exact dependency
closure, trainer configuration, five seeds, search limits, or product runtime
limits into one immutable pre-training plan.

The human/data lane is still open. The 30-frame calibration task is not
human-approved, campaign labels are unresolved, validation evaluation is
undecided, locked test remains closed, and there are zero eligible candidates
and zero accepted checkpoints. A serializer must not convert those open gates
into training-execution readiness. Decision 0050's existing local
model-training scope remains unchanged.

This is a new decision in the current product sequence. The archived Vision
program's historical Decision 0056 remains preserved and non-authoritative; it
is not revived or amended here.

## Decision

1. Track
   `research/vision-models/yolox-pretraining-freeze-v2.json` as the canonical
   non-private policy. It binds the current decision, Decision 0050, the exact
   YOLOX-Tiny source and license-file observation, the zero-eligibility source
   registry, the immutable Decisions 0050–0054 mechanism index, ordered
   generated-mechanism patches, safe-checkpoint implementation and receipt,
   evaluator receipt, score policy, and a purpose-specific dependency lock.
2. Describe the candidate only as a YOLOX-Tiny pre-training research arm.
   `candidate_eligible`, `candidate_selected`, and `model_quality_measured`
   remain false. The observed Apache-2.0 source license file supplies no
   conclusion about checkpoint, pretraining-data, private-data, derived-weight,
   redistribution, or legal suitability.
3. Keep the tracked starting point unresolved and forbidden. No checkpoint is
   accepted and ambient or pretrained weight loading is disallowed. A future
   external budget contract may request only explicit random initialization;
   that byte-bound request does not authenticate human approval or make the
   candidate eligible.
4. Freeze a proposed Python 3.12.11 Apple-arm64/MPS dependency closure in a
   separate hash-locked input and lock file. It is not installed,
   runtime-verified, portable, Windows evidence, or proof that the environment
   is executable. It does not establish training-execution readiness.
   CPU fallback, network access, and third-party logging remain disallowed.
5. Require any future materialized detector arm to remain ignored/private and
   to arrive with an externally supplied exact receipt hash. Accept only the
   YOLOX-Tiny train and validation arm, canonical POSIX paths, exact artifact
   hashes, the ambiguity-exclusion rule, and explicit source dataset,
   authorization, ontology, IAA, and resolution identities. Reject symlinks,
   path ambiguity, case collisions, missing or extra files, drift, and every
   test path. Hash-binding validation bytes is not authorization to evaluate
   them.
6. Require a separately supplied exact budget-contract hash. The contract must
   bind the complete single-process, zero-worker MPS configuration, corrected
   Mosaic scale `[0.5, 1.5]`, EMA and safe epoch-boundary checkpoint behavior,
   exactly five seeds (`1103`, `2203`, `3301`, `4409`, `5501`), no
   hyperparameter search or retries, finite time and storage ceilings, and
   representative-event, packaged-wall-clock, memory, model-size, and package
   growth limits. An expected hash proves byte identity, not who authored or
   approved those values.
7. Implement
   `pipeline/vision/freeze_yolox_training_run_v2.py` as a publication
   boundary. It must validate the canonical policy and the two external
   inputs, then publish one deterministic ignored `TRAINING-FREEZE.json`
   atomically without overwrite. It must not import Torch or YOLOX, invoke a
   trainer, load a checkpoint, or train or evaluate a model. The plan may
   contain frozen configuration values, but it must not instantiate a trainer,
   emit a runnable trainer command, or retain weights. This tranche must accept
   only the exact purpose-built generated fixture identity and hashes. A
   private/real detector-arm mode requires a later validator revision and its
   own governing authority.
8. Prove the publication mechanism with a purpose-built generated fixture
   only. Require two fresh processes to emit byte-identical receipts, a
   concurrent two-publisher race to produce exactly one immutable winner,
   fail-closed hash/tamper/symlink/path/configuration/scope behavior, and no
   extra output. These are receipt-publication semantics, not a real Film Room
   runtime-budget freeze or trainer-recovery result.
9. Keep validation evaluation, locked test, ONNX, Core ML, Windows runtime
   export, public-weight export, third-party transfer, derived-weight
   distribution, package integration, and production cutover false.
10. Preserve the Decisions 0050–0054 mechanism index unchanged. This policy
    consumes that immutable input rather than rewriting earlier evidence.

## Meaning of a pass

A pass proves that a complete generated fixture can exercise the exact
pre-training publication contract and that the resulting plan receipt is
deterministic, hash-bound, atomic, and no-overwrite. It also freezes the
proposed dependency bytes and the static configuration boundary for later
review.

A pass does not prove that Film Room's numeric product budget has been chosen,
that the environment installs, that a real detector arm is ready, that
training-execution readiness is established, that recovery works on Windows,
that a model is useful, or that licensed source has replaced the production
analysis engine. A future `TRAINING-FREEZE.json` is a bound plan receipt, not
readiness or execution authority. A future trainer wrapper must revalidate its
exact inputs and freeze receipt immediately before importing or invoking
trainer code.

## Remaining gates

The next human gate remains the 30-frame calibration encounter and explicit
ontology/worked-example approval. After human calibration and campaign
readiness, the operator must supply or approve the exact starting-point and
numeric product/search budgets, materialize the authorized ignored detector
arm, and invoke this boundary with exact expected hashes. Validation
evaluation, locked-test opening, candidate selection, derived-weight
distribution, runtime conversion, Windows-native recovery, shadow parity, and
cutover each retain their separate authority.

## Rollback

Mechanical rollback removes this decision, the tracked policy and dependency
closure, validator, generated test, and check routing. It may revert the
canonical-POSIX and detector-arm receipt additions before any real export uses
them. It does not rewrite Decisions 0050–0055, the archived Vision history,
private operator data, existing production analysis, desktop implementation,
or beta-site artifacts.
