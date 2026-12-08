# Decision 0051 — inventory private events behind a locked-test identity guard

Date: 2026-07-25
Status: accepted for source inventory tooling only; no frame extraction, human
annotation, model training, or dataset mutation is authorized by this decision
Product base: `b7bac08d7b2fcf323eb3420f535843d371d79168`

## Context

The operator identified two local source events for the next detector-training
phase:

- `event-05`: 69 MP4 clips, 69 matching XML sidecars, and two orphan XML
  sidecars; approximately 15.37 minutes and 11.15 GB of 1920×1080,
  119.88-fps H.264/Rec.709 footage.
- `jpo`: 138 MP4 clips with matching XML sidecars; approximately 26.56 minutes
  and 21.03 GB, primarily 1920×1080 with two 3840×2160 clips, all 119.88-fps
  H.264/Rec.709.

Those observations are bound to ignored private receipts, not tracked footage:

- `jpo`: receipt SHA-256
  `a318f98c27b1dc75ec46795ea596aee18012df9e69b7e414a2b61dc938c1250a`;
  portable source identity
  `6addf8b826a8897035b66cfbefe31023847a0f9111c41f30967d36532b01d208`.
- `event-05`: receipt SHA-256
  `943fe89a9e263e2691c10a0e2429cd42f4c5b39c108ae95ff32e8a42c70fd9f8`;
  portable source identity
  `e6fa43484e2c9d6cd90ff114322edea08333aa621bd3201826982b6a85417d01`.

The ignored receipt locations are
`data/vision-source-inventories-v2/jpo-holdout.json` and
`data/vision-source-inventories-v2/event-05-candidate.json`. The hashes permit
integrity checks without exposing absolute private source paths. They are
source-inventory observations, not labels, quality evidence, or a training
result.

The executable redacted binding is
`research/vision-dataset/source-identities-v2.json`, SHA-256
`d22c57049e2fc8670aadfc0831f48aeaf389760928eda2e5beeae919653b62a7`.
The intake tool recomputes each known receipt's canonical file-ledger identity
and requires both its receipt and content hashes to match that tracked
registry. Decision prose alone is not the trust mechanism.

The existing private v1 manifest already assigns `jpo` to `event-test-01`.
Reusing it in training would contaminate the locked holdout. The same manifest
assigns only `event-03` to `event-train-01`.

Decision 0044 requires exactly three independent training-side events for the
disposable 30-frame ontology calibration. If `event-05` is later admitted and
confirmed independent, it can supply a second training event, but calibration
still remains blocked until one more genuinely independent event is available.

## Decision

1. Add a non-mutating source-event inventory tool. From the source event it may
   read only MP4/XML files and ffprobe metadata; it also reads the authoritative
   manifest, known receipts, and tracked redacted registry. It may not extract
   frames, create annotations, append to a dataset, launch a trainer, or infer
   authorization.
2. Identify source bytes with a portable SHA-256 content map over normalized
   relative paths, file roles, sizes, and hashes. Record ffprobe version and
   media metadata separately so a probe implementation cannot redefine source
   identity. Do not write an absolute source path into the receipt.
3. Reject symlinked source roots or members and case-insensitive duplicate
   stems. Resolve Sony `M01` sidecars only when the exact and camera stems are
   unambiguous. Report missing and orphan sidecars without silently dropping
   source files.
4. Require and strictly validate at least one authoritative existing manifest.
   Compare normalized local names and refuse alias collisions, duplicate source
   aliases, malformed assignment ledgers, and normalized-name split changes.
5. Bind every existing locked-test assignment to a private source receipt
   before inventorying a new training candidate. Compare the current portable
   content identity with those receipts and reject byte-identical source reuse
   even when a folder has been renamed or copied. Recompute every known
   receipt's file-ledger identity and require its receipt/content hashes to
   match the tracked redacted identity registry.
6. Hash and probe each source member through one pinned no-follow file
   descriptor, reject non-finite or invalid metadata and concurrent source
   or membership changes, and publish only through a pinned directory
   descriptor to a new, exclusive path outside the source event.
7. Preserve `jpo` as the locked test event. Treat `event-05` only as the
   proposed `event-train-02`, without proving its independence or admission.
8. Keep every downstream claim false: authorization granted, human annotation
   complete, dataset mutated, frames extracted, training started, and training
   eligible. Proposed event capacity may be reported, but event independence
   and calibration readiness remain false.
9. Leave private source receipts outside the tracked repository or beneath an
   existing ignored path. The tracked repository receives only tooling,
   synthetic fixtures, documentation, and this decision.

## What this advances

This boundary makes the two events mechanically legible without laundering
their availability into training readiness. It gives later frame-preparation
work a stable, relative-path source identity and prevents accidental reuse of
the now-bound `jpo` holdout.

It does not resolve:

- the missing third independent training-side event;
- source-identity receipts for the historical training and validation events;
- the operator-authored private authorization record and its six scopes;
- human calibration, annotation, blind IAA, or adjudication;
- a CPU/MPS trainer port or separately authorized CUDA execution;
- checkpoint acceptance, trained-model quality, pose-provider replacement,
  Core ML postprocessing, packaging, or product cutover.

## Verification

Synthetic tests must prove deterministic content identity, path redaction,
media-profile aggregation, sidecar reporting, ambiguous-sidecar rejection,
mandatory strict manifests, normalized-name and byte-identity split rejection,
no-follow source stability, exclusive output publication, matching existing
assignment recognition, and permanently false calibration readiness. The
complete `vision:v2:check` remains the executable mechanism gate.

No synthetic result counts as a footage-rights assertion, human annotation,
independence, model-quality evidence, or training readiness.

## Rollback

Mechanical rollback removes this decision, the source-event inventory tool and
its synthetic test, the redacted source-identity registry, the README intake
section, and the check-runner entry. No source footage, private dataset, or
model artifact is changed.
