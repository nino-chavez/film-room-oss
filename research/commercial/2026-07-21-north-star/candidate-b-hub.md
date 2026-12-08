# North-star candidate B — The Decided-Substrate Hub

**Date:** 2026-07-21. **What this is:** one of several competing north-star candidates for what
film-room becomes commercially. This one argues the hub stance: film-room owns **decisions and
automated production** — review with rationales, rights and match facts, renders, caption drafts,
delivery reports — and **composes with the editor ecosystem** through interchange artifacts
(clip-map CSV, FCPXML/EDL, editor kits) instead of building or replacing the editor. It was
written to stand alone; a reader needs no other prompt context.

**Evidence base.** Read in full this session: `research/commercial/2026-07-21-north-star/swot-synthesis.md`,
`research/current-state/2026-07-21-letspepper-workflow-encounter.md`,
`research/current-state/2026-07-21-film-room-coverage-map.md`,
`research/platform-publishing/2026-07-21-platform-policy-refresh.md`,
`research/competitive/2026-07-21-creator-editor-lane.md`,
`research/competitive/2026-07-21-sports-video-lane-refresh.md`,
`research/competitive/2026-07-21-analogous-shapes.md`. Claims about `prescription.yml`,
`schema.sql`, and the ADRs are carried from those documents' citations, which verified them in
their own sessions — labeled "carried" below, not "verified." All paths relative to
`/Users/operator/Workspace/dev/wip/film-room-wt-golden/` unless a full path is given.

---

## Thesis

Film-room's one asset no competitor generates is the adjudicated decision record — keeps, picks,
rationales, match facts, rights attestations — proven when a real editor rebuilt it by hand for
138 clips because film-room's version was unreachable (letspepper encounter §3). The hub bets
that owning this substrate plus the automated production it drives (renders, captions, reports),
and exporting it in formats every editor already consumes, beats trying to own the editing
last mile that CapCut, Premiere, and Resolve already won. The letspepper toolchain — Footage Desk,
Clip Desk, clip-map CSV, edit-plan JSON, CapCut track stack — is the existence proof: a real
operator built exactly this hub-and-spokes shape by hand for one event, and every hour it cost
is an hour film-room can delete by shipping the hub for real.

---

## The operator's year with this product

The operator is the pilot persona: a solo media contractor (`research/personas/solo-media-operator.md`)
serving one or two volleyball clubs, shooting tournaments and league play, publishing to the
clubs' social accounts and delivering archives. A concrete year:

**January — install and first event.** Downloads the signed DMG (Developer ID direct download —
the converged channel across podcast clipping, esports, and NVR analogs;
`research/competitive/2026-07-21-analogous-shapes.md` §(c)). First-run wizard vendors python,
ffmpeg, YOLO weights; the measured cold-walk is 3 interventions, 19 minutes, all install-time
(swot-synthesis Strength 2, carried from `research/current-state/portability-audit.md`). That
night: card dump in, one ingest command, proxies/features/scores/thumbs/detector tags out (J1,
shipped — coverage map "Ingest" row).

**February–May, club season, roughly two events a month.** Each event: keyboard review pass —
234 clips in one sitting is the proven rate (coverage map "Review" row) — recording keep/pick
plus, new under this candidate, an editorial role (`hero`, `support`, `fast-open`, `reaction`)
and the rights/credit facts at the moment of judgment, once, instead of re-deriving them from
memory at publish time the way the letspepper Clip Desk run did (encounter §1 step 7, §5).
Ninety percent of deliverables take the automated path film-room already ships: graded/stabilized
renders, per-platform caption drafts (never auto-posted, ADR-0005), the client delivery report
(J3, all shipped — coverage map "Render," "Captions/copy," "Reporting" rows). The operator's
editing tool never opens.

**For the hero cuts — the 10% that need a human editor** — the operator exports the interchange
kit: a clip-map CSV in letspepper's own 25-column schema, pre-filled from the substrate (match
facts, in/out points from apex/play-end, role, rights status, caption draft), plus FCPXML/EDL
with markers for whatever NLE the editor runs. The editor — the operator themself in CapCut, or
a hired cutter — starts from decisions, not from 138 raw thumbnails. The duplicate review pass
that the Event One actually paid for (encounter §3: the Footage Desk re-reviewed all 138
clips from scratch because film-room's 116 keeps / 12 picks were unreachable) never happens
again. That is the hub's founding scene.

**July — tournament weekend, the Event One-Open-shaped event.** Same flow at higher volume.
Sony XML sidecars group clips into capture blocks automatically (the Footage Desk proved their
value from the identical file type — encounter §1 step 2; prescribed low/deferred in
`prescription.yml`, carried). Turnaround to first delivery is the metric the report already
tracks (memory `turnaround-metric-bug.md`, fixed and regenerated).

**Ongoing — the queue-worth panel.** Approved, rendered, gate-passed deliverables age. The hub
surfaces them with staleness flags and a one-key "still worth posting? keep / retire / rework"
judgment — the exact question nobody asked of letspepper's 74 past-due Reels that passed every
mechanical gate (encounter §3, count computed in that session from the queue JSONs themselves).
Retiring is a recorded decision with a rationale, like every other decision in the substrate.

**November — season's end.** The substrate is now the archive and the finder (J4): every clip
findable by team, event, role, decision, rationale. The season recap is a query — "all `hero`
picks, all events, this team" — exported as one interchange kit to whoever cuts it. When club #2
signs, the operator hands their editor the same kit format; nothing about film-room's core had
to grow to serve a second downstream tool.

What the year does **not** contain: film-room never opens a timeline, never renders a
mascot sting, never schedules a post. The operator runs two or three tools, not one. That
fragmentation is the price of the stance, argued honestly in the steel-man section.

---

## Feature-set deltas vs today

Numbered, smallest core first. Each maps to a JTBD (J1 ingest-health, J2 review, J3 deliver,
J4 find, J5 segmentation-qa, J6 day-one-install) or names a new one with its evidence.

1. **Clip-map interchange export — ship it, first.** (J3, extends J2's payoff.) Export the
   substrate as letspepper's 25-column CSV — a schema a real production run already uses, so the
   schema-design risk is already retired — plus per-clip edit-plan JSON. Already in
   `prescription.yml` (impact: medium, NOT deferred; carried via coverage map "Manual-edit
   handoff" row). Direct fix for the measured failure: a full duplicate 138-clip review pass
   paid in labor (encounter §3). Fastest payback on the board per all three SWOT lenses
   (swot-synthesis Opportunity 1).

2. **FCPXML/EDL timeline export with apex/play-end markers — un-park it.** (J3.) Currently
   "parked behind real editing demand" (`output-layer-design.md` build sequence item 5, carried).
   The demand arrived: the Event One was a real hand-edit event, and the hub thesis makes
   editor handoff a first-class output, not an afterthought. Vendor-agnostic formats only —
   FCPXML and EDL, never a CapCut-project-specific format — because CapCut carries unresolved
   PAFACA exposure (ByteDance at a reported 19.9%, one point under the statutory threshold,
   secondary-sourced; `research/competitive/2026-07-21-creator-editor-lane.md` ownership
   paragraph; swot-synthesis Threat 4). Wideframe's `.prproj` export is the shipped precedent
   for substrate-to-NLE handoff (creator-editor lane §4).

3. **Editorial role field at review time.** (J2 extension.) One extra keystroke per pick:
   `hero` / `support` / `fast-open` / `reaction` / `character-beat` — the `suggestedRole`
   vocabulary the letspepper operator invented under real deadline pressure
   (`review-seed.json`, encounter §4) and film-room's schema has no concept of (coverage map
   "Editorial planning" row: absent-unexamined). This is deliberately NOT sequencing automation —
   the ranker already failed at that (AUC 0.546/0.552, a coin flip; coverage map, carried from
   `output-layer-design.md`). The operator assigns; the tool records, groups, and exports.
   Judgment stays human per the three-domain convergence (analogous-shapes §(a)); the hub just
   stops the judgment from evaporating after it's made.

4. **Rights/credits ledger in the substrate — reverse the deferral.** NEW JTBD: **J7,
   publish-readiness attestation** — "record who owns this footage and who gets credit, once,
   at review time, so every publish surface downstream inherits it." Evidence the job exists:
   the Clip Desk's fourth question group ("Can this be published?") made the operator re-attest
   credit and rights per clip from memory (encounter §1 step 7, §5 — "the gate is a required
   *field*, not a required *proof*"); `schema.sql` has zero rights/credit/license fields
   (grep-confirmed in a lens session, carried via swot-synthesis Weakness 2). The current
   deferral reason — "serves a distributed-second-operator job that doesn't exist yet" — is
   wrong under the hub stance: the consumer is not a second operator, it is the interchange
   export itself, and every hand-edit event hits it. This is also the structural-moat move:
   cloud clippers' engagement-volume business models are misaligned with deliberate-judgment
   features (swot-synthesis Opportunity 3).

5. **Queue-worth governance.** NEW JTBD: **J8, backlog worth-judgment** — "tell me which
   approved deliverables have gone stale and make retiring them a one-key recorded decision."
   Evidence: 74 of 82 queued Reels past-due, every one passing every mechanical gate, nobody
   judging worth (encounter §3; creator-editor lane §3 names it the sharpest cross-incumbent
   gap). Mechanism: staleness aging on rendered-but-undelivered/unposted items, a review-style
   keep/retire/rework pass, rationale recorded. Stays fully inside ADR-0005 — it governs drafts
   and queues on the operator's machine; nothing posts.

6. **Sony XML sidecar ingest.** (J1, J4 — cheap compounding win.) Capture blocks, camera/lens,
   rotation flags land in the substrate free at ingest and flow out through the interchange
   export. The Footage Desk built its whole inventory from these sidecars (encounter §1 step 2).
   Prescribed low/deferred today (carried); the interchange export raises its value because
   every exported row gets provenance for free.

7. **Import-back as unconfirmed hints only.** (J2 guardrail, not a feature bet.) If an editor's
   tool round-trips decisions (ratings made in a desk, in/out changes), they enter as
   unconfirmed-hint class needing operator confirmation — the principle `blueprint.yml`'s
   "Caption drafts (R6)" item and `output-layer-design.md`'s caption section already establish
   for detector guesses (ADR-0005 itself has no hint-class language), and the coverage map
   already assigns to this exact path ("Manual-edit handoff" row, carried). Scoped small
   deliberately; the treadmill risk lives here (see kill criteria).

**Explicitly not in this candidate:** a timeline editor, motion-graphics rendering, template
systems, a publish scheduler, any hosted anything. The hub's discipline is that the last mile
belongs to tools that already won it (creator-editor lane §4 "composes with, does not compete").

---

## PRD/BRD deltas

**PRD.**
- New section: **the interchange contract**. The 25-column clip-map schema and the FCPXML/EDL
  marker semantics become a versioned, documented, public contract — film-room's second product
  surface after the console. Contract changes get the same discipline as the substrate schema.
- The golden harness (`tests/golden/`, carried via swot-synthesis Strength 2) gains an
  interchange baseline: full-event export snapshot, contract-vs-informational diff rules, same
  shape as the render baseline. An interchange product whose exports silently drift is worse
  than no interchange product.
- New F-numbers: editorial role field (delta 3), rights ledger (delta 4), queue-worth pass
  (delta 5), each with the JTBD anchor above. J7 and J8 join the persona doc with the encounter
  citations as their evidence-of-existence.
- F2 (review) acceptance criteria extend: a review pass captures role + rights facts without
  measurably slowing the proven 234-clips-in-a-sitting rate. If it slows the pass, the fields
  move to the curate (pick) pass only.

**BRD.**
- Positioning changes from "tool that produces finished deliverables" to **"the decision system
  your whole content pipeline runs on — and your editor keeps their editor."** The
  switching-cost objection for a CapCut-invested buyer drops to near zero because nothing asks
  them to leave CapCut (swot-synthesis Opportunity 1 makes the same point).
- The pitch gains a bundling line that costs nothing to keep true: caption drafts, stabilized
  graded renders, and client reports — what Submagic ($19–69/mo) and Captions.ai
  ($24.99–279.99/mo) meter — ship as byproducts of the substrate (swot-synthesis Strength 6,
  pricing carried from creator-editor lane fetches).
- New commitment: **the interchange treadmill budget.** Supporting downstream formats is
  recurring maintenance, not a one-time feature. The BRD caps it: vendor-agnostic formats
  (CSV, FCPXML, EDL) only; a vendor-specific format requires a named paying customer whose
  contract covers its upkeep. This is the honest cost of the stance, written down where a
  future session can't un-know it.
- Original-content tailwind goes in the outreach copy, attributed: Meta reports it raised
  original-content prevalence ~10 points in Q4 rankings and that 75% of recommendations now
  come from original posts — platform self-marketing, not independently measured, but useful
  as Meta's own stated direction: club-owned raw footage favored over recuts (Meta's claims,
  primary fetch in `research/platform-publishing/2026-07-21-platform-policy-refresh.md` item 3).

---

## ADR impacts

- **ADR-0001 (solo-first, local-first) — stands, strengthened.** The hub is the smallest core
  consistent with the whitespace: no hosting, no multi-tenancy, and composition-by-files means
  growth adds export formats, not infrastructure. The interchange artifact is a file on the
  operator's disk; nothing about it re-enters the hosted quadrant that killed Athenascope and
  Powder (analogous-shapes Domain 2).
- **ADR-0002 (detectors never identify players) — stands, with one new enforcement point.**
  The letspepper clip-map schema has a `players` column (encounter §1 step 6). Film-room's
  export fills identity columns **only from operator-entered names** (the two-layer model:
  detectors sight, operator names — coverage map "Analyze" row), never from detector output.
  The interchange contract document states this and the golden interchange baseline enforces
  it. No revision needed; the boundary just gains a new surface to hold at.
- **ADR-0003 (one HTML surface, two shells) — stands.** Interchange is files, not a second UI.
  The queue-worth panel and role keystrokes live in the existing console surface.
- **ADR-0005 (nothing auto-posts) — stands; two extensions inside its principle.** Queue-worth
  governance is more human judgment before anything ships, the direction all three analog
  domains converged on (analogous-shapes §(a)). Import-back uses the unconfirmed-hint class
  established in `blueprint.yml`'s "Caption drafts (R6)" item and
  `output-layer-design.md`'s caption section, not language ADR-0005 itself contains. The
  platform-policy refresh independently found no ADR-0005 change needed (policy-refresh "Net
  read," verified fetches).
- **Trigger-gated revision proposed — the rights-layer deferral in `prescription.yml`** (not an
  ADR, but a recorded commitment). Current state: impact low, `deferred: true`, reason "no
  second-operator persona" (carried via coverage map "Rights/credits" row). Proposed trigger
  statement: *the deferral's own trigger evidence has fired* — the Clip Desk VERIFY step is
  cited in the prescription itself as the trigger evidence, and the encounter showed the cost
  recurs per event with the consumer being the interchange export, not a second operator.
  Un-defer; raise impact to medium.
- **New ADR required: the interchange contract.** Decision: substrate exports are a versioned
  public contract; vendor-agnostic formats first-class; vendor-specific formats trigger-gated
  on a paying customer; identity columns operator-sourced only; import-back is hint-class (per
  `blueprint.yml`/`output-layer-design.md`'s existing unconfirmed-hint precedent, not ADR-0005
  text).
  This is the hub's constitution and deserves ADR weight because every future "just add the X
  format" request will test it.
- **ADR-0006 (portal retire) — unaffected.** The hub needs no public build-provenance surface.

---

## Monetization

All prices below are proposals anchored to comps fetched in the cited research sessions; none
are validated willingness-to-pay. That gap is Weakness 3 in the SWOT and kill criterion 3 here.

**Launch motion — contractor-with-tooling, per the adjudicated payer model** (annual platform
fee + per-event fee, resting on incumbent trust at Club One; project memory
`commercialization-sequencing.md`, carried):

- **Annual platform fee: $1,800/club/yr.** Anchors: Wideframe at $100/mo = $1,200/yr for local
  analysis alone with no sports semantics, no rights ledger, no captions, no reports
  (creator-editor lane "Wideframe — the direct comp," carried from its 2026-07-16 fetch);
  Hylytr Team at $49/mo = $588/yr cloud-only, athlete-framed (verified fetch,
  sports-video-lane refresh); Trace Pro at $300/yr family-tier (verified fetch, same file).
  $1,800 prices the hub above the athlete tools and above Wideframe-alone because it bundles
  what Submagic ($19–69/mo) and Captions.ai ($24.99+/mo) charge separately for — and a club is
  buying deliverables about its whole roster, not one athlete's self-promo.
- **Per-event fee: $350–500/event**, covering the delivered package: reviewed archive, graded
  renders, caption drafts, client report, interchange kit. Justification is labor replaced,
  not software: the report alone plausibly replaces on the order of an hour of manual writeup
  per event (swot-synthesis Strength 6 — an unmeasured operator estimate, not a measured
  figure; the rate card does not lean on it as data), and the interchange kit deletes the
  duplicate-review pass the Event One actually paid for, which *is* measured (encounter §3).
- Owned Apple-Silicon compute means a heavier event costs time, not a larger bill — no
  per-minute meter to defend, unlike Opus Clip's 1 credit/source-minute (analogous-shapes
  Domain 1, carried) — so per-event pricing is a value price, not a cost-plus price.

**Later, self-serve tier (only after the Club One template proves repeatable —
swot-synthesis Opportunity 5): $59–79/mo direct-download.** Deliberately under Wideframe's
$100/mo: film-room wins that comparison on sports semantics and bundled last-mile byproducts,
not on architecture, which Wideframe already matches (swot-synthesis Threat 1).

**Later still, the accuracy layer: ~$99/yr per club, Frigate+-shaped.** Fine-tune the detector
on the club's own gyms, jerseys, camera angles; the operator keeps the trained artifact,
exactly the Frigate+ model at $50/yr with ~12 training credits (analogous-shapes Domain 3,
secondary-corroborated). This is also the funding mechanism for closing the generic-YOLO gap —
the roadmap item and its revenue are the same move (swot-synthesis Opportunity 4). Priced above
Frigate+ because sport-specific labeled data is costlier to produce than security-camera
stills; adjust when real training-cost data exists.

**What the hub deliberately leaves unmonetized:** the editor ecosystem. No revenue share, no
paid plugin marketplace, no per-format fees. Interchange is the moat-widener, not the meter —
metering the export would recreate the walled-garden mistake named in Athenascope's postmortem
(clip hosting that blocked cross-posting; analogous-shapes Domain 2, SEO-grade source,
directional).

---

## Kill criteria

Evidence that would prove this shape wrong. Each is checkable, most within two or three events.

1. **The export ships and the next real event still rebuilds the desk.** If letspepper's next
   tournament (or Club One's first) hand-builds another Footage-Desk-class tool or re-reviews from
   scratch despite a working clip-map export, decisions don't transfer through files in
   practice, and the hub's core mechanism is disproven. The founding failure (encounter §3)
   would then be a tooling-awareness problem, not an interchange problem — different product.
2. **Exports generated but never consumed.** Instrument nothing remotely (ADR-0001); just ask,
   per event: did a human open the kit in an editor? Three consecutive hand-edit events with
   unconsumed exports kills delta 2 and demotes the hub to renders-plus-reports.
3. **Club One pays for deliverables and shrugs at the decision record.** If the WTP conversation
   (currently one anecdote, validation deliberately skipped — swot-synthesis Weakness 3,
   Claim 2) reveals price attaches only to finished renders and the report, and the interchange
   kit, rights ledger, and queue-worth surface move no money, the hub is an engineering
   preference wearing a strategy. The deliverables-first rival candidate wins.
4. **The treadmill eats the win.** If interchange-format maintenance (FCPXML dialect drift,
   editor-version breakage, import-back edge cases) costs more operator-hours per quarter than
   the duplicate-review hours it deletes, the compose-with-ecosystem bet is net negative for a
   solo maintainer. Track it in the prescription; two consecutive negative quarters kills
   delta 7 first, then delta 2.
5. **Wideframe ships sport detection.** Wideframe already ships the architectural half —
   local-first, on-device, substrate-to-NLE `.prproj` handoff at $100/mo (swot-synthesis
   Threat 1). If it adds usable volleyball/sport semantics before film-room's sport-judgment
   layer is demonstrable, the hub's differentiation collapses to rights ledger + queue-worth
   alone; if those then fail criterion 3, there is no candidate left to save.
6. **Role fields go unused.** If the operator's own review passes skip the role keystroke for
   two consecutive events, the letspepper `suggestedRole` vocabulary was deadline-specific,
   not workflow-general, and delta 3 reverts to a plain tag.

---

## Steel-man: the strongest objection

**"The hub cedes the demo, and buyers buy demos."** The finished reel is what a club director
reacts to — the Club One interest was expressed at the sight of the running console and a full
media/content/social package (swot-synthesis Strength 4), not at the sight of a CSV. Under the
hub stance, the most emotionally legible artifacts — the hero cut with the mascot sting, the
speed-ramped rally, the graphics — are made in CapCut, by a human, and CapCut's brand is on
that experience. Meanwhile the operator's day fragments across film-room, a browser desk, an
NLE, and queue files — and the letspepper toolchain, this candidate's own existence proof, is
equally proof of how fragmented the hub shape feels in practice: two separate browser tools,
node scripts, browser-storage decisions that vanish on a data clear, and a hand-maintained
queue JSON (encounter §1). Wideframe — funded, shipped, $100/mo — already sells the
substrate-to-editor handoff shape footage-agnostically, so the hub's whole margin over it rides
on sport-specific judgment that is currently generic YOLO weights with no extractor golden gate
(swot-synthesis Weakness 1, Claim 1). A rival candidate that owns the last mile — templated
sports renders good enough that CapCut never opens — would demo better, price higher, and own
the moment of delight.

**The honest response, conceding what it must.** First: the hub does not demo a CSV. The demo
is what already ships — ingest to graded renders, captions, and a client report with no
terminal (coverage map: J1/J2/J3 shipped) — and that automated path plausibly covers most
deliverables; the interchange serves the hand-edit minority. The concession inside that
answer: **if the hand-edit minority is where most of the perceived value lives** — and the
Event One's own editorial starters suggest the hero content is exactly the hand-crafted
part (encounter §1 step 5) — then film-room's automated output is the commodity layer and the
objection substantially stands. Second: the last-mile rival must out-build CapCut's
vendor-claimed 12M-asset template ecosystem with a solo maintainer, against the measured finding that no analog domain
ever moved final editorial judgment into the tool (analogous-shapes §(a), three-for-three
convergence, two funded deaths). The hub only has to move decisions across a file boundary —
strictly smaller. Third, on fragmentation: this persona already lives fragmented; the hub
reduces tool-hopping by making one substrate feed every desk, rather than pretending one tool
can absorb the whole pipeline. But the fragmentation cost is real and permanent under this
stance, and criterion 3 — a buyer who shrugs at everything except the finished reel — is the
observation that would prove the objection right. It is the first thing the Club One conversation
should test.
