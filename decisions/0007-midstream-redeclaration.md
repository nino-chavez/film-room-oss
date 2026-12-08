# ADR-0007 — Variant re-declaration: greenfield → midstream for the commercialization effort

**Status:** accepted · 2026-07-21 · operator direction ("skip the WTP conversation, build the standalone app, App Store considered") executed under the repo's own variant taxonomy

## In plain words

**We renamed what kind of work this is: improving a working tool, not building a new one**
The first push built the tool and finished. The work now is different — making it
install and run on someone else's computer. Under our own rules that is a different
kind of project: you diagnose a working product and prescribe fixes, instead of
designing from scratch. We had already been working that way for days, so this
writes it down to match what actually happened rather than pretending we planned it.
It also parks four things we know but have not decided: the club is interested but
has never been asked to pay; a second tool of ours does a similar review step; we
assume the operator owns the footage and have not handled permissions; and one piece
of video software's license blocks the Mac App Store, so version one ships as a
direct download instead.

## Context

The greenfield initiative stamped 2026-07-16 ran its arc: console P0–P6 shipped 2026-07-20, portal deployed, feedback triaged — `blueprint stage status` derives Stage 5–8 substantially green under the greenfield model. The effort now in flight is different work: making a working product installable by a second operator (portability, packaging, distribution). That is prescription-against-a-working-product — the midstream shape by the canonical taxonomy (variant-selection.md § Midstream: "The product exists; only the area the prototype touches gets diagnosed. Scope the diagnose to the prototype's blast radius").

Blueprint says pick the variant before Stage 0 runs. This effort's Stage 0/1 ran anyway — organically, before the re-declaration — which is exactly the "stamp overdue" condition this ADR closes:

- **Stage 0 (Application Legibility):** the golden master (`tests/golden/`, same-outcome contract) plus the running console are the captured current touchpoint.
- **Stage 1 (Targeted Diagnose):** `research/current-state/portability-audit.md` — 17 items / 5 files + plist, scoped precisely to the standalone-app blast radius, with "Encountered evidence — cold walk #1" (issue #1: second-laptop clone-to-pass in 19 min, 3 interventions, every one install-time, none pipeline logic).
- **Stage 2 (Prescription):** the remediation classes (CONFIG/SEAM/PACKAGING/PLATFORM/CUT) existed as audit taxonomy; `prescription.yml` (this commit) formalizes them with evidence and JTBD anchors.
- **Stage 3/4 (Design Principles / Prototype-as-Patch):** ADR-0003's addendum ("one HTML surface, two shells"; view=browser, orchestration=local server) is the inherited design principle; the shell slices (0f2e99f skeleton, 85d2d75 vendored runtime, 9289175 extract sidecar) are the patch-prototype, each gated by the golden check.

## Decision

1. `blueprint.yml` declares `variant: midstream`. The greenfield record is not rewritten — its stage state and artifacts stand as the completed prior arc.
2. `prescription.yml` at the initiative root is the Stage-2 artifact. Items already landed by the strangler slices stay in it with their commits — the record catches up to the encounter rather than pretending it led.
3. The pilot persona gains `J6-day-one` (install on a non-origin machine, no engineer in the loop). Its walkthrough evidence is cold walk #1; its job statement is the operator's own framing at the effort's origin ("a macos desktop app that takes care of all setup and config needed to use the tool on day one"). Prescription items anchor to it via `serves_jtbd`.
4. `methodology_version` bumped 0.6.0 → 0.7.0 via `blueprint upgrade --apply` (gate: non-breaking).

## Inputs recorded, not yet adjudicated

Held here so they stop arriving as unrecorded chat context; each gets adjudicated by its own trigger, not this ADR:

- **Second-person trigger fired** (2026-07-20, `research/current-state/club-one-director-interest.md`): heavy interest, content/social/marketing automation ask. The WTP conversation was deliberately skipped by operator direction — interest ≠ willingness-to-pay; the second persona ("media producers with the same shape", per the personas doc) stays un-instantiated until a pay-ask lands.
- **Clip Desk convergence** (2026-07-21, letspepper `clip-mapper/`): second instance of review→facts→destination-output. Prescription item (deferred, `J3-deliver`): the interchange is the clip-map record format, not a shared UI.
- **Rights/credits gap**: Clip Desk's VERIFY step vs film-room's operator-owns-footage assumption. Deferred with reason in `prescription.yml`; wakes with ADR-0005's consent trigger.
- **Licensing wall** (verified at source 2026-07-21: vid.stab README requires `--enable-gpl`; ffmpeg legal page): GPL build → Mac App Store blocked → v1 is Developer ID + notarized DMG with the GPL ffmpeg as an arms-length exec'd sidecar + source offer; MAS waits on a Vision/VideoToolbox stabilizer swap (deferred prescription item).

## Consequences

- The SEAM-phase surface (first-run doctor/wizard) now builds against a recorded prescription item with a JTBD anchor, closing the "feature-shape decisions arriving ad hoc" pattern this stamp was overdue for.
- The midstream reviewer gates (`prescription-evidence-reviewer`, `prescription-jtbd-traceability-reviewer`) become the standing check on this file — run them before Stage 3 work continues.
- ADR-0006's portal disposition question is unaffected; the actor-output migration pair (`portal_type` + `migration: actor-output`) carries unchanged.
