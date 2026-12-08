# Film Room UX audit and redesign north star

Status: core redesign, look-and-feel source closure, exact-stage dynamic matrix,
and signed/notarized candidate complete; assistive, clean-install, founder, and
cold-human gates remain
Audit date: 2026-07-23
Product boundary: branch from `a3706472`; Blueprint semantics and receipts are
frozen and are not evidence for this redesign candidate

## North star

A solo sports-media operator can open Film Room, understand the current job,
complete one real event, recover from interruption, and hand work to an editor
without terminal knowledge or coaching. At every step the interface answers:

1. Where am I in the event workflow?
2. What is the one job on this screen?
3. What will Film Room read, create, reference, or change?
4. What is happening now, what has been preserved, and what should I do next?
5. Which decisions remain mine?

Film Room should feel like a focused assistant editor: it performs preparation,
keeps progress durable, explains its plan, and returns editable/operator-owned
work. It must not feel like a developer console or an autonomous black box.

## Evidence considered

- the D-series visual findings, interaction contract, component catalog, and
  deterministic screenshots;
- the Lightroom, Premiere, Resolve, CapCut, Serato, djay, and Traktor workflow
  comparison;
- four exact native founder encounters covering first-run footage entry,
  default routing, native folder selection, missing operator configuration,
  and the successful-but-invisible Settings return;
- the exact `5496edd` screenshots and the maintained 1440×900 / 800×600 matrix;
- the [Wideframe live benchmark](wideframe-live-benchmark.md); and
- the [CapCut, DaVinci Resolve, Descript, HeyGen, and Traktor live
  benchmarks](comparable-live-benchmarks.md).

Wideframe is competitive evidence for the emerging agentic model, not proof of
its in-app interaction quality. Its useful product grammar is:

- describe the outcome instead of wiring every mechanical step;
- expose the real-footage scope;
- make preparation the agent's job and creative judgment the human's job; and
- return an editable project rather than a flattened opaque result.

Film Room adopts the authority model and rejects the unsupported leap to an
open-ended prompt as the primary first-event interface.

## Prioritized findings

| ID | Severity | Finding | Evidence | Candidate response |
|---|---|---|---|---|
| UX-001 | P1 | Settings recovery had no visible route back to the preserved event. | Exact `5496edd` founder encounter; keyboard Back worked only after coaching/discovery. | Persistent header return plus adjacent post-save **Return to event** action with focus. |
| UX-002 | P1 | `Saved. Choose your first move below.` referenced controls above and outside the current viewport. | Exact native screenshot after a successful deep-page save. | Success copy names the adjacent action and no off-screen control. |
| UX-003 | P1 | The shell gave workflow stages and utilities nearly equal visual weight. | Current app screenshots at both supported sizes. | Group numbered workflow destinations; separate Library/Settings/Help. |
| UX-004 | P1 | The current job was embedded in a low-contrast note rather than a page heading. | Ingest, Library, Publish, and Handoff captures. | Task header on every primary surface with job, consequence, and authority. |
| UX-005 | P1 | Ingest presented source identity, Analyze, progress explanation, and prior events as one flat band. | Empty and founder Ingest captures. | Event work card, primary Analyze action, separate analysis-plan card, explicit ready-event section. |
| UX-006 | P1 | Practice-library presence was mistaken for real-footage readiness. | Third founder failure. | Closed in Decision 0014; redesign keeps setup state and practice state visually distinct. |
| UX-007 | P1 | The long Settings page placed first moves above the form and save result below it, breaking spatial continuity. | Setup baseline and exact founder encounter. | Recovery-specific context, sticky top return, adjacent success action, 720px viewport test. |
| UX-008 | P1 | Small dim text and low-contrast boundaries made operational hierarchy hard to scan. | Existing screenshots and token inspection. | Larger five-step type scale, brighter secondary text, clearer boundaries and focus offset. |
| UX-009 | P2 | Large empty canvas areas did not reinforce the next event action. | Review and Ingest wide captures. | Constrain task framing and use job-specific workspace grids; media still receives dominant space in Review. |
| UX-010 | P1 | Progress could be technically present without explaining current work, preserved stages, or next action. | Comparable preparation flows and existing Ingest stage cards. | Name the analysis plan and resumability; retain durable Activity state. Timed native evidence remains open. |
| UX-011 | P1 | Founder failures revealed functional fixes one at a time because the first-event journey lacked an explicit end-to-end receipt. | Four sequential exact encounters. | Candidate gate requires one uninterrupted native launch → folder → setup if needed → Analyze → Review → export observation. |
| UX-012 | P2 | The app has no bounded intent brief for future agentic assembly. | Wideframe benchmark. | Plan later: event/output brief with visible proposed scope and approval. Do not add before the real-event core is stable. |
| UX-013 | P1 | A custom desktop surface can appear clear while its jobs and controls are absent or meaningless in the native accessibility tree. | CapCut and Traktor live encounters; contrast with Resolve and Descript. | Native semantic-name, keyboard, focus, zoom, and selected-state evidence is required for every redesigned component. |
| UX-014 | P1 | Consequential source or output mismatches do not yet have a common decision pattern. | Resolve's explicit frame-rate mismatch choice; current Film Room source/output copy audit. | Conflict state names the mismatch, alternatives, preserved work, and downstream consequence before continuing. |
| UX-015 | P2 | One fixed control density cannot serve empty, preparing, deciding, recovering, and delivering jobs. | Resolve task pages, Traktor layouts, and HeyGen creation modes. | Keep the workflow spine stable while changing valid controls and guidance by job state. |
| UX-016 | P2 | A persistent AI panel can compete with the primary job before useful context exists. | Descript empty-project encounter. | No global agent panel; bounded event brief appears only after valid source selection and yields to the active job. |
| UX-017 | P2 | Setup and learning are more legible when prerequisites and unlock conditions are visible beside the next action. | HeyGen dependency sequence; Traktor's help-only setup routes. | Add adjacent prerequisites and a resumable practice path; keep full Help as a secondary route. |

## Redesign rules

- Task hierarchy precedes decoration.
- One primary action belongs to one current job.
- Recovery actions stay adjacent to the status they resolve.
- Navigation preserves operator input and makes return paths visible.
- Dense controls appear only after the relevant media or event exists.
- Agentic work shows scope, plan, progress, result, and approval.
- The product uses real footage locally and returns inspectable artifacts.
- Human observation, not automated screenshots, closes comprehension findings.

## Direct-install comparison status

1. **Wideframe:** synthetic task completed. Plan enforcement, temp-file
   lifecycle, and editor handoff remain open.
2. **CapCut Desktop:** synthetic clip imported locally. Timeline completion and
   local export remain open.
3. **DaVinci Resolve:** synthetic clip imported and appended to a six-second
   local timeline. Deliver-queue observation remains open.
4. **Descript Desktop:** empty project and assistant architecture inspected.
   Synthetic upload, transcription, revision, and export remain unapproved.
5. **HeyGen:** Home, Video agent, and Scene by scene inspected read-only. No
   generation or credits used.
6. **Traktor:** workspace, guidance routes, and layout names inspected read-only.
   No collection, playback, or layout change was made.

No comparison app received private founder footage. See the live benchmark
documents for exact state left in each product and the authority boundary for
any next encounter.

## Open human gates

- one uninterrupted real-event founder workflow;
- VoiceOver and high-contrast perception;
- cold second operator comprehension;
- clean-account install and first launch of the signed/notarized DMG;
- monitored support owner and schedule.

## Closure index

All visual-foundation dimensions (color, fonts/type, spacing, layout, density,
components, motion, iconography, native chrome, responsive behavior, and
accessibility appearance) plus every comparable-product disposition are
classified in
[`../design-system/look-and-feel-closure.md`](../design-system/look-and-feel-closure.md).
That matrix also distinguishes the implemented UX-001–011/013/015–017 work from
the deliberately deferred UX-012 bounded agent brief and UX-014 mismatch
decision pattern. Missing native or human evidence is not presented as a
missing undocumented design task.
