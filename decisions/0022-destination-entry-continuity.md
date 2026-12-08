# Decision 0022 — Destination entry continuity

Status: accepted for the isolated package-readiness candidate

## Context

The exact `4a59e27` package dynamic matrix passed state and overflow assertions,
but rendered review exposed VS-040. After the test scrolled through a minimum-
height Ingest state, activating Publish or Handoff changed the selected workflow
tab without resetting the document offset. The destination task header entered
behind the sticky shell. Handoff's heading was visibly clipped; Publish began
below its heading.

This defeats the task-header contract even though the destination and controls
are technically present. A new surface must answer where the operator is and
what job happens there before controls.

## Decision

1. Every in-app destination change resets the document to the start of the new
   task immediately, before focusing the destination heading.
2. The reset is not animated. Reduced-motion preference is therefore respected,
   and the orientation cue is deterministic.
3. The destination heading keeps programmatic focus with `preventScroll`, so
   focus and the visible start position cannot fight each other.
4. Navigation does not clear form fields, saved decisions, selected event scope,
   or supervised work.
5. The exact-package dynamic encounter deliberately deep-scrolls first, then
   proves pointer entry to Publish and keyboard entry to Handoff. The full task
   header must sit below the sticky shell at both audited viewport sizes.

## Evidence boundary

This repairs destination entry position and focus. It does not prove VoiceOver
speech order, human comprehension, real-event completion, or signed-package
installation.

## Rollback

Revert the product commit containing this decision and the `showView` scroll
reset. Existing editorial data and the preserved `4a59e27` failure receipt are
outside the rollback boundary.
