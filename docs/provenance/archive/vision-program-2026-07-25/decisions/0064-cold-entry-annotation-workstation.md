# Decision 0064 — make the calibration workstation navigable on cold entry

Date: 2026-07-26
Status: accepted for the Vision v2 human-calibration workstation
Repository base: `aceff2e`

## Live finding

During the first maintainer encounter with the real 30-frame calibration set,
the maintainer sealed one valid primary attempt and then reported that the page
could not be navigated or fully scrolled and that repeated tagging felt
clumsy. The supplied 1,900-pixel-wide browser screenshot shows the full-height
queue and inspector competing with a locked body, an overlaid shortcut footer,
and required controls extending beyond the visible work area.

The sealed attempt proves that the mechanism can record work. It does not make
the workstation usable for a 30-frame cold-entry session, and it is not a
completion receipt for the human calibration gate.

## Decision

1. Keep the desktop three-pane workstation, because seeing the queue, source
   pixels, and current attempt together is important for repeated annotation.
2. Give the queue and inspector explicit independent scrolling with visible
   scrollbars and remove the global shortcut footer that competes with them.
3. Keep frame navigation, validation state, discard, and append-only sealing in
   a persistent inspector dock. These controls must remain visible while the
   annotation steps scroll.
4. Reorder cold entry into three numbered steps: read the frame, mark visible
   evidence, then check and seal. Put observed-scene and ball-state choices
   before drawing tools so the rendered order matches the task instruction.
   Once the operator starts, the one-time helper yields to the numbered steps
   for the rest of the session.
5. Explain that a selected box tool remains active for repeated marks. Bring
   the selected mark's properties into the inspector viewport after a mark is
   added or selected.
6. Allow one explicit “I completed all five checks” action. It records the same
   five authored attestation booleans and does not infer, auto-complete, or
   weaken any geometric, scene, ball, pose, or ignore validation.
7. Keep the compact-width browse-only boundary and all frozen ontology,
   attempt, comparison, authorization, and append-only server behavior
   unchanged.

## Verification

- At a 1,440×720 rendered viewport, the inspector has real overflow, can be
  scrolled directly, and its completion dock remains fully visible.
- “Start with step 1” moves the step into view and focuses the first observed
  scene choice.
- The explicit all-checks action sets exactly the five existing attestations
  and remains undoable before sealing.
- The desktop, compact browse-only, source-contract, and complete Vision v2
  suites remain green.

## Rollback

Revert this decision and the accompanying HTML, CSS, JavaScript, and focused
tests. Calibration records and image workspaces are ignored data and are not
part of the product rollback.
