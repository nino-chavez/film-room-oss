# Desktop Deliver redesign brief

Status: working brief for a bounded prototype. The operator directed work to
continue after the corrected Desktop Ingest production encounter, but that
direction is not recorded as an Ingest production-approval receipt. Production
Deliver is unchanged and no Desktop Deliver composition is approved.

Authority:

- [`../../docs/product-baseline.md`](../../docs/product-baseline.md);
- [`../../docs/content/output-layer-design.md`](../../docs/content/output-layer-design.md);
- Decisions
  [`0003`](../../decisions/0003-output-layer-shape.md),
  [`0019`](../../decisions/0019-dynamic-work-state-closure.md),
  [`0024`](../../decisions/0024-recipient-report-delivery-honesty.md), and
  [`0033`](../../decisions/0033-shared-event-scope-and-output-ownership.md);
- the original local-first operator intent; and
- the current production Deliver encounter as evidence, not as the design
  foundation.

## Job

Turn the current event's saved Review decisions, trims, and corrections into a
specific local recipient output; inspect exactly what will be included; adjust
membership only by exception; start or recover the bounded generation job; and
find the resulting files.

Within five seconds, the operator should know:

1. which event and output are current;
2. which reviewed clips belong to that output and why;
3. what will be generated, where it will be written, and whether anything will
   be uploaded or posted;
4. which bounded settings can still change;
5. what the primary action will do; and
6. what is preserved if generation is interrupted.

## Primary encounter

Desktop Deliver is an output-preparation workspace, not a pipeline dashboard:

```text
Choose output → inspect exact manifest → adjust by exception
→ generate locally → recover if needed → reveal files
```

Saved Review decisions derive the manifest. Deliver never asks for a second
editorial pass and never silently turns analysis signals into membership.

## Retained contracts

- Source footage remains unchanged.
- Nothing uploads, publishes, or sends automatically.
- Manifest precedes generation.
- Membership is event-scoped and derived from saved operator decisions and
  confirmed tags.
- Saved trims and corrections flow into local output.
- One clip may belong to more than one output.
- Durable jobs expose queued, running, interrupted, failed, and completed
  states; a retry creates new work without erasing prior history.
- Recipient outputs remain in Deliver. Clip maps, source references, and editor
  folder packages remain in Handoff.
- Generated recipient reports list only artifacts recorded in the substrate.

## Information architecture

### Persistent orientation

- Keep the native shell, current event, and Review progress visible.
- Use a compact output rail: **Reviewed clips**, **Highlight reel**,
  **Event report**, **Caption drafts**, and **Generated files**.
- Choosing an output changes one central workspace rather than revealing a
  longer page of peer controls.

### Manifest workspace

- The current output name, count, estimated duration or size, and membership
  rule lead the workspace.
- Reviewed clips and Highlight reel show a playable, keyboard-navigable media
  manifest. Portrait footage remains portrait and uncropped.
- Inclusion is derived by default. An operator may exclude a clip from this
  output without changing its Review decision.
- Highlight ordering is explicit and operator-adjustable. Machine order may be
  a starting point, never a hidden verdict.
- Event report shows the recipient-safe document shape before generation.
- Caption drafts pair a bounded clip list with one selected editable draft;
  they do not render twelve full editors into the page at once.
- Generated files list recorded artifacts with **Open** or **Reveal in
  Finder** actions and their provenance sidecars.

### Output settings

- A compact utility region contains only settings relevant to the selected
  output.
- Reviewed clips expose delivery name, destination, format, and the bounded
  event-look choice.
- Highlight reel exposes name, aspect, order, and the current measured-window
  treatment.
- Event report exposes recipient title and the private-frame warning.
- Caption drafts expose the selected draft, approval, and copy action.
- The primary action names its exact consequence and count.

### Incomplete Review

- Undecided clips are explicitly excluded; the operator may generate the
  currently reviewed manifest or return to Review.
- The warning does not fabricate readiness and does not silently block an
  intentional partial delivery.

### Running, interrupted, and failed

- Keep the output, manifest, destination, completed count, current file, and
  elapsed progress visible.
- State what remains preserved if the window closes.
- Cancellation is bounded to the durable job behavior and never presented as
  undoing already completed files.
- A failed file is named. Retry resumes or starts a new job according to the
  underlying renderer contract without erasing prior history.

### Complete

- Promote the generated artifact or folder, count, location, and completed
  time.
- Make **Reveal in Finder** or **Open report** primary.
- Keep **Create another output** secondary.
- Generated files become the durable cross-output history; the page does not
  retain a completed job as permanent stage theater.

## Removed from the Deliver composition

These may remain valid product capabilities, but they are not peer controls in
this bounded recipient-output workspace:

- camera-card or archive transfer;
- Google Drive synchronization;
- gallery upload or publication flips;
- editor workbench construction;
- clip-map or NLE interchange;
- destructive disk release;
- platform-policy maintenance; and
- global job history.

Handoff owns editor artifacts. Ingest owns source preparation. Activity owns
global work history. Storage lifecycle and publication require their own
explicit product decisions rather than inheriting a place in Deliver because
an old pilot page contained them.

## Interaction

- Standard Tab, Shift-Tab, Enter, Escape, copy, paste, and undo behavior remain
  conventional.
- Up and Down move through the output rail when it owns focus.
- Arrow keys move spatially through the active media manifest.
- Space plays or pauses the selected manifest clip.
- Command-Return or Control-Return activates the selected output's primary
  action when an editable field does not own the keystroke.
- `?` opens the complete Deliver keyboard reference.
- Focus moves to running status after generation starts, to recovery after a
  failure, and to the artifact action after completion.

## Visual and responsive constraints

- Calm native workspace, one restrained accent, no hero, dashboard, badge
  collection, decorative destination colors, or control-room theater.
- At 1440×900, the manifest receives the largest useful region. The output rail
  and utility panel remain bounded rather than stretching into empty space.
- Portrait manifest media stays legible and uncropped.
- At 800×600, the utility region follows the manifest and the output rail
  remains compact.
- At a 720×450 effective viewport for 200 percent zoom, orientation, output
  choice, current manifest, recovery, and primary action remain reachable
  without horizontal page overflow.
- Review and Ingest composition are not propagated into Deliver. Only shared
  shell, tokens, focus grammar, and source/editorial boundaries carry forward.

## Prototype acceptance

The prototype must demonstrate:

1. a fully reviewed event and Reviewed clips manifest;
2. Highlight reel membership and order;
3. Event report preview;
4. bounded Caption drafts editing;
5. Generated files;
6. incomplete Review with undecided clips explicitly excluded;
7. per-output membership exception without changing Review decisions;
8. queued/running work;
9. exact-file recoverable failure;
10. completion into an artifact action;
11. keyboard navigation and generation;
12. 1440×900, 800×600, and 200 percent reflow; and
13. explicit local/source-unchanged/nothing-sent/editor-handoff boundaries.

Synthetic checks may challenge containment and state transitions. Only the
operator can approve the prototype and authorize production Deliver changes.
