# Decision 0033 — shared event scope and output ownership

Status: accepted after operator approval of the inspectable IA prototype at
exact evidence parent `7fe2b898ce6629b5e5adc22f1c3937da9bbb3d1b`.

## Context

The current app had four individually functional stages but no single answer
to “which event am I working on?” Review could expose an all-events queue,
Publish and Handoff owned independent selectors, the window title stayed
generic, and Library selection changed only Review. Publish also offered the
clip-map handoff action while Handoff contained recipient caption drafts.
Setup held readiness facts without mirroring them where Analysis or delivery
needed them. These seams made one workflow read as several adjacent web pages.

The approved prototype and the Claude–Codex exchange converged on one shared
event context, distinct recipient versus editor outputs, destination-aware
recovery, and denser repeat-use states. The prototype was inspectable evidence,
not a production claim. Blueprint semantics and receipt history remain frozen.

## Decision

1. Review, Deliver, and Handoff share one persistent working event. Changing
   it in the shell updates all three stages, their page context, and the window
   title. Review is never an all-events decision queue.
2. Ingest explicitly represents a new/restored draft. Library explicitly
   represents All events. Opening a Library clip sets its event as the working
   event before entering Review.
3. The visible stage name is Deliver. The internal `publish` route and command
   identifier remain compatible with existing integrations; `start=deliver`
   is an operator-facing alias.
4. Deliver owns reviewed local clips, highlight reels, private event reports,
   and caption drafts. Handoff owns the clip-map CSV, source references, and
   rebuildable editor folder package. The native File command remains a
   conventional alternate entry to Handoff.
5. Ingest mirrors analysis setup readiness and routes directly to the relevant
   Setup context. Deliver mirrors delivery-identity readiness. Setup preserves
   the exact destination and working event through save and deep-scroll return.
6. First-use and empty states retain orientation. After a successful analysis,
   Ingest collapses its six-stage explainer unless work is active, interrupted,
   failed, or explicitly expanded. Every completed event row has Open Review.
   Populated Deliver and Handoff compact their introductory chrome.
7. Decorative numbering is limited to the four global workflow stages.
   Existing numbered on-disk folder names remain unchanged because they are an
   interchange contract, not interface decoration.

## Protected behavior

Trim & Color, native content zoom, current accessibility semantics, the
Cutting Room visual system, native pickers and menus, filename-pattern
analysis, durable jobs, and source-footage safety are unchanged. This decision
does not claim a human founder completion, VoiceOver result, signed-package
result, or Blueprint readiness transition.

## Verification

Require source contracts and a browser encounter proving:

- changing the shell event keeps Review, Deliver, Handoff, page context, and
  document title synchronized;
- Library and Ingest expose their exceptional scopes;
- Deliver contains no clip-map action and Handoff contains no recipient
  caption action;
- analysis and delivery readiness each have a visible contextual recovery;
- Setup returns to every allowed destination while preserving event and draft;
- repeat-use Ingest collapse and per-event Open Review work by keyboard; and
- 1280×720 plus 200-percent content zoom do not introduce page-level
  horizontal overflow or unreachable primary/recovery actions.

Run the existing smoke, visual-system, first-run, setup-recovery, native-menu,
rendered-data/CSP, format, type/build, packaging-contract, and secret checks in
proportion to the changed surfaces.

## Rollback

Revert this decision and its product/test commit. The shared event value is
session-local and introduces no schema migration. No source footage, operator
configuration, review decision, rendered artifact, or Blueprint receipt is
rewritten.
