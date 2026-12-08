# Decision 0060 — execute the frozen YOLOX training environment on generated data

Date: 2026-08-02
Status: accepted as a generated-data-only mechanical continuation of Decisions
0050, 0051, and 0056. This decision does not use private data, close the human
calibration gate, choose a numeric product budget, authorize real training or
evaluation, accept a checkpoint, produce useful weights, resolve production
package licensing, or approve product cutover.

## Context

Decision 0056 froze a purpose-specific Python 3.12.11 Apple-arm64 dependency
input and hash-locked resolution for future YOLOX-Tiny training. It correctly
recorded those files as proposed bytes: the environment had not been installed
or executed.

The existing Decision 0051 recovery proof ran under the earlier generated
Trainer-smoke lock. The purpose-specific training lock contains the same direct
dependencies but resolves a different `fsspec` version. Treating the two locks
as interchangeable would defeat the exact-environment boundary.

Three implementation shapes were considered. An import-only check would not
exercise the Trainer or checkpoint path. A copied recovery probe would create
a second recovery contract that could drift. An explicit named environment
profile in the existing probe preserves its default historical behavior while
reusing the exact fresh-process recovery and publication checks. This decision
chooses the named profile.

## Decision

1. Consume the exact `yolox-training.in` and `yolox-training.lock` bytes already
   frozen by Decision 0056. Do not regenerate or silently update them in this
   tranche.
2. Add a disposable environment materializer for Darwin arm64. It must require
   the exact recorded `uv` and Python versions, verify the input and lock hashes,
   accept only unique `/private/tmp/film-room-yolox-training-*` destinations,
   refuse pre-existing environment or cache paths, install only hash-verified
   binary distributions, and require the installed distribution set to equal
   the lock exactly.
3. Permit network access only while the disposable environment is being
   materialized from the exact hash-locked dependency file. The execution
   probe itself must disable network, third-party logging, ambient checkpoint
   loading, Python user-site packages, bytecode output, and MPS CPU fallback.
4. Add an explicit `training` environment profile to the existing Decision
   0051 recovery harness. Keep its default `smoke` profile and historical
   receipt unchanged. Reject every unknown profile.
5. Bind the selected profile, exact environment input and lock hashes,
   Decision 0056 policy hash, this decision hash, source archive, generated
   fixture, configuration, score policy, patches, device, and progress into
   each training-profile checkpoint identity.
6. Use only the exact public YOLOX source archive and the generated four-image
   COCO fixture. Run uninterrupted, split-save, and split-resume phases in
   fresh processes on CPU and MPS. Require exact CPU trace, checkpoint state,
   model, optimizer, RNG, and final-state equivalence. Preserve the distinct
   bounded MPS result.
7. Re-run the Decision 0051 corruption, external-digest, identity, atomic
   publication, publication-race, and no-overwrite checks under the training
   lock. A failed or competing publication may not replace or damage the first
   complete bundle.
8. Retain no environment, source extraction, generated fixture, checkpoint,
   model state, optimizer state, or trained weight in Git. Publish only one
   canonical no-overwrite execution receipt after the exact clean revision has
   passed.
9. Keep private footage, `data/vision-*`, human annotations, authorization
   records, exported datasets, validation and locked-test data, existing
   production analysis, and packaged desktop artifacts outside this work.

## Meaning of a pass

A pass proves that the exact purpose-specific dependency lock can be
materialized on this Darwin-arm64 machine and can execute the existing bounded
generated YOLOX epoch-boundary recovery contract. It also proves that the
training-profile checkpoint identity is hash-bound and that its synthetic
publication remains atomic and no-overwrite.

A pass does not prove that the environment is portable, supported on Windows,
ready for private data, or suitable for a long training run. It does not choose
a starting point or product budget, authorize training or evaluation, measure
quality, create a candidate, replace Ultralytics, resolve distribution rights,
or make either desktop artifact publishable.

## Remaining gates

The next human gate remains the 30-frame calibration encounter and explicit
ontology and worked-example approval. Real training still requires resolved
human labels, an authorized private detector arm, an operator-approved starting
point and numeric budget, an actual no-overwrite `TRAINING-FREEZE.json`, and
immediate revalidation before any trainer import or invocation.

Validation evaluation, locked-test opening, candidate selection, derived-weight
distribution, runtime conversion, Windows-native execution and recovery,
shadow parity, production cutover, and replacement beta publication remain
separate gates.

## Rollback

Mechanical rollback removes this decision, the named environment profile,
materializer, tests, check routing, and generated execution receipt. Disposable
environment and probe roots may be deleted after verification because they
contain no private or retained model artifact.
