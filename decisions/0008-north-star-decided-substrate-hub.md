# ADR-0008 — North star: the Decided-Substrate Hub (candidate B, four grafts)

**Status:** accepted · 2026-07-21 · operator adjudicated ("document the decisions … then plan the features")
**Context:** the north-star research track (workflow wf_b9c29841-a5c, 18 agents, committed a7db8a6) authored three competing commercial shapes for the standalone app, judged them on three rubrics, and produced a decision memo. Full argument: `research/commercial/2026-07-21-north-star/memo.md`; judge reports persisted in `judges.md` (same directory). This ADR records what was decided, what was decided against, and why — the memo remains the evidence trail; this file is the commitment.

## In plain words

**We decided what this product is: the place decisions live — your editor keeps their editor**
We compared three futures and wrote each one up before choosing. One: grow into a
full editing studio. Two: stay a service where one person runs events for clubs.
Three: own the judgment calls — which clips matter and why, whose footage it is,
what is still worth posting — and hand that decided work to whatever editing tool
people already use, in files those tools read. We chose the third, because it is
what a real event this month proved people need: an editor re-reviewed 138 clips
from scratch because our decisions were locked inside this tool. We also wrote down
what we will not build — no editing timeline, no software that ranks plays by
itself, no auto-posting, no tracking individual kids, no online service — and why.
Prices are written down as a proposal only; nobody has been asked to pay yet.
Nothing in this plan is allowed to slow down getting the signed Mac app out the
door.

## Decision

Film-room's commercial shape is **the Decided-Substrate Hub**: the tool owns *decisions and automated production* — review with rationales, editorial roles, rights facts, renders, captions, reports, queue-worth judgments — and composes with the editing ecosystem through **versioned interchange artifacts** (clip-map CSV now; FCPXML/EDL trigger-gated). It never becomes the editor. "Your editor keeps their editor" is the positioning sentence.

Four grafts from the losing candidates are adopted as part of the decision:

- **g1 — cheap-gate pre-filter before YOLO** (from C): deterministic whistle-audio / scoreboard-OCR / motion-boundary gate so full inference runs only on candidate windows. Closes the inference-cost threat B left unanswered — the shape that killed Athenascope and Powder. Volume-gated (W3).
- **g2 — season-value / renewal report** (from C): the renewal artifact for the annual platform fee. Must exist before the Club One WTP conversation.
- **g3 — caption copy gate + platform-policy freshness ledger** (from A): both tiny, deterministic, closing named weaknesses (publish-time copy risk; silent policy decay — one claim found ~2 years stale).
- **g4 — rights scoped to two review-time fields** (from C): `footage_credit` + `rights_status` captured at review; the full rights ledger (proof attachments, permission workflows) stays trigger-gated.

**Sequencing ground rule:** Developer ID signing → notarization → DMG stays the critical path and finishes first. Every north-star feature is pipeline/console work that must not preempt it. Waves: W1 buildable now in parallel, W2 after signing or W1, W3 trigger/volume-gated. The plan: `docs/content/north-star-feature-plan.md`.

**New jobs recorded** (persona `solo-media-operator`, evidence in the memo): **J7 publish-readiness attestation**, **J8 backlog worth-judgment**, **J9 renewal proof**. The editorial role field is a J2 extension, not a new job.

## What was decided against, and why

### Candidate A — the Whole-Workflow Studio (rejected)

The tool grows toward the edit: recipe-compiled renders, richer editorial planning, three new JTBD, eight deltas. Judge tally 20.8/30. Rejected on **scope-vs-window**: A's own kill criterion concedes its scope eats the signing→DMG window, and it lands exactly when the prescription says the job is signing and first delivery. Its underlying bet — that operators want final editorial judgment inside the tool — is contradicted three-for-three by the analogous domains studied (podcast repurposing, esports, NVR), including two funded deaths. Two of its cheap, deterministic ideas were grafted (g3); its recipe-render idea is not adopted but has an armed reopen trigger (below).

### Candidate C — the Operator-Service Platform (rejected as identity, kept as channel)

The business is the operator running events as a service; the app is internal tooling; signing demoted. Judge tally 19.7/30. Rejected on **ceiling and inversion**: its own steel-man arithmetic caps revenue at one calendar (~$25–50K/yr), and demoting the distributable artifact reverses the operator's standing fork decision (build the app — `commercialization-sequencing.md`). The service motion **remains the launch channel** — club pays per-event + annual platform fee, contractor-services-with-tooling — but it is the channel, not the identity. Three of C's ideas were grafted (g1, g2, g4) plus its honest-scope disclosure: footage-derived recap is ~15–20% of a club's content volume, and the pitch never claims more.

### The not-build list (reaffirmed, with sources)

- **Timeline editor, motion graphics, templates** — the last mile belongs to CapCut/Premiere/Resolve; no analog domain moved final editorial judgment into the tool.
- **ML sequencing/ranking** — measured coin flip (AUC 0.546/0.552, `output-layer-design.md`). Roles are operator judgment, recorded.
- **Auto-posting / schedulers / platform-API publishing** — ADR-0005; the 2026-07-21 platform-policy refresh independently found no change needed.
- **Per-player identity** — ADR-0002; interchange identity columns are operator-typed only (enforced at the new surface by ADR-0009). Club requests for automated player spotlights are a decline-the-scope conversation.
- **Multi-tenancy, auth, billing, hosting** — ADR-0001 survives intact; the club buys outcomes, not software.
- **Mac App Store as v1 channel** — GPL wall (ADR-0003/0007 record); three unrelated industries converge on direct download.
- **Full rights ledger** — two fields ship (g4); the ledger waits for its trigger.
- **Vendor-specific export formats** — PAFACA/ByteDance exposure + the interchange treadmill budget (ADR-0009).
- **Self-serve funnel / pricing page before club #2 converts** — the revenue thesis rests on one anecdote; funnel investment is forbidden until a second conversion.

## Pricing direction (proposal, not validated)

Annual platform fee $1,500–1,800/club + per-event $350–500; self-serve tier ($59–79/mo, under Wideframe's $100/mo) only after club #2 converts; club-tuned detector (~$99–150/yr, Frigate+ shape) as a later accuracy layer. Exact numbers are open question 4 in the memo and must be set before the Club One conversation, bounded by Gipper's tiers and the day-rate ladder. Willingness-to-pay is still one anecdote — this is a proposal, and the memo says so.

## Triggers armed (each reopens a specific decision)

1. **Reopen A's recipe renders:** two real events with the interchange kit shipped where >~half of deliverables still exit to a hand editor → recipes compile to the existing ffmpeg chain (still no timeline).
2. **Reopen C as primary sequencing:** Club One signs annual+per-event and no second tool buyer appears within 12 months → re-run the memo with C's demotions on the table.
3. **Demote the hub to renders-plus-reports:** three consecutive hand-edit events with unconsumed exports.
4. **Full rights ledger:** a second operator installs, or a club contract requires proof-of-permission attachments.
4b. **Club registry (added at the I-2 build, 2026-07-21):** club #2 converts, or a second operator installs. Until then film-room serves one implicit club: the two brand marks are named by role (club co-brand vs operator wordmark, `pipeline/club.py`), which is the whole generalization a second club needs, and no `clubs.json` / event-to-club column is built — a one-entry registry whose club column is NULL on every row is a record that lies. Same reasoning the queue-worth build used to derive its queue instead of storing it.
5. **ADR-0005 bounded amendment (TikTok draft-to-inbox):** only if the pilot club asks for scheduled delivery AND the minors-consent question is answered by the club's media release; drafts to the operator's own inbox; the tool still never publishes.
6. **Wideframe ships sport detection:** differentiation collapses to rights + queue-worth alone — re-run the north-star immediately. The freshness ledger (F16) carries the Wideframe/Hylytr watch cadence.
7. **Cheap-gate becomes urgent:** first overnight ingest not done by morning, or before a second club's season — whichever first.
8. **Vendor-specific interchange format:** a named paying customer whose contract covers its upkeep (ADR-0009 clause).
9. **Interchange treadmill kill:** two consecutive quarters where format maintenance costs more operator-hours than the duplicate-review hours it deletes → kill import-back first, then FCPXML/EDL.

## Adjudications — operator interview, 2026-07-21 (closes memo §5)

1. **Club One WTP conversation: next natural touchpoint — no artifact gate.** The conversation is not preconditioned on the season report (F15) or the DMG; it happens when the calendar offers it, with whatever exists then (the per-event jpo report is the fallback artifact). F15 keeps its W2 priority so it likely exists by then — it's just not a blocker. The first conversation *gathers the six answers* (`club-one-director-interest.md`); it does not present numbers.
2. **Rate card: held until after the WTP answers.** Numbers land in the follow-up conversation, not the first. The researched bands ($1,500–1,800/yr, $350–500/event) stand as the working proposal, bounded by Gipper's tiers and the day-rate ladder.
3. **Interchange consumers: all three.** The operator's CapCut desk flow, the letspepper clip-mapper import, AND a second editor in an NLE — whose tool is not yet settled. Consequence: F18 specs against FCPXML + EDL dual (vendor-agnostic both, covering Final Cut/Resolve either way and Premiere via EDL); its start trigger (CSV consumed on one real event) is expected to fire at the next tournament. The unconsumed-export kill test (trigger 3) is armed with three named consumers to check against.
4. **Role + rights keystrokes: start in the full review pass, measured.** The next event's review pass runs with both fields live, measured against the 234-clips-in-a-sitting baseline; demotion to pick-pass-only is the fallback if the rate drops. Instrumented, not debated — as specced.
5. **Signing checkpoint: T+7 days from Apple Developer approval.** The scope guard is now mechanical: Developer ID cert + notarized DMG within one week of the account clearing (the surface is pre-verified; only the cert is missing). A miss cuts W2/W3 scope and forces a re-plan.
6. **Next measurement event: a tournament, later** (not imminently scheduled). W1 features (F10–F13) must land before its review pass to earn their data; the runway is comfortable but not open-ended.

## Consequences

- `prescription.yml` gains the north-star items (roles, rights fields, queue-worth, season report, copy gate, policy ledger, FCPXML/EDL, cheap-gate, interchange baseline); Sony XML ingest un-defers; the clip-map export is the first feature build after signing.
- ADR-0009 (interchange contract) is written alongside this decision — deltas 1, 3, and 9 all build against it.
- The persona file gains J7/J8/J9 with encounter citations; the PRD gains the positioning, honest-scope, treadmill-budget, bundling, and pricing addendum.
- The five open questions in memo §5 are the operator's queue; questions 1 (Club One WTP timing), 2 (keystroke cost at review pace), and 5 (a dated signing checkpoint) gate the most.
