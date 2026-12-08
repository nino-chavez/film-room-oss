# Desktop Ingest redesign brief

Status: working brief for the next bounded prototype. Desktop Review is
approved for production; Desktop Ingest production code is unchanged and no
Ingest design is approved yet.

Authority:

- [`../../docs/product-baseline.md`](../../docs/product-baseline.md)
- the original local-first operator intent;
- the accepted cross-product interaction and source-safety contracts; and
- the current production Ingest encounter as evidence, not as the design
  foundation.

## Job

Add footage from a removable camera card, a previously copied card, or any
chosen local folder; assign that source batch to an event; intentionally start
local preparation; understand what is happening when it takes time or fails;
and arrive in the approved Review loop with preserved work.

Within five seconds, the operator should know:

1. which footage location is selected and which event it will join;
2. whether Film Room will use originals in place or copy and verify them;
3. what must be supplied before preparation can begin;
4. that originals remain unchanged and nothing is uploaded;
5. what the primary preparation action will produce; and
6. where the operator will go when preparation finishes.

## Primary encounter

Desktop Ingest is one stateful task, not a dashboard:

```text
Choose footage → assign event → choose transfer only when needed
→ prepare locally → recover if needed → open Review
```

The selected footage location is primary before work starts. Running transfer
or analysis becomes primary after it starts. The completed event and **Open
Review** become primary when it finishes. Explanations, prior events, and
global settings recede.

A source batch and an event are different objects. One event may receive one or
more folders or cards, while each preparation job operates on one selected
source batch at a time.

## Information architecture

### Persistent orientation

- Keep the native application shell and event scope.
- Name the task **Add footage** while idle.
- Name the active event and current preparation stage while work runs.
- Preserve a direct return from a blocking setup repair to the same entered
  source and event values.

### Idle and ready

- One prominent **Choose footage folder** action, with `Command-O` in the native
  shell. Its helper explicitly permits a camera card, copied card, or any local
  folder.
- Detect and label a removable camera card after selection. Do not require the
  operator to categorize the folder before using the native picker.
- Assign the source batch to a new or existing event. Infer a new event name
  from the folder when safe; the operator can edit it.
- Shot date and venue live behind **Event details** unless missing information
  blocks a required downstream contract.
- For an ordinary local folder, use originals in place and present one primary
  action: **Analyze footage**.
- For a removable card, explicitly offer **Copy, verify, and analyze** or the
  secondary **Analyze in place** path. Never copy implicitly.
- A concise source-safety line: local preparation, originals unchanged,
  nothing uploaded.
- A short disclosure may explain the resulting review copies and suggested
  ordering. Do not show a six-stage explainer as peer content before the
  operator chooses a card.

### Running

- Replace the entry form's prominence with the active event, source, elapsed
  state, current stage, and overall progress.
- A chosen card transfer reports copied and verified file counts, destination,
  remaining space, resumability, and when the card may be safely removed.
- Distinguish completed, current, pending, interrupted, and failed stages with
  text, not color alone.
- Say what is already preserved and what happens if the window closes.
- Keep a bounded cancel or stop action only where the underlying job contract
  supports it.
- Do not present analysis signals as editorial decisions.

### Interrupted or failed

- Keep the source, event name, completed stages, and diagnostic detail.
- Present one recovery action whose consequence is explicit: **Resume
  analysis**, **Retry current stage**, or **Fix setup and return**.
- A verified transfer resumes without recopying completed files. A failed
  verification names the file and preserves verified work.
- Never make the operator reselect a source merely to recover from a local
  tool or configuration failure.
- Keep **Choose a different source** available but secondary.

### Complete

- State that Review media and suggested order are ready.
- Make **Open Review** the primary action.
- Preserve event identity, source-batch count, clip count, source handling, and
  any bounded warning that still matters in Review.
- Keep **Add more footage** available for another source batch in the same
  event.
- Do not turn Ingest into a list of every existing event. The working-event
  control and Library already own that navigation.

## Interaction

- The configured repeat path must work by keyboard after the native folder
  picker: choose the event, edit its name if needed, choose transfer only for a
  removable card, start preparation, follow progress, and open Review.
- Native text fields own their keystrokes.
- `Command-O` opens the footage-folder chooser; standard Tab, Shift-Tab, Enter,
  Escape, copy, paste, and undo behavior remain conventional.
- Review-only decision, playback, trim, and grouping keys do not appear here.
- Focus moves to the active status after analysis starts, to the recovery
  heading after failure, and to **Open Review** after completion without
  stealing focus from an editable field.

## Visual and responsive constraints

- Calm native workspace, one restrained accent, no dashboard cards, hero,
  analysis badge collection, or control-room stage theater.
- At 1440×900, the current task uses the useful window instead of dividing the
  screen between a form and a permanently empty explanation panel.
- At 800×600 and a 720×450 effective viewport for 200 percent zoom, source,
  event, status, primary action, and recovery remain reachable without
  horizontal page overflow.
- Configuration detail, stage detail, and event metadata disclose vertically.
- Review's card-board and Inspect composition do not propagate into Ingest.

## Prototype acceptance

The click-through prototype must demonstrate:

1. configured idle;
2. setup required and return with entered work preserved;
3. an ordinary local folder used in place;
4. a removable card with explicit copy-and-verify versus in-place paths;
5. a source batch assigned to a new or existing event;
6. copy or analysis queued and running;
7. interrupted transfer or analysis with completed work preserved;
8. recoverable verification or analysis failure;
9. complete with **Open Review** plus **Add more footage**;
10. keyboard order and focus return;
11. 1440×900, 800×600, and 200 percent reflow; and
12. explicit local/originals-unchanged/analysis-does-not-decide boundaries.

Synthetic checks may challenge containment and state transitions. Only the
operator can approve the prototype and authorize production Ingest changes.
