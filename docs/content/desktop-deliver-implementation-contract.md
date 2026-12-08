# Desktop Deliver implementation contract

Status: normative production reference for Decision
[0045](../../decisions/0045-desktop-deliver-manifest-workspace.md). The
fingerprinted prototype is design authority; this document translates it into
production behavior.

## Reader and job

This is a reference for the engineer integrating Desktop Deliver. The job is
to turn the current event's saved Review work into one explicit local
recipient output, show its exact membership before generation, preserve
durable progress and recovery, and expose the resulting recorded files.

Keep these terms distinct: **Review decision**, **output membership**,
**manifest**, **job**, **artifact**, **recipient output**, and **editor
handoff**. Deliver derives from editorial work; it does not replace or reopen
that work.

## Scope

Implement only:

- the event-scoped Deliver workspace;
- Reviewed clips;
- Highlight reel;
- Event report;
- Caption drafts;
- Generated files;
- exact pre-generation manifests;
- per-output membership exceptions;
- bounded output-specific settings;
- queued, running, interrupted, failed, and complete states;
- retry, cancellation, artifact Open or Reveal actions;
- the Deliver keyboard reference;
- current event and Review-progress orientation; and
- responsive and focus behavior for this task.

Do not redesign Ingest, Review, Hosted Review, Public Entry, Library, Handoff,
the retired analysis boundary, packaging, distribution, publication, or storage lifecycle. Do not
add a timeline editor, a second editorial pass, a global pipeline dashboard,
or destination cards that become decorative status badges.

## Information architecture

### Persistent orientation

- Use the shared full-width operational task band directly beneath the global
  shell: current output job and event, immediate instruction, and Review
  completeness. Match the page gutter and compact desktop height used by
  Ingest, Review, and Handoff.
- Keep the shared working event visible and synchronized with Review and
  Handoff.
- Show Review progress as recorded progress, not inferred readiness.
- Name the task **Prepare a local output**.
- Keep the output rail bounded to Reviewed clips, Highlight reel, Event
  report, Caption drafts, and Generated files.
- Selecting an output replaces the central manifest and utility content while
  preserving event scope.
- Keep **Open Review** available when the operator needs to resolve Undecided
  clips or change editorial work. Put that recovery action in the incomplete
  Review state beside its consequence; do not duplicate it in the task band.
- Use the global contextual **Keys** control for Deliver's keyboard reference;
  do not add a second Keys action to the task band.

### Current output

The manifest receives the largest useful region. Its header states:

- output name and recipient/local-output role;
- membership count;
- estimated duration or size where production data supports it;
- the exact membership rule;
- current order; and
- whether Review is incomplete.

The utility region contains only settings and actions relevant to the selected
output. It stays within a useful reading measure and never expands merely
because the window is wide.

### Ownership and trust boundary

Keep these consequences visible in the workspace:

- saved Review decisions are used;
- source files are unchanged;
- nothing is uploaded, published, sent, or posted automatically; and
- clip maps, source references, and editor packages remain in Handoff.

Delivery-identity readiness from Decision 0033 remains protected. When a
selected report or caption operation requires missing identity, show a
contextual recovery in that output's utility region, preserve the current
event and entered work through Settings, and return to the same output. Do not
restore delivery readiness as permanent peer chrome.

## Output contracts

### Reviewed clips

- Derive membership from current event-scoped Keep and Highlight decisions.
- Exclude Reject and Undecided.
- Apply each clip's saved trim and correction.
- Preserve source orientation; portrait footage remains portrait and
  uncropped.
- Expose delivery name, local destination, MP4 format, and event look.
- Event look has None, Auto, and Reference modes only where their production
  renderer contracts exist. It is applied after the saved clip correction.
- Generate one named local file per included clip plus the required sidecar
  records.

### Highlight reel

- Derive membership from current event-scoped Highlight decisions.
- Show every included clip before render.
- Make order explicit and operator-adjustable. Review order may be the
  starting point; it is never an editorial verdict.
- Preserve saved trims. Use the latest operator-marked moment strictly inside a
  Highlight clip's current trim; do not substitute a measured moment.
- Expose reel name, 9:16 frame, capture order, operator-moment treatment, playback
  speed, and cut treatment only to the degree implemented by the renderer.
- Generate one local reel plus a membership/settings/source-revision sidecar.

### Event report

- Preview the recipient-safe document shape before generation.
- Use recorded event facts, Review counts, turnaround evidence, and artifacts
  present in the substrate.
- Do not expose retired analysis scores, detector speculation, internal editor
  packages, or inferred upload, publication, sending, receipt, or delivery.
- State that player frames require private handling.
- Generate one local HTML report and record it as an artifact.

### Caption drafts

- Show a bounded list of eligible clips and one selected draft editor.
- Compose drafts from confirmed event facts, confirmed tags, resolved identity,
  and operator rationale.
- Keep unconfirmed detector hints out of asserted copy.
- Preserve ordinary text editing, copy, paste, and undo.
- Approval is local and clip/platform-scoped.
- Copy requests the platform clipboard operation. Approval or copy never posts
  or sends the caption.
- Do not render one full editor for every draft at once.

### Generated files

- List only completed artifacts recorded in the local substrate.
- Show type, name, count or duration, size where known, completion time,
  sidecar presence, and local Open or Reveal action.
- Do not infer an upload, publication, recipient receipt, or successful
  delivery from file generation.
- Keep global queued, failed, cancelled, and completed job history in Activity;
  this output is the compact cross-output record of completed local artifacts.

## Manifest and persistence

Manifest is a first-class pre-generation state, not a visual estimate.

1. Derive candidate membership from the latest saved event-scoped Review
   decisions, adjustments, confirmed tags, and output rules.
2. Apply durable output-scoped exclusions without mutating Review decisions.
3. Display the resulting exact count and ordered membership.
4. On activation, snapshot clip IDs, source references, decision revision,
   adjustment revision, order, output settings, destination, and renderer
   version into the job arguments or an equivalent immutable manifest record.
5. Generate from that snapshot. Later Review changes affect the next manifest,
   not an already-running job.
6. Record the same membership and settings in the artifact sidecar.

An output exception belongs to one event and output type. It must survive
navigation and restart until the operator restores inclusion or creates a
fresh output configuration. Excluding a clip from Reviewed clips must not
exclude it from Highlight reel, clear its Review decision, alter its rationale,
or modify its source.

## Incomplete Review

- Name the exact Undecided count.
- State that Undecided clips are excluded from the current manifest.
- Keep **Open Review** adjacent.
- Permit intentional generation of the currently reviewed manifest.
- Never label an incomplete event complete, and never silently include
  Undecided clips.

## Durable work and recovery

Use the existing supervised-job and artifact-registry contracts:

| State | Required Deliver behavior |
| --- | --- |
| Ready | exact manifest, settings, destination, and named primary consequence |
| Queued | prevent duplicate activation; retain manifest and destination |
| Running | show completed count, total, current file or clip, and preserved-work consequence |
| Interrupted | show the saved job and a truthful Resume or Retry action |
| Failed | name the failed file, retain completed files, and expose the error |
| Complete | promote Open or Reveal, recorded location, completion time, and artifact history |

A retry creates a new job row and preserves prior history. Cancellation becomes
effective at the renderer boundary named by the UI. Use **Cancel after current
file** or **Cancel after current clip** only when the runner enforces that
boundary. Cancellation never claims to remove already completed files.

Closing or leaving Deliver does not stop supervised work. When the operator
returns, the originating output must reconstruct its state from the durable job
record.

## Keyboard and focus

| Context | Key | Result |
| --- | --- | --- |
| Output rail | `Up` / `Down` | move through outputs and select the focused output |
| Media manifest | Arrow keys | move spatially through manifest clips |
| Media manifest | `Space` | play or pause the selected clip |
| Deliver | `Command-Return` / `Control-Return` | activate the current primary action outside editable controls |
| Deliver | `?` | open the complete Deliver keyboard reference |
| Dialog or preview | `Escape` | close and restore focus to the invoking control |
| All controls | `Tab` / `Shift-Tab` | conventional focus order |

Editable fields and native controls own their keystrokes. Selecting a new clip
stops prior playback. After generation starts, focus the current job status.
After failure, focus recovery. After completion, focus Open or Reveal. Returning
from Review or Settings restores the current output and useful focus.

Keep, Highlight, Reject, Undecided, rationale, trim, and correction shortcuts
remain Review actions and must not be advertised as Deliver commands.

## Responsive contract

| Effective viewport | Required composition |
| --- | --- |
| 1440×900 | bounded output rail, largest central manifest, bounded utility region |
| 800×600 | compact horizontal output rail; manifest remains primary; utility follows and is reachable by vertical scroll |
| 720×450 | horizontal output rail and vertically reflowed manifest/utility; current output and primary action remain reachable |

No supported state may introduce horizontal page overflow. Horizontal scrolling
inside the compact output rail is allowed. Portrait manifest media remains
uncropped and large enough to identify membership. At 200 percent native zoom,
the complete keyboard reference, recovery, and primary action remain reachable.

## Reuse and replacement map

Retain:

- the `start=deliver` route and shared working-event behavior;
- Review-decision and adjustment persistence;
- current renderers and operator-moment rule where they satisfy this
  contract;
- the supervised jobs table, worker, cancellation, retry, and progress stream;
- artifact registry and provenance sidecars;
- recipient-safe report truth from Decision 0024;
- confirmed-fact caption generation and local approval;
- delivery-identity contextual recovery;
- missing-media and failed-job honesty; and
- native zoom, focus, and viewport contracts.

Replace:

- the monolithic page of delivery render, archive, gallery, workbench, disk
  release, reel, report, policy, artifact, and caption peers;
- a full simultaneous editor for every caption;
- permanent completed-job stage theater;
- manifest estimates that do not bind the job input;
- any output control that silently mutates Review decisions; and
- any copy that implies automatic publication, sending, receipt, or delivery.

Do not delete archive, gallery, workbench, disk, policy, or Activity substrate
merely because it leaves this composition. Their future ownership and lifecycle
require separately authorized work.

## Required evidence

Before calling the production candidate implemented:

1. exact prototype fingerprints and operator approval remain recorded;
2. source contracts prove the approved five-output IA and absence of old
   control-room peers;
3. manifest tests prove event scope, decision derivation, output-scoped
   exceptions, stable job snapshots, and unchanged Review decisions;
4. browser tests exercise every output, keyboard navigation, playback,
   incomplete Review, contextual identity recovery, and focus restoration;
5. durable-job tests exercise queued, running, interrupted, failed, cancelled,
   retried, and complete states with preserved work and history;
6. report tests prohibit inferred artifacts or recipient delivery;
7. caption tests prove confirmed-fact composition, one selected editor, local
   approval, and no automatic post or send;
8. completed artifact rows and sidecars match actual recorded files;
9. 1440×900, 800×600, and 720×450 encounters have no page-level horizontal
   overflow and keep recovery and the primary action reachable;
10. existing Review, Ingest, Handoff, Activity, output renderer, and shared
    event contracts remain green; and
11. an exact packaged Tauri candidate is inspected separately.

Only the operator can approve the production composition, native feel, or
recipient usefulness.
