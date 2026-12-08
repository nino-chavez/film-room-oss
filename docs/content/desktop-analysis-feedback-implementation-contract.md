# Desktop local analysis feedback implementation contract

Status: normative production contract under Decision
[0058](../../decisions/0058-local-analysis-feedback-production-contract.md).
This contract governs the bounded local feedback slice. It does not authorize
remote transfer, training import, human-label promotion, or model cutover.

## Reader and job

The reader is a solo operator already in Inspect. Their job is to report that
the suggested order was unhelpful or preserve a problem they noticed on one
exact frame without losing or changing Review work.

The interface assumes the reader knows Review, person, volleyball, pose, and
local files. It must explain these consequences where the action happens:

- order feedback is not a frame correction;
- a frame report is a candidate, not a training label;
- source footage and Review work do not change;
- saves stay on this computer;
- package creation is explicit; and
- no save or package action uploads or shares anything.

## Inspect composition

Place **Analysis feedback** immediately after **Why this clip is here** in Clip
Work. Keep the entry visually restrained and label it optional and local-only.
It exposes two actions:

1. **Order wasn’t useful** opens the order-feedback dialog.
2. **Report a frame problem** opens the exact-frame candidate dialog.

The event-wide local queue appears below the entry. It shows only un-packaged
correction candidates. Packaging a candidate changes the ready count but does
not remove its saved history.

Review decisions, rationale, trim, and color remain where they are. Feedback
does not advance Review, select another clip, or change any editorial state.

## Order feedback

The dialog requires exactly one reason: too early, too late, or explanation did
not match. The optional note is limited to 240 characters. The consequence
copy states that the record is local and cannot become a person, volleyball,
pose, or training label.

The server owns clip and event resolution, current position, ordering identity,
request hashing, and append-only attempt identity. An exact retry returns the
existing record. Reusing an attempt for changed content is refused.

Order feedback is available only while **Suggested** order is visible with
grouping off. The ordering identity contains event membership, active rank
values and provenance, derank tags, current Highlight state, the comparator
and tie-breaks, exact ordered clip IDs, and the selected one-based position.
Equal-rank labels use the same deterministic UTF-8-byte comparison in the
browser and server. The client submits its displayed labels and selected
position; the server accepts them only when they match its independently
reconstructed snapshot. Capture order, grouped presentation, or a changed
Suggested order fails closed instead of being recorded as order feedback.

## Exact-frame problem report

Opening the dialog pauses playback and asks the local service for the source
frame at the current clip time. The service:

1. resolves the source from the selected clip;
2. verifies the current source hash against the recorded hash;
3. resolves the latest exact analysis identity;
4. decodes the exact numbered source frame;
5. returns the PNG plus frame, source, analysis, time, index, and record-format
   identity; and
6. writes nothing.

For newly analyzed clips, that identity includes original-source and
analyzed-proxy hashes, clip bounds, the proxy-generation contract, engine and
model hashes, Python/OpenCV/NumPy/PyTorch/Ultralytics runtime versions, device,
and sampling parameters. A proxy mismatch or an older observation snapshot
that cannot be bound exactly fails closed. This tranche never attaches a new
identity to prior production feature/event rows and does not replace them.

The dialog shows the exact still and shortened frame and analysis hashes. It
offers only these candidate problem categories:

- person was missed;
- volleyball was missed or misplaced; and
- pose was not usable.

The product must not draw or prefill a detection that the current substrate did
not retain. The first production slice does not create geometry. A separate
authorized Vision Lab reviewer can later inspect the still and create or verify
spatial annotation under the existing role-separated rules.

Save requires at least one category. The client retains one attempt UUID and
the entire draft across a failed request. The server re-renders the frame and
refuses a changed frame hash, changed analysis hash, changed source, missing
identity, malformed category, oversized note, or changed retry.

The complete PNG is stored in SQLite with the record. A successful response
states that the candidate stayed local, source footage was unchanged, and the
record is not training-ready.

## Local package

**Review local package** reads the exact current ready set before showing the
package dialog. Before creation, the dialog names:

- exact still count;
- correction record count;
- frame times, hashes, and analysis versions;
- full clips, Review decisions, rationale, order feedback, unrelated media,
  validation material, and locked-test material as excluded; and
- the fact that creation does not share the package.

The client submits the exact displayed correction IDs and one retained request
UUID. Before publication, the server appends an immutable SQLite package
intent that binds the exact selection, canonical request UUID, timestamp,
package ID, and final path. A restarted client may submit a new UUID; the
server reuses the matching pending intent rather than stranding a published
file. The server writes one ZIP to `Film Room Analysis Feedback` inside the
configured Finished work folder. The ZIP contains `manifest.json`,
`corrections.json`, and one deduplicated `frames/<sha256>.png` per exact still.
It contains no source path.

The builder stages and hashes the complete ZIP in the destination filesystem,
uses a deterministic request-scoped pending file and hard-link as the atomic
no-overwrite publication step, verifies the published bytes, and then appends
the package and membership rows. Publication and membership are serialized by
a cross-process SQLite write transaction. If a process stops after the hard
link, a fresh process reconstructs the canonical ZIP from the selected rows
and retained intent, requires whole-file byte equality, removes only the
verified same-inode pending link, and completes the database record.
Self-declared manifests and different pre-existing bytes are never trusted or
replaced.

After creation, the interface shows the local path, says that saved history
remains, and repeats that nothing was uploaded or shared.

## Persistence and backup

Schema version 6 adds:

- `analysis_identities`;
- `analysis_order_feedback`;
- `analysis_corrections`;
- `analysis_feedback_packages`;
- `analysis_feedback_package_intents`; and
- `analysis_feedback_package_items`.

The readable export replaces the correction PNG BLOB with its byte count and
SHA-256 metadata. The restorable SQLite backup retains the PNG itself. Package
ZIPs already in Finished work remain outside the backup.

An older database is copied to Recovery before schema migration. A newer
database remains unreadable by an older build. No rollback may discard saved
schema-6 records.

## Required states and recovery

The rendered surface must cover:

- zero ready corrections;
- one or more ready corrections;
- exact frame loading and ready states;
- missing historical analysis identity;
- source unavailable or changed;
- failed order save with the choice and note retained;
- failed correction save with frame, choices, note, and attempt retained;
- failed package creation with saved corrections unchanged;
- successful order save;
- successful correction save; and
- successful local package creation.

Dialogs and their essential actions must remain reachable without page-level
horizontal overflow at 1440×900, 800×600, and a 720×450 effective viewport.

## Closed boundaries

This implementation must not:

- read or write `data/vision-*`;
- read human annotation or locked-test material;
- import a correction into a dataset;
- treat a category-level report as geometry or truth;
- expose a remote endpoint;
- upload, synchronize, send analytics, or transfer a package;
- alter the campaign exporter or its human gates;
- alter existing production analysis results; or
- claim calibration, model quality, promotion, or release readiness.
