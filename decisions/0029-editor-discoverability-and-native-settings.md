# Decision 0029 — reveal bounded editing and honor native Settings

Status: accepted for the isolated editor-discoverability candidate based on
exact parent `81bfbe5566158c44d4e16ab0b7ca84f7af54a478`.

## Context

Decision 0028 added a spatially stable Review workspace, owned transport,
per-clip trim, and bounded color/exposure correction. Mechanical, browser,
package, and native-window checks proved those capabilities. The human
discovery gate remained open.

A black-box Claude Code encounter against the exact candidate understood the
overall preparation job but had to hunt for trim and correction because:

- the inspector opens on **Decision**;
- the second tab is labeled only **Adjust**; and
- the Decision surface gives no persistent indication that the selected clip
  has its own trim and correction controls.

The same encounter also exposed two smaller convention gaps: the first source
entry leads with the internal noun **event** rather than the camera card in the
operator's hand, and the macOS app menu lacks the standard **Settings…**
Command-comma route.

## Decision

1. The selected-clip inspector labels its second job **Trim & Color**. The job
   contains the existing nondestructive trim plus exposure, temperature,
   saturation, and contrast; it does not add grading, effects, or timeline
   scope.
2. Decision always shows a compact selected-clip edit summary containing
   saved/current In, Out, Exposure, and Temperature values. Activating it opens
   **Trim & Color** and moves focus into the first trim control.
3. Correction copy names **Color & exposure correction**, states that it
   affects this clip, and explains that a creative grade remains the external
   editor's job.
4. Ingest leads with **Import a camera card** and defines one card as one named
   footage batch or event. Internal storage and interchange continue to use
   `event`; this is a comprehension change, not a schema migration.
5. The primary source action is **Analyze footage**. It still launches the
   existing local analysis pipeline and never makes editorial decisions.
6. The macOS app menu exposes **Settings…** with Command-comma and routes to
   the existing Settings page without losing saved application state.
7. Content zoom and refresh remain available. Their tested accessibility and
   recovery roles outweigh a synthetic claim that their presence alone feels
   web-like.
8. Synthetic evidence remains explicitly separate from human evidence. This
   decision does not close the founder, second-operator, VoiceOver, or
   clean-install gates.

## Verification

Require source-contract assertions, browser interaction for pointer and
keyboard activation of the edit summary, focus transfer, value updates,
minimum-window layout, named accessibility semantics, native menu source
contracts, formatting, and the relevant native-editor visual matrix.

## Rollback

Revert this decision and its product/test/evidence commit. No substrate,
package, source-footage, or output migration is involved.
