# Desktop Review reframe

## Current status

The direct, aspect-aware Review board is the approved implementation direction.
The prior Inspect composition was rejected because Nearby clips and controls
received too much visual weight while selected media remained in a smaller
fixed column.

This revision is the media-first candidate approved in Decision 0043. It
keeps portrait media height-led, limits Nearby to a seven-clip single-column
rail, and caps the control stack at a useful reading measure. The media column
can continue growing when window height supports a larger uncropped portrait
frame; it is no longer stopped by the prior 500 CSS-pixel ceiling. It adds no
`Clip`, `Nearby`, or `Adjust` product modes.

See [`../../docs/product-baseline.md`](../../docs/product-baseline.md) and
Decision
[`0043`](../../decisions/0043-desktop-review-direct-board-implementation.md)
for the exact fingerprints, approval boundary, and implementation authority.
This prototype is design evidence, not production or release evidence.

## Why this prototype exists

The prior Grid / Detail prototype failed its first real operator encounter.
The failure is structural, not cosmetic:

- Grid became a contact sheet for finding clips instead of the place where
  review happens.
- A forced landscape crop reduced portrait footage to small, unreliable
  fragments.
- Detail reserved a landscape monitor across the full window, then centered a
  narrow portrait image inside it. Most of the highest-value screen area became
  black gutter.
- The same clip collection appeared twice as Grid and Nearby, while decisions,
  transport, media, and context were separated across distant regions.
- Moving between peer modes added a navigation tax to the action repeated for
  every clip.

The current Grid therefore has only overview and navigation utility. That is
not enough to justify it as the primary Review surface, and it regresses the
original Film Room behavior where clips were reviewed directly in the grid.

## Revised information architecture

Desktop Review has one primary place: **Review**.

1. **Review board**
   - Default and persistent.
   - Shows uncropped, aspect-aware footage at a size suitable for judgment.
   - The selected card mounts the playable proxy in place.
   - Keep, Highlight, and Reject are direct card actions.
   - The selected card exposes an optional one-line operator rationale. `T`
     focuses it without leaving Review.
   - A visible **Inspect** action makes the detailed workspace discoverable.
   - A decision saves, then advances to the next undecided clip.
   - Order can switch between Suggested and Capture without changing the
     selection or any clip state.
   - Optional Capture block and Match mark grouping divides the same board into
     legible work sections with per-section progress.
2. **Inspect**
   - An optional detailed workspace, not a second top-level navigation mode.
   - Opened only when the operator needs frame accuracy, trimming, or a bounded
     correction.
   - Once opened, it stays open while Previous / Next, Up / Down, or a decision
     moves between clips.
   - Portrait footage receives a tall, central media column. Nearby becomes a
     bounded navigation rail and controls use a compact utility stack rather
     than competing containers.
   - In and out points appear as markers and a delivery span in the playback
     timeline. They never mask the footage.
   - The same operator rationale appears beside decisions and adjustments.
   - A separate read-only **Why this clip is here** disclosure explains
     suggested-order signals without presenting them as editorial judgment.
   - Escape returns to the same card and scroll position.
3. **Keyboard reference**
   - On demand.
   - Uses the same command set in Review and Inspect.

There is no Detail tab, duplicate review mode, dashboard, or separate overview
mode in this prototype. Inspect persists only after the operator explicitly
opens it and closes with Escape.

## Bounded Review organization

- **Suggested order** is attention guidance from analysis. It never supplies a
  decision.
- **Capture order** restores camera-card chronology.
- **Capture blocks** are small, contiguous capture-order sections. The
  prototype uses five clips per block to test the interaction; production
  boundaries would come from event media context.
- **Match marks** are operator-authored boundaries, not inferred identities.
  Adding or removing a mark in Inspect applies from the current clip forward in
  capture order.
- Changing order or grouping preserves the selected clip, decisions,
  rationale, trims, and corrections. These controls reorganize Review; they do
  not create passes, queues, tags, roles, or output collections.

## Repeated loop

1. The current event, selected clip, position, and remaining work are visible.
2. Arrow keys move through the Review board.
3. Space or J/K/L controls the selected clip in place.
4. `T` optionally records the operator's one-line rationale.
5. P, H, or X records the operator's decision.
6. Selection moves to the next undecided clip and remains in the Review board.
7. Enter or the visible Inspect action opens the detailed workspace when more
   precision is required.
8. Up / Down or Previous / Next moves through the same Review order while
   Inspect stays open; Escape returns.

Analysis may affect suggested order, but it is not shown as a verdict and never
selects a decision.

## Two different explanations

- **Your rationale** is editable operator-authored text. It belongs to the clip
  decision and can flow to search, reports, and editor handoff.
- **Why this clip is here** is read-only analysis guidance about suggested
  order. It is always labeled as an attention aid and never substitutes for the
  operator's rationale.

Rationale is optional so it does not block repetitive review. Highlight and
Reject may make a missing rationale visible, but the operator can continue and
add one on revisit.

## Human-interaction constraints

- The media frame is never cropped to fit a generic thumbnail ratio.
- At 1440x900, portrait cards target roughly 250-300 CSS pixels in width.
- At 800x600, the board reduces its column count instead of shrinking clips
  below a useful judgment size.
- At an effective 200% zoom viewport, the board becomes one or two columns and
  remains horizontally contained.
- In Inspect, portrait media is height-led and receives the first claim on
  useful width and height. It is not held to a small fixed column merely
  because the original prototype used one.
- Tall windows may grow the portrait media column up to its bounded maximum.
  A desktop shell can recover browser-toolbar height, but the layout does not
  depend on shell chrome to allocate that space correctly.
- The Inspect tool column stays within a useful 340-430 CSS-pixel measure and
  wraps its content instead of stretching controls across surplus width.
- Nearby context is compact by default. It may expand only through an explicit,
  useful focus change; wide-window surplus does not automatically make it
  compete with the selected clip.
- The complete Inspect workbench grows when that growth produces a larger
  uncropped media frame. It does not fill surplus horizontal width by
  stretching Nearby or controls.
- The tool panel wraps its content vertically; it does not extend an empty box
  to the bottom of the window.
- In and out boundaries live in the playback timeline; trim state never
  obscures the selected frame.
- Selecting or playing a card does not resize the card or reflow the board.
- Primary decisions stay adjacent to the selected footage.
- Focus, selection, playback, decision, and saved state are distinct and
  visible.
- One restrained amber accent communicates current focus or active state.
  Keep, Highlight, and Reject do not become decorative color categories.
- Runtime display orientation, rather than database dimensions alone, should
  determine portrait or landscape layout in production.

## Prototype questions for operator review

1. Can ten clips be judged and decided without leaving the board or using a
   pointer?
2. Is each portrait clip large enough to inspect from a normal seated distance?
3. Does Inspect add precision without feeling like a second place to manage?
4. Does Escape return to the exact place the operator expects?
5. Is it always clear what a decision will do next?
6. Can the operator distinguish their rationale from the analysis-order
   explanation without instruction?
7. Do Capture blocks and Match marks add enough context to justify their
   presence without recreating pass or mode clutter?
8. Can an operator open Inspect once, trim or correct several clips, and return
   to the exact selected card?
9. Does the selected clip remain the visual priority before and after any
   context or adjustment disclosure?

## Boundary

This is a separate, local Desktop Review prototype. It does not change
production Review, Ingest, Hosted Review, Public Entry, Deliver, or Handoff.
The prior prototype remains intact as evidence of the rejected direction.
