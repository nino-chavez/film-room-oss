# Desktop Ingest implementation contract

Status: normative production reference for Decision
[0044](../../decisions/0044-desktop-ingest-source-preparation.md). The
fingerprinted prototype is design authority; this document translates it into
runtime and source-safety behavior.

## Reader and job

This is a reference for the engineer integrating Desktop Ingest. The job is to
let an operator choose owned local footage, assign that source batch to an
event, intentionally prepare it, recover without re-entry or recopying, and
arrive in Desktop Review.

Keep these terms distinct: **source**, **source batch**, **event**, **verified
originals**, **Review media**, **capture order**, and **operator decision**.

## Scope

Implement only:

- **Add footage** entry and orientation;
- the native folder chooser plus typed and dropped local paths;
- conservative removable-source detection;
- new or existing event assignment;
- optional date and venue;
- explicit copy-and-verify versus analyze-in-place handling;
- the supervised preparation state;
- interrupted and failed recovery;
- completion into Review;
- the optional verified-originals setting;
- `Command-O` / `Control-O`; and
- responsive and focus behavior for this task.

Do not redesign Review, Hosted Review, Public Entry, Library, Deliver,
Handoff, the preparation workflow, packaging, or distribution. Do not turn
Ingest into an event dashboard or a general media manager.

## Information architecture

### Idle and ready

- Name the task **Add footage**.
- Put the selected source and event assignment before explanations.
- Accept a camera card, copied card, or any local folder containing footage.
- Infer a new event name from the selected folder only as editable convenience.
- Offer existing events in **Add to event**. Never imply one folder equals one
  event.
- Keep date and venue behind **Event details**.
- Keep a short **What Film Room prepares** disclosure.
- Keep local, unchanged-originals, no-upload, and operator-decision boundaries
  visible.
- Use the shared compact operational task header as a full-width band directly
  beneath the global shell: current task and event, immediate instruction, and
  next consequence. Align the band's inner content to the same responsive page
  gutters as the preparation form; do not constrain the band, background, or
  divider itself. Do not restore a document-style page header or hero above the
  preparation surface.

### Source handling

| Source | Default | Alternative |
| --- | --- | --- |
| Ordinary local folder | Analyze in place | None promoted |
| Removable source | Copy, verify, and analyze | Analyze in place |

Removable detection is conservative and may offer the removable-source choice
for another mounted external volume. This is safe because copying remains an
explicit operator action and analyze in place remains available.

### Active work

Once a job is queued, running, interrupted, failed, or complete, its state
replaces the entry form's prominence. Show:

- event;
- source path;
- current stage and overall progress;
- consequence of leaving or closing the view;
- completed versus pending work; and
- the one next action.

For verified copy, also show:

- exact allocated destination;
- verified file count;
- estimated free space after the remaining copy;
- whether the source must stay connected; and
- when verification is complete and the card is safe to remove.

### Recovery

- A queued or running job is cancellable through the supervised job contract.
- A cancelled, partial, failed, or orphaned job stays visible.
- **Resume preparation** creates a new auditable job row with the same saved
  source, event, transfer choice, and exact copy destination.
- A copied file is skipped only after size and SHA-256 verification.
- A dot-prefixed partial file is removed and recopied.
- A verification failure keeps verified files and names the failed file.
- **Choose a different source** is secondary and returns to entry.

### Complete

- State that Review media is ready in capture order.
- Make **Open Review** primary.
- Keep **Add more footage** available.
- Preserve the event scope when entering Review.
- State the final source handling and no-upload consequence.

## Verified-copy substrate

`copy_analyze` is one supervised preparation job with these stages:

```text
copy & verify → proxies → ingest → posters
```

Before inserting the job row, the runner:

1. validates configured camera filename patterns;
2. validates the selected source;
3. allocates a unique destination below the configured verified-originals
   folder;
4. records that exact destination in job args;
5. records selected file count, remaining bytes, and available bytes; and
6. enforces the existing single-preparation-job constraint.

For each selected file:

1. copy to `.<filename>.filmroom-copying`;
2. flush and sync the temporary file;
3. compute SHA-256 of source and temporary copy;
4. refuse on mismatch without promoting the temporary file;
5. atomically replace the destination on match; and
6. report `[verified/total]` progress.

Preparation receives the verified destination, never the card, after copy
completion. The selected source is read-only throughout.

## Configuration and compatibility

`archive_mount_base`, `workbench_dest`, and `raw_globs` remain the existing
preparation-readiness contract. `originals_dest` is optional:

- existing operators are not forced back through setup;
- ordinary local-folder preparation remains available without it; and
- the copy path routes to Settings and preserves entered work when it is
  absent.

Setup saves `originals_dest` in the existing machine-local operator file.
Backup and restore already include that file. Verified originals live at the
operator-selected external path and are not deleted with Film Room app data.

## Keyboard and focus

| Context | Key | Result |
| --- | --- | --- |
| Ingest | `Command-O` / `Control-O` | open the native footage-folder chooser |
| Ingest | `Tab` / `Shift-Tab` | move through source, event, transfer, details, setup, and action |
| Native controls | standard text/edit keys | remain owned by the control |
| Dialog or disclosure | `Escape` | retain conventional close behavior |

After start, focus the active status heading. After failure, focus the recovery
heading. After completion, **Open Review** must be reachable without a pointer.
Do not expose Review decision, playback, trim, or grouping keys in Ingest.

## Responsive contract

| Effective viewport | Required composition |
| --- | --- |
| 1440×900 | the task band spans the viewport; its inner content aligns with the source and event/preparation work surface through the shared page gutter |
| 800×600 | the task band remains full width; source stacks above event/preparation; primary action and recovery remain reachable |
| 720×450 | the full-width task band compacts and its content reflows with no horizontal page overflow |

At all sizes, source, event, current state, primary action, recovery, and trust
boundaries remain readable. Active copy facts reflow to one column at compact
sizes.

## Required evidence

Before calling a production candidate implemented:

1. exact prototype fingerprints and operator approval are recorded;
2. source tests exercise copy, verification, resume, unique destination, and
   source immutability;
3. setup tests cover legacy config, optional `originals_dest`, and preserved
   return;
4. exact release staging includes the CSS, copy utility, and job type;
5. native-picker success and failure recovery pass;
6. browser encounters cover local source, removable source, existing event,
   setup required, running, interrupted, complete, 1440×900, 800×600, and
   720×450;
7. no supported state has horizontal page overflow; and
8. the production encounter is opened for operator inspection.

Only the operator can approve the production composition or native feel.
