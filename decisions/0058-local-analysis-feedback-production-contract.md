# Decision 0058 — ship bounded local analysis feedback without creating ground truth

Date: 2026-08-02
Status: accepted for bounded production implementation. The operator instructed
the product session to continue with “next” immediately after the exact
Decision 0057 candidate was opened and its implementation gate was named. That
instruction is implementation direction; it is not a claim that the operator
inspected every state, understood every consequence, preferred every detail,
or supplied a human-label or calibration receipt.
Repository base: `b4ab5d0d3d238d88778d7d55011e344e1a2ea2a1`

## Context

Decision 0057 selected a restrained Inspect entry that keeps suggested-order
feedback separate from exact-frame observation correction candidates. The
synthetic candidate proved the interaction shape, but it wrote no record or
package and explicitly withheld production authority.

The production substrate adds two facts the prototype could not assume:

1. current Review does not display or persist per-frame person, volleyball, or
   pose boxes; it persists aggregate analysis facts and ordering provenance;
2. historical clips do not bind those facts to exact model artifact hashes.

Pretending that a historical box exists, redrawing a generated marker over a
private frame, or naming the currently installed model as the model that
analyzed an older clip would create false provenance. Production must fail
closed instead.

Three correction structures were compared:

| Structure | Benefit | Failure | Disposition |
| --- | --- | --- | --- |
| Recreate or prefill incumbent boxes | Looks like direct correction | The product does not retain those exact boxes, so the overlay would be invented | Rejected |
| Add a full drawing and dragging tool now | Could create spatial labels | Expands ordinary Review into annotation work before representative calibration and role-separated review are complete | Deferred |
| Save an exact-frame, category-level candidate report | Preserves the operator-noticed error and the exact still without inventing geometry | A later authorized reviewer must create or verify spatial labels | Selected |

Three still-storage structures were also compared:

| Structure | Benefit | Failure | Disposition |
| --- | --- | --- | --- |
| Loose PNG beside the database | Easy to inspect | Database backups can retain the record but lose the still; a crash can leave an orphan | Rejected |
| Re-extract the frame when packaging | Small database | The source can move or change, making the saved report unreproducible | Rejected |
| Store the exact PNG in the same SQLite row | One transaction binds bytes, hash, provenance, and choices | Increases local database size | Selected for this bounded candidate pool |

An immutable ZIP is selected over a visible package directory. A same-filesystem
hard-link publishes the verified ZIP only if its final path does not exist. A
crash after publication but before the database membership commit can be
recovered in a fresh process from the durable database intent and independently
reconstructed canonical bytes. The ZIP manifest is never recovery authority.
A conflicting existing file is never replaced.

## Decision

1. Add two append-only local record classes:
   - **order feedback** records `too-early`, `too-late`, or
     `explanation-mismatch`, an optional note, the clip and event, the observed
     position, exact ordering inputs and provenance, a request hash, and an
     idempotent attempt UUID;
   - **observation correction candidate** records one exact source still, its
     source and frame hashes, clip and source time, decoded frame index and
     time, dimensions, event-local clip identity, exact analysis identity,
     correction format, selected person/volleyball/pose problem categories,
     optional note, request hash, and idempotent attempt UUID.
   Order feedback is accepted only for ungrouped Suggested order. Its exact
   snapshot includes event membership, active rank values and provenance,
   derank tags, current Highlight state, comparator/tie-break rules, ordered
   clip IDs, and the selected position. Equal-rank labels are compared by their
   UTF-8 bytes in both the browser and server. The browser submits the labels
   and one-based position it displayed; the server accepts the record only
   when both match its independently reconstructed snapshot. Capture, grouped,
   or changed presentation fails closed.
2. Keep the selected production correction vocabulary bounded to:
   - `person-missed`;
   - `volleyball-missed-or-misplaced`; and
   - `pose-not-usable`.
   These values report an operator-noticed problem. They are not bounding
   boxes, keypoints, canonical annotations, or training-ready labels.
3. Record exact analysis identities for newly analyzed clips. Each identity
   binds the feature engine name, semantic version and source hash; every model
   role, filename and artifact hash; original-source and analyzed-proxy hashes;
   clip bounds; the proxy-generation contract; runtime versions including
   NumPy and PyTorch; and sampling parameters.
   The bundled generated practice clip receives an explicitly generated
   practice identity. A historical clip without this record cannot save an
   observation correction until a future versioned-observation path can bind a
   new analysis exactly. This tranche refuses to attach a different identity
   to prior feature/event rows and never replaces those production
   observations.
4. The correction sheet renders one exact frame from the recorded source, not
   a CSS approximation or a historical verification image. Save re-renders
   the frame and refuses the request if the preview frame hash or analysis hash
   changed. Source hash drift also refuses the request. Source footage is never
   rewritten.
5. Store the PNG inside the append-only correction row. A SQLite transaction
   either commits the complete candidate or no candidate. Retrying the same
   attempt with the same request returns the saved record; reusing an attempt
   UUID for different content is a conflict.
6. Keep Review decisions, rationale, trim, color, order feedback, and
   observation correction candidates in separate tables and API routes. None
   of these actions changes another class.
7. Show the local candidate count in Inspect. Package creation is a separate,
   explicit action. It writes one immutable ZIP under `Film Room Analysis
   Feedback` in the operator’s Finished work folder.
8. A package may contain only:
   - selected exact PNG stills;
   - correction candidate records; and
   - a versioned provenance and hash manifest.
   It excludes full clips, source paths, Review decisions, rationale, order
   feedback, unrelated media, validation material, and locked-test material.
9. Package membership is append-only and does not modify correction rows. The
   ZIP is fully staged and hashed before an atomic no-overwrite hard-link names
   the final file. A durable package intent first binds the exact selection,
   request, timestamp, and path. The database membership commit follows
   publication. A fresh process can reuse that intent even if restarted UI
   state submits a new UUID. Recovery reconstructs the canonical ZIP from the
   selected rows and requires whole-file equality; a self-consistent but
   different archive is refused. A cross-process write transaction ensures
   concurrent requests converge on one intent, artifact, and membership. An
   existing different file, changed package, missing package, or
   already-packaged correction fails closed.
10. Creating a package performs no upload, synchronization, analytics event,
    remote submission, training import, validation use, locked-test use, or
    transfer. It grants no new recipient or data authority.
11. Backups retain the SQLite correction stills. Already-created package ZIPs
    remain in Finished work and are not duplicated inside a Film Room backup.
12. Do not change the local Vision Lab, the 30-frame calibration workspace,
    campaign roles, dataset exporter, training freeze, incumbent analysis
    output, or owned-model cutover gates in this tranche.

## Required proof before a recovery claim

Generated-data tests must establish all of the following:

1. a failed correction save creates no row and the same attempt can retry;
2. an exact retry is idempotent and a changed retry is refused;
3. a stale frame or analysis preview is refused;
4. an uninterrupted package and a separately launched process killed directly
   after ZIP publication produce byte-identical ZIP, package hash, and manifest
   hash after another fresh process resumes without retaining the first UI UUID;
5. a conflicting final path is not overwritten;
6. package creation leaves the correction bytes and history unchanged; and
7. the ZIP inventory contains only the allowed classes;
8. a self-consistent but noncanonical ZIP is refused; and
9. simultaneous fresh processes converge on one intent, ZIP, package row, and
   membership row without leaving a pending file.

These checks support the named mechanical recovery behavior only. They do not
prove disk durability after hardware failure, operator comprehension, useful
labels, calibration quality, model quality, transfer authority, or release
readiness.

## Remaining gates

- Human calibration, blind verification, adjudication, campaign completion,
  actual training freeze, real training, authorized evaluation, model
  selection, conversion, packaged shadow parity, and cutover authority remain
  open.
- Category-level product reports need authorized local Vision Lab review before
  any spatial annotation can be created or promoted.
- Representative sampled checks remain separate from operator-noticed errors.
- Direct drawing, sampling prompts, actor identity, local import, retention,
  deletion, and any remote transfer require later product and data decisions.
- Beta use may test whether the interaction is understandable and useful. Use
  volume or package count is not a human-validation or quality receipt.

## Rollback

Rollback removes the Inspect entry and API routes, restores the prior schema
reader after exporting or preserving any schema-6 database, and stops creating
new analysis identities and packages. It must not silently downgrade a schema-6
database or delete saved local feedback. It does not touch private footage,
`data/vision-*`, human annotations, locked-test data, existing analysis,
archived provenance, approved desktop work, or beta distribution artifacts.
