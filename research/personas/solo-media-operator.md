# Persona — solo media operator (the pilot, observed not invented)

**Slug**: `solo-media-operator` · matches `blueprint.yml pilot_profile.slug`.
**Grounding**: `research/current-state/operator-intent.md` (verbatim initiating statement), `docs/content/tool-ux-design.md` § Session modes (M1–M5, each with observed evidence), `blueprint.yml pilot_profile`. This file consolidates those sources into the canonical Stage-1 persona leg; it introduces no new claims.

## Who

Nino Chavez — solo sports-media producer; shoots volleyball as a subcontractor for 630 Volleyball. Owns the footage, owns the hardware, owns the deliverable obligations (highlight reels, content assets, online copy). Not a coach, not a club admin, not a parent. Technical enough to run a terminal, but the tool exists so the work *stops* living in the terminal.

**Pain (verbatim shape)**: owned volleyball footage sits unanalyzed because Hudl/BallerTV-class tooling is team-priced, hosted, and platform-locked — so reels, content assets, and copy get made by hand or not at all.

## Jobs to be done

The five session modes in `tool-ux-design.md` are this persona's observed jobs — from real usage of the running tool, not invented. Surfaces name the app's destinations (Library / Review / Deliver / Jobs + rally QA).

jtbd:
  - id: J1-ingest-health
    surface: jobs
    job: "New event in — is it processed? did anything break?"
    time_budget: "minutes after a shoot; zero terminal round-trips in the target state"
    acceptance: "A fresh event dir lands queue-ready from one command (F1, proven on event-03); any running pipeline job is discoverable in ≤1 click with live progress and failures surfaced in-app (F6/U5)"
  - id: J2-review
    surface: review
    job: "Decide the corpus fast, with reasons — pick/reject/trim with a rationale on every decision"
    time_budget: "one sitting per event; baseline 1–2h per ~113 clips (pass 1), tracked to shrink"
    acceptance: "234-clip pass completes keyboard-only in one sitting; decisions land append-only with rationale coverage ≥ pass 1 (F2)"
  - id: J3-deliver
    surface: deliver
    job: "Make outputs from what I decided — reels, destination cuts, branded deliverables"
    time_budget: "minutes from decided corpus to previewed manifest; render time visible, never mystery (18.5-min unscoped-render confusion is the negative baseline)"
    acceptance: "No render without a previewed manifest; every artifact listed with provenance sidecars (F5, R1–R7 in output-layer-design.md)"
  - id: J4-find
    surface: library
    job: "All bounce kills; that one clip from Saturday; everything of team X — across events"
    time_budget: "under 30 seconds per question"
    acceptance: "Faceted grid + free-text search over labels/tags/rationales answers cross-event queries in <30s inside the tool (F4)"
  - id: J5-segmentation-qa
    surface: rally-qa
    job: "Did the segmenter cut the match right? Fix boundaries before they poison downstream"
    time_budget: "minutes per match, as a QA pass — not a peer of Review in the IA"
    acceptance: "Rally candidates reviewable with first-class trim that round-trips (validated in the fact-check pass); QA filed as pipeline QA, not as a top-level destination (tool-ux-design.md structural finding)"
    disposition: "pass-through-unchanged in the 2026-07-21 north-star round (decisions/0008) — the trim round-trip is already validated and no north-star delta touches segmentation"
  - id: J6-day-one
    surface: shell
    job: "Get the tool running on a machine that isn't the origin — install and configure on day one with no engineer in the loop"
    time_budget: "under 20 minutes install-to-first-render; zero engineer interventions (cold walk #1 baseline: 19 min clone-to-pass WITH 3 interventions — python floor, storage identity, ffmpeg capability — every one install-time, none pipeline logic)"
    acceptance: "A signed, notarized app bundle carries its own runtime (python + GPL ffmpeg with libvidstab + torch stack) and boots the console with a fresh DB on first launch; remaining machine-specific facts (storage mount, workbench dest, brand assets) are collected by a first-run surface that probes capability, not presence (research/current-state/portability-audit.md § Encountered evidence). Added 2026-07-21 with the midstream re-declaration (decisions/0007) — the job the operator stated verbatim at the effort's origin: 'a macos desktop app that takes care of all setup and config needed to use the tool on day one.'"

  - id: J7-publish-readiness
    surface: review
    job: "Can this be published — whose footage is it, and what permission do we hold?"
    time_budget: "seconds per clip inside the existing review pass; club-level defaults absorb the common case"
    acceptance: "footage_credit + rights_status captured per clip at review time and stamped into the clip-map export and delivery report; defaults from club profile; no proof attachments or permission workflows (full ledger stays trigger-gated, ADR-0008). Added 2026-07-21 with the north-star adjudication (decisions/0008) — evidence the job exists: the letspepper Clip Desk's fourth question group is 'Can this be published?', re-attested from operator memory per clip (2026-07-21-letspepper-workflow-encounter.md §1 step 7, §5); schema.sql holds zero rights fields (grep-confirmed)."
  - id: J8-backlog-worth
    surface: deliver
    job: "Is this queued item still worth publishing — keep, retire, or rework?"
    time_budget: "one keystroke per lapsed item; queue health visible in passing, never a standing chore"
    acceptance: "Approved deliverables carry a freshness window; lapsed items resurface in console for a one-key keep/retire/rework decision with recorded rationale, append-only like all substrate decisions; queue health appears in the delivery report; never an ML worth-scorer. Added 2026-07-21 (decisions/0008) — evidence: 74 of 82 queued letspepper Reels past-due, all passing every mechanical gate, zero worth judgments (encounter §3); no incumbent models this (the structural-moat finding, swot-synthesis Opportunity 3)."
  - id: J9-renewal-proof
    surface: deliver
    job: "Show the season's value at renewal — what did the club actually get?"
    time_budget: "minutes to generate; every number already in the substrate"
    acceptance: "A season rollup extending pipeline/report.py — events covered, clips reviewed, highlights delivered, median turnaround, queue hygiene, album links — exists before the 630 WTP conversation. Added 2026-07-21 (decisions/0008, graft g2) — evidence: the adjudicated payer model's annual platform fee 'must be earned into existence' (club-pricing-notes.md Finding 6); the substrate already holds every figure, making this the cheapest delta on the board."

## Personas that do not exist (deliberate, not an omission)

Per `blueprint.yml pilot_profile.out_of_scope_pilots` and the PRD non-goals: no coach doing tactical/opponent scouting, no club selling streams to parents, no player building recruiting profiles. These are the audiences the incumbent tools serve — their absence here *is* the whitespace (`research/competitive/2026-07-16-gap-sweep.md`). A second persona (media producers with the same shape) activates only at the second-person product trigger recorded in ADR-0003.
