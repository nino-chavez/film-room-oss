# Decision 0036 — adopt Studio Graphite and selectable Review views

Status: accepted for implementation after the operator approved the revised
Decision 0035 click-through prototype on 2026-07-24.

## Context

Film Room already had the correct event workflow, native folder panel, durable
jobs, first-run recovery, detailed clip editor, Trim & Color controls, and
explicit Deliver/Handoff ownership. It still read as a web application because
operational destinations used page headers, rounded card composition, generous
spacing, and a pastel action system inside the native shell.

The approved Studio Graphite prototype replaces that composition with compact
application chrome, flat adjacent panes, media-first work surfaces, native
system typography, macOS action blue, and a tighter workstation rhythm.

The operator also approved a Lightroom-like choice inside Review:

- **Grid** scans and compares the current event as a contact sheet.
- **Detail** shows the selected clip in the existing filmstrip, source monitor,
  decision inspector, and Trim & Color editor.

Library remains cross-event reference space. It is not renamed or reused as
Review Grid.

## Decision

1. Generate the Studio Graphite palette, type scale, radii, control height, and
   flat-surface treatment from `packages/design-tokens/tokens.json`.
2. Keep the real native title bar, menus, folder panel, and app-window
   accessibility behavior. HTML must not draw substitute production chrome.
3. Compose operational destinations as adjacent panes with one-pixel
   separators. Cards remain appropriate for bounded empty, warning, recovery,
   and result objects.
4. Add a persistent Review view preference:
   - Grid and Detail use the same current event, sort, pass, tag filter,
     selected clip, decisions, and clip edits.
   - A single click selects a Grid cell. Double-click or the adjacent
     **Open selected in Detail** action opens that exact clip.
   - Returning to Grid keeps the selection.
5. Preserve lowercase `g` as the existing match-boundary command. View
   switching uses visible controls and `Shift-G` / `Shift-D`; it may not steal
   the established editorial shortcut.
6. Review Grid is explicitly labeled current-event editorial work. Library
   retains all-event sources, decisions, saved selections, broad search, and
   filtering in a separate collection rail.
7. Practice guidance remains visible only when the current event is
   `Film Room Sample`.
8. Preserve every existing analysis, decision, adjustment, truth-frame,
   recovery, output, source-safety, and lifecycle contract.

## Evidence required

- source contracts for generated tokens, the Grid/Detail distinction, shared
  selection, Library ownership, and shortcut preservation;
- browser interaction at 1440×900 and the supported 800×600 minimum;
- focused Review editing, event switching, sample guidance, Library filtering,
  Ingest, Deliver, Handoff, dynamic/recovery states, and accessibility checks;
- an exact unsigned macOS application built from the candidate revision;
- a fresh native-window comparison and operator encounter before any
  native-feel or usability-completion claim.

Synthetic browser checks may prove rendering and interaction mechanics. They
may not stand in for native feel, VoiceOver behavior, or an operator finding
the controls without coaching.

## Rollback

The production change is one branch from the accepted prototype boundary.
Revert this decision, the generated Studio Graphite token change, the
application composition, and its focused tests. Stored events, reviews,
adjustments, media, jobs, and output contracts require no data rollback.
