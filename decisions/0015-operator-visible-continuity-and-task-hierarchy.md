# Decision 0015 — make the current job and return path visible

Status: accepted for the Film Room UX redesign candidate after the fourth
native founder encounter exposed a wayfinding failure during successful setup
recovery.

## Context

The exact `5496edd` application preserved the founder's Ingest draft, opened
Settings, saved valid operator configuration, and restored the event when the
founder used browser Back. The functional recovery path existed, but the
rendered screen did not expose it:

- the success message said `Choose your first move below` while the activation
  choices were above the viewport;
- no adjacent action returned to the preserved event;
- no persistent Settings control made the main application visible; and
- the wider shell presented workflow stages, Library, Settings, and Help with
  nearly equal visual weight.

The earlier D-series pass established a sound dark visual language and repaired
control semantics. It did not establish sufficient task hierarchy or spatial
continuity for an uncoached first event.

## Decision

Film Room remains a dark, local-first desktop media tool, but its visual system
is reorganized around operator jobs rather than generic console surfaces.

1. Every primary destination has a visible task header naming the current job,
   consequence, and authority boundary.
2. Ingest, Review, Publish, and Handoff form one visually grouped workflow.
   Library and support utilities remain available but are visually secondary.
3. Settings always exposes a visible return control when entered from Film Room
   or when saved setup already exists.
4. Recovery entry from Ingest is explicit. A successful save presents an
   adjacent primary **Return to event** action, moves keyboard focus to it, and
   retains the same-origin Ingest draft.
5. Success copy references only controls visible in the same viewport.
6. Ingest groups event identity and its primary Analyze action in one work card.
   The analysis plan is a separate, durable-progress explanation.
7. The Cutting Room palette remains recognizable, while normal text, boundaries,
   type scale, focus offset, and surface hierarchy become more legible for
   sustained use.
8. Film Room continues to state that analysis orders and prepares; the operator
   decides. No redesign may imply automatic publishing, uploading, moving, or
   deletion.

This tranche does not add an open-ended prompt box or claim autonomous editing.
Agentic affordances must expose the proposed plan, source scope, progress,
editable result, and operator approval before consequential actions.

## Evidence boundary

Automated evidence must cover:

- direct Settings and Ingest-recovery entry;
- successful and failed save at a 720px-high viewport;
- visible header return, adjacent success action, keyboard focus, and Enter;
- byte-preserved operator configuration on rejected saves;
- preserved Ingest folder, event, date, and venue after the round trip;
- default Ingest launch with and without the practice sample;
- task-header and navigation semantics at 1440×900 and 800×600;
- no horizontal overflow, rendered-data/CSP regression, release-profile
  staging, and packaged browser/backend operation.

Automated evidence is not a native founder outcome. The exact packaged candidate
still requires a fresh operator encounter.

## Rollback

Revert this decision with the shared task-framing primitives, shell hierarchy,
Ingest layout, Settings return controls, generated desktop token changes,
focused tests, and current-candidate captures. Preserve the founder encounter
history and operator configuration; rollback must not erase settings or Ingest
drafts.
