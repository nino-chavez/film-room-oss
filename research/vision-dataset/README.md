# Film Room Vision pilot dataset

This directory tracks the contract for the private, local annotation pilot. It
does not contain operator footage, extracted frames, private paths, annotation
records, or model weights.

The v1 files preserve the original prepared frame pool and are now historical.
Current Decision 0050 retains the v2 boundary originally defined by archived
Vision Decision 0044:

- `annotation-v2.schema.json` stores sealed attempts and adjudications;
- `ontology-v2.md` defines the provisional object, ignore, lookalike, and pose
  policy;
- `iaa-v2.json` freezes the blind-agreement design; and
- `authorization.schema.json` separates analysis, annotation, training,
  evaluation, transfer, and derived-weight distribution rights.

`authorization.example.json` grants nothing. A real authorization record stays
private and requires an operator assertion; an agent may not fill it in.

## Inventory an additional source event

Before extracting any frames, bootstrap a private, path-redacted source receipt
for the existing locked test assignment:

```sh
python3 pipeline/vision/inventory_source_event_v2.py \
  --source-root /absolute/path/to/private/test-camera-card \
  --event-alias event-test-01 \
  --split test \
  --local-event-name jpo \
  --existing-manifest /absolute/path/to/ignored/vision-pilot-v1/manifest.json \
  --out /absolute/path/to/ignored/test-source-inventory.json
```

Then compare a proposed training event against both the authoritative
assignment manifest and the locked test's content identity:

```sh
python3 pipeline/vision/inventory_source_event_v2.py \
  --source-root /absolute/path/to/private/camera-card \
  --event-alias event-train-02 \
  --split train \
  --local-event-name event-05 \
  --existing-manifest /absolute/path/to/ignored/vision-pilot-v1/manifest.json \
  --known-source-receipt /absolute/path/to/ignored/test-source-inventory.json \
  --out /absolute/path/to/ignored/source-event-inventory.json
```

`--local-event-name` is the stable private label already used by the
authoritative assignment manifest. It is intentionally independent of a Drive
folder or export name and defaults to the source folder name for compatibility.
The label is recorded in the private receipt; the absolute source path remains
redacted. Supplying a label does not admit an event, establish independence, or
grant any authorization.

The receipt hashes all MP4/XML source bytes by relative path, records separately
versioned ffprobe profiles and sidecar pairing, and omits the absolute source
path. It refuses symlinks, ambiguous Sony `M01` sidecars, case-insensitive
duplicate stems, malformed or missing assignment manifests, normalized-name
split reuse, and byte-identical reuse of a known locked-test source even after
it is renamed. A new training candidate requires a source-identity receipt for
every locked-test assignment. Each known receipt must reproduce its complete
file-ledger identity and match the exact redacted binding in
`source-identities-v2.json`; a self-asserted receipt hash is insufficient.
Receipt publication is exclusive/no-overwrite and must remain outside the
source event.

The inventory command never infers event independence, authorization,
calibration readiness, or training eligibility. It does not extract frames,
alter either source or dataset, complete human annotation, or start training.

File probing uses the FFmpeg `fd:` protocol over the same no-follow descriptor
that is hashed. A final full content-hash pass catches source changes across the
event. The stability snapshot deliberately excludes `ctime`: macOS File
Provider changes that metadata while hydrating unchanged Drive bytes. Device,
inode, size, modification time, complete content hash, membership, and
no-symlink checks remain mandatory.

The redacted registry now binds exact private receipts for all current
assignments: three training events, the validation event, and the locked test
event. That coverage permits exact-assignment checks without putting media
paths or file ledgers in the tracked repository. It does not complete human
annotation, calibration, training, evaluation, or distribution authorization.
`jpo` remains locked to `event-test-01` and cannot be reused for training.

## Migrate the untouched frame pool

After the operator supplies a private authorization record with
`local_analysis` and `human_annotation` allowed:

```sh
python3 pipeline/vision/prepare_annotation_pilot_v2.py \
  --source-v1-root /absolute/path/to/ignored/vision-pilot-v1 \
  --output-root /absolute/path/to/ignored/vision-pilot-v2 \
  --authorization /absolute/path/to/private-authorization.json
```

This creates fresh v2 annotation stubs and a privately salted 180-frame blind
campaign: 60 per split. The pre-selection IAA compiler deliberately sees only
the 120 train and validation frames; the 60 locked-test blind labels remain
unread until a selected test slot has been reserved. Migration accepts only
revision-zero, unreviewed, empty v1 annotation stubs and binds their aggregate
snapshot; it refuses a previously operated v1 corpus. It copies no v1 labels
and marks the result `campaign_ready: false`.

Append two operator-assigned training events only after exact private receipts
for every assignment match `source-identities-v2.json`:

```sh
python3 pipeline/vision/append_training_events_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --assignment-manifest /absolute/path/to/private/source-assignments.json \
  --source event-train-02=/absolute/path/to/private/train-event-02 \
  --receipt event-train-02=/absolute/path/to/private/train-event-02-receipt.json \
  --source event-train-03=/absolute/path/to/private/train-event-03 \
  --receipt event-train-03=/absolute/path/to/private/train-event-03-receipt.json
```

The expansion selects exactly 24 clips per event, eight from each duration
third, and extracts the existing apex/play-end/post temporal fallbacks at a
maximum 1280-pixel edge. It reads source bytes through pinned no-follow file
descriptors and stages the complete transaction before publishing. It consults
no comparator detections and creates only 144 unreviewed training frames and
empty v2 annotation stubs. It never changes validation or test membership,
labels a frame, completes calibration, or starts training.

Prepare the disposable 30-frame calibration workspace separately. The source
pool must contain exactly three assigned training-side events with enough
challenge frames outside the salted 180-frame blind-IAA subset. The frozen
matrix rotates 4/3/3 frames per phase so each event and phase contributes
exactly 10. Validation and test events are never eligible. The current private
v2 pool satisfies the three-assignment mechanism precondition and has a
30-frame second calibration workspace; the human calibration gate remains
open:

```sh
python3 pipeline/vision/prepare_calibration_v2.py \
  --source-v2-root /absolute/path/to/ignored/vision-pilot-v2 \
  --output-root /absolute/path/to/ignored/vision-calibration-v2 \
  --policy-root research/vision-dataset \
  --authorization-file /absolute/path/to/exact-authorization.json
```

`--policy-root` freezes the exact tracked schema, ontology, and IAA policy into
the new disposable workspace. It permits a calibration-only policy revision
without rewriting an older unreviewed source pool or a prior disposable
workspace. The output remains a new, empty path; the preparer never upgrades or
overwrites an existing workspace. An older embedded source schema is accepted
only through a read-only compatibility view after every source annotation is
proven revision-zero, `unreviewed`, and empty of attempts, comparisons,
resolutions, and audit events.

`--authorization-file` is optional and applies only to the newly prepared
workspace. It must be a valid authorization for the same dataset with local
analysis and human annotation allowed. The preparer copies its exact bytes,
pins its hash in every annotation stub and the manifest, and never rewrites the
source pool or an existing workspace. Use a separately authorized pristine
workspace for remote human review rather than changing the authorization under
an already-open local snapshot.

The provisional policy now requires an observed scene state independent of the
temporal sampling phase, limits post-play pose evidence to
`participant-or-official` people, provides a full-frame unreviewable route,
distinguishes non-game volleyballs, and compares lookalike/ignore geometry with
tolerant semantic matching. The lab provides Fit, 2×, and source-pixel 1:1
views so minimum-size decisions can be made against native pixels.

After both calibration attempts are sealed and every frame is independently
resolved, compile the machine-checkable resolution evidence. This receipt
still leaves human approval to the operator:

```sh
python3 pipeline/vision/summarize_calibration_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-calibration-v2 \
  --out /absolute/path/to/ignored/calibration-resolution-evidence.json
```

Add the 72 incumbent-independent, clip-balanced central-footage controls to
each evaluation event only after the private local-analysis authorization is
valid. This weights eligible proxy clips equally and samples only their middle
15–85%; it is not a duration-weighted uniform sample of every event frame:

```sh
python3 pipeline/vision/append_uniform_controls_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --data-root /absolute/path/to/private/film-room-data
```

## Run the role-separated workflow

```sh
python3 pipeline/vision/annotation_server_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --role annotate \
  --actor human-a
```

Blind frames use `--role blind-verify --actor human-b`; other frames use
`--role verify --actor human-b`. Both verifier roles start with an empty
canvas. Disagreements use
`--role adjudicate --actor human-c`. Each role authors a sealed attempt with
fresh checks. Blind responses contain no earlier attempt, count, checkmark, or
note. The adjudicator may seed a draft from sealed attempt A or B to reduce
mechanical re-entry, but must recheck every mark and seals a distinct
adjudication. The interface exposes both sealed attempts; the stored resolution
does not claim that rendering proves a human actually compared them. Reopening
starts a new round and preserves all prior evidence in the append-only local
record. The current interface renders the active round and a bounded
comparison summary; complete prior-round geometry remains an explicit
inspection improvement, not a human-completion claim. Local JSON remains
operator-editable and is not a tamper-proof external ledger.

The server proves only that normalized actor identifiers differ. It cannot
prove that two different people operated them. Synthetic agent passes test the
mechanism but do not satisfy human annotation or IAA.

## Export and evaluate

Training export is blocked until the private authorization allows
`model_training`, calibration, validation-only ball-density, and hash-bound
human IAA approval receipts are present, the calibration approval binds the
exact computed resolution snapshot and worked examples, the campaign is
marked ready, and every
train/validation frame has a canonical human resolution:

```sh
python3 pipeline/vision/export_training_dataset_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --output-root /absolute/path/to/ignored/coco-v2
```

An out-of-repository destination is an explicit operator privacy boundary. The
export boundary hashes every emitted image, annotation document, and resolution
ledger. The exporter cannot know whether that path is synced, shared, or
removable storage; choose a local private destination intentionally.

Before D-FINE-N, D-FINE-S, or YOLOX-Tiny can read that COCO export, prepare an
ambiguity-safe candidate arm:

```sh
python3 pipeline/vision/prepare_detector_arm_v2.py \
  --source-export /absolute/path/to/ignored/coco-v2 \
  --expected-export-boundary-sha256 <hash-printed-by-the-export-command> \
  --candidate d-fine-n \
  --output-root /absolute/path/to/ignored/d-fine-n-arm
```

The audited upstream loaders discard COCO crowd annotations while retaining the
image. Film Room uses those annotations for uncertain volleyballs and ignore
regions, so the adapter excludes each affected image in full and records the
loss. It also remaps D-FINE custom-training categories to contiguous zero-based
IDs while preserving YOLOX's loader-compatible COCO IDs. It verifies every
source-export artifact hash against the exact boundary hash printed by the
exporter, accepts only the canonical train/validation path grammar, and never
includes test. This produces a non-executable data arm only. It does not emit
a trainer configuration, map a checkpoint head, accept a checkpoint, train a
model, or make the candidate eligible.

Public checkpoint provenance is a separate, non-executing boundary:

```sh
python3 pipeline/vision/verify_checkpoint_assets_v2.py \
  --asset-root /absolute/path/to/disposable/public-assets \
  --output-root /absolute/path/to/ignored/checkpoint-inspection
```

The tracked manifest pins official release metadata, locally observed hashes,
and repository-tag license-file hashes. The verifier reads ZIP metadata only;
it never unpickles or loads a checkpoint. Exact bytes are not checkpoint
acceptance, a legal conclusion, trainer compatibility, or model fitness. The
output root must be a new path beneath an existing ignored or external
directory; the verifier will not reuse or overwrite it.

Exact upstream trainer surfaces can be checked separately without importing or
executing either project:

```sh
python3 pipeline/vision/verify_trainer_sources_v2.py \
  --dfine-source-root /absolute/path/to/exact-dfine-source \
  --yolox-source-root /absolute/path/to/exact-yolox-source
```

This proves only the audited source-file bytes and the fail-open defaults
recorded in archived Vision Decision 0047. It installs no dependency and emits no trainer
configuration or invocation. D-FINE-N automatic backbone retrieval, all
checkpoint loading, real data, training, conversion, and product cutover remain
blocked.

Compile the validation-only density receipt after human resolution. It never
opens a test annotation. Training export recomputes the entire receipt from
current validation labels rather than trusting its recorded counts. The
receipt supports bounded experimental export; it deliberately leaves the
positive-instance target, model eligibility, and production cutover for human
review:

```sh
python3 pipeline/vision/summarize_ball_density_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --out /absolute/path/to/ignored/vision-pilot-v2/evidence/validation-ball-density.json
```

Evaluation defaults to validation, requires a prediction file bound to the
exact dataset/model/config/score policy, and rejects missing or extra frames:

```sh
python3 pipeline/vision/evaluate_detector_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --predictions /absolute/path/to/validation-predictions.json \
  --out /absolute/path/to/ignored/validation-report.json
```

After annotation is complete, and before any model is selected, the annotation
campaign owner compiles a non-semantic locked-test readiness index:

```sh
python3 pipeline/vision/summarize_locked_test_readiness_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --out /absolute/path/to/ignored/vision-pilot-v2/evidence/locked-test-readiness.json
```

That compiler may inspect test resolution state because it belongs to the
annotation phase. The selection receipts bind its exact bytes and annotation
snapshot. Before reservation, the evaluator may hash opaque test annotation
files to detect drift, but it never parses their label semantics.

Opening `--split test` additionally requires `--selection-slot
selected-candidate` or `--selection-slot incumbent-comparator`. The private
manifest must bind the exact human selection receipt and canonical use-ledger
path. Both slots are selected against one byte-canonical pristine ledger. Its
validated hash chain lets each slot open once without requiring the second
selection to be authored after the first result. Only one slot may be in
flight. The ledger records `reserved` before label semantics are opened,
`publishing` with the evaluator-computed expected report hash before bytes are
written, `completed` with the exact prediction/report path/hash, or
`failed-after-open` for a pre-intent terminal failure. Because it is a local
file, an abrupt exit can be resumed only by the exact same selection,
predictions, slot, and report path. A resumed `publishing` run must reproduce
the durable expected report hash before publication. An operator with
filesystem authority can still roll the ledger back; a remotely
anchored or
append-only external receipt is required if rollback resistance is a
governance requirement.

A locked-test run requires a new, non-symlink `--out` outside the private
dataset. Film Room atomically writes that exact pretty-printed JSON byte
sequence only after durably recording its expected SHA-256. If the process
stops after publication but before completion, the same command can finalize
the report without reading test labels again only when its bytes exactly match
that prior intent. A failure before publication intent remains a visible
consumed slot rather than inviting an undetectable retry.

Compute numerical blind agreement without claiming human independence:

```sh
python3 pipeline/vision/summarize_iaa_v2.py \
  --dataset-root /absolute/path/to/ignored/vision-pilot-v2 \
  --policy research/vision-dataset/iaa-v2.json \
  --out /absolute/path/to/ignored/vision-pilot-v2/evidence/iaa-metrics.json
```

The output deliberately leaves `human_independence_attested` and
`training_gate_passed` false. The separate human approval schema is
`blind-iaa-approval.schema.json`. Pre-selection IAA covers train and validation
only; test agreement is not computed before reservation.

Run the complete executable mechanism suite, including the rendered
adjudication, keyboard, and mobile encounter:

```sh
npm run vision:v2:check
```

The score emission floor, AP50 interpolation, threshold sweep, and bounded
tiny-ball operating-point exception are frozen in
`research/vision-models/score-policy-v2.json`. Evaluation predictions must
bind that exact policy hash. The stable dataset-definition hash excludes
mutable approval and locked-test receipt references; reports separately bind
the live manifest and exact annotation snapshot so a gate update cannot
launder stale labels.

Historical detector measurements influence only deterministic coverage
stratification. They are recorded as `comparator_only` and never copied into an
annotation object.

The v1 864-frame pool is a historical challenge-sample input, not a cutover
corpus. The ignored v2 pool contains 1,008 frames and remains entirely without
canonical human resolutions. The old independent-instance `n=139` claim is
retired. Human calibration, annotation, ball density, clip clustering, blind
IAA, and uniform evaluation controls remain open gates.
