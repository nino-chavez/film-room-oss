# Decision 0016 — make task context native, concise, and skippable

Status: accepted for the post-comparison Film Room UX candidate after direct
native encounters in Film Room, CapCut, DaVinci Resolve, Descript, HeyGen, and
Traktor.

## Context

The exact `4aa74a5` Film Room package exposed substantially more of its visible
workflow through the macOS accessibility tree than CapCut and Traktor. The
native tree contained the workflow, current task, source fields, analysis
stages, ownership copy, and Activity state. Its keyboard order also followed
the rendered navigation and Ingest form.

The encounter still exposed three avoidable ambiguities:

- CSS-generated step numbers collapsed into native names such as `01Ingest`;
- the native folder picker was announced as `Camera-card folder`, not as the
  action **Choose camera-card folder**; and
- a keyboard operator had to traverse every persistent destination before
  reaching the current job.

The wider comparison also reinforced that small status labels can make a dense
workspace faster to scan when their meaning remains textual and stable.

## Decision

1. Every primary app and setup surface starts with a focus-visible skip link to
   the current job or setup choices.
2. Workflow controls keep concise native names despite visual step numbers and
   expose their controlled task region.
3. Each task region is programmatically named by its visible job heading.
4. Every native picker names the action and the exact source or destination it
   chooses.
5. Existing consequence copy becomes a compact textual context pill plus its
   fuller explanation: Local only, Reference view, You decide, Local output,
   Editable handoff, Durable history, or Local settings.
6. The pills do not represent automated readiness or success. They state
   ownership and authority and remain meaningful without color.
7. This tranche does not add a global assistant, new workflow destination,
   source mutation, output behavior, or Blueprint semantic claim.

## Evidence boundary

Automated evidence must prove:

- skip links are the first keyboard targets, become visible on focus, and move
  focus to the current workspace;
- each workflow control has a concise accessible name, `aria-controls`, and a
  matching labelled region;
- destination changes focus the new job heading;
- every native picker has an action-specific accessible name;
- context pills render at wide and minimum supported layouts without horizontal
  overflow;
- the staged native tree has no unnamed visible controls; and
- existing launch, first-run, recovery, rendered-data, release-profile, and
  visual-system contracts remain green.

The automated browser tree and native inspection narrow the accessibility gate.
They do not replace a fresh VoiceOver and actual 200 percent zoom observation
against the exact rebuilt package.

## Rollback

Revert this decision with the shared skip-link/context primitives, app/setup
markup, focused semantic tests, and any recaptured current-candidate images.
Preserve the live comparison evidence and all prior product/founder history.
