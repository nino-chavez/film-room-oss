# Film Room visual and interaction system audit

Status: visual foundation, source remediation, and exact-stage core plus
dynamic-state matrices and signed-package machine gates complete; assistive,
clean-install, founder, and context-cold operator evidence remain before the
second-operator receipt
Owner: primary product/release agent with operator review
Release effect: all P0 and P1 findings block the assisted design-partner beta

## Reader contract

- **Reader:** a solo sports-media operator who knows camera files and creative
  tools but has never seen Film Room.
- **Job:** move an event from a camera-card folder to reviewed local deliverables
  and an editor handoff without learning the implementation.
- **Assumed knowledge:** folders, video playback, picks/rejects, and event delivery.
  Do not assume Film Room’s internal experiments, codes, model names, or history.
- **Plainness:** practitioner.
- **Precision locks:** Ingest → Review → Publish → Handoff; Keep, Highlight, and
  Reject; local-first storage; no automatic uploads or posting; operator decisions
  remain authoritative.
- **Copy sources:** `pipeline/setup.html`, `pipeline/app.html`, `pipeline/help.html`,
  and user-facing responses assembled by `pipeline/serve.py` and `pipeline/jobs.py`.

## Audit outcome

Produce a coherent Film Room visual and interaction grammar, then prove every
release surface and important state uses it. The audit must answer three separate
questions:

1. **Comprehension:** can the operator identify the current job, primary action,
   consequence, progress, and recovery without remembering another screen?
2. **Interaction:** are controls, keyboard behavior, state transitions, feedback,
   and failure recovery predictable across the product?
3. **Visual system:** do typography, color, spacing, density, components, layout,
   iconography, and motion create consistent hierarchy and trust?

This is not a request to make every screen prettier. A visual change is valuable
when it improves understanding, accuracy, speed, accessibility, or confidence.

## Required surface and state inventory

Capture and inspect each row at the primary 1440×900 app window and at the minimum
supported usable window established by the audit. Add any state discovered during
the walk; this table is a floor, not a ceiling.

| Surface | States that must be audited |
|---|---|
| First-run setup | fresh, health checks loading, warning/failure, saved, optional brand skipped |
| Sample activation | available, installing, unavailable, sample guide, first decision saved |
| Ingest | empty, valid input, invalid path, running each stage, interrupted, failed, resumed, done |
| Review | empty, triage, curate, focused card, playing, decided, rationale edit, undo/revisit |
| Library | empty, populated, filtered, no results, broken poster, large collection |
| Publish | no event, undecided work, missing prerequisite, ready, running, failed, done, artifact available |
| Handoff | no keeps, stale, rebuilding, current, missing source, export available |
| Activity | no jobs, queued, running, partial, failed, orphaned, cancelled, done, log open, rerun |
| Settings and Help | first visit, return visit, changed path, capability warning, data export |
| App shell | launch, server startup delay, unsupported/fatal runtime failure, window resize |

## Audit dimensions

For every captured state, record:

- Entry cue: how the operator knows where they are and why they arrived.
- Primary action: the one action or intentional fork that should dominate.
- Hierarchy: what is read first, second, and only on demand.
- Vocabulary: whether every label is self-evident or explained within one gesture.
- Consequence: what changes in files, decisions, or product state.
- Feedback: immediate save/action acknowledgement and durable status.
- Progress: what is running, how long it may take, and whether it can be left alone.
- Recovery: cause, operator-owned fix, retry/resume path, and preserved work.
- Control behavior: hover, focus, pressed, selected, disabled, loading, and error.
- Accessibility: keyboard order, visible focus, semantics, target size, contrast,
  non-color status cues, reduced motion, and readable zoom.
- Layout: alignment, density, scan path, truncation, overflow, media proportions,
  and behavior at both audited window sizes.
- Trust: no ambiguous deletion, upload, posting, or authority claim.

## Visual-system deliverables

| Deliverable | Canonical path | Required contents |
|---|---|---|
| Current-state screenshot catalog | generated on demand by `tests/run_*_visual.py`; output is gitignored | Every surface/state above, named by journey, state, and viewport. The committed catalog and its `manifest.yml` were retired by [Decision 0069](../../decisions/0069-retire-the-hash-bound-visual-evidence-bundle.md) — captures are reviewed by a person, not hash-bound |
| Findings ledger | `docs/launch/visual-system-findings.md` | One observable failure per item with evidence, severity, affected journey, owner, status, and acceptance condition |
| Film Room design-system reference | `docs/design-system/film-room.md` | Approved type, color, spacing, elevation/borders, layout, density, icon, motion, and language rules |
| Look-and-feel closure matrix | `docs/design-system/look-and-feel-closure.md` | Exact implementation, verification, human-gate, defer, and comparable-product status for every visual dimension |
| Component/state catalog | `docs/design-system/component-state-catalog.md` | Every production component and its interaction, loading, empty, error, disabled, and success states |
| Interaction contract | `docs/design-system/interaction-contract.md` | Keyboard model, focus restoration, async feedback, cancel/rerun/resume behavior, confirmation rules, and navigation persistence |
| Regression checks | `tests/test_visual_system.py` | Deterministic capture and mechanical assertions for states seedable without private footage |
| Audit receipts | `docs/launch/receipts/visual-system/` | Comparison decisions, check results, and the observed cold-operator receipt |

These paths are contracts, not placeholders to satisfy by existence. The
`visual-system` gate must validate their content, currentness, and recorded result.

The audit may consolidate CSS and HTML into shared tokens and primitives. It must
not introduce React, a component framework, or a large design-system dependency
unless the findings prove the current implementation prevents consistency or testability.

## Severity and release policy

| Severity | Definition | Release effect |
|---|---|---|
| P0 | A primary journey is blocked, data/file consequences are misleading, a destructive or publishing action is ambiguous, or the interface becomes unusable at the supported window | Blocks any external build candidate |
| P1 | Likely operator error or abandonment: unclear hierarchy, inconsistent control behavior, keyboard/accessibility blocker, missing progress/recovery, unreadable contrast, or clipped primary action | Blocks assisted design-partner beta |
| P2 | Systemic inconsistency or avoidable friction that does not prevent task completion | Must be planned before invitation beta; may be explicitly deferred from assisted beta |
| P3 | Cosmetic preference without demonstrated comprehension, speed, accessibility, or trust impact | Does not block; retain only if it supports the intended look and feel |

“Looks dated” is not a finding by itself. Name the effect on hierarchy, legibility,
trust, product positioning, or operator performance.

## Execution sequence

1. **Inventory:** seed deterministic release-profile states and capture the actual
   rendered app, not source screenshots or the founder pilot surface.
2. **Journey walk:** inspect the primary path and recovery branches in encounter
   order. Record questions the UI forces the operator to hold in memory.
3. **Comparable pass:** compare workflow grammar—not feature volume—with Lightroom,
   Premiere, Resolve, CapCut, Serato, djay, and Traktor. Record adopt/adapt/reject.
   Initial evidence and decisions are recorded in `comparable-workflow-audit.md`.
4. **System definition:** derive tokens, components, layouts, language, and
   interaction rules from the product job and findings.
5. **Repair:** fix P0/P1 findings in journey order. Address information architecture
   and behavior before visual polish.
6. **Regression:** recapture the matrix, run contrast/keyboard/layout checks, and
   prove fixed states remain fixed.
7. **Human validation:** run the cold-install receipt. A coaching intervention or
   unrecognized primary action reopens the corresponding audit finding.

## Mechanical acceptance

`scripts/release-check.sh visual-system` no longer enforces the capture criteria below —
[Decision 0069](../../decisions/0069-retire-the-hash-bound-visual-evidence-bundle.md)
retired the hash-bound bundle it compared against. The list is kept as the standard a
human review should meet, and as the specification any future perceptual gate would
implement. It is a checklist now, not a gate:

- every required surface/state has a current release-profile capture;
- the findings ledger has no open P0 or P1 items;
- the component catalog covers every production control class;
- critical paths work by keyboard with visible focus and sensible restoration;
- status is never communicated by color alone;
- normal text meets WCAG AA contrast and primary controls remain readable at zoom;
- both audited window sizes have no clipped primary action or unintended overflow;
- loading, empty, failure, resume, and success are distinct and understandable;
- destructive, upload, posting, and file-location consequences are explicit;
- the encounter audit and browser regression checks pass; and
- the operator receipt records no visual/interaction coaching intervention.

When implemented, the gate must verify the manifest and ledger mechanically,
run `tests/test_visual_system.py`, and reject stale baselines whose recorded app
revision differs from the release candidate. Human receipt fields remain observed
evidence; they must never be manufactured from the automated checks.

## Explicit non-goals

- A framework migration.
- A public marketing-site visual identity project.
- A logo or brand campaign disconnected from the operator workflow.
- Matching the density or feature count of professional NLEs and DJ software.
- Treating a static style guide as proof that the running app is coherent.
