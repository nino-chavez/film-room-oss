# North-star candidate C — the operator-service platform

**Date:** 2026-07-21. **Stance argued:** film-room is the tool behind a contractor business.
The product is whatever makes the service — club media deliverables, delivered by one operator —
repeatable, provable, and sellable to more clubs. Distribution of the app itself is secondary.
This is the payer model the operator already adjudicated on 2026-07-20 (club pays a flat annual
platform fee plus per-event fees; per-family is out) — this candidate takes that adjudication
seriously as the *whole* commercial identity, not a stepping stone to a boxed app.

**Provenance:** every claim cites a file read in this session (2026-07-21) unless labeled
otherwise. Key sources: `research/commercial/2026-07-21-north-star/swot-synthesis.md`,
`research/platform-publishing/club-pricing-notes.md`,
`research/current-state/club-one-director-interest.md`,
`research/current-state/2026-07-21-letspepper-workflow-encounter.md`,
`research/current-state/2026-07-21-film-room-coverage-map.md`,
`research/competitive/2026-07-21-creator-editor-lane.md`,
`research/competitive/2026-07-21-sports-video-lane-refresh.md`,
`research/competitive/2026-07-21-analogous-shapes.md`, `prescription.yml`, and project memory
`commercialization-sequencing.md`. Vendor prices cited below were fetched in the sessions those
research files record, not re-fetched here; they carry their original verified/secondary labels.
All paths relative to `/Users/operator/Workspace/dev/wip/film-room-wt-golden/` unless absolute.

---

## Thesis

Film-room's only paying buyer today is a club that wants outcomes, not software, and the
research shows no vendor anywhere sells service-plus-tooling to volleyball clubs — the
adjudicated shape is literally unoccupied (`club-pricing-notes.md` Finding 7: "the combination —
the operator runs capture and edit while the club gets tooling on top — appears from no vendor
reached"). So the north star is: build the smallest set of features that lets one operator run
club media as a repeatable contract — delivery discipline, renewal proof, multi-club seams —
and treat every hour spent on distributable-app packaging as deferred until a second operator
actually asks to pay for the tool. The service is not a detour from the product; it is the only
mechanism on the board that converts the single largest evidence gap (Weakness 3: one anecdote,
WTP deliberately unvalidated) into paid, recurring evidence while funding the roadmap.

---

## The operator's year with this product

Concrete season, club volleyball calendar, one operator, starting from what already runs.
Precedents cited per step; nothing below assumes a feature this candidate doesn't name in the
deltas section.

**August — the sale.** Nino walks into the Club One renewal/expansion conversation armed with the six
gating questions already written (`club-one-director-interest.md` §Open questions) and a rate card
(below). The pitch is honest per `club-pricing-notes.md` Finding 9: not "fully automate your
media" — footage-derived content is ~15–20% of a club's content volume and none of its
revenue-driving categories — but "your tournament footage becomes branded, rights-clean,
delivered highlights within 48 hours, plus a season-end report proving what you got." Contract:
annual platform fee + per-event fee. The annual fee attaches to an existing vendor relationship
(the counter to the no-budget-line problem, argued explicitly in `club-pricing-notes.md`
§Adjudicated).

**November–December — tryouts and setup.** Low footage volume. Operator loads the club's brand
kit into the per-club config seam (delta 4), sets the club profile that already drives caption
tone (`config/club-profile.json`, cited in coverage map "Captions/copy" row). If a second club
signed off the Club One reference story, its kit goes in beside the first — same substrate, separate
brand/profile config.

**January–May — the tournament loop, repeated 8–12 times.** This is the business. One weekend
event, JPO-shaped (138 clips, ~20 GB, 7 capture blocks, 9:22 AM–3:45 PM —
`2026-07-21-letspepper-workflow-encounter.md` §header):

- Saturday night: card dump, one-command ingest (shipped — PRD F1, proven on event-03 per
  coverage map). Sony XML sidecars parsed for block/court grouping (delta 6).
- Sunday morning: keyboard review with rationales — the 234-clips-in-one-sitting precedent
  (coverage map "Review" row). Role tags (hero/support/fast-open, delta 5) assigned during the
  same pass, not a second pass.
- Sunday afternoon: batch renders (shipped grading/stabilize/brand chain), clip-map CSV export
  (delta 2) into CapCut for the 3–5 hand-edited hero reels — no duplicate triage, which is the
  exact labor the JPO run paid twice (`letspepper-workflow-encounter.md` §3).
- Monday: delivery report to the director (shipped — `pipeline/report.py`, turnaround metric
  verified per memory `turnaround-metric-bug.md`), gallery/Drive publish, caption drafts.
  Operator posts manually — ADR-0005 untouched. Invoice goes out with the report attached.

**Rolling, all season — the queue-worth pass.** Once a week the console surfaces anything
approved-but-unposted past its freshness window (delta 3). The operator kills or reschedules it
in minutes. The 74-past-due-reels failure (`letspepper:exports/media-kit-v1/reports/copy-lint.json`
via `2026-07-21-creator-editor-lane.md` §1) never recurs — which matters commercially, because a
stale post under a client's brand is the operator's reputation across every club at once.

**June–July — the renewal artifact.** The season-value report (delta 1) rolls up the substrate:
events covered, clips reviewed by hand, highlights delivered, median turnaround, albums
published. It is the thing `club-pricing-notes.md` names as the build implication of the payer
model: "a flat annual fee needs *visible* value at renewal time." The renewal conversation for
year two opens with it, and the same document is the reference story shown to club #2.

**What the operator does NOT do this year:** notarize a DMG for strangers, build a pricing page,
swap the stabilizer for Mac App Store eligibility, or write a first-run wizard for a user who
doesn't exist yet. Those artifacts keep their value as insurance (the golden harness and config
seams stay — see PRD/BRD deltas), but they stop being the critical path.

---

## Feature-set deltas vs today

Ordered by build priority under this stance. "Today" = the coverage map's shipped column.

1. **Season-value / renewal report.** Extend the shipped per-event delivery report
   (`pipeline/report.py`) into a season rollup: events, review counts, delivery turnaround,
   highlight inventory, album links. NEW JTBD — **J7: prove the retainer earned its renewal.**
   Evidence the job exists: `club-pricing-notes.md` §Adjudicated names this surface as "the one
   genuinely new surface this payer model implies," and Finding 6 downgrades the annual fee to
   "the thing that must be *earned* into existence." Cheapest delta on the list — the substrate
   already holds every number.

2. **Clip-map interchange export** (already in `prescription.yml`, impact medium, not deferred).
   Substrate → letspepper's 25-column CSV so hand edits start from decided truth. Serves J3
   (deliver). Evidence: the duplicate 138-clip review pass on the operator's own event
   (`prescription.yml` item 7 why-line; `letspepper-workflow-encounter.md` §3). Under this
   stance it is the #1 labor-recovery item because hand-edited hero reels are part of every
   deliverable, every event.

3. **Queue-worth / staleness governance.** A freshness window per deliverable and a weekly
   "still worth posting?" review surface. NEW JTBD — **J8: keep the client-facing queue worth
   shipping, not just compliant.** Evidence: 74 of 82 queued Reels past-due while passing every
   mechanical gate, computed in-session in the encounter doc (§3); coverage map files this as
   absent-unexamined ("gates measure compliance, not worth"). No incumbent automates this
   judgment (`2026-07-21-creator-editor-lane.md` §3), and under a service model staleness is a
   direct client-trust liability. Scope: a flag and a review list, not an ML worth-scorer — the
   judgment stays human per the three-domain convergence (`2026-07-21-analogous-shapes.md` §(a)).

4. **Multi-club seam: per-club brand kit + club profile.** Generalize `config/brand-assets.json`
   and `config/club-profile.json` from one implicit club to N named clients; this also settles
   the undecided permanent home for `watermark-reel.png` that already caused one silent break
   (`tests/golden/README.md` known gaps, via swot-synthesis Weakness 7). Serves J3 and J6.
   Evidence: the service is only "sellable to more clubs" if club #2 is a config entry, not a
   fork; the letspepper brand-asset restructure breaking film-room's watermark (memory
   `commercialization-sequencing.md`, methodology-locked paragraph) is the encounter proof the
   seam is currently shared and fragile.

5. **Editorial role taxonomy in the substrate.** Adopt letspepper's `suggestedRole` vocabulary
   (fast-open / support / hero-rally / character-beat / reaction-close —
   `letspepper-workflow-encounter.md` §4) as operator-assigned tags during review. Serves J2 and
   J3. Explicitly NOT ML sequencing — the ranker already failed at coin-flip AUC 0.546/0.552
   (coverage map "Editorial planning" row). Evidence the job exists: `EDITORIAL-STARTERS.md` was
   hand-authored per event; the taxonomy re-costs every event it isn't captured in the tool.

6. **Sony XML sidecar ingest** (in `prescription.yml`, deferred/low — promote to build). Capture
   timestamps, body/lens, block/court grouping parsed at ingest. Serves J1 and J4. Evidence:
   138 sidecar files verified present in the JPO dump; the Footage Desk proved their review
   value on this exact corpus (`prescription.yml` item 8 evidence line). Promoted because
   multi-court tournament review is the service's every-weekend reality.

7. **Rights/credits fields, scoped down** (in `prescription.yml`, deferred — trigger
   re-adjudicated under this stance). Not the full distributed-product ledger: two per-clip
   fields (`footage_credit`, `rights_status`) surfaced at review and stamped into the clip-map
   export and delivery report. Serves J3/J5. Evidence the trigger has effectively fired for the
   *service*: the JPO run handled mixed-provenance footage ("FOOTAGE · FLICKDAY MEDIA" credit
   rules, `2026-07-21-creator-editor-lane.md` §1), and credit verification is "pure operator
   memory every time" (swot-synthesis Weakness 2). The deferral reasoning in `prescription.yml`
   ("serves a distributed-second-operator job") is correct for the ledger, wrong for the fields —
   a multi-club operator republishing other shooters' footage is the current persona, not a
   future one.

8. **Cheap-gate pre-filter before YOLO** (whistle audio / scoreboard OCR / motion boundary).
   Serves J1 and the service's unit economics. Evidence: two funded competitors died on
   full-frame inference cost; every survivor runs cheap-gate-then-expensive-confirm
   (`2026-07-21-analogous-shapes.md` Domains 2–3 and cross-domain synthesis). Owned hardware
   softens the bill, not the lesson (swot-synthesis adjudication C3): at 8–12 events per club
   per season times N clubs, overnight ingest on one Mac becomes the calendar's hidden
   bottleneck. Build after deltas 1–4; before club #3.

**Explicitly demoted under this stance:** Developer ID signing/notarization/DMG (prescription
item 3) drops from critical path to insurance; MAS stabilizer swap stays dead; first-run
doctor/wizard is done and stays done, but gets no further polish. J6 (day-one-install) is
served for the only installer who exists: the operator's own machines and the cold-walk rig.

---

## PRD/BRD deltas

**PRD changes:**
- Add J7 (renewal proof) and J8 (queue worth) to the solo-media-operator persona with the
  evidence lines above. The persona itself does not change — the club is a *customer*, never a
  user. No coach/parent/recruiting persona; that non-goal stands and Finding 6's arithmetic
  independently re-confirms it (`club-pricing-notes.md`: per-family fails on attach-rate math,
  not just principle).
- Add an honest-scope requirement: the product claims the footage-derived recap component of a
  club's media operation, ~15–20% of content volume, and says so — "fully automate our media is
  not a claim this product can currently support" (`club-pricing-notes.md` Finding 9). The
  director's wider ask (social/marketing automation, `club-one-director-interest.md`) is recorded as
  out-of-scope-with-trigger, not silently absorbed.
- Deliverable contract enters the PRD: per-event delivery report within a stated turnaround,
  season report at renewal. The substrate already measures turnaround correctly (memory
  `turnaround-metric-bug.md`, both call sites fixed and regen-verified).

**BRD / commitment changes:**
- A rate card becomes a governed artifact (prices below), replacing "pricing page" work.
- The WTP conversation is re-armed and REQUIRED: the fork decision skipped it
  (memory `commercialization-sequencing.md` "FORK DECIDED"); this candidate cannot proceed past
  one quarter without the signed Club One commitment. The six questions in
  `club-one-director-interest.md` are the agenda.
- `prescription.yml` gets re-ordered, not rewritten: items 7 (clip-map export) and 8 (sidecars)
  promote; item 9 (rights) partially un-defers as the two-field version; item 3 (signing/DMG)
  and 10 (MAS swap) demote. The golden harness and config seams stay mandatory — they are what
  keeps service-driven features product-shaped instead of Club One-hardcoded (the standing risk of
  this stance).

---

## ADR impacts

| ADR | Verdict under this stance |
|---|---|
| **ADR-0001 solo/local-first** | **Stands, strengthened.** The service shape is the zero-blocking-engineering shape (`club-pricing-notes.md` §Adjudicated: "the club is a customer of *outcomes*, not an operator of software"). No multi-tenancy, auth, or billing needed — the club never touches the tool. |
| **ADR-0002 no player identity** | **Stands.** Pressure named honestly: clubs want player spotlights and commitment posts (`club-pricing-notes.md` Finding 9), which the two-layer model already permits — detectors sight, the human operator names. No detector-side revision. If a club contract ever demands automated per-player features, that is a decline-the-scope conversation, not an ADR revision. |
| **ADR-0003 one surface, two shells** | **Stands.** The console is the operator's tool either way. The Tauri shell keeps its value on the operator's own machines; nothing forks. |
| **ADR-0005 nothing auto-posts** | **Stands for the service's v1 — operator posts manually.** Trigger-gated revision named: if a signed club contract requires scheduled multi-channel posting, revisit against `research/platform-publishing/api-feasibility.md` (Meta/YouTube "not yet," TikTok public permanently blocked) and the consent gap ADR-0005 itself names — automated publishing of minors' footage is question 5 in `club-one-director-interest.md` and must be answered by the club's media release before any revision drafts. Until then, contract language says "drafts plus operator-executed posting." |
| **ADR-0006 portal disposition** | **Ratify retire.** Under this stance the build-evaluator actor is even deader; the client-facing surfaces are the delivery and season reports, not a provenance portal. |
| **ADR-0007 midstream stamp** | **Re-adjudicate two of the four floating inputs:** the Club One trigger resolves into the WTP ask (required, above); the rights/credits input fires in scoped-down form (delta 7). The GPL wall becomes moot for v1 (no MAS ambition); Clip Desk input already resolved into delta 2. |

---

## Monetization

Specific numbers, anchored to the comps the research fetched. All comp figures carry the
provenance labels of the files that fetched them (`club-pricing-notes.md` unless noted).

- **Per-event fee: $500–900 per tournament day.** Anchor: the sports-media day-rate ladder runs
  ~$50/game (slow turnaround, generic naming) to ~$1,100/day (strict turnaround, metadata
  tagging, organized delivery) — practitioner source fetched in `club-pricing-notes.md` Finding 4.
  The ladder is priced on **delivery discipline, which is exactly the axis the console
  automates** (Finding 6: "the best-evidenced revenue line in the entire research set"). The
  tool's pitch inside the price: premium-tier delivery (48h, tagged, branded, reported) at a
  mid-ladder price, sustainable because the marginal cost is operator time, not rented compute
  (swot-synthesis Strength 3).
- **Annual platform fee: $1,500–2,500/club/year.** Ceiling set by the only club-software
  incumbent with published prices: Gipper at $625/$1,500/$3,000 per year (fetched, Finding 5),
  sitting on the JVA model budget's combined ~$5,000 advertising+website allocation; IRS 990
  data puts median club IT spend at $2,966 (Finding 8). Price under the Gipper Premier tier and
  above its Pro tier, differentiated on the thing Gipper structurally lacks: "Gipper has no
  video production from footage" (Finding 5). The fee buys the platform layer — season report,
  gallery/archive, brand kit maintenance, queue governance — and is *earned into existence* by
  the per-event work (Finding 6's re-weighting).
- **Year-one club economics:** $2,000 annual + 10 events × $650 ≈ **$8,500/club/year.** Three
  clubs ≈ $25K/year; five clubs ≈ $42K — approaching the operator's realistic calendar ceiling
  (tournament weekends overlap across clubs; see kill criterion 4).
- **Floor to clear:** Opus Clip Pro at $29/mo (fetched, `2026-07-21-creator-editor-lane.md` §2)
  is what "software that makes clips" costs; the price above is defensible only as a media
  operation, never as clipping (`club-pricing-notes.md` §Adjudicated, restated). Wideframe at
  $100/mo (vendor-page figure via `research/competitive/wideframe.md`, marketing-labeled) prices
  the tool-alone comp; this model's tool cost to the client is $0 because the client isn't
  buying a tool.
- **Later accuracy layer (not year one):** a club-tuned detector on the Frigate+ shape — $50/yr
  personalization comp, operator keeps the trained artifact
  (`2026-07-21-analogous-shapes.md` Domain 3 and adopt table). Under the service stance this is
  an internal quality investment first, a line item only if a second *operator* ever exists.

---

## Kill criteria

Evidence that would prove this shape wrong. Each maps to a claim the shape depends on.

1. **Club One does not convert.** Two structured WTP asks (armed with the six questions) fail to
   produce a signed annual+per-event commitment within one quarter → the model's only warm
   channel is dead, Weakness 3 is confirmed as fatal, and the candidate falls back to
   product-first shapes. The whole stance rests on swot-synthesis Claim 2.
2. **Per-event converts but the annual fee never does.** Club One (and any club #2) happily pays per
   event and declines the platform fee twice at renewal → this is a freelance day-rate business
   with nice tooling, not a platform; the incumbent evidence (LeagueApps rides transactions,
   Trace bills families — Findings 1–2) was right and the incumbency counter-argument was wrong.
3. **No club #2 within 12 months of a Club One conversion,** despite the season-report reference
   story → the model is not repeatable; Opportunity 5's chain never starts and Weakness 6's
   bandwidth-bound channel is the binding constraint, not a manageable cost.
4. **Calendar saturation below a living wage-fraction.** If at full weekend booking the service
   plateaus under ~$40–50K/yr while consuming most weekends January–May, the shape cannot grow
   without hiring (violating the solo premise) or productizing (a different candidate). The
   arithmetic ceiling is visible in the monetization section; the test is whether real
   deliveries hit it.
5. **The ask-mix collapses into the graphics bucket.** If >50% of what clubs actually request
   under contract is calendar/graphics/commitment content (the majority bucket Finding 9
   documents), film-room's core is serving a minority of its own service, and the honest move
   is either a Gipper partnership/integration or admitting the product and the business have
   diverged.
6. **Whitespace closure changes what "the tool behind the service" is worth.** If
   Wideframe-class or Hylytr-class vendors ship sports-native, club-branded output
   (Threat 1/Threat 3; Hylytr's custom-branding bullet is the first probe,
   `2026-07-21-sports-video-lane-refresh.md`) the service survives — relationships and delivery
   discipline don't commoditize as fast as software — but the eventual product-option value
   this stance keeps as a free call option is impaired. Not a kill for the service; a kill for
   the "service now, product later" hedge.

---

## Steel-man: the strongest objection

**"This isn't a company; it's a weekend job with custom tooling — and it burns the product's
clock."** The full-strength version: revenue is capped by one person's calendar at roughly the
price of a modest consulting sideline ($25–50K/yr, own arithmetic above). The buyer evidence is
n=1 and the annual-fee half of the model is the *weakest-evidenced* part of the entire research
set — both incumbents deliberately route around the club's checkbook (`club-pricing-notes.md`
Findings 1–2), club media labor is volunteer or barter where it isn't a free-to-club vendor
(Finding 8), and there is no budget line to displace, only one to create. Meanwhile the
whitespace has a clock measured in weeks (swot-synthesis Threat 3), Wideframe already ships the
architectural half of the moat (Threat 1), and every weekend spent shooting for Club One is a
weekend not spent closing the sport-model gap or the distribution gap. Worse, service work
gravitationally hardcodes the one client: the letspepper brand-asset restructure already broke
film-room's watermark once. In five years this path is a tired operator with one or two club
accounts and a beautifully instrumented tool nobody else can install.

**Why the stance survives it — honestly, and only partly.** Three counters, each bounded:

1. *The service is the cheapest WTP instrument that pays instead of costs.* Every rival
   candidate also depends on Claim 2 (somebody pays); only this one tests it with signed
   invoices in one quarter. If kill criterion 1 or 2 fires, the finding transfers to every
   other candidate at near-zero sunk product cost.
2. *The service's feature list is the product's feature list.* Deltas 2, 3, 5, 7 (interchange
   export, queue-worth, role taxonomy, rights fields) are precisely the whitespace features the
   competitive research says no incumbent will build
   (`2026-07-21-creator-editor-lane.md` §3–4). Building them under contract revenue, against
   real events, with the golden harness and config seams enforcing product shape, is
   encounter-driven development with a payroll. The hedge is real but requires the discipline
   the PRD delta names: no Club One hardcoding, ever.
3. *The ceiling is a fact, not a refutation.* The objection is right that this shape alone
   never exceeds the calendar. The stance's honest claim is sequencing, not destiny: it is the
   highest-evidence next move, it keeps the Wideframe-lane option open at the cost of delay
   risk (kill criterion 6 prices that), and it converts before it scales. If the operator wants
   a company rather than a practice, this candidate must hand off to a product candidate at a
   named trigger — a second operator asking to pay for the *tool* — and that trigger is already
   ADR-0001's own revisit clause.
