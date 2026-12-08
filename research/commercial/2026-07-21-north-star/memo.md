# North-star decision memo — film-room commercial shape

**Date:** 2026-07-21. **What this is:** the deliverable of the north-star research track. Three
candidates were authored independently (`candidate-a-studio.md`, `candidate-b-hub.md`,
`candidate-c-service.md`, all in this directory), a judge panel scored them, and this memo
synthesizes the result into one recommendation with concrete PRD/BRD and `prescription.yml`
changes. The operator adjudicates; nothing here is self-executing.

**Provenance:** all three candidates, `swot-synthesis.md`, and `prescription.yml` were read in
full in this session. Claims those documents carry from underlying research keep their original
verified/carried labels; this memo does not re-fetch vendor pages. All paths relative to
`/Users/operator/Workspace/dev/wip/film-room-wt-golden/` unless absolute.

---

## 1. Recommendation

Adopt **candidate B — the Decided-Substrate Hub — with four grafts from the losing candidates.**
Film-room owns decisions and automated production (review with rationales, editorial roles,
rights facts, renders, captions, reports, queue-worth judgments) and composes with the editor
ecosystem through versioned interchange artifacts (clip-map CSV, FCPXML/EDL), never building the
editor. The judge tally is right, and it is right for the reasons that survive re-reading: B is
the only candidate whose founding scene is the encounter itself (a real operator hand-built
exactly this hub shape for 138 clips because film-room's decisions were unreachable —
`research/current-state/2026-07-21-letspepper-workflow-encounter.md` §3); it is the smallest
delta set that still claims the structural-moat whitespace (rights + queue-worth, swot-synthesis
Opportunity 3); and it is the only candidate that neither collides with the in-flight signing→DMG
track (A's own kill criterion 3 concedes scope eats that window) nor demotes it (C explicitly
drops signing from the critical path, which this memo rejects). The grafts close B's two real
holes and cheapen one of its bets: **(g1)** the cheap-gate pre-filter before YOLO from C delta 8 —
B had no answer to Threat 2, the inference-cost shape that killed Athenascope and Powder;
**(g2)** the season-value/renewal report from C delta 1 — B left the renewal artifact as an
ad-hoc query, and the renewal conversation is exactly where B's kill criterion 3 gets tested;
**(g3)** the copy/brand gate and platform-policy freshness ledger from A deltas 5 and 7 — both
cheap, both deterministic, both closing named weaknesses (publish-time copy risk; swot-synthesis
Weakness 8's silent policy decay); **(g4)** C's scope-down of the rights layer to two
review-time fields (`footage_credit`, `rights_status`) instead of B's fuller ledger — same
publish-readiness job, same encounter evidence, a fraction of the build. C's honest-scope
disclosure (footage-derived content is ~15–20% of a club's content volume,
`research/platform-publishing/club-pricing-notes.md` Finding 9, carried) goes into the BRD so
the hub pitch never oversells its coverage.

**On the tally itself:** the tally comes from `judges.md` — three Sonnet judges, one rubric each
(persona-fit, constraint-moat, market-realism), totals A 20.8, B 25.8, C 19.7, candidate-b-hub
named winner by all three. What was verified against the candidate files is the winner's
justification, not the scores themselves: B leads in all three scoring groups (8.5, 9.3, 8 vs
A's 6.5/8.3/6 and C's 5/7.7/7). The judges did not reward the wrong thing — but they
under-priced two B gaps (Threat 2 and the renewal artifact) that the graft list, to its credit,
already caught. C's low score is not a verdict on the service motion, which remains the launch
channel (the adjudicated payer model, project memory `commercialization-sequencing.md`); it is a
verdict on making the service the *whole identity*, which caps revenue at one calendar
(C's own steel-man arithmetic: $25–50K/yr ceiling) and demotes the distributable artifact the
operator already decided to build. A's loss is scope: three new JTBD and eight deltas landing
exactly when the prescription says the job is signing and first delivery.

---

## 2. What to EXPAND — PRD/BRD and feature deltas

Numbering convention adopted here (the three candidates conflicted): **J7 =
publish-readiness attestation** (B's rights JTBD), **J8 = backlog worth-judgment** (B's queue
JTBD), **J9 = renewal proof** (C's season-report JTBD, grafted). The editorial role field is a
J2 extension, not a new JTBD, per B — A's "J7 plan-the-cut" framing is dropped.

**Sequencing ground rule:** Developer ID signing → notarization → DMG (`prescription.yml` item 3)
stays the critical path and finishes first. Every delta below is pipeline/console work that does
not touch `apps/shell`; none may preempt signing. Waves: **W1** = buildable now in parallel
(console/pipeline only, small), **W2** = after signing ships or after W1, **W3** = trigger- or
volume-gated.

### Delta 1 — Clip-map interchange export (W1, first build)
- **JTBD:** J3 deliver; repairs J2's value leak (the duplicate 138-clip review pass,
  swot-synthesis Weakness 4).
- **Prescription:** already present, correctly scoped (25-column letspepper CSV + edit-plan
  JSON, impact: medium, not deferred). Change: promote to top of the build order below the
  signing items. No field edits needed — the item's why-line already cites the fired trigger.
- **Sequencing:** first feature build; all three candidates and all three SWOT lenses rank it
  fastest payback (swot-synthesis Opportunity 1).

### Delta 2 — Editorial role field at review time (W1)
- **JTBD:** J2 extension. One keystroke family per pick: `hero` / `support` / `fast-open` /
  `reaction` / `character-beat` — the `suggestedRole` vocabulary a real editor invented under
  deadline (encounter §4). Operator assigns; tool records, groups, exports. NOT ML sequencing
  (ranker AUC 0.546/0.552, a coin flip — `docs/content/output-layer-design.md`, carried).
- **Prescription item (new):**
  - what: "Editorial role field in the substrate: operator-assigned role tag per pick at review
    time (hero/support/fast-open/reaction/character-beat), grouped in console, emitted in the
    clip-map export"
  - why: "The letspepper run hand-authored this exact taxonomy per event (EDITORIAL-STARTERS.md)
    because the schema has no concept of it; recording the judgment at review time stops it
    evaporating; explicitly not ML ordering — the ranker experiment already failed at coin-flip
    AUC"
  - impact: medium
  - evidence: "letspepper review-seed.json suggestedRole vocabulary (encounter §4); coverage map
    'Editorial planning' row: absent-unexamined; output-layer-design.md AUC 0.546/0.552"
- **Acceptance criterion (PRD F2):** the review pass captures role without measurably slowing
  the proven 234-clips-in-a-sitting rate; if it slows, the field moves to the pick pass only.
- **Sequencing:** W1 — must exist before the next real event's review pass to earn its data.

### Delta 3 — Rights fields, scoped down (W1) [graft g4]
- **JTBD:** **J7 publish-readiness attestation (NEW).** Evidence the job exists: Clip Desk's
  fourth question group is "Can this be published?", re-attested from operator memory per clip
  (encounter §1 step 7, §5); `schema.sql` has zero rights/credit fields (grep-confirmed,
  carried via swot-synthesis Weakness 2).
- **Prescription:** amend the existing deferred item, do not replace it. The two-field version
  un-defers; the full ledger stays trigger-gated (§4 below).
  - what: "Rights fields at review time: per-clip footage_credit + rights_status captured in the
    review pass, stamped into the clip-map export and delivery report; club-level defaults in
    club profile"
  - why: "The deferral reason ('serves a distributed-second-operator job') is correct for the
    full ledger, wrong for the fields — a multi-club operator republishing other shooters'
    footage is the current persona; the consumer is the interchange export, not a second
    operator"
  - impact: medium (raised from low)
  - evidence: "encounter §1 step 7 ('a required field, not a required proof'); FLICKDAY MEDIA
    mixed-provenance credit rules (creator-editor-lane §1); schema.sql zero rights fields"
- **Sequencing:** W1, same review-pass change as delta 2 — ship them together.

### Delta 4 — Queue-worth governance (W2)
- **JTBD:** **J8 backlog worth-judgment (NEW).** Evidence: 74 of 82 queued Reels past-due, all
  passing every mechanical gate, zero worth judgments (encounter §3, count computed in-session);
  no incumbent models it and cloud clippers' engagement-volume models work against building it
  (swot-synthesis Opportunity 3) — the structural-moat feature.
- **Prescription item (new):**
  - what: "Queue-worth pass: freshness window per approved deliverable; lapsed items resurface
    in console for a one-key keep/retire/rework decision with recorded rationale, append-only
    like all substrate decisions; queue health in the delivery report"
  - why: "Gates measure compliance, not worth — 74 past-due reels passed every mechanical gate
    unjudged; a flag and a review list, never an ML worth-scorer (three-domain convergence:
    judgment stays human)"
  - impact: medium
  - evidence: "encounter §3; creator-editor-lane §3 (sharpest cross-incumbent gap);
    analogous-shapes §(a)"
- **ADR check:** sits fully inside ADR-0005 — it governs drafts and queues on the operator's
  machine; nothing posts.

### Delta 5 — Season-value / renewal report (W2) [graft g2]
- **JTBD:** **J9 renewal proof (NEW).** Evidence: `club-pricing-notes.md` §Adjudicated names
  this "the one genuinely new surface this payer model implies"; the flat annual fee "must be
  earned into existence" (Finding 6, carried).
- **Prescription item (new):**
  - what: "Season rollup report extending pipeline/report.py: events covered, clips reviewed,
    highlights delivered, median turnaround, queue hygiene, album links — the renewal artifact"
  - why: "The annual platform fee needs visible value at renewal; the substrate already holds
    every number, so this is the cheapest delta on the board; also the reference story for
    club #2"
  - impact: medium
  - evidence: "club-pricing-notes.md Findings 6/9; pipeline/report.py per-event report shipped;
    turnaround metric verified fixed (memory turnaround-metric-bug.md, both call sites)"
- **Sequencing:** W2, but must exist before the Club One renewal/WTP conversation (open question 1).

### Delta 6 — Copy/brand gate on caption drafts (W1, tiny) [graft g3]
- **JTBD:** J3 deliver. Deterministic blocked-phrase lint + approved/draft status per caption,
  seeded from letspepper's copy-audit findings; the `lint-copy.mjs` shape is ~80 lines
  (candidate A delta 5; encounter §2 copy-gate row).
- **Prescription item (new):**
  - what: "Caption copy gate: deterministic blocked-phrase lint on caption drafts with
    approved/draft status; blocklist seeded from letspepper copy-audit, extended as human
    judgments are discovered"
  - why: "B's interchange discipline has no gate on the caption output it already ships; a bad
    phrase under a client's brand is publish-time risk at near-zero build cost"
  - impact: low
  - evidence: "letspepper lint-copy.mjs (~80 lines, deterministic); encounter §2/§5 copy-gate
    findings"

### Delta 7 — Platform-policy freshness ledger (W2, tiny) [graft g3]
- **JTBD:** J3-adjacent governance — this delta ships without a recorded JTBD; it is justified
  as a governance item by the real pain evidence below (the Trial Reels claim found ~2 years
  stale), not by a named job. Store platform-policy research as dated snapshots with a
  re-check threshold; surface staleness in console; never auto-update claims.
- **Prescription item (new):**
  - what: "Policy freshness ledger: platform-policy claims stored as dated snapshots with
    re-check thresholds; console surfaces 'this guidance is N months old — re-check'; nothing
    auto-updates"
  - why: "One claim was found nearly two years stale on the 2026-07-21 refresh with no re-check
    mechanism (Weakness 8); flagging staleness composes with 'don't automate judgment'; also
    the mechanism for watching Hylytr's whitespace probe cadence (Threat 3)"
  - impact: low
  - evidence: "platform-policy-refresh (Trial Reels claim ~2 years stale); coverage map
    'Platform strategy' row; swot-synthesis Weakness 8, Threat 3"

### Delta 8 — Sony XML sidecar ingest (W2)
- **JTBD:** J1 ingest-health, J4 find. Promote from deferred/low: the interchange export raises
  its value (every exported row gets provenance free), and multi-court tournament grouping is
  every-weekend reality.
- **Prescription:** existing item; flip `deferred: true` off, impact stays low. Evidence line
  already correct (138 sidecars verified present; Footage Desk proved the value on this corpus).

### Delta 9 — FCPXML/EDL export with apex/play-end markers (W3)
- **JTBD:** J3. Un-park from "behind real editing demand" (`output-layer-design.md` item 5) —
  the demand arrived at the Event One. **Vendor-agnostic only** — never a
  CapCut-project-specific format (PAFACA exposure, ByteDance at reported 19.9%,
  secondary-sourced; swot-synthesis Threat 4).
- **Prescription item (new):**
  - what: "FCPXML/EDL timeline export with apex/play-end markers; vendor-agnostic formats only"
  - why: "Hand-edit handoff is a first-class hub output; CSV serves the desk, FCPXML/EDL serves
    the NLE; vendor-specific formats require a named paying customer (interchange treadmill
    budget)"
  - impact: medium
  - evidence: "output-layer-design.md build item 5 (parked, trigger fired); Wideframe .prproj
    precedent (creator-editor-lane §4, carried); Threat 4 PAFACA paragraph"
- **Sequencing:** W3 — after the CSV export has been consumed on one real event (kill test
  first; see §4).

### Delta 10 — Cheap-gate pre-filter before YOLO (W3, volume-gated) [graft g1]
- **JTBD:** J1 ingest-health economics. B's file-boundary design avoids the hosted-compute trap
  but never schedules the local fix; this schedules it.
- **Prescription item (new):**
  - what: "Deterministic pre-filter cascade before YOLO: whistle audio / scoreboard OCR /
    motion-boundary gate so full-frame inference runs only on candidate windows"
  - why: "Two funded competitors (Athenascope, Powder) died on full-frame inference cost; every
    survivor runs cheap-gate-then-expensive-confirm; owned hardware softens the bill, not the
    lesson — at multi-club event volume, overnight ingest on one Mac becomes the calendar's
    hidden bottleneck"
  - impact: medium
  - evidence: "analogous-shapes Domains 2–3 + cross-domain synthesis; swot-synthesis
    adjudication C3, Threat 2, Claim 5"
- **Sequencing:** W3 — build before club #2's season doubles ingest volume; not before the
  W1/W2 substrate features.

### Delta 11 — Interchange contract ADR + golden interchange baseline (W1 doc / W2 test)
- **JTBD:** meta — protects deltas 1, 3, 9.
- **New ADR (per candidate B):** substrate exports are a versioned public contract;
  vendor-agnostic formats first-class; vendor-specific formats trigger-gated on a paying
  customer; **identity columns filled only from operator-entered names, never detector output**
  (the letspepper schema has a `players` column — this is ADR-0002's new enforcement surface);
  import-back is unconfirmed-hint class (the principle `blueprint.yml`'s "Caption drafts (R6)"
  item and `docs/content/output-layer-design.md`'s caption section already establish for
  detector guesses — ADR-0005 itself contains no hint-class language).
- **Golden harness:** add a full-event interchange export snapshot with
  contract-vs-informational diff rules, same shape as the render baseline. Also resolve the
  `watermark-reel.png` brand-asset seam (Weakness 7) before the render chain grows — the
  multi-club brand-kit seam from C delta 4 lands here as config generalization
  (`config/brand-assets.json`, `config/club-profile.json` from one implicit club to N named).

### Delta 12 — BRD/PRD document changes (W1, doc-only)
- **Positioning:** "the decision system your whole content pipeline runs on — and your editor
  keeps their editor." Switching cost for a CapCut-invested buyer drops to near zero.
- **Name is unresolved; Flickday is disqualified (added 2026-07-26).** The public mark is an
  open decision — see `docs/launch/naming/00-market-and-architecture-screen.md`. Two things
  bind this memo. (1) *Film Room* cannot be the public name: exact-name collision with
  GameChanger's 2024 AI video-analysis tool for youth basketball and volleyball, verified at
  source. (2) *Flickday* is rejected as the software mark on channel conflict derived from this
  memo's own buyer model: clubs hire media vendors, so software sold to a club under its
  vendor's mark makes the transaction ambiguous and corrupts the WTP signal the Club One demo exists
  to produce; and the $59–79/mo self-serve tier sells to operators competing with Flickday
  Media for the same club work. Naming the software after the services company is also a weaker
  form of the service-as-identity shape §1 rejected in candidate C. A standalone mark is
  required; none is selected. Do not stamp a product name into BRD/PRD copy until it clears
  legal review.
- **Provenance line for BRD positioning (keep; this is the asset the rejection preserves):**
  "Built by a working media company as its own first customer, then made available to the
  operators it competes with." Disclose the founding-operator relationship rather than
  concealing it — stated plainly it reads as production-proven, and it is the honest answer
  when club #2 asks who built this.
- **Honest-scope line (graft from C):** footage-derived recap is ~15–20% of a club's content
  volume; "fully automate your media" is not a claim this product currently supports
  (`club-pricing-notes.md` Finding 9, carried). Protects B's steel-man concession from being
  oversold in the actual Club One pitch.
- **Interchange treadmill budget (B's BRD commitment):** format maintenance is recurring cost;
  cap at vendor-agnostic formats; vendor-specific requires a paying customer's contract.
- **Bundling line:** captions, graded renders, and reports — what Submagic ($19–69/mo) and
  Captions.ai ($24.99+/mo) meter — ship as substrate byproducts (Strength 6; prices carried,
  vendor pages are marketing).
- **Persona doc:** J7/J8/J9 added with the encounter citations above. The club stays a
  customer, never a user — no coach/parent/recruiting persona (Finding 6 attach-rate math).
- **Pricing (proposal, not validated — Weakness 3 stands):** annual platform fee in the
  $1,500–1,800/club band, per-event $350–500; self-serve tier ($59–79/mo, under Wideframe's
  $100/mo) only after club #2 converts; club-tuned detector (Frigate+ shape, ~$99–150/yr) as
  the later accuracy layer that funds closing Weakness 1. Exact numbers are open question 4.

---

## 3. What NOT to build — reaffirmed

- **A timeline editor, motion graphics, template systems.** CapCut/Premiere/Resolve won the
  last mile; no analog domain ever moved final editorial judgment into the tool
  (analogous-shapes §(a), three-for-three, two funded deaths). A's recipe-compiler is not
  adopted; if its trigger fires (§4) it compiles to the existing ffmpeg chain only, never a
  timeline.
- **ML sequencing/ranking.** Measured coin flip (AUC 0.546/0.552). Roles are operator judgment,
  recorded.
- **Auto-posting, schedulers, platform API publishing.** ADR-0005. The platform-policy refresh
  independently found no change needed. Consent model stays deliberately unbuilt.
- **Per-player identity features.** ADR-0002. Interchange identity columns are operator-typed
  only (delta 11 enforces at the new surface). Club requests for automated player spotlights
  are a decline-the-scope conversation, not an ADR revision (C's ADR table, adopted).
- **Multi-tenancy, auth, billing, hosting.** ADR-0001. A second club is a config profile, not a
  tenant. Composition-by-files means growth adds export formats, not infrastructure — the
  hosted quadrant is where Athenascope and Powder died.
- **MAS stabilizer swap.** Stays deferred. Adjudication C1: three unrelated industries converge
  on direct download; MAS-discovery value for this shape has no supporting analog.
- **Full rights ledger (proof attachments, permission workflows).** The two-field version ships
  (delta 3); the ledger stays trigger-gated (§4).
- **Vendor-specific export formats** (CapCut project files). Threat 4 PAFACA exposure +
  treadmill budget.
- **Self-serve funnel / pricing page before club #2 converts.** Weakness 3 forbids funnel
  investment on a one-anecdote revenue thesis.
- **C's demotion of signing→DMG.** Rejected. The distributable artifact is the operator's
  standing fork decision (`commercialization-sequencing.md`); the service motion is the launch
  channel, not a reason to stall the product track.

---

## 4. Triggers to arm

1. **Reopen A's recipe renders:** if, across two real events with the interchange kit shipped,
   more than ~half of deliverables still exit to a hand editor, the automated path is too thin —
   adopt A delta 2 (recipes compile to the existing ffmpeg chain; still no timeline).
2. **Reopen C as primary sequencing:** if Club One signs annual+per-event and no second *tool* buyer
   appears within 12 months, the service is the business — re-run this memo with C's demotions
   on the table.
3. **Demote the hub to renders-plus-reports:** three consecutive hand-edit events with
   unconsumed exports (B kill criterion 2). Ask per event, instrument nothing remotely
   (ADR-0001).
4. **Full rights ledger:** a second operator installs, or a club contract requires
   proof-of-permission attachments — un-defer the remainder of the prescription item.
5. **ADR-0005 bounded amendment (TikTok draft-to-inbox):** only if the pilot club asks for
   scheduled delivery, and only after the minors-consent question (club-one-director-interest.md
   question 5) is answered by the club's media release. Drafts to the operator's own inbox;
   the tool still never publishes.
6. **Wideframe ships sport detection (B kill criterion 5):** differentiation collapses to
   rights + queue-worth alone — re-run the north-star immediately. The freshness ledger
   (delta 7) is the watch mechanism; put Wideframe and Hylytr on its re-check cadence.
7. **Cheap-gate becomes urgent:** the first time an event's overnight ingest is not done by
   morning, or before a second club's season begins — whichever comes first (delta 10 promotes
   to next build).
8. **Vendor-specific interchange format:** a named paying customer whose contract covers its
   upkeep (interchange-contract ADR clause).
9. **Interchange treadmill kill:** two consecutive quarters where format maintenance costs more
   operator-hours than the duplicate-review hours it deletes — kill import-back first, then
   FCPXML/EDL (B kill criterion 4).

---

## 5. Open questions for the operator (each gates something)

1. **When does the structured Club One WTP conversation happen, and is the season report (delta 5)
   a precondition?** Gates Claim 2 — the whole revenue model rests on one anecdote and
   validation was deliberately skipped. B's kill criterion 3 (pays for renders, shrugs at the
   decision record) can only be tested in this conversation. The six questions in
   `club-one-director-interest.md` are the agenda.
2. **Do role + rights keystrokes survive a real review pass at the 234-clips-in-a-sitting
   rate?** Gates deltas 2–3's placement (review pass vs pick pass only). Measure on the next
   event, not in theory — this is the PRD F2 acceptance criterion.
3. **Who consumes the interchange kit on the next real event, and in what tool?** Gates delta 9
   (FCPXML/EDL priority vs CSV-only) and arms triggers 3 and 9. If the operator is the only
   editor and CapCut is the only NLE, the CSV desk path may be enough for a season.
4. **Rate card numbers.** The candidates propose $1,500 (A) vs $1,800 (B) annual and
   $250 (A) / $350–500 (B) / $500–900 (C) per event. The card must be set before the Club One
   conversation; Gipper's $625/$1,500/$3,000 tiers and the day-rate ladder
   (`club-pricing-notes.md` Findings 4–5, carried) bound it.
5. **Does the signing→DMG track have a date?** Everything in §2 sequences around it, and A's
   kill criterion 3 (adopted here as a scope guard) says: if signing hasn't shipped within one
   Hylytr re-check cycle, cut W2/W3 scope and re-plan. A dated checkpoint makes that guard
   mechanical instead of vibes.

---

## Sources

Read in full this session: `candidate-a-studio.md`, `candidate-b-hub.md`,
`candidate-c-service.md`, `swot-synthesis.md`, `judges.md` (this directory); `prescription.yml`
(repo root). Judge tally and per-rubric scores are sourced from `judges.md` (three Sonnet judges,
rubrics persona-fit / constraint-moat / market-realism, persisted verbatim from the run journal
of workflow wf_b9c29841-a5c). All other citations are carried from those documents with their
original labels; vendor prices are marketing figures fetched in the cited research sessions, not
re-fetched here.
