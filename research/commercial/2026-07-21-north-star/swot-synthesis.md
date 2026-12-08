# SWOT — film-room, adjudicated synthesis

**Date:** 2026-07-21. **What this is:** one merged SWOT built from three single-lens SWOTs —
operator economics (`swot-operator.md`), technical moat (`swot-technical.md`), and
market/distribution (`swot-market.md`), all in this directory. Duplicate entries are merged,
cross-lens conflicts are resolved explicitly in the Adjudications section, and each quadrant is
ranked by evidence strength × consequence: encounter evidence (labor actually spent, gates that
actually fired on the Event One run) ranks above in-repo verified artifacts, which rank above
vendor-page claims, which rank above secondary reporting. Consequence is weighted toward the
north-star decision this research feeds: what film-room becomes commercially.

**Lens tags:** [O] operator, [T] technical, [M] market. Multiple tags mean independent lenses
converged on the same finding — treated as stronger evidence than a single lens.

**Provenance:** the three lens SWOTs were read in full in this session. The underlying research
files they cite (`research/current-state/`, `research/competitive/`,
`research/platform-publishing/`, `prescription.yml`, `tests/golden/README.md`, project memory
`commercialization-sequencing.md`) were verified in the lens sessions, not re-verified here; this
document carries their citations forward and preserves their verified/unverified labels. All
paths relative to `/Users/operator/Workspace/dev/wip/film-room-wt-golden/` unless a full path is
given.

---

## Adjudications (cross-lens conflicts, resolved)

**C1 — Mac App Store block: weakness or non-issue?** Market W3 calls the GPL/vidstab MAS block
"cutting off the single largest built-in discovery channel for a paid Mac utility." Technical O3
and market S3 counter with three unrelated industries (podcast clipping, esports highlights,
local NVR) converging on direct download / open-core with zero App Store precedent for this
product shape (`research/competitive/2026-07-21-analogous-shapes.md` §(c)). **Ruling: the
precedent side wins.** Three independent domains' converged behavior is evidence; MAS-discovery
value for this shape is a hypothesis with no analog supporting it. The MAS block drops out of
Weaknesses. What survives is the residual market point: if the club channel underperforms, no
fallback self-serve channel is ready (Threat 5).

**C2 — Hylytr's "custom branding" move: opportunity or threat?** Market O2 reads it as demand
evidence usable in outreach ("the market is starting to add what film-room already ships").
Operator T3, technical T3, and market T4 read it as the first probe of film-room's whitespace.
**Ruling: threat, per the source research's own framing** ("watch item, not a whitespace-closer,"
`research/competitive/2026-07-21-sports-video-lane-refresh.md`). The move is a competitor
crossing toward film-room's position, however thinly; the marketing-wedge use is legitimate but
secondary and is noted inside Threat 3 rather than promoted to its own opportunity.

**C3 — Owned compute: strength or unmitigated risk?** Operator S4 and market S5 list owned
Apple-Silicon compute as the core economic strength versus metered-SaaS competitors. Technical T2
counters that two funded competitors (Athenascope, Powder) died on full-frame ML inference cost,
and film-room runs a lighter version of the same shape — YOLO on every sampled frame of the
720p extraction proxy (`SAMPLE_STRIDE = 3`, ~10fps effective, `pipeline/extract/features.py`),
not every raw frame, but still with no deterministic pre-filter (whistle audio / scoreboard OCR
/ motion boundary) in front of it
(`research/competitive/2026-07-21-analogous-shapes.md` Domains 2–3). **Ruling: both stand, at
different layers.** Owned hardware deletes the rented-GPU bill — that strength versus per-minute
pricing is real (Strength 3). It does not delete the compute-cost lesson; the strength stays
conditional until the cheap-gate cascade exists (Threat 2). Neither entry cancels the other.

**C4 — Empty whitespace: strength or opportunity?** Operator S5 and market S4 file "the
solo/local/sports-native intersection is still unoccupied" under Strengths; technical O4 files it
under Opportunities. **Ruling: opportunity.** The unoccupied intersection is a market condition
film-room does not own or control; classifying it as a strength overstates its durability (the
same research gives it a shelf life measured in weeks — market T4). What film-room owns is the
verification discipline that keeps the claim falsifiable and current. Filed as Opportunity 2,
with the clock as Threat 3.

**C5 — Platform-policy staleness: weakness or threat?** Operator W6 files it as a weakness;
technical T6 and market T3 file it as a threat. **Ruling: weakness.** The external fact
(platforms change policy) is unavoidable; what bites is the internal gap — no re-check mechanism
exists, so snapshots decay silently (`research/current-state/2026-07-21-film-room-coverage-map.md`
"Platform strategy" row). The external consequence (a stale caption template or a marketing claim
a prospect disproves) is folded into Weakness 7's so-what.

**C6 — Solo-first: design constraint or bus-factor weakness?** Technical W2 and market W5/T5 name
single-operator structure as a weakness (everything routes through one person; the sales channel
is bandwidth-bound). ADR-0001 makes solo-first a deliberate design constraint, not a staffing
gap. **Ruling: scope the weakness, don't dismiss it.** The architecture being solo-first is a
decision and stays out of Weaknesses. What stays in (Weakness 6) is what ADR-0001 does not
cover: no second-operator-readiness artifacts beyond the packaging wizard, and a go-to-market
channel that scales only with Nino's personal trust-building bandwidth.

**C7 — The Club One relationship: strength and weakness at once?** Market S1/S2 (warm buyer, payer
model built on incumbency) versus market W1 (the whole plan rests on one anecdote; the operator
chose to skip WTP validation before building). **Ruling: both, split cleanly.** The relationship
and the adjudicated payer model are real assets (Strength 4). The evidence that anyone will pay
is one conversation (`research/current-state/club-one-director-interest.md`), and the fork decision
explicitly skipped validating it — that stays a top-ranked weakness (Weakness 3). This is the
single largest evidence gap in the north-star decision (Claim 2, below).

---

## Strengths

1. **The review substrate is an adjudicated, rationale-bearing record that a real editor has
   already validated by rebuilding it by hand.** [O][T] Append-only keeps/picks with recorded
   rationales, proven on a 234-clip pass in one sitting; the letspepper Footage Desk
   independently re-implemented the same rating/rationale structure for 138 clips because
   film-room's 116 keeps / 12 picks were unreachable from that context.
   *(`research/current-state/2026-07-21-film-room-coverage-map.md` "Review" row;
   `research/current-state/2026-07-21-letspepper-workflow-encounter.md` §3)*
   So what: this is the one asset no incumbent generates (Opus Clip, Descript, Captions/Submagic
   throw away or never capture *why*), and its value is encounter-proven — a manual editor asked
   for it by rebuilding it. Highest evidence grade in the whole SWOT.

2. **The golden regression harness and the vendored-runtime Mac app verify each other — a
   compounding pair, not two separate assets.** [T] The golden-master contract (full-event
   substrate snapshot, 10-clip render baseline, contract-vs-informational diff rules) has already
   caught one real silent break (watermark asset path), and the vendored stack (CPython 3.12,
   static ffmpeg, torch/ultralytics, YOLO weights, first-run wizard — landed with commit hashes)
   passed the golden check through itself. *(`tests/golden/README.md`; `prescription.yml` items
   1–6; `research/current-state/portability-audit.md` cold-walk: 3 interventions, 19 minutes,
   all install-time)* So what: film-room can prove a refactor or a packaging change didn't alter
   output — the "works on my machine" failure that kills most local-AI tools at distribution has
   a measured, closing fix, not a hope. Caveats tracked as Weakness 5.

3. **Owned compute inverts every metered competitor's cost structure.** [O][M][T] Competitors
   meter source minutes (Opus Clip 1 credit/minute, Descript per-tier hour caps); film-room runs
   on the operator's own Apple-Silicon hardware with a shipped mps→cpu degrade path
   (`pick_device()`, commit `f5aca5e`). A heavier event costs time, not a larger bill.
   *(`research/competitive/2026-07-21-analogous-shapes.md` Domain 1 §(b); `prescription.yml`
   item 5)* So what: film-room can price on value per event instead of defending a per-minute
   meter against churn. Conditional per adjudication C3 — the compute-cost lesson still applies
   locally (Threat 2).

4. **A warm, already-trusting first buyer exists, and the payer model was built to exploit that
   incumbency.** [M] The Club One director saw the running console and expressed heavy interest
   in a full media/content/social package; the adjudicated payer model (flat annual platform fee
   plus per-event fee, "contractor-services-with-tooling") rests on Nino already being an
   incumbent vendor, not a cold seller. *(project memory `commercialization-sequencing.md`;
   `research/current-state/club-one-director-interest.md`)* So what: launch revenue depends on
   converting an existing relationship, the cheapest acquisition channel available — but see
   Weakness 3 and adjudication C7 for the evidence gap underneath it.

5. **Direct-download DMG distribution matches every surviving analog across three unrelated
   industries.** [O][M][T] Descript/Riverside/OpusClip (direct SaaS), Medal (free direct app),
   Frigate (self-hosted open-core) — zero App Store precedent for this product shape. Developer
   ID signing is already in the prescription. *(`research/competitive/2026-07-21-analogous-shapes.md`
   §(c); `prescription.yml` "Developer ID signing + notarization + DMG")* So what: no 30%
   platform cut, no review cycle blocking a fix, and the channel choice is the converged norm,
   not a compromise (adjudication C1).

6. **The last-mile steps competitors sell as whole products are already shipped as byproducts of
   the substrate.** [O] Caption drafts per platform (`pipeline/captions.py` — never fabricates,
   never auto-posts, per ADR-0005) cover exactly what Submagic ($19–69/mo) and Captions.ai
   ($24.99–279.99/mo) charge for; the grading ladder plus stabilize→fade→brand→upload chain
   replaces the render-step case for a paid NLE seat; `pipeline/report.py` plausibly replaces
   on the order of an hour of manual client writeup per event — an operator estimate, unmeasured
   in any evidence file. *(`research/current-state/2026-07-21-film-room-coverage-map.md`
   "Captions/copy," "Render," "Reporting" rows;
   `research/competitive/2026-07-21-creator-editor-lane.md` §2)* So what: at $0 marginal cost,
   film-room already bundles what the creator-tool lane meters — a pricing-story asset even
   before any new feature ships.

7. **One HTML surface, two shells is ADR-locked, not accidental.** [T] ADR-0003 requires that a
   native Tauri/WKWebView wrap "must not fork the UI." *(`decisions/0003-output-layer-shape.md`
   §Decision item 3 and §Consequences)* So what: film-room structurally avoids the
   double-maintenance tax native-first or web-then-rewrite competitors pay. Lowest-consequence
   strength; listed for completeness.

---

## Weaknesses

1. **The claimed differentiator — sports-native judgment — is not yet built or protected.**
   [T] Extraction runs generic YOLO weights, not a sport-tuned model; the extractor's golden gate
   is explicitly still open even after the device-selection fix landed. The whitespace thesis
   rests on sport-specific judgment (rally structure, contact point) that generic YOLO does not
   encode. *(`prescription.yml` item 5 evidence line;
   `research/competitive/2026-07-21-creator-editor-lane.md`)* So what: the one capability the
   entire positioning depends on is an assumption without a regression contract — and Threat 1
   shows the architectural strengths around it are already matched by a shipped competitor. Most
   consequential weakness in this SWOT.

2. **The features named as the sharpest whitespace — rights ledger and queue-worth judgment —
   are deferred, not built.** [O][T][M] All three lenses converge. `schema.sql` has zero
   rights/credit/license fields (grep-confirmed in the lens session); the rights layer is
   `impact: low, deferred: true` in `prescription.yml`; publish-queue governance is flagged
   absent-unexamined. The letspepper evidence that the gap costs real hours is concrete: credit
   verification is pure operator memory every time, and 74 of 82 queued Reels sit past-due,
   passing every mechanical gate with nobody judging worth.
   *(`research/current-state/2026-07-21-film-room-coverage-map.md` "Rights/credits" and
   "Publish-queue governance" rows; `research/current-state/2026-07-21-letspepper-workflow-encounter.md`
   §3; `research/competitive/2026-07-21-creator-editor-lane.md` §3–4)* So what: today's pitch
   must sell on architecture alone; the differentiation story ("we solved what every incumbent's
   customers complain about") is a research finding, not an asset. Deferral is by design (no
   second-publisher persona yet) — but the trigger hasn't fired and nothing is scheduled.

3. **The commercialization plan rests on one anecdote, and validation was deliberately
   skipped.** [M] The fork decision — skip the WTP conversation, build the standalone Mac app —
   supersedes the wait-on-triggers plan; the only demand evidence is one captured conversation.
   No packaging, pricing page, or self-serve funnel exists; all nine `prescription.yml` items are
   install/runtime/interchange work. *(project memory `commercialization-sequencing.md` "FORK
   DECIDED BY OPERATOR"; `research/current-state/club-one-director-interest.md`;
   `prescription.yml`)* So what: film-room is building a distributable product against a single
   club's expressed interest, with no mechanism to find buyer #2 even if Club One converts.

4. **The substrate's value leaked on a real event: the review pass got duplicated, and the
   interchange export that fixes it is scoped but unbuilt.** [O][T] The letspepper Footage Desk
   duplicate pass (Strength 1's evidence, read from the cost side) happened because film-room's
   decisions were unreachable; FCPXML/EDL manual-edit handoff remains parked "behind real editing
   demand," so every hand-edit still starts from scratch in CapCut.
   *(`research/current-state/2026-07-21-letspepper-workflow-encounter.md` §3;
   `research/current-state/2026-07-21-film-room-coverage-map.md` "Manual-edit handoff" row;
   `prescription.yml` "Clip-map interchange export," impact: medium, not deferred)* So what: the
   exact hours the review loop exists to save were spent twice on the operator's own event. The
   fix is the fastest-payback item on the board (Opportunity 1), which caps this weakness's rank.

5. **Editorial planning has a measured negative result behind it and no tool support.**
   [O][T][M] Sequencing-as-ML-ranking was tried and failed (AUC 0.546/0.552 — a coin flip);
   no hero/support/fast-open role taxonomy exists in schema, PRD, or ADRs; letspepper's
   `EDITORIAL-STARTERS.md` shows the whole planning layer is hand-authored per event.
   *(`research/current-state/2026-07-21-film-room-coverage-map.md` "Editorial planning" row,
   citing `output-layer-design.md` "Explicitly not building")* So what: the highest-judgment
   planning step re-costs every event, no moat can be claimed here, and a buyer's obvious demo
   question ("does it help me sequence a cut?") has no prepared answer.

6. **Every commercial path routes through one person, and the sales channel scales only with his
   bandwidth.** [T][M] No second-operator-readiness artifacts exist beyond the packaging wizard;
   the payer model depends on Nino personally being a trusted incumbent at each club — a linear
   channel, not a compounding one. Scoped per adjudication C6: solo-first architecture is
   ADR-0001 design, not the weakness; commercial-path readiness is.
   *(`prescription.yml` header framing; project memory `commercialization-sequencing.md`;
   `decisions/` ADR-0001)* So what: growth beyond club #1 is bounded by personal trust-building
   time, and no near-term channel exists that isn't.

7. **The golden baseline is narrow, and its own fixture chain carries the failure class it was
   built to catch.** [T] The baseline covers one camera body's rotation behavior on one event
   (vertical watermark path baselined; horizontal corner-bug path not), and the brand-asset
   config coupling that caused the original silent break is patched, not resolved — the
   permanent home for `watermark-reel.png` is an undecided follow-up.
   *(`tests/golden/README.md` "Known gaps")* So what: the confidence Strength 2 provides is real
   but narrower than it sounds; a second silent break of the same shape remains possible until
   the brand-kit seam decision lands.

8. **No mechanism notices platform-policy drift.** [O; reclassified from T/M threats per C5]
   The 2026-07-21 policy refresh had to re-fetch five claims by hand and found one prior claim
   (Trial Reels "2026-current") nearly two years stale; nothing schedules a re-check.
   *(`research/platform-publishing/2026-07-21-platform-policy-refresh.md`;
   `research/current-state/2026-07-21-film-room-coverage-map.md` "Platform strategy" row)*
   So what: a stale caption default degrades content silently, and a marketing claim citing a
   dead platform rule erodes buyer trust the first time a prospect checks. Low severity today,
   structural, and the same silent-decay shape as Weakness 7.

---

## Opportunities

1. **The clip-map interchange export converts the duplicate-labor weakness into leverage, with
   the schema risk already retired.** [O][T][M] All three lenses rank it first or near-first.
   Scoped in `prescription.yml` (impact: medium, not deferred), adopting letspepper's own
   25-column CSV rather than inventing one — a schema a real production run already uses.
   Composes with CapCut/Submagic instead of competing: film-room owns triage, rights facts, and
   match facts; the editor keeps their cutting tool. *(`prescription.yml` "Clip-map interchange
   export"; `research/current-state/2026-07-21-letspepper-workflow-encounter.md` §3;
   `research/competitive/2026-07-21-creator-editor-lane.md` §4)* So what: fastest payback on the
   board — the labor it removes was measured on a real event, and it lowers the switching-cost
   objection for any CapCut-invested buyer. Build it vendor-agnostic (EDL/FCPXML, not
   CapCut-project-specific) per Threat 4.

2. **The solo/local/sports-native intersection remains unoccupied, verified five days after the
   previous check.** [O][T][M; classified opportunity per C4] Re-fetching Hudl/Balltime, Veo,
   Trace, Hylytr on 2026-07-21: no vendor crossed from team-priced/hosted into
   solo-operator/local-owned. "Every sports-capable tool is hosted; every local tool is
   sports-blind." *(`research/competitive/2026-07-21-sports-video-lane-refresh.md` "Bottom
   line")* So what: the positioning claim underpinning any pitch is current and falsifiably
   re-tested, not carried forward on faith — but it is a market condition with a clock
   (Threat 3), not an owned asset.

3. **Rights ledger + queue-worth judgment is whitespace that cloud incumbents are structurally
   discouraged from closing.** [O][T] No incumbent models rights-as-a-gate, queue staleness as
   judgment distinct from mechanical pass/fail, or sport-specific action semantics — and a cloud
   clipper's engagement-volume business model works against building deliberate-judgment
   features, where film-room's substrate-owning, ADR-0002-constrained architecture is aligned
   with them. *(`research/competitive/2026-07-21-creator-editor-lane.md` §3)* So what: the one
   product move with zero competitive answer where the moat would be structural (business-model
   misalignment for competitors), not just temporal. Converts Weakness 2 if built.

4. **The Frigate+ accuracy-personalization shape is the validated monetization analog — and it
   funds closing the sport-model gap.** [O][T][M] Sell a detector fine-tuned on a club's own
   footage/jerseys/gyms (operator keeps the trained artifact) as a one-time or annual accuracy
   layer, not a usage meter; pair with the free-base/paid-control pattern both Riverside and
   Frigate+ validate. *(`research/competitive/2026-07-21-analogous-shapes.md` §(b) and
   adopt/reject table)* So what: Weakness 1 (generic YOLO) and the business model that pays to
   fix it are the same finding — the roadmap item and its revenue are one move.

5. **A converted Club One deal is a repeatable template, not a one-off.** [M] The
   annual-fee-plus-per-event shape is designed as a repeatable contractor-services package; a
   successful first conversion becomes the reference story that lowers trust cost at the next
   club. *(project memory `commercialization-sequencing.md` "PAYER MODEL ADJUDICATED")* So what:
   the warm-lead motion can chain — within the bandwidth ceiling Weakness 6 names. Wideframe's
   $100/mo local-app price point anchors the category if a self-serve tier ever ships.
   *(`research/competitive/2026-07-21-creator-editor-lane.md` "Wideframe — the direct comp")*

6. **Two small tailwinds: Meta's original-content ranking shift, and free capture metadata
   already in every card dump.** [M][O] Meta reports it raised original-content prevalence ~10
   percentage points in Q4 rankings — content made from a club's own raw footage would be
   algorithmically favored over recuts under Meta's own claimed ranking behavior, a usable
   pitch point but platform self-marketing, not independently measured.
   *(`research/platform-publishing/2026-07-21-platform-policy-refresh.md` item 3, primary source
   fetched in the lens session)* Sony XML sidecars already ship in every ingest; the letspepper
   Footage Desk proved their value (block/court grouping, provenance) from the identical file
   type. *(`prescription.yml` "Sony XML sidecar ingest," deferred/low;
   `research/current-state/2026-07-21-letspepper-workflow-encounter.md` item 2)* So what: cheap
   wins; neither moves the north-star, both compound it.

---

## Threats

1. **Wideframe already ships the architectural half of film-room's moat; only sport-specificity
   is left to defend, and Weakness 1 says it isn't built.** [T] Local-first, on-device,
   Apple-Silicon-native, analysis-as-substrate, solo-professional price — matched by a shipped,
   funded product that is footage-agnostic where film-room is sports-specific.
   *(`research/competitive/2026-07-21-creator-editor-lane.md` "Wideframe — the direct comp")*
   So what: the single most consequential finding across all three lenses. Local-first
   Apple-Silicon architecture is table stakes against the closest comp; Wideframe adding sport
   detection is plausibly faster than film-room closing its own distribution and sport-model
   gaps. Everything in the north-star decision prices off this.

2. **Full-frame ML inference is the shape two funded competitors died on, and film-room runs it
   without the cheap-gate pre-filter every survivor uses.** [T][O] Athenascope ($2.5M raised)
   and Powder died on inference compute cost; Medal (game-event triggers) and Frigate
   (OpenCV-motion-before-detector cascade) survived on cheap-deterministic-gate-first. film-room
   shows no whistle-audio / scoreboard-OCR / motion-boundary pre-filter before YOLO. Owned
   hardware softens the bill but not the lesson (adjudication C3).
   *(`research/competitive/2026-07-21-analogous-shapes.md` Domains 2–3)* So what: the local-cost
   advantage erodes with event volume until the cascade exists — and the cascade is also the
   architecture the whole analog set converged on, so building it is de-risked.

3. **The whitespace has a clock: Hylytr is the first vendor probing it.** [O][T][M; classified
   threat per C2] "Custom branding" is present on Hylytr's $49/mo Team tier in the 2026-07-21
   read and was not called out in the 2026-07-16 read — that gap shows only that the feature
   wasn't noted then, not that it launched in the window; it may be new, or an earlier omission.
   Either way it is thin, cloud-only, club-administered, but the first brand-identity feature in
   the set aimed at something other than the athlete, from a vendor with existing club/coach
   relationships. *(`research/competitive/2026-07-21-sports-video-lane-refresh.md` "the one
   actual delta")* So what: a moat built on "nobody else does this yet" has a shelf life —
   but with one five-day observation the cadence itself isn't established; "weeks, not
   quarters" is a plausible read of a single datum, not a measured rate. Secondary use: the
   same fact is demand evidence for outreach copy. film-room currently has no scheduled
   re-check mechanism (Weakness 8) to watch this with.

4. **CapCut — the composition strategy's downstream destination — carries unresolved
   regulatory exposure.** [O][T][M] ByteDance-owned; pulled from US app stores 2025-01-19 under
   PAFACA and restored days later; the reported divestiture leaves ByteDance at 19.9%, one point
   under the statutory 20% threshold — secondary-sourced, explicitly not a primary filing.
   *(`research/competitive/2026-07-21-creator-editor-lane.md` ownership/ban-risk paragraph,
   labeled unverified-primary in the lens session)* So what: build the handoff vendor-agnostic
   (EDL/FCPXML) and caveat any pitch that leans on "hands off cleanly to CapCut"; re-verify
   against a primary filing before treating the composition strategy as durable infrastructure.

5. **Category churn is severe, the gaps that would blunt it are open, and no fallback channel
   exists if the club channel stalls.** [M] A competing vendor's (reap.video) published report
   claims ~70% of generated clips across the category need manual cleanup, roughly 1-in-5 clear
   a performance threshold — hearsay from a rival, not an admission against interest — and
   buyers in this category cancel fast. film-room would enter with editorial planning and
   queue-worth governance absent
   (Weaknesses 2, 5), risking early churn that poisons the reference-story chain Opportunity 5
   depends on. Meanwhile the only channel not dependent on Nino's personal relationships (MAS
   self-serve) is deferred with no trigger date. *(`research/competitive/2026-07-21-analogous-shapes.md`
   "Where automation stops, judgment starts"; `prescription.yml` "MAS stabilizer swap," deferred)*
   So what: a failed first trial costs more than a delayed one; and if Club One underperforms, nothing
   is ready to activate behind it.

6. **The human-judgment floor is permanent — film-room cannot out-automate its way past it.**
   [O] Every surviving analog across three industries converged on human-confirms-before-ship;
   zero counterexamples; two funded companies died trying to skip the human step. Review,
   credit verification, and queue-worth hours are a floor to minimize, not a gap to delete.
   *(`research/competitive/2026-07-21-analogous-shapes.md` §(a))* So what: this bounds every
   automation promise in the pitch and every internal roadmap fantasy — the honest economic
   claim is "smallest possible operator-time floor," and products that claimed otherwise are
   dead. A forward echo: YouTube's AI-disclosure rules make a disclosure-flag field cheap to
   plan now and costly to retrofit if generative elements ever ship.
   *(`research/platform-publishing/2026-07-21-platform-policy-refresh.md` §5)*

---

## The five claims the north-star decision depends on

Ranked by how much of the decision falls over if the claim is wrong.

1. **Sport-specific judgment is the only defensible layer, and it is currently unproven.**
   Architecture (local, Apple-Silicon, substrate-owning) is table stakes against Wideframe;
   the differentiator is generic YOLO weights with no extractor golden gate and no sport-tuned
   model. If film-room cannot demonstrably out-judge a footage-agnostic tool on volleyball, the
   positioning collapses to "cheaper Wideframe." *(Threat 1, Weakness 1)*

2. **Club One converts from expressed interest to a paid annual+per-event commitment.** The entire
   launch revenue model rests on one conversation; WTP validation was deliberately skipped in
   favor of building. If this claim fails, there is no buyer #2 mechanism, no fallback channel,
   and the standalone-app investment has no revenue thesis behind it. *(Strength 4, Weakness 3,
   Threat 5)*

3. **The whitespace stays open long enough to ship into it.** Re-verified unoccupied on
   2026-07-21, but Hylytr is probing (one unattributed feature appearing between two reads,
   not a measured cadence — see Threat 3) and the shelf life could plausibly be short. The
   claim is falsifiable and currently true; the decision depends on it staying true through
   packaging, signing, and first delivery. *(Opportunity 2, Threat 3)*

4. **The rights-ledger + queue-worth gap is the real commercial differentiator, and cloud
   incumbents' business models genuinely prevent them from closing it.** This is what upgrades
   the moat from temporal (nobody yet) to structural (nobody profitably can). Today it is a
   research finding, deferred in the prescription — the decision depends on believing it enough
   to schedule it. *(Weakness 2, Opportunity 3)*

5. **The human-judgment floor is permanent, and the cheap-gate-before-expensive-confirm cascade
   is the required compute shape.** Every analog that skipped either one is dead. This bounds
   what film-room may promise (drafts and decisions support, never autonomy — consistent with
   ADR-0002/0005) and dictates the next architectural move (deterministic pre-filter before
   YOLO) before event volume grows. *(Threats 2, 6)*

---

## Inputs

- `research/commercial/2026-07-21-north-star/swot-operator.md` (read in full, this session)
- `research/commercial/2026-07-21-north-star/swot-technical.md` (read in full, this session)
- `research/commercial/2026-07-21-north-star/swot-market.md` (read in full, this session)

Underlying evidence files cited above are carried from those three documents, which verified
them in their own sessions; this synthesis did not re-fetch them.
