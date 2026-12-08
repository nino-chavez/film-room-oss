# Decision 0040 — record the first approved Desktop Review direction

Status: partially superseded by Decision
[0042](0042-product-and-desktop-review-rebaseline.md). The operator approved the
live
[`prototype/archive/desktop-review-grid-detail-2026-07-27`](../prototype/archive/desktop-review-grid-detail-2026-07-27/)
design direction on
2026-07-27, then superseded its Grid/Detail composition after direct use.

The stable decision, persistence, playback, nondestructive-edit, focus, and
viewport constraints below remain active. The peer Grid/Detail architecture,
visual authority of the original prototype, and implementation authorization
do not.

## Context

The approved prototype starts again from Film Room's stated product intent:
footage dominates, the current review task comes second, and secondary controls
recede until requested. It covers only the repetitive Desktop Review loop after
an event has been selected.

The earlier Broadcast Desk and Studio Graphite work remains evidence about
workstation density, native-window constraints, and failure modes. It is not the
visual foundation for this direction. Where this decision conflicts with the
Review composition or shortcut grammar in Decisions
[0035](0035-native-workstation-visual-direction.md) and
[0036](0036-studio-graphite-production-adoption.md), this decision governs
Desktop Review.

The browser prototype proves a bounded interaction and layout direction. It
does not prove native feel, production persistence, media reliability,
accessibility in the packaged app, or release readiness.

## Decision

### Scope and hierarchy

1. Apply this direction only to Desktop Review:
   - Grid and Detail;
   - clip selection;
   - playback and shuttle;
   - Keep, Highlight, and Reject;
   - previous, next, and next undecided;
   - Trim & Color disclosure;
   - keyboard reference; and
   - current event and review progress.
2. Grid and Detail share the same current event, clip order, selected clip,
   saved decisions, and saved clip adjustments.
3. Keep the stable hierarchy demonstrated by the prototype:
   - compact event, view, and progress toolbar;
   - footage-dominant Grid or Detail workspace;
   - one stable decision dock;
   - a quiet status line that explains the result and next state; and
   - Trim & Color and the complete key reference hidden until requested.
4. Suggested order is an attention aid only. Analysis does not assign an
   editorial decision, identify an athlete, coach a player, or replace the
   operator's taste.

### Selection and decisions

1. Grid arrow keys move spatially through the visible contact sheet. `Enter`
   opens the selected clip in Detail. `G` opens Grid and `D` opens Detail
   without changing the selected clip.
2. In Detail, `Up` and `Down` select the previous and next clip. `Left` and
   `Right` remain one-frame playback steps.
3. `P`, `H`, and `X` are the advertised Keep, Highlight, and Reject commands.
   `R` may remain an unadvertised Reject alias during migration, but it must
   not appear in the primary controls or key reference.
4. A decision is an operator action. Production saves it before advancing to
   the next undecided clip. If the save fails, Film Room stays on the current
   clip, preserves the attempted choice for retry, and says what happened.
5. Repeating the clip's current decision may advance without rewriting the
   same value. `U` returns the current clip to Undecided without advancing.
   `N` selects the next undecided clip.
6. `Command-Z` on macOS and `Control-Z` elsewhere undo the most recent review
   decision, restore that clip and its prior state, and make the restoration
   visible. Bare `Z` does nothing. Other modified system shortcuts are not
   intercepted.
7. Every result states the clip, the action, and what became current. Decision
   state uses a word and mark; it never relies on color.

### Playback and bounded adjustments

1. Desktop Review adopts the complete playback contract in Decision
   [0038](0038-editor-playback-keyboard-contract.md):
   - `Space` toggles 1× playback and restarts at clip end;
   - repeated `J` and `L` shuttle backward or forward at 1×, 2×, 4×, and 8×;
   - `K` stops and resets the shuttle;
   - `Left` and `Right` step one 30 fps frame in Detail; and
   - changing clips stops the prior clip's shuttle.
2. `I` and `O` set bounded in and out points. `M` mutes or restores audio. `M`
   is a deliberate player-style exception to applications that reserve it for
   markers; Film Room does not expose markers in this bounded loop.
3. Trim & Color is closed by default, opens for the current clip, and explicitly
   says that source footage stays untouched. Its production persistence and
   output semantics remain governed by Decision
   [0028](0028-native-editor-workspace-and-light-edits.md).
4. The prototype does not redefine correction math. Temperature preview and
   truth-frame behavior remain governed by Decision
   [0039](0039-bounded-temperature-preview.md).

### Presentation, focus, and containment

1. Use one restrained amber accent only for current selection, keyboard focus,
   active state, and progress. Accent never means editorial quality.
2. Keep decisions monochrome. Do not introduce a green/yellow/red review
   palette, decorative badges, gradients, glass, dashboard cards, page heroes,
   generic AI styling, or control-room theater.
3. Essential shortcuts stay printed on their controls. `?` opens the complete
   current key reference, and `Escape` closes that reference or the open
   Trim & Color disclosure.
4. Editable fields and native text controls own their keystrokes. Review
   shortcuts do not fire while the operator is typing. Transport shortcuts
   remain active after a transport control was clicked, as bounded by Decision
   0038.
5. The loop must remain operable without a pointer after an event is selected.
   Grid and Detail must remain contained and usable at:
   - 1440×900;
   - the supported 800×600 minimum; and
   - a 720×450 effective content viewport representing 1440×900 at 200 percent.
   The compact keyboard reference may scroll, but the application must not
   introduce horizontal page overflow.

## Supersession boundary

For Desktop Review, this decision supersedes:

- the old Triage/Curate shortcut map in the
  [interaction contract](../docs/design-system/interaction-contract.md);
- Decision 0036's `Shift-G` / `Shift-D` view switch; and
- the older Review pane composition wherever it conflicts with the approved
  footage-first Grid and Detail hierarchy.

This decision does not redesign or authorize changes to Ingest, Hosted Review,
Public Entry, Library, Deliver, Handoff, the global shell, product naming,
analysis methodology, distribution, packaging, or a full timeline editor. It
does not change source-safety, event ownership, output ownership, or lifecycle
contracts.

## Evidence that was required for implementation

At the time of this decision, the approved prototype and its focused browser
checks were the interaction reference. A production candidate still required:

- source tests for shared selection, persistence-before-advance, undo, focus
  guards, and the exact key grammar;
- browser interaction at all three effective viewports;
- failure, missing-media, all-decided, empty-event, and event-switch checks;
- the Decision 0038 playback regression encounter;
- the existing nondestructive adjustment and truth-frame checks; and
- an exact packaged macOS candidate followed by a fresh operator encounter.

The 2026-07-27 approval closed the design-direction gate only for that
candidate. Decision 0042 reopened it after later operator encounters. The
approval was never an implementation, native-feel, accessibility, or
release-readiness receipt.

## Rollback

Before production adoption, rollback is documentation-only: revert this
decision and the bounded prototype. After adoption, revert the Desktop Review
composition and key-routing change while preserving stored events, decisions,
adjustments, source media, and output records. Any implementation that requires
a data migration needs its own decision and rollback plan.
