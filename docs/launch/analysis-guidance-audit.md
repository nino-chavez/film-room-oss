# Analysis-guidance and editorial-affordance audit

Status: historical source-remediation audit. 2026-09-25: Decision 0070 retired
the analysis, ordering, signal, and hint mechanisms assessed here. The findings
remain evidence of the earlier candidate; they do not describe current behavior.

Audit date: 2026-07-23

## North-star comprehension

A cold operator should be able to answer four questions from the interface
without opening implementation documentation:

1. **What goes in?** One named event from a camera-card folder.
2. **What does Film Room do?** It creates review media, measures visible
   signals, orders clips within the event, and may add unconfirmed hints.
3. **What do I do?** Play clips in context and decide Keep, Highlight, or Reject.
4. **What comes out?** Saved decisions drive local deliverables and an organized
   editor handoff.

## Findings and remediation

| ID | Surface | Prior comprehension gap | Implemented affordance | Verification |
|---|---|---|---|---|
| AG-001 | Setup | “Prepares footage” did not explain the useful work or why the sample mattered. | Names review copies, thumbnails, signals, queue order, and the sample's analysis-to-decision lesson. | Source contract + staged first-run encounter. |
| AG-002 | Ingest hierarchy | Source, stages, and result were adjacent but did not read as input, first pass, and output. | Adds visible Input, Film Room's first pass, and Output labels inside the existing two-card layout. | 1440×900 and 800×600 captures with no clipped action. |
| AG-003 | Ingest progress | Features, scoring, catalog, thumbs, and detector tags were implementation language. | Operator labels describe Review copies, Visual scan, Queue order, Library, Thumbnails, and Action hints; backend keys remain unchanged. | Dynamic queued/running/interrupted/done state matrix. |
| AG-004 | Ingest completion | “Reload once” described a mechanism rather than the next job. | Completion says the review queue is ready and presents Open Review or Load review queue beside the state. | Pointer, keyboard, focus, event-scope, and draft-preservation checks. |
| AG-005 | Review entry | The page stated that Film Room orders and the user decides, but the layout did not show how to use the order. | A compact three-part path connects queue → footage/context → saved editorial call. | Populated Review at both supported sizes and 200 percent proxy. |
| AG-006 | Review controls | Strongest, beauty, and arm language implied an editorial quality judgment and exposed model internals. | Sorts and card evidence use analysis order, visual signal, and story signal with explicit non-verdict tooltips. | Source contract + rendered interaction assertions. |
| AG-007 | Help/trust | Proxies and ranker language did not explain measured signals or model limits. | Help and Release Information name outputs, signals, unconfirmed hints, and the no-identity/no-outcome boundary. | Document render and copy audit. |
| AG-008 | Downstream continuity | Publish and Handoff could appear to start a separate job. | Review states that the saved decision becomes the source for both; existing task headers name local output and editable handoff. | Cross-destination browser walk. |

## Look-and-feel effect

This remediation uses the existing audited Cutting Room design system. It adds
no palette, typeface, spacing scale, radius, icon system, or native-chrome
variant. The new hierarchy uses existing semantic colors, type roles, borders,
cards, task headers, state banners, focus treatment, responsive breakpoints,
and reduced-motion behavior.

The design change is structural:

- explicit hierarchy replaces extra prose;
- adjacent next actions replace mechanism instructions;
- signal names replace model-internal labels;
- the analysis/decision boundary is repeated at the moment it matters; and
- compact responsive groups preserve the current task at the supported minimum
  window instead of adding a permanent assistant panel.

## Comparable-product implications

- **Lightroom / Premiere / Resolve:** retain stable job destinations, persistent
  event context, and explicit ingest/output structure; do not import NLE-scale
  panel density.
- **CapCut / Descript / HeyGen:** retain direct first actions and progressive
  disclosure; do not make effects, generation, or credits the product frame.
- **Traktor / Serato / djay:** retain durable preparation/progress and a stable
  performance map; do not import deck or hardware configuration metaphors.
- **Wideframe:** adopt delegated, verifiable preparation followed by human
  review; do not add an unbounded chat box or imply autonomous taste.

## Open human evidence

- Can a new content creator explain the analysis inputs, outputs, and limits
  after one uncoached pass?
- Do they interpret analysis order as optional help rather than a quality grade?
- Do they reach Review from a completed event without coaching?
- Do VoiceOver and actual native zoom preserve the same mental model?

These are assisted-beta observation questions, not claims closed by source.
