# North-star feature plan — specs and implementation

> This plan governs product-capability growth. Distribution and second-operator
> readiness are a separate, higher-priority contract: `launch-contract.yml` and
> `docs/launch/readiness-plan.md`. No feature wave can turn a failed launch
> lifecycle gate green or preempt a P0 release blocker.
>
> **2026-09-25:** Decision 0070 retires the analysis-dependent plan: F18 uses the operator-marked moment where present, and F19 is historical.

**What this is:** the build plan for ADR-0008 (Decided-Substrate Hub). Ten features (F10–F19, continuing the PRD's F-series) and two infrastructure items, each with spec, acceptance, and implementation sketch. Source of authority: `decisions/0008` (the decision), `decisions/0009` (the interchange contract), `research/commercial/2026-07-21-north-star/memo.md` (the evidence). `prescription.yml` carries the same items in gate-checkable form.

**Sequencing ground rule (ADR-0008):** Developer ID signing → notarization → DMG finishes first. Everything below is pipeline/console work that must not preempt it. If signing hasn't shipped within one policy-ledger re-check cycle, cut W2/W3 scope and re-plan (the scope guard adopted from candidate A's kill criterion).

| Wave | Features | Gate to start |
|---|---|---|
| W1 | F10 export, F11 roles, F12 rights, F13 copy gate, I-1 doc half | none — buildable now in parallel with signing |
| W2 | F14 queue-worth, F15 season report, F16 policy ledger, F17 XML ingest, I-1 test half, I-2 brand seam | signing shipped, or W1 done |
| W3 | F18 FCPXML/EDL, F19 cheap-gate | trigger/volume-gated (ADR-0008 triggers 7–8; F18 needs F10 consumed on one real event) |

Memo §5's five open questions were adjudicated in the 2026-07-21 operator interview — answers recorded in ADR-0008 § Adjudications. The ones that bind this plan: role/rights start in the full review pass measured at the next tournament (the next real event — not imminently scheduled, so W1 has runway); the signing checkpoint is **T+7 days from Apple Developer approval** (miss → cut W2/W3, re-plan); F18 specs FCPXML + EDL dual because a second editor is a confirmed consumer with an unsettled NLE; the Club One WTP conversation takes the next natural touchpoint ungated, so F15 is priority, not precondition.

---

## F10 — Clip-map interchange export (W1, first feature build)

**JTBD:** J3 deliver; repairs J2's value leak (the duplicate 138-clip review pass).
**Contract:** ADR-0009. Adopt the letspepper 25-column schema verbatim (`creative/editor-kits/capcut/jpo-review/jpo-clip-map.csv` is the reference instance); do not invent columns. Embed `contract_version: 1.0` as a header comment row.

**Spec.** New module `pipeline/export_clipmap.py`:
- Input: event scope (`--event <slug>` or `--all`), DB via the existing `FILMROOM_DB`/`--db` convention.
- Column mapping from substrate: `clip_id`/`file` from `clips`+`sources`; `event`/`event_date` from `events`; `team_a`/`team_b` from `clip_teams`→`teams` (operator-resolved names only); `clip_in`/`clip_out` from `reviews.adjusted_start_s/adjusted_end_s` (latest decision wins); `play_type`/`outcome` from verdict-backed tags (F3 rules — no measured-as-failed detector output); `caption_action` from `captions` where operator-edited; `footage_credit`/`rights_status` from F12 once it lands (blank until then, never guessed); role column from F11.
- **Identity columns (`players`, `participant_handles`): operator-typed values only, else blank** — ADR-0009 §4, ADR-0002's enforcement surface. Never detector output.
- Console: an "Export clip map" action on the Deliver surface, downloading the CSV; CLI parity for scripting.
- Also emit the edit-plan JSON variant (same facts, machine shape) the memo's delta 1 names.

**Acceptance:** exporting the jpo event produces a CSV a desk can import with zero hand-tweaks (the letspepper clip-mapper's Import button is the first consumer); all 116 keeps + 12 picks present with rationales; identity columns blank or operator-typed; golden interchange baseline (I-1) passes once it exists.
**Implementation sketch:** read-only over the substrate — no schema change; ~200 lines + tests. The exporter is the contract's producer, so it lands with a `contract_version` constant and a docstring pointing at ADR-0009.

## F11 — Editorial role field (W1)

**JTBD:** J2 extension (not a new job). The `suggestedRole` taxonomy a real editor invented under deadline: `hero` / `support` / `fast-open` / `reaction` / `character-beat` as the starter vocabulary (the observed set had 15 values; start small, extend from operator use, never from ML — ranker AUC 0.546/0.552 is the standing negative).

**Spec.** Append-only, latest-wins, mirroring `reviews`:
- Schema: new table `editorial_roles (id INTEGER PK, clip_id REFERENCES clips(id), role TEXT NOT NULL, decided_at TEXT DEFAULT datetime('now'))`. Append-only like `reviews` — corrections are new rows.
- Review surface: one keystroke family during the pick pass (e.g. `r` then a letter); zero required — a pick with no role is valid forever.
- Console: picks groupable by role on the Deliver surface; role emitted in F10's role column.
**Acceptance (PRD F2 guard):** the review pass with roles enabled completes at the proven 234-clips-in-a-sitting rate; if measured slower on the next real event, the field moves to the pick pass only. Placement adjudicated (ADR-0008 § Adjudications 4): starts in the full review pass, measured at the next tournament.
**Implementation sketch:** schema migration + ~30 lines in the review keyboard handler + grouping in the Deliver view + one exporter column.

## F12 — Rights fields (W1, ships with F11)

**JTBD:** **J7 publish-readiness** (new, persona-recorded). Two fields, not a ledger: `footage_credit` (whose camera) and `rights_status` (what permission we hold). The full ledger — proof attachments, permission workflows — stays behind ADR-0008 trigger 4.

**Spec.**
- Schema: new table `clip_rights (id INTEGER PK, clip_id REFERENCES clips(id), footage_credit TEXT, rights_status TEXT NOT NULL, decided_at TEXT DEFAULT datetime('now'))`, append-only latest-wins. `rights_status` starts as a small enum (`own` / `club-license` / `third-party` / `unknown`) — `unknown` is an honest value, never a blocker.
- Defaults: `config/club-profile.json` (new, part of I-2) carries per-club defaults (the common case is "operator shot it" — one keystroke confirms, zero typing).
- Review surface: same keystroke pattern as F11; club default pre-filled.
- Consumers: F10 export columns; delivery report gains a rights summary line ("14 third-party clips, 2 unknown").
**Acceptance:** same review-rate guard as F11 (they ship together, one measurement covers both); jpo backfill possible from club defaults in one command.
**Implementation sketch:** migration + shared review-keystroke work with F11 + exporter columns + one report section.

## F13 — Caption copy gate (W1, tiny)

**JTBD:** J3. Deterministic blocked-phrase lint on caption drafts, plus an approved/draft status.
**Spec.** `captions` table gains a `status TEXT DEFAULT 'draft' CHECK (status IN ('draft','approved'))` column (in-place update is correct here — the table is deliberately not append-only). Blocklist at `config/copy-blocklist.txt`, seeded from the letspepper copy-audit findings; lint runs at caption save and at export: a blocked phrase forces status back to `draft` with the match shown. Nothing auto-rewrites — the gate flags, the operator fixes.
**Acceptance:** a caption containing a seeded blocked phrase cannot reach `approved` without an override rationale; the F10 export carries only approved captions in `caption_action` (drafts export blank).
**Implementation sketch:** ~80 lines (the `lint-copy.mjs` shape, ported to the pipeline's Python), one migration, one save-path hook.

## F14 — Queue-worth governance (W2)

**JTBD:** **J8 backlog worth-judgment** (new). Gates measure compliance; nothing measures worth — 74 of 82 letspepper reels were past-due, all green on every mechanical gate, zero worth judgments.
**Spec.**
- Every approved deliverable (approved caption + rendered artifact pair, and any queued handoff item) carries a freshness window (default per destination type, override per item).
- Lapsed items resurface as a console list on the Deliver surface: one-key **keep** (re-arm window) / **retire** (with rationale) / **rework** (back to draft). Decisions land in a new append-only `worth_reviews` table — same audit shape as `reviews`.
- Delivery report gains a queue-health section: counts by fresh/lapsed/retired, oldest lapsed item.
- **Never an ML worth-scorer** — a flag and a review list. Fully inside ADR-0005: nothing posts, this governs the operator's own queue.
**Acceptance:** on a backfilled jpo queue, lapsed items surface and a full keep/retire pass is a per-item single keystroke; every retire has a recorded rationale.
**Implementation sketch:** migration (`worth_reviews`, freshness column on the deliverable manifest), console list view, report section. The exact "deliverable" join deserves a design note in the PR — it spans captions, renders, and handoff folders.

## F15 — Season-value / renewal report (W2, before the Club One WTP conversation)

**JTBD:** **J9 renewal proof** (new). The renewal artifact for the annual platform fee.
**Spec.** `pipeline/report.py` gains a season mode (`--season <year-range>` or `--club <slug>`): events covered, clips ingested/reviewed, highlights delivered, median turnaround to first real delivery (the fixed metric — MIN over real delivery jobs, per `turnaround-metric-bug.md`), queue hygiene (F14's numbers once present), album links. Same HTML shape as the per-event report; one page, club-facing plain language.
**Acceptance:** generated for the pilot club's real season in minutes; every number traces to a substrate query (no hand-typed figures); readable by the Club One director without a translator — this document sits on the table at the WTP conversation.
**Implementation sketch:** aggregation queries over existing tables + one template; the cheapest feature on the board because the substrate already holds every figure.

## F16 — Platform-policy freshness ledger (W2, tiny)

**JTBD:** none recorded — governance item, deliberately (prescription carries the `none-deferred` reason). Evidence: a policy claim found ~2 years stale on the 2026-07-21 refresh.
**Spec.** `research/platform-publishing/policy-ledger.yml`: one entry per operative claim — claim text, source URL, `fetched: <date>`, `recheck_months: N`. Console (Deliver surface footer or doctor panel) surfaces any claim past its threshold: "this guidance is N months old — re-check." Nothing auto-updates; re-checking is a human fetch that updates the date. Wideframe and Hylytr competitor-watch entries ride the same ledger (ADR-0008 trigger 6's watch mechanism).
**Acceptance:** the Trial-Reels claim and the four ADR-0005 platform claims are ledgered with dates; a stale entry visibly flags in console; the ledger is the memo's designated Wideframe/Hylytr cadence.
**Implementation sketch:** one YAML + ~40 lines in `serve.py`'s doctor/status path + seeding from the 2026-07-21 refresh.

## F17 — Sony XML sidecar ingest (W2)

**JTBD:** J1 ingest-health, J4 find. Un-deferred by ADR-0008 delta 8.
**Spec.** Ingest parses the `<clip>M01.XML` NonRealTimeMeta sidecar beside each source file when present: `CreationDate` → `sources.captured_at`, `Device`/`Lens` → `sources.camera_body`/`sources.lens`, capture fps → `sources.capture_fps` (migration adds the four nullable columns). `LtcChangeTable` timecode parsed but stored raw for later use. Absent sidecar = nulls, never an error.
**Consumers:** capture timestamps give block/court grouping in Library facets for free; body/lens flow into render provenance sidecars and F10's export.
**Acceptance:** re-ingesting jpo populates capture metadata for all 138 sources; golden check still passes 0-byte-diff (the substrate contract gains columns, existing values untouched).
**Implementation sketch:** one XML parser (~60 lines, stdlib ElementTree), migration, ingest hook, two facet additions.

## F18 — FCPXML/EDL export (W3 — after F10 is consumed on one real event)

**JTBD:** J3. The NLE half of the handoff; F10 serves the desk.
**Consumer adjudicated (ADR-0008 § Adjudications 3):** a second editor is a confirmed intended consumer with an unsettled NLE — so both formats are first-class, not FCPXML-plus-fallback: FCPXML covers Final Cut/Resolve, EDL covers Premiere and everything older. The start trigger is expected to fire at the next tournament.

**Spec.** Generate FCPXML and EDL from the picked corpus: one clip per pick with trim marks from `reviews`, an operator-marked moment where present, and role (F11) as clip notes/keywords. **Vendor-agnostic formats only** — a CapCut project format requires a named paying customer (ADR-0009 §3).
**Acceptance:** the export opens in Final Cut and Resolve with clips, trims, and markers intact; the kill test is armed — if exports go unconsumed three consecutive hand-edit events, ADR-0008 trigger 3 fires.
**Implementation sketch:** FCPXML is XML generation over the same query layer as F10; the marker source is the operator-marked moment, when present.

## F19 — Cheap-gate pre-filter (W3 — volume-gated, historical — superseded by Decision 0070)

**JTBD:** J1 economics. Trigger: first overnight ingest not done by morning, or before club #2's season — whichever first (ADR-0008 trigger 7).
**Spec.** A deterministic cascade in `pipeline/extract/` ahead of YOLO: (a) audio energy/whistle detection over the proxy's track, (b) motion-boundary gate (frame-diff over the existing 720p proxies), (c) scoreboard OCR only if (a)+(b) underperform. Output: candidate windows; the existing sampled inference (`SAMPLE_STRIDE = 3`) runs only inside windows. Honest baseline: today's shape is already sampled — the gate multiplies that saving, it doesn't invent it.
**Acceptance:** on the jpo corpus, gated extraction reproduces the golden substrate's keep/pick-relevant detections (extractor golden gate — prescription item 13's baseline is a prerequisite) at materially lower wall-clock; any window-miss that drops a golden detection fails the gate.
**Implementation sketch:** build AFTER the extractor golden gate exists — without that baseline, "didn't miss anything" is unverifiable. That ordering is the plan's one hard technical dependency.

## I-1 — Golden interchange baseline (doc W1, test W2)

ADR-0009 §6. A full-event clip-map export snapshot under `tests/golden/` with contract-vs-informational diff rules (structural columns byte-exact; free-text informational), same harness shape as the render baseline. Lands as soon as F10's output stabilizes on jpo; from then on, no exporter change ships without it.

## I-2 — Brand-kit / club-profile seam (W2) — **re-scoped at build, 2026-07-21**

**As specified:** `config/brand-assets.json` and new `config/club-profile.json` generalize from one implicit club to N named clubs: brand files, club defaults for F12, club slug for F15's season scope. The first-run wizard's brand step becomes per-club. Resolves the watermark-seam fragility (the `watermark-reel.png` near-loss) before the render chain grows.

**As built, and why not the plain build.** The N-club half was deferred; the fragility half shipped. There is no second club — not in the substrate (every event is one operator shooting for one club), not in config, not in a scheduled conversation — and ADR-0008 already gates second-club machinery on club #2 converting (self-serve tier, full rights ledger, trigger 4). A `clubs.json` holding one entry and an event-to-club column that is NULL on every row is the speculative registry F14 rejected on its own evidence: a record every producer path must remember to write, wrong the first time one forgets. Two of the spec's three sub-goals are no-ops at one club (a season scope that scopes nothing, a per-club wizard step identical to the current one); the third — the watermark fragility — has present force and is now fixed.

**What shipped:** `pipeline/club.py` names the two marks by ROLE — the vertical watermark is the *club's* co-brand, the horizontal bug is the *operator's* own wordmark. That distinction is the generalization club #2 actually needs, and it costs one module. The marks are vendored into the app's own config directory instead of referenced by absolute path into the letspepper and flickdaymedia repos: those files move, one was already nearly lost, every render hash-pins them into its manifest, and a bundled `.app` on a second machine could not resolve a sibling-checkout path at all. The setup wizard copies chosen marks in (all-or-nothing) rather than remembering where they were.

**Trigger to build the registry:** club #2 converts, or a second operator installs — the same trigger ADR-0008 arms for the rights ledger.

---

## PRD/BRD addendum (doc-only, W1 — memo delta 12)

Recorded in `docs/content/product-requirements.md` § North-star addendum:
- **Positioning:** "the decision system your whole content pipeline runs on — and your editor keeps their editor."
- **Honest-scope line:** footage-derived recap is ~15–20% of a club's content volume; "fully automate your media" is not a supported claim.
- **Interchange treadmill budget:** format maintenance is recurring cost; vendor-agnostic only; vendor-specific needs a paying customer's contract (ADR-0009 §7).
- **Bundling line:** captions, graded renders, and reports — what Submagic and Captions.ai meter — ship as substrate byproducts.
- **Pricing proposal (not validated):** $1,500–1,800/yr platform + $350–500/event; self-serve only after club #2; numbers are memo open question 4.
