# Desktop Review prototype brief

Status: historical evidence of the superseded peer Grid/Detail direction.
Decision 0042 and
[`../../../docs/product-baseline.md`](../../../docs/product-baseline.md) govern
current Desktop Review.

This click-through prototype was approved in a bounded encounter, then rejected
after direct use exposed poor judgment visibility in Grid and wasted space
around portrait footage in Detail. It is preserved to explain that failure. It
is not a production implementation, current visual reference, or approval
receipt for the replacement.

## Shape

This brief uses Impeccable's public `shape` fields as a bounded planning aid.
Film Room's product intent and the operator's stated acceptance bar remain the
authority.

### Purpose

Let one media operator move through an event's clips quickly, understand the
first-pass order, and personally mark every clip Keep, Highlight, or Reject.

### User

A sports or event video producer in a repetitive review session. They are
looking at footage, not learning a dashboard. They may use only the keyboard
for long stretches and need stable spatial memory.

### Content

- Current event and total clip count
- Review progress and number still undecided
- Grid and Detail views with one shared clip selection
- Local proxy footage and poster frames
- Playback, shuttle, frame step, mute, previous, and next
- Keep, Highlight, and Reject decisions
- Bounded per-clip trim and color controls behind one disclosure
- A complete, current keyboard reference on request
- Clear status after every decision

### Feeling

Calm, focused, native, and workmanlike. Footage is first, the current decision
is second, and everything else recedes. The interface should feel closer to a
quiet media utility than a web dashboard or an AI product.

### Constraints

- Desktop Review only; no Ingest, Hosted Review, Public Entry, or global shell
  redesign
- No naming or decorative branding work
- One restrained amber accent, reserved for selection, focus, active state,
  and progress
- No analysis score presented as an editorial verdict
- No green/yellow/red decision palette; state is conveyed with words and marks
- No hero, dashboard cards, badge collection, glass, gradients, or theatrical
  monitoring chrome
- Full repeated loop without a pointer after an event is selected
- No horizontal overflow at 1440x900, 800x600, or a 720x450 effective viewport
  representing 1440x900 at 200% content zoom
- Source media remains untouched; prototype adjustments are in-memory only

## Core loop

1. Choose an event.
2. Select a clip in Grid or enter Detail.
3. Play, shuttle, or frame-step as needed.
4. Press `P`, `H`, or `X`.
5. The decision is recorded in prototype state, progress updates, and the next
   undecided clip becomes current.
6. Press `Command-Z` or `Control-Z` to undo and return to the clip just decided.
   Press `U` to return the current clip to Undecided, or `N` to jump to the next
   undecided clip.

## Deliberate design choices

- The event selector and Grid/Detail switch occupy the native-style toolbar;
  there is no product-wide navigation in this bounded slice.
- Suggested order is named as an ordering aid, not a judgment or score.
- Decision states remain monochrome. The accent means "current," not "good."
- Playback is directly beneath footage. Decision controls occupy a stable dock
  beneath the workspace.
- Trim & Color is closed by default and names its nondestructive boundary when
  opened.
- The full keyboard map is a dialog opened with `?`; essential keys remain
  printed on their controls.

## Approval boundary

Automated checks and synthetic visual critique can establish reachability,
keyboard behavior, responsive containment, and obvious anti-patterns. Only an
operator encounter can approve five-second comprehension, repetitive comfort,
and native feel.
