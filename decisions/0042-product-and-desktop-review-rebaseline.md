# Decision 0042 — rebaseline product authority and Desktop Review

Status: accepted as the 2026-07-27 product/provenance rebaseline. Decision
[0043](0043-desktop-review-direct-board-implementation.md) later approves the
fingerprinted Review/Inspect candidate and closes this decision's design gate.

## Context

Decision [0040](0040-desktop-review-approved-direction.md) recorded approval of
a bounded Grid/Detail prototype. Subsequent operator encounters found that its
Grid was too small for direct human review and its Detail view wasted the
window around portrait footage.

A replacement prototype restored direct work in an aspect-aware Review board
and made Inspect optional. That resolved the peer-mode problem, but its latest
Inspect composition placed too much visual weight on Nearby clips and controls
while holding the selected media to a smaller fixed column.

At the same time, the repository accumulated Blueprint ledgers, generated
summaries, design studies, agent reviews, screenshots, and implementation
handoffs with different authority and currentness. A future agent could mistake
methodology state or historical evidence for the current product direction.

## Decision

1. [`docs/product-baseline.md`](../docs/product-baseline.md) is the first
   product-orientation document for future product, design, and implementation
   work.
2. Blueprint remains the source of governance and evidence discipline. It is
   not the art director or the source of human product approval.
3. Desktop Review uses one primary Review board for direct, aspect-aware clip
   review and an optional Inspect workspace for precision work.
4. The selected clip must be the primary component in Inspect. Nearby context
   and controls must stay bounded by their utility.
5. Operator rationale and analysis explanation remain separate:
   - rationale is optional, editable, and operator-authored;
   - “Why this clip is here” is read-only attention guidance.
6. Suggested/Capture ordering and bounded grouping may organize the Review
   board without creating another review pass or editorial decision.
7. At this rebaseline, exact Inspect geometry, focus presets, responsive
   transformations, and production grouping semantics remained prototype
   questions. Decision 0043 resolves geometry and responsive behavior, rejects
   focus presets for this slice, and leaves production grouping mutation
   semantics outside it.
8. No production Review implementation was authorized until the operator
   approved the revised exact candidate. Decision 0043 records that approval.
9. Existing uncommitted implementation and test work based on Decision 0040 is
   preserved for later separation of reusable behavior from superseded layout.
   Preservation is not approval to continue that composition.

## What remains binding from Decision 0040

- `P`, `H`, and `X` for Keep, Highlight, and Reject;
- `U`, next-undecided, and persisted standard undo behavior;
- persistence before progress or advance;
- explicit save-failure recovery;
- the Decision 0038 playback/shuttle contract;
- bounded `I`/`O` trim and nondestructive correction semantics;
- editable-field shortcut guards;
- current event, current clip, progress, and next-state orientation;
- monochrome editorial states and one restrained accent; and
- containment at 1440×900, 800×600, and 200 percent zoom.

The final responsive board may refine navigation keys where the old
Grid/Detail-specific geometry no longer applies.

## Supersession boundary

This decision supersedes Decision 0040's:

- peer Grid and Detail information architecture;
- dense landscape contact-sheet composition;
- landscape-monitor Detail composition;
- `G`/`D` mode-switch requirement;
- visual authority assigned to the prototype now archived at
  `prototype/archive/desktop-review-grid-detail-2026-07-27/`; and
- statement that the production implementation gate was closed.

It does not supersede Decision
[0041](0041-append-only-undecided-review-state.md), source safety, stored
operator decisions, adjustment semantics, or the stable interaction behavior
listed above.

## Provenance disposition

Historical prototypes, decisions, audits, and feedback remain evidence, but
their currentness is identified by [`docs/provenance/README.md`](../docs/provenance/README.md).
Generated Blueprint outputs and `.blueprint/stage-state.json` are snapshots,
not product authority or readiness claims.

## Rollback

Before production adoption, rollback is documentation and prototype only:
withdraw this decision and restore the prior authority map. Do not change
stored media, reviews, adjustments, outputs, or the existing production
implementation as part of that rollback.
