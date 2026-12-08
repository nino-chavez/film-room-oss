# North-star candidate A — The Whole-Workflow Studio

**Date:** 2026-07-21. **Stance assigned:** film-room absorbs the workflow around its current
pipeline — editorial roles, edit planning, rights/credits, queue worth-judgment, publish
governance — so that one local app owns the path from event card dump to ready-to-post package.
This document argues the stance honestly: what it wins, what it costs, and what evidence would
kill it. It is one of several competing candidates authored independently for comparison.

**Base paths:** film-room repo = `/Users/operator/Workspace/dev/wip/film-room-wt-golden/`;
letspepper encounter = `/Users/operator/Workspace/dev/apps/letspepper/creative/`. "Verified" below
means the cited research file was read in this session; claims inside those files carry the
verification labels those files assigned.

---

## Thesis

Film-room becomes the single local app a solo sports-media operator opens after a shoot and does
not leave until every deliverable is a ready-to-post package — clip, caption draft, credits,
rights record, and a queue slot with a freshness judgment attached. The evidence for this shape
is that a real operator, running a real event with film-room available, hand-built the missing
workflow layer anyway — a duplicate 138-clip review desk, a hand-authored editorial role map, a
rights-fields spreadsheet, and a publish queue that accumulated 74 past-due items nobody judged
(`research/current-state/2026-07-21-letspepper-workflow-encounter.md` §3, §5). The studio bet is
that the labor lives in the workflow, not the detection, and that hosting every judgment in one
substrate — not automating those judgments — is the product.

---

## The operator's year with this product

Concrete walkthrough: a solo media operator (the pilot persona,
`research/personas/solo-media-operator.md`) contracted by one club, one season, using the
studio-shape app. Volumes extrapolated from the two real events in evidence (event-03
234-clip review pass; Event One 138 clips / 19.58 GiB).

**August — install and club setup.** DMG download, first-run wizard (already shipped;
`prescription.yml` vendored-runtime items, per swot-synthesis Strength 2). New in the studio
shape: a one-time club profile that now includes the rights defaults — footage credit line,
photographer roster with handles, sponsor obligations, allowed channels. Entered once, applied
to every event all year. Today this lives in the operator's memory and gets re-asserted per clip
(`2026-07-21-letspepper-workflow-encounter.md` §2, rights row: "a required *field*, not a
required *proof*" — and the field is re-filled by hand every time).

**September — first tournament.** Card dump, one-command ingest, detector pass, keyboard review
— all as today (coverage map, Ingest/Analyze/Review rows: shipped). New: during review, one
extra keystroke family assigns an editorial role — the vocabulary the Event One run invented by
hand: `fast-open`, `support`, `hero-rally`, `character-beat`, `hero-save`, `serve-build`
(`2026-07-21-letspepper-workflow-encounter.md` §4, `suggestedRole`, verified against
`review-seed.json` in that session). Role assignment is operator judgment, recorded — not ML;
the ranker experiment already proved ML ordering is a coin flip (AUC 0.546/0.552,
`docs/content/output-layer-design.md` via coverage map "Editorial planning" row).

**Same week — plan and render.** The Plan page groups picks by role and offers recipes distilled
from the encounter's five hand-scripted example edits: cold-open on action, selective 25% speed
window around the contact, reaction finish, graphics as punctuation on cuts and dead balls only
(`EDITORIAL-STARTERS.md` per encounter §1 item 5). A recipe compiles to the existing ffmpeg
chain (stabilize → speed ramp → fade → brand → caption-safe zones) — an extension of the shipped
render ladder (coverage map, Render row), not a timeline editor. Twelve reels render this way.
Three hero edits that need hand craft export as a clip-map + FCPXML/EDL kit — the already-
prescribed interchange export (`prescription.yml` "Clip-map interchange export", impact medium,
not deferred) — and come back from CapCut or Resolve as finished files the substrate re-attaches
to the event. The studio owns the common case; the hand edit is a first-class exit, not a leak.

**Delivery.** Each deliverable leaves the app as a package: rendered video, caption draft
(≤5 hashtags per the Mosseri-sourced default,
`research/platform-publishing/2026-07-21-platform-policy-refresh.md` item 1), credits pulled
from the rights ledger, and a queue entry with a posting window. Nothing posts. The operator
posts by hand, per ADR-0005, and marks the entry posted.

**October–February — the part today's tools all skip.** The queue ages. When an entry's posting
window lapses, the app resurfaces it with one question: still worth posting? Keep, reschedule,
or archive-with-reason — an append-only judgment, same shape as the review substrate. This is
the direct answer to the 74 past-due reels that passed every mechanical gate and sat unjudged
for months (`2026-07-21-letspepper-workflow-encounter.md` §3, count computed in-session from
queue JSON, not taken from any doc). Mid-season, a platform-policy freshness nudge fires: the
caption defaults carry a snapshot date, and past a threshold the app says "this guidance is N
months old — re-check" (closes swot-synthesis Weakness 8's silent-decay gap with a reminder, not
an auto-updater).

**March — second club.** The club profile is the unit of onboarding: new rights defaults, new
brand kit, same app, same substrate discipline. The delivery report (`pipeline/report.py`,
shipped) plus a season-level roll-up — events covered, turnaround, queue hygiene — is the
renewal artifact for club #1 and the reference story for club #2 (swot-synthesis Opportunity 5).

**What the operator never did all year:** rebuild a review tool in a browser, hand-author a role
map in markdown, re-derive credit lines from memory, or discover a stale queue by accident. Every
one of those is a labor sink the Event One run actually paid
(`2026-07-21-letspepper-workflow-encounter.md` §3, §5).

---

## Feature-set deltas vs today

Baseline: the coverage map (`research/current-state/2026-07-21-film-room-coverage-map.md`) —
shipped: ingest, analyze, review, render, captions, reporting, archive; partial: manual-edit
handoff, platform strategy; prescribed-deferred: rights; absent-unexamined: editorial planning,
publish-queue governance.

1. **Editorial role taxonomy in the substrate.** Per-pick role field using the encounter's
   proven vocabulary (`suggestedRole` set, encounter §4), assigned by the operator at review
   time, append-only like all decisions. **NEW JTBD — J7 plan-the-cut.** Evidence: the whole
   planning layer was hand-authored per event (`EDITORIAL-STARTERS.md`), and the coverage map
   flags editorial planning absent-unexamined; a real editor invented and used this exact
   taxonomy on a real event.

2. **Recipe-driven edit plans and extended renders.** Plan page: group picks by role, apply a
   named recipe (cold-open, speed-window, reaction-finish, overlay-on-cuts-only), compile to the
   existing ffmpeg chain. Explicitly NOT a timeline editor and NOT ML sequencing — ordering
   within a recipe is operator drag-or-accept, honoring the AUC 0.546/0.552 negative result.
   Maps to **J7** and **J3 deliver**. Evidence: five fully-scripted example edits existed as
   prose because no tool held them (encounter §1 item 5).

3. **Rights/credits ledger, undeferred, wired as a gate.** Per-source-clip footage ownership,
   photographer credit, permission status, sponsor obligations; club-level defaults; a
   deliverable is not "ready" until its rights record is complete. Un-defers the existing
   `prescription.yml` item ("Rights/credits layer", currently `deferred: true`;
   `grep -in "rights|credit|license" pipeline/schema.sql` returned zero matches per coverage
   map). **NEW JTBD — J8 prove-it-can-ship.** Evidence: Clip Desk's fourth question group is
   literally "Can this be published?" (encounter §1 item 7), and credit verification is pure
   operator memory today (swot-synthesis Weakness 2). The trigger the deferral waited on has
   arguably fired: the encounter is a real operator paying the gap on a real event, not a
   hypothetical second persona.

4. **Publish queue with worth-judgment.** Queue entries carry posting windows; lapsed entries
   resurface for an explicit keep/reschedule/archive decision with recorded rationale; queue
   health (pending, past-due, judged) is visible on the console and in the delivery report.
   **NEW JTBD — J9 keep-the-queue-honest.** Evidence: 74 of 82 queued reels past-due, all
   passing mechanical gates, zero worth judgments (encounter §3); coverage map flags this
   absent-unexamined; no incumbent models it (creator-editor-lane §3) and cloud clippers'
   engagement-volume business model works against building it (swot-synthesis Opportunity 3) —
   this is the structural-moat feature of the studio.

5. **Copy/brand gate on caption drafts.** Blocked-phrase lint plus an approved/draft status per
   caption, seeded from the encounter's copy-audit learnings (regex-linted hard blocks; human
   judgments hard-coded once discovered — encounter §2 copy-gate row, §5). Maps to **J3** and
   **J9**. Cheap: the letspepper `lint-copy.mjs` shape is ~80 lines of deterministic checks.

6. **Clip-map interchange + editor-kit export (FCPXML/EDL, vendor-agnostic).** Already
   prescribed (`prescription.yml`, impact medium, not deferred); in the studio shape it is
   re-framed from "handoff feature" to "the sanctioned exit for the hand-edit minority," with
   finished externals re-attached to the event. Vendor-agnostic per the CapCut regulatory
   exposure (creator-editor-lane, ownership paragraph — secondary-sourced, flagged unverified-
   primary there). Maps to **J3** and repairs **J2**'s value leak (the duplicate 138-clip review
   pass, swot-synthesis Weakness 4).

7. **Platform-policy freshness ledger.** Store the existing platform research as dated
   snapshots with a re-check threshold; surface staleness in the console; never auto-update
   claims. Maps to **J9** (governance of what ships and how). Evidence: one claim found nearly
   two years stale on the 2026-07-21 refresh; no re-check mechanism exists (swot-synthesis
   Weakness 8).

8. **Season/club roll-up reporting.** Extend `pipeline/report.py` per-event reports with a
   club-level view: events, turnaround, queue hygiene, coverage balance. Maps to **J3** and the
   renewal motion (Opportunity 5). Smallest delta; listed because the studio's commercial story
   ("one app owned the whole year") needs an artifact that shows it.

Deliberately absent from the delta list: a timeline editor (competes with CapCut where CapCut is
strongest — see steel-man), auto-posting (ADR-0005), ML sequencing (measured coin flip), and
sport-model fine-tuning (real, but it belongs to a different candidate's center of gravity; here
it stays the Frigate+-style paid layer noted under Monetization).

## Existing-JTBD coverage check

J1 ingest-health, J2 review, J4 find, J5 segmentation-qa, J6 day-one-install: unchanged by this
candidate; deltas 1–8 build on them. J2 and J3 are directly extended as noted above. The three
new JTBD (J7 plan-the-cut, J8 prove-it-can-ship, J9 keep-the-queue-honest) each rest on
encounter evidence, not persona speculation — the strongest available grade per the
swot-synthesis ranking rule (encounter > in-repo > vendor > secondary).

---

## PRD/BRD deltas

- **PRD (`docs/content/product-requirements.md`)**: adds J7/J8/J9 with their encounter
  citations. The definition of a deliverable changes from "rendered, gated output" to
  "ready-to-post package" — video + caption draft + credits + rights record + queue slot. That
  redefinition is the single most load-bearing document change in this candidate: it moves the
  finish line from "cleared to leave the machine" to "judged worth shipping, with provenance."
- **`docs/content/output-layer-design.md`**: the "Explicitly not building" sequencing entry gets
  split, not deleted. ML ranking stays not-built (the AUC result stands). Operator-assigned
  roles and recipe compilation are new scope, distinguished explicitly from the rejected ranking
  approach — the coverage map itself notes these are different questions ("that's about *which
  clips*, not *what order/role*").
- **`prescription.yml`**: rights layer flips `deferred: true` → active, citing the encounter as
  the fired trigger; new items for role taxonomy, recipe renders, queue governance, copy gate,
  policy-freshness ledger. The clip-map interchange item stands unchanged (already correct).
- **BRD/commercial commitments**: the pitch changes from "sports-native local pipeline" to "the
  whole workflow in one local app" — which commits marketing to demonstrating roles, rights, and
  queue on demo day, not just detection. It also commits the Club One package to including queue and
  rights governance as named line items (they justify the flat annual fee — see Monetization).
- **Golden harness (`tests/golden/`)**: contract surface grows — recipe renders and package
  exports need baselines, and the known brand-asset seam gap (swot-synthesis Weakness 7) must be
  resolved before the render chain grows more configurable, or the silent-break class it caught
  once recurs at larger scale.

---

## ADR impacts

- **ADR-0001 (solo-first, local-first) — stands, strengthened.** Every studio feature is more
  substrate, more local judgment, zero hosting. No multi-tenancy is introduced; a second club is
  a profile, not a tenant.
- **ADR-0002 (detectors never identify players) — stands untouched.** Roles describe clips, not
  people. The rights ledger records footage ownership and photographer credit, not player
  identity. The encounter's own A/B/pass rating carried the identical disclaimer (encounter §4),
  which is independent validation that the workflow layer and the no-identity constraint
  compose.
- **ADR-0005 (nothing auto-posts) — stands, with one boundary made explicit and one named
  trigger.** The studio ends at ready-to-post; the posting act stays human. Queue governance is
  judgment *before* the human posts, so it sits inside the ADR, and the three-domain convergence
  on human-confirms-before-ship (`research/competitive/2026-07-21-analogous-shapes.md` §(a),
  two funded deaths from skipping it) says the ADR is load-bearing, not cautious. Trigger-gated
  revision to propose now, act on later: if the pilot club asks for scheduled delivery to a
  platform inbox, the only compliant shape found in the platform research is TikTok
  draft-to-inbox (coverage map, Platform strategy row) — a bounded amendment, drafts delivered
  to the operator's own inbox, still never published by the tool. Do not build it before the
  ask.
- **ADR-0003 (one HTML surface, two shells) — stands.** Plan, Rights, and Queue are new console
  pages in the same surface; no fork.
- **ADR-0004 (pipeline-bar pages) — stands, extended** by the same three pages.
- **ADR-0006 (portal retire, proposed) — unaffected;** this candidate takes no position.

The honest tension to record: ADR-0005's *spirit* is "film-room stops before the platform." The
studio pushes the boundary as far downstream as it can go without crossing — package, queue,
worth-judgment, freshness — and a future operator under deadline pressure will feel the one
remaining manual step as friction. That pressure is the kill-criterion probe (below), not a
reason to pre-breach the ADR.

---

## Monetization

Model per the adjudicated payer shape (project memory `commercialization-sequencing.md`, cited
via swot-synthesis Strength 4): contractor-services-with-tooling — flat annual platform fee plus
per-event fee, sold on incumbency to club #1.

**What the studio replaces, priced from comps** (all pricing labels as assigned in
`research/competitive/2026-07-21-creator-editor-lane.md`; vendor pages are marketing):
- Wideframe, the direct architectural comp: $100/mo = $1,200/yr, local Apple-Silicon
  footage-indexing only, no sports semantics, no rights, no queue (fetched 2026-07-16 per that
  file).
- Submagic $19–69/mo / Captions $24.99+/mo: the caption last-mile film-room already ships free
  (swot-synthesis Strength 6).
- Opus Clip $15–29/mo: clip-surfacing with a metered cloud model.
- Hylytr Team $49/mo: the nearest sports-side price point, cloud, club-administered
  (`research/competitive/2026-07-21-sports-video-lane-refresh.md`, fetched 2026-07-21).
- Frigate+ $50/yr: the accuracy-personalization analog (analogous-shapes Domain 3).

**Proposed pricing:**
- **Club package (launch channel): $1,500/yr platform fee + $250/event.** The annual fee is
  priced just above a Wideframe seat ($1,200/yr) because the studio covers strictly more of the
  job than Wideframe plus a caption tool combined ($1,200 + ~$300/yr Submagic-class), and the
  workflow layer (rights, queue, roles) has no substitute at any price — the operator's
  alternative is rebuilding it by hand, which the encounter shows costs real event-days. The
  per-event fee prices the operator's service labor, not compute (owned hardware — Strength 3
  inverts the meter).
- **Self-serve tier (only after club #2 converts): $79/mo or $790/yr.** Between Hylytr Team
  ($49) and Wideframe ($100), defensible because it spans both of their jobs. Not built until
  the reference story exists — Weakness 3 (one-anecdote revenue thesis) forbids investing in a
  funnel before a second paying club proves the package.
- **Club-tuned detector (later, Frigate+ shape): $150/yr per club, operator keeps the trained
  artifact.** Priced 3× Frigate+ because a club's jersey/gym/camera context is narrower and more
  valuable than home-camera object classes. This is where the sport-model gap (Weakness 1) gets
  funded — the roadmap item and its revenue are one move (swot-synthesis Opportunity 4). In the
  studio candidate it is an add-on, not the center.

Sanity check against the buyer: a club currently paying a contractor plus tolerating
weeks-stale queues gets, for $1,500/yr, a named answer to "what did we get, was it credited
correctly, and why is it still worth posting" — questions no comp on the list prices at all.

---

## Kill criteria

Evidence that would prove the studio shape wrong. Each is observable within one to two real
events.

1. **The hand-edit exit dominates.** If, after recipe renders ship, more than ~half of a real
   event's deliverables still exit to CapCut/Resolve, the edit — not the workflow — is the
   product, and the studio collapses back to a feeder (candidate-composition shape). Measure on
   the next two Club One events: count renders-in-app vs. interchange exports.
2. **The governance features go unjudged.** If rights fields sit at placeholder or queue
   resurfacing prompts get dismissed without decisions across two consecutive events, the
   operator is telling us worth-judgment doesn't want a tool — it wants to stay ambient. The 74
   past-due reels would then be evidence of tolerable neglect, not unmet demand. (This is the
   sharpest risk: the encounter proves the gap exists, not that anyone will pay attention to a
   feature that closes it.)
3. **Scope eats the window.** If building deltas 1–8 pushes Developer ID signing and first paid
   delivery past the point where Hylytr's custom-branding probe (Threat 3, observed cadence in
   weeks) deepens into a real vendor/white-label path, breadth killed the whitespace the
   candidate needs. Checkpoint: if signing hasn't shipped within one Hylytr re-check cycle,
   cut the studio scope to deltas 3, 4, 6 and re-plan.
4. **WTP fails at the studio price.** If Club One converts only below ~$500/yr — tool-replacement
   money, not workflow money — the market is pricing film-room as a Wideframe-alternative, and
   the studio's extra surface has no revenue behind it (Claim 2, swot-synthesis).
5. **The demo question is detection, not workflow.** If prospect conversations repeatedly open
   with "does it find the plays better than X" and never reach roles/rights/queue, the buyer's
   value model contradicts the studio's, and Claim 1 (sport judgment is the only defensible
   layer) should govern instead.

---

## Steel-man: the strongest objection

**"You are building breadth on top of an unproven core, and breadth is the part a solo
developer can least afford."** In full: the swot-synthesis ranks as its most consequential
finding (Claim 1, Threat 1, Weakness 1) that film-room's only defensible layer is sport-specific
judgment — and that layer is generic YOLO weights today, with no extractor golden gate, while
Wideframe already ships the entire architectural half at $100/mo. The studio candidate responds
to that by building *around* the unproven core: roles, rights, queues, gates. Every one of those
is horizontal workflow software — the kind CapCut, Notion-for-video startups, or Hylytr's next
two sprints could bolt on — while the one thing nobody can fast-follow (a volleyball model that
demonstrably out-judges footage-agnostic tools) stays unbuilt. Worse, the studio drags film-room
toward CapCut's turf: the moment recipes exist, users will ask for one more transition, one more
overlay control, and the roadmap becomes an NLE death march a solo maintainer cannot win — ADR-
0003's single-surface discipline notwithstanding. And the scope bill lands exactly when the
prescription says the job is signing, notarization, and first delivery. The objection's
conclusion: ship the narrow thing, prove the detector, sell the substrate; let CapCut keep the
workflow.

**Why the studio survives it — partially.** Three answers, each conceding ground. First, the
encounter evidence is about labor, and the labor was not in detection: the Event One run's paid
hours went to triage duplication, hand-authored planning, memory-based credit checks, and an
unjudged queue (encounter §3, §5) — the studio targets the measured cost, the objection targets
the theorized moat. Second, the studio's deltas are substrate features, not editor features:
append-only judgments, deterministic gates, CSV/FCPXML exports — the exact shape film-room has
already proven it builds well (Strength 1), and the NLE death march is avoided by a hard rule
this document sets: recipes compile to the existing ffmpeg chain; there is no timeline. Third,
the queue-worth and rights layers are the one whitespace with a *structural* moat argument —
cloud incumbents' volume-engagement business models work against deliberate-judgment features
(Opportunity 3) — whereas the sport-model moat is temporal and contested. But the concession
stands: if kill-criterion 5 fires — if buyers ask "does it find the plays" and never reach the
workflow — the objection was right, and the correct north star is the narrow sport-judgment
candidate, with the studio's rights/queue deltas surviving only as its supporting cast.

---

## Sources

All read in this session unless noted:
- `research/commercial/2026-07-21-north-star/swot-synthesis.md`
- `research/current-state/2026-07-21-letspepper-workflow-encounter.md`
- `research/current-state/2026-07-21-film-room-coverage-map.md`
- `research/platform-publishing/2026-07-21-platform-policy-refresh.md`
- `research/competitive/2026-07-21-creator-editor-lane.md`
- `research/competitive/2026-07-21-sports-video-lane-refresh.md`
- `research/competitive/2026-07-21-analogous-shapes.md`
- Pricing figures are carried from the competitive files above with their original labels;
  vendor pages are marketing and were not re-fetched for this document.
