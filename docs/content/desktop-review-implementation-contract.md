# Desktop Review implementation contract

Status: normative implementation reference for Decision
[0043](../../decisions/0043-desktop-review-direct-board-implementation.md).
The fingerprinted prototype is design authority; this document translates it
into production behavior.

## Reader and job

This is a reference for the engineer integrating Desktop Review. The job is to
replace the superseded Grid/Detail composition without losing stored operator
work, playback behavior, failure recovery, or source safety.

Assume familiarity with browser UI code, the local Review API, and basic video
editing terms. Keep these terms exact: Review, Inspect, Keep, Highlight,
Reject, Undecided, Capture, moment, Trim & Color, `pick`, `undecided`,
`/api/review`, and `/api/adjustment`.

## Scope

Implement only:

- the event-scoped direct Review board;
- clip selection and in-place playback;
- Keep, Highlight, Reject, and Undecided;
- previous, next, and next undecided;
- optional operator rationale;
- optional Inspect;
- playback, shuttle, frame step, and mute;
- timeline-based in and out points;
- bounded Trim & Color;
- keyboard reference;
- current event, clip, progress, and next-state orientation; and
- save, failure, missing-media, and return-focus behavior.

Do not redesign Ingest, Hosted Review, Public Entry, Library, Deliver,
Handoff, the global shell, analysis, packaging, or distribution. Do not add a
timeline editor or guessed focus modes.

## Information architecture

### Task band

- Use the same full-width operational task-band architecture as Ingest,
  Deliver, and Handoff: current clip and queue position, immediate instruction,
  and recorded event progress.
- Keep its page gutter and desktop height aligned with the other workflow steps
  even though the Review board below remains the densest screen.

### Review board

Review is the default and persistent workspace.

- Show the current event, reviewed count, remaining count, order, and selected
  clip.
- Render uncropped, aspect-aware cards large enough for judgment.
- Mount a playable proxy only where needed; do not autoplay on selection.
- Keep decision actions and the optional rationale on the selected card.
- Save a decision before changing progress or advancing.
- After a successful Keep, Highlight, or Reject, select the next undecided
  clip. Stay put on failure.
- Keep a visible **Inspect** action. Inspect is not a peer navigation mode.
- Keep the representative poster mounted when selection moves onto a card.
  Selection alone must not replace it with an arbitrary decoded video frame.
  Reveal live video only after an explicit playback or shuttle action.
- Selection emphasis is paint only. It must not change the card, media,
  metadata, rationale, or decision-control dimensions.
- Moving selection between visible cards must not rebuild the board, change
  its scroll position, or move the application shell, task band, heading, or
  unaffected cards. Update only the selection-dependent controls in the
  departing and arriving cards while keeping their posters and card nodes
  mounted. If the destination is outside the usable Review viewport, scroll
  the Review pane only by the distance required to reveal it.

Review opens and stays in capture order (Decision 0070); there is no
suggested order and no order control. Moving between clips must preserve
selection, decisions, rationale, playhead, trim, and corrections.

### Inspect

Inspect is a full Review-workspace disclosure over the same Review state. It
replaces the Review board below the persistent application shell; it does not
cover or reproduce product identity, workflow navigation, event scope,
contextual Keys, Settings, Help, or ambient Activity.

- Keep the selected clip visually primary.
- Keep portrait footage uncropped and height-led.
- Bound Nearby to seven clips in the same Review order.
- Bound Clip Work to a useful reading width; do not stretch fields or sliders
  merely because the window is wide.
- Keep Inspect open across Previous, Next, `Up`, `Down`, and saved decisions.
- Moving between clips must preserve shell, header, workspace, media, timeline,
  transport, and Clip Work geometry. Reconcile the bounded Nearby list by clip
  identity so overlapping items remain mounted instead of replacing the list.
- `Escape` returns to the selected Review card and restores its scroll
  position. Sync changed clip state into the mounted board; do not rebuild the
  Review grid, card, poster, or representative frame.
- Show the same rationale and decision state as Review.
- Keep **Why this clip is here** read-only and label it as attention guidance.
- Keep Trim & Color closed until requested. Opening it must not automatically
  scroll Clip Work or move the media workspace.
- Keep a true full screen viewer separate and explicit. Fullscreen may contain
  the selected media, trim timeline, and transport, but not Clip Work or a
  duplicate application shell. Leaving fullscreen returns to Inspect.

### Trim timeline

- The playback timeline owns the playhead, `I`, `O`, and the delivery span.
- The complete current-time and duration readout remains visible on its own
  row; transport controls must not squeeze or ellipsize it.
- The playhead is visually distinct from trim markers.
- If only `I` exists, the delivery span runs from `I` to clip end.
- If only `O` exists, the delivery span runs from clip start to `O`.
- Enforce `clip start ≤ I ≤ O ≤ clip end`.
- Never show trim state as a mask, tint, crop, or dimming layer over footage.
- Source footage remains unchanged.

## State and persistence

Production has one current state for each event-scoped clip:

| State | Source of truth | Required behavior |
| --- | --- | --- |
| Current event | shared event scope | Review, Deliver, Handoff, and title remain synchronized |
| Order | local Review preference plus production clip data | changing it never rewrites editorial work |
| Selected clip | current Review session | shared by Review and Inspect |
| Decision | latest `reel` review row | `pick` renders as Highlight; no current row renders as Undecided |
| Rationale | latest review row | operator-authored, optional, mirrored in Review and Inspect |
| Cleared decision | append-only `undecided` row | never delete review history |
| Trim and correction | `/api/adjustment` | nondestructive and clip-scoped |
| Playhead and shuttle | current session | stop the prior clip when selection changes |
| Pending save | current request | disable duplicate decisions; retain selection on failure |

Use `/api/review` with queue `reel` for decisions and rationale. Use
`/api/adjustment` for saved trim and correction. Preserve Decision 0041's
append-only Undecided model and the existing verified adjustment/output
semantics.

## Keyboard contract

| Context | Key | Result |
| --- | --- | --- |
| Review | Arrow keys | move spatially through visible cards |
| Review | `Enter` | open Inspect for the selected clip |
| Inspect | `Escape` | return to the same Review card and scroll position |
| Inspect | `Up` / `Down` | previous / next clip in current Review order |
| Inspect | `Left` / `Right` | step one 30 fps frame |
| Either | `Space` | play or pause at 1×; restart at clip end |
| Either | `J` / `K` / `L` | reverse shuttle / stop / forward shuttle |
| Either | `P` / `H` / `X` | Keep / Highlight / Reject, save, then advance |
| Either | `U` | append Undecided without advancing |
| Either | `N` | select the next undecided clip |
| Either | `T` | focus the current clip's rationale |
| Inspect | `I` / `O` | set delivery in / out at the playhead |
| Inspect | `A` | mark the moment at the playhead; makes the clip a Highlight if it is not; does not advance |
| Either | `M` | mute or restore the active clip |
| Inspect | `F` | toggle the viewer-only full screen mode |
| Either | `Command-Z` / `Control-Z` | persistently undo the latest decision |
| Either | `?` | open the complete current keyboard reference |

Bare `Z` is inert. The former `G` / `D` view commands are removed. `R` may
remain an unadvertised Reject migration alias for one release, but must not
appear in controls or the key reference. Editable fields and native controls
own their keystrokes.

## Responsive contract

| Effective viewport | Required composition |
| --- | --- |
| 1440×900 | direct multi-column Review board; Inspect shows Nearby, height-led media, and bounded Clip Work |
| 800×600 | Review reduces columns without shrinking below judgment size; Inspect hides Nearby and keeps media, timeline, timecode, and transport visible before scrollable Clip Work |
| 720×450 | compact Review remains keyboard-operable; Inspect keeps a usable media viewport plus timeline, timecode, and transport visible, with Clip Work reachable by vertical scroll |
| tall or ultrawide | portrait media grows while height is useful; Nearby and Clip Work do not inflate to fill surplus width |

No supported state may introduce horizontal page overflow. At 200 percent
native zoom, the complete keyboard reference remains available on demand.

## Failure and recovery

- A failed decision save leaves the operator on the clip, retains the attempted
  choice for retry, and names the failure.
- A failed rationale save preserves the entered text.
- A failed adjustment save preserves the current controls and the last saved
  adjustment.
- Missing proxy or thumbnail media retains clip identity, decision, rationale,
  and adjustments and shows a named unavailable-media placeholder.
- Switching events stops playback and rebuilds Review from the new event.
- All-decided and no-clips states name the result and provide a valid next
  action.

## Reuse and replacement map

Retain from the current dirty implementation:

- `/api/review` persistence and failure handling;
- append-only Undecided and persistent undo;
- event synchronization;
- one-active-video and shuttle-stop behavior;
- Decision 0038 playback mechanics;
- `/api/adjustment`, truth frame, and correction preview;
- missing-media fallback; and
- native zoom and viewport contracts.

Replace:

- `REVIEW_LAYOUT_KEY` and peer Grid/Detail state;
- `G` / `D` commands and labels;
- the dense 16:10 contact sheet;
- the fixed landscape Detail monitor;
- the always-present clip rail plus bottom decision dock;
- duplicate decision surfaces that do not share one selected-card context; and
- any trim overlay over the picture.

Preserve stored match-boundary events. Do not add production Capture block or
Match mutation rules from the prototype's synthetic grouping model in this
slice.

## Required evidence

Before calling the production candidate implemented:

1. source contracts prove the approved DOM language and removal of Grid/Detail;
2. browser tests exercise the complete pointer-free loop and persistence before
   advance;
3. failure, retry, undo, all-decided, empty-event, event-switch, and missing
   media states pass;
4. playback and adjustment regression checks pass;
5. moving selection preserves the Review pane, task band, grid, and unaffected
   card geometry and does not rebuild unaffected card media;
6. 1440×900, 800×600, and 720×450 encounters have no horizontal overflow;
7. trim markers are present in the timeline and absent from the media frame;
8. strict reader-copy checks pass; and
9. an exact packaged Tauri candidate is inspected separately.

Only the operator can approve the production encounter or native feel.
