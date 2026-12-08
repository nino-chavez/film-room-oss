# Film Room native-workstation visual foundation

Status: historical Studio Graphite proposal and workstation-density evidence.
It is not the current Desktop Review visual foundation. See
[`../../../product-baseline.md`](../../../product-baseline.md) and Decision
0042.

## Outcome

Film Room should look like a focused assistant editor: one persistent job map,
one current event, one selected object, one dominant work surface, and one
clear next action. It should borrow the spatial confidence of Lightroom,
Resolve, Traktor, and other sustained-use desktop tools without inheriting
their feature volume.

The direction is called **Studio Graphite**. It is an evolution of the selected
dark Cutting Room direction, not an unrelated brand exercise.

## Why the current app reads as a web application

| Current signal | Resulting impression | Proposed response |
|---|---|---|
| App masthead followed by destination-level hero heading | Website header plus page body | One compact application toolbar; pane title replaces hero copy in populated states |
| Rounded cards as the main layout primitive | Dashboard / SaaS surface | Flat adjacent panes; cards only for discrete states and bounded results |
| Filter form above Library card grid | Search page | Collection source rail plus compact query toolbar and media grid |
| Large gaps between related controls | Responsive marketing density | 4 / 6 / 8 / 12 / 16px workstation rhythm |
| Pastel blue button with dark bold label | Custom web theme beside native system sheets | macOS action blue with white regular/medium label |
| Every destination restates orientation | First-run guidance never yields to work | Guidance collapses when scope and work exist; Help remains available |
| Utility and status copy compete with selected media | Weak object hierarchy | Current event and selected object own stable toolbar/pane positions |
| Panels use radius and shadow despite adjoining | Floating cards | One-pixel separators, square adjoining edges, elevation only for menus/popovers |

## Color roles

The prototype uses hex values for review legibility. Production adoption must
convert accepted values into generated OKLCH tokens.

| Role | Prototype value | Use |
|---|---:|---|
| Window canvas | `#0d0f13` | deepest application background |
| Toolbar chrome | `#15171c` | persistent app and query toolbars |
| Workspace pane | `#191c22` | rails, inspector, table/list surfaces |
| Raised control | `#23262e` | fields, segmented controls, selected tool rows |
| Separator | `#30343d` | one-pixel spatial boundaries |
| Strong separator | `#444a56` | focused/selected structural boundary |
| Primary text | `#f2f4f7` | selected object and actionable labels |
| Secondary text | `#a8afb9` | descriptions and values |
| Tertiary text | `#777f8b` | metadata and inactive context |
| Action / focus | `#0a84ff` | primary action, focus, current destination |
| Positive | `#32d583` | Keep and completed state |
| Warning | `#f5a524` | unresolved/recoverable state |
| Negative | `#ff5d5d` | Reject and failure |
| Supporting signal | `#a78bfa` | analysis/supporting information only |
| Media black | `#000000` | monitor and thumbnail letterbox |

Selection uses `rgba(10, 132, 255, 0.18)` plus a solid blue edge. Status never
depends on color alone.

## Type system

Use the native system stack. Weight, contrast, and position establish hierarchy
before increasing size.

| Role | Size | Weight | Example |
|---|---:|---:|---|
| Metadata | 11px | 500 | time, path, counts, state detail |
| Section label | 11px | 650, tracked | CLIPS, SOURCE MONITOR, OUTPUTS |
| Operational body | 13px | 400 | descriptions, rows, inspector values |
| Control | 13px | 500 | buttons, segments, popup labels |
| Pane title | 15px | 650 | selected clip, event, output group |
| Empty/first-run title | 20px | 650 | no source, first camera card |

Mono is reserved for timecode, keyboard shortcuts, paths, hashes, and logs.

## Spatial grammar

### Window

- Real platform title bar above the app surface.
- 48px application toolbar.
- Remaining height belongs to the active workspace.
- 24px status bar at the bottom.
- No page max-width in operational workspaces.

### Review

- Review has two operator-selectable views over the same current-event query,
  selection, decision state, and sort/pass context.
- Grid is an edge-to-edge, event-scoped contact sheet for scanning and
  comparing clips. It shows editorial decisions and supporting analysis but
  does not expose Library collections or cross-event search.
- Detail has a clip rail at 220px default / 176px compact, a flexible dominant
  source monitor, and a 316px default / 280px compact inspector.
- Grid selection persists into Detail; opening a selected grid cell reveals
  that exact clip in the rail, monitor, and inspector.
- Transport attaches directly to the Detail monitor.
- Detail inspector sections use row and divider rhythm rather than nested
  cards.

### Library

- Collection rail: 216px default.
- Query toolbar: 40px.
- Media grid: adaptive 156–220px cells.
- Cells have square/3px media corners and compact metadata; selection reads as
  a field, not an elevated card.
- Library is explicitly cross-event reference space: event sources, saved
  selections, broad search, and filtering. It must not become the only way to
  see an event as a grid.

### Ingest

- Source/action pane: minmax 420–620px.
- Activity pane: flexible.
- The native folder action remains adjacent to the source path.
- Durable stage progress reads as a list with state icons and timing, not six
  equal explainer cards.

### Deliver

- Output groups and jobs use rows with artifact, status, ownership, and action.
- A narrow details inspector may explain the selected output and its location.
- Handoff remains a separate destination with editor-package ownership.

## Component treatment

- Buttons: 28px compact, 32px normal, 5–6px radius.
- Primary: system blue, white text, medium weight.
- Secondary: raised neutral fill with separator border.
- Quiet: transparent until hover/focus.
- Segmented control: one raised track with selected segment fill; no separate
  outlined pills.
- Fields/popups: raised neutral fill, 1px separator, 5px radius.
- Tabs in inspector: underline or inset selection inside one flat tab strip.
- Media cells: no shadow; selection edge and field only.
- Alerts: one bordered strip inside the pane that owns recovery.
- Focus: 2px system-blue ring with 2px offset, never clipped.
- Scrollbars: platform default; do not simulate them.

## State invariants

- Changing state may update rows, status, progress, and available actions; it
  may not move the current event or recompose the window.
- Missing media stays in the same browser/list position and names the recovery.
- Running analysis keeps source scope and Cancel visible.
- Interrupted analysis keeps completed stages and the exact Resume action.
- Completed analysis replaces progress with Open Review in the same activity
  region.
- Practice guidance is a compact contextual strip shown only for the sample
  event.
- Switching Review Grid/Detail never clears the selected clip, current event,
  sort, pass, or decision state.

## Accessibility and native boundaries

- Text labels remain visible for all workflow and consequential actions.
- Icons are reinforcing; they are never the only accessible name.
- Keyboard order follows toolbar → source rail → work surface → inspector →
  status.
- Content remains usable at 200 percent and at the supported 800×600 minimum.
- Motion is limited to focus, progress, and disclosure; reduced motion removes
  all nonessential transitions.
- The browser prototype intentionally draws a review-only window frame. The
  production app must keep real system title-bar controls and menus.

## Production-token migration if approved

1. Add a versioned Studio Graphite role set to `tokens.json`.
2. Generate `desktop.css`; do not hand-edit generated output.
3. Replace current card/document composition incrementally by destination.
4. Preserve semantic state colors and all existing interaction contracts.
5. Recapture current browser matrices.
6. Build the exact unsigned app and run a real native-window comparison before
   any “feels native” claim.
