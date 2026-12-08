# film-room coverage map — full operator workflow vs. current build

**2026-07-21.** What this is: a stage-by-stage check of film-room's actual coverage against the
full workflow a solo sports-media operator runs, from card dump to archived deliverable. The lens
is the letspepper Event One pipeline (`/Users/operator/Workspace/dev/apps/letspepper/creative/`,
2026-07-18, 138 clips) — a real event run through a real hand-built workflow, used here only to
name the stages a video pipeline has to cover, not re-audited for its own findings.

Every claim below cites a repo path. "Verified" is used only for evidence read in this session.
No claim about letspepper internals is asserted beyond what the pipeline-workflow lens supplies:
the shape of the stages, not a re-audit of that repo.

Status legend:
- **shipped** — built, in the running console, cited to code/ADR/portal `operate.items`.
- **partial** — some of the stage exists; gap named.
- **prescribed** — named in `prescription.yml` as planned/deferred work with a trigger.
- **absent-by-design** — deliberately not built; cites the ADR that rejects it.
- **absent-unexamined** — no repo evidence it was ever considered. Research target.

## Coverage matrix

| Stage | Status | Evidence |
|---|---|---|
| **Ingest** | shipped | F1 in `docs/content/product-requirements.md` §3 — "one command per event dir → proxies, features, scores, thumbs, detector tags, queue-ready," proven on event-03. Console Ingest page: `blueprint.yml` `portal.operate.items[0]` "Run an event end to end (no terminal)" — six-stage pipeline (proxies → features → scoring → ingest → thumbs → detector tags) with live progress. ADR-0004 names Ingest as the first pipeline-bar page. |
| **Analyze (detection/tagging)** | shipped | F3 (tags & derank) ✅ in PRD §3: "operator rationales mined to tags; only verdict-backed detectors ingest; error-family derank." Team identity sightings: F7 ✅ substrate + Exp 3 (UI still 📋). Two-layer identity (detectors sight, operator names) — ADR-0002, adopted verbatim from the photography repo, drift-checked by `pipeline/taxonomy.py` against `schema.sql`. Device fallback (`pick_device()`) landed per `prescription.yml` item 5 (commit f5aca5e). |
| **Review** | shipped | F2 ✅ v2 in PRD §3 — keyboard-first decide-with-rationale, append-only, 234-clip pass in one sitting. `reviews` table is append-only decisions+rationales, named the core asset in ADR-0002's divergence section. Console Review page per ADR-0004. Two-pass model (triage `keep`/`reject` then curate `pick`) codified in `docs/content/output-layer-design.md` "Two-pass revision (2026-07-18)." |
| **Editorial planning** (role taxonomy: hero/support/fast-open, pacing/sequencing decisions) | absent-unexamined | The routing/destination model (D1–D6 in `output-layer-design.md`) assigns a clip to *which output* it belongs to (highlight post, album, compilation, archive) by decision+tag. It does **not** assign an editorial *role within* an output — no hero/support/fast-open-style ordering, no "this clip opens the reel" concept. Compilation ordering is explicitly punted to the operator or "machine-suggested at best" (`output-layer-design.md` "Explicitly not building" — ranker AUC 0.546/0.552, a proven coin flip). Nothing in `schema.sql`, PRD, or ADRs names sequencing/pacing as a planning stage distinct from render. This is a genuine gap relative to a manual-editor workflow that plans a cut's shape before touching footage. |
| **Render** (graded/stabilized ffmpeg output) | shipped | R8 grading ladder (none/auto/reference) in `output-layer-design.md`, portal `operate.items` "Grade without leaving the app" — reference-clip picker, four sliders, CSS live preview + ffmpeg truth frame sharing `grade_chain()` with the batch (≤2.7/255 channel-mean delta verified). Album batch chain: stabilize (ffmpeg vidstab) → fade in/out → brand overlay → upload (`output-layer-design.md` S3 revision). `deliver_album.py` renders the directory (`output-layer-design.md` "Open operator inputs" #1, answered 2026-07-18). |
| **Manual-edit handoff** (to CapCut/Premiere-class tools) | partial | Shipped: Handoff page (workbench grids, reveal-in-Finder/Premiere) per `blueprint.yml` console surface description; `portal.operate.planned` still lists "Editor export (S5)" — FCPXML/EDL with apex/play-end markers — as **not yet built** ("parked behind real editing demand," `output-layer-design.md` build sequence item 5). Prescription item "Clip-map interchange export" (`prescription.yml`, impact: medium, NOT deferred) is the direct response to a named failure: the letspepper Footage Desk re-reviewed the same 138 clips from scratch because film-room's 116 keeps/12 picks with rationales were unreachable from that context — "a full duplicate review pass paid in labor." Direction: substrate → clip-map CSV export (adopting letspepper's 25-column schema); import-back is unconfirmed-hint class per the principle `blueprint.yml`'s "Caption drafts (R6)" item and `output-layer-design.md`'s caption section already establish for detector guesses (ADR-0005 itself contains no hint-class language). This is the one stage where the letspepper encounter changed film-room's own prescription, already recorded before this task ran. |
| **Captions/copy** | shipped | F9 in PRD (was 📋, now shipped per output-layer-design.md changelog: "S4 — SHIPPED 2026-07-20" as `pipeline/captions.py`). Header comments (`pipeline/captions.py` lines 1-30): four load-bearing design rules — never fabricate, detector tags are suggestions not facts, drafts only, club's voice not operator's (tone config in `config/club-profile.json`). Portal `operate.items` "Caption drafts (R6)." Nothing auto-posts — ADR-0005. |
| **Rights/credits verification** | prescribed (deferred) | `prescription.yml`: "Rights/credits layer: footage ownership + permission status recorded per clip before publish surfaces offer it." Impact low, `deferred: true`. Evidence cited in the file itself: "letspepper Clip Desk step 04 vs pipeline/serve.py publish path (no rights field anywhere in schema.sql)" — confirmed in this session: `grep -in "rights\|credit\|license" pipeline/schema.sql` returns zero matches. Deferral reason given: serves a distributed-second-operator job that doesn't exist yet; building it now "would gold-plate a surface no current persona reaches." This is a **named** gap, not an unexamined one — the letspepper Clip Desk VERIFY step is cited as the trigger evidence. |
| **Publish-queue governance** (which finished, gated deliverables are actually worth posting — vs. mechanically pass QA) | absent-unexamined | Film-room's publish path is a supervised stage chain per-event (portal `operate.items` "Publish an event (supervised chain)": render → Drive archive → gallery upload → album flip → workbench → gated disk release), and ADR-0005 gates *whether an individual item leaves the machine* (review-then-approve, platform-by-platform compliance). Neither mechanism addresses a **backlog of already-approved, already-rendered deliverables going stale** — the letspepper-lens finding that "gates measure compliance, not worth" (74 past-due reels that pass mechanical gates). No queue-aging, no staleness flag, no "still worth posting" review step anywhere in `schema.sql`, `serve.py`, or the ADRs. This is a genuine unexamined gap: film-room's publish model assumes "gated and ready" is the finish line, and has no concept of a deliverable that ages out of relevance after gating. |
| **Platform strategy** (policy shifts, per-platform posting rules, changing constraints) | partial | `research/platform-publishing/api-feasibility.md`, `bipa-and-minors.md`, `club-pricing-notes.md` are a one-time primary-source research pass (ADR-0005), current as of 2026-07-20: Meta/YouTube "not yet" (untested permissions / no published SLA), TikTok public "permanently blocked" for a single-club tool, TikTok draft-to-inbox available. This is real research, correctly cited, but it is a **snapshot**, not a monitored/maintained capability — no mechanism in the repo re-checks platform policy over time. If a platform's policy shifts (the letspepper-lens finding this stage names), film-room has no process to notice. Partial: the research exists and is load-bearing (it reclassified auto-publish from assumption to evidence-backed decision), but "stay current with policy shifts" itself is absent-unexamined. |
| **Reporting (client-facing)** | shipped | `pipeline/report.py` header (lines 1-27): "Delivery report — what the club got, rendered from the substrate." Portal `operate.items` "Delivery report (client-facing)": coverage, share reviewed by hand, highlights selected, turnaround — "Embeds player frames: private handoff, never posted." Privacy discipline explicit in the header: data-URI thumbnails so the file can't hotlink or half-render publicly. Turnaround metric bug fixed and verified per memory (`turnaround-metric-bug.md`, both call sites, 2026-07-20/21). |
| **Archive/storage** | shipped | Portal `operate.items` "Storage discipline": "Held HFR footage runs ~40 GB/hr — proxy-then-archive; originals stay on operator hardware; everything derived rebuilds from `pipeline/filmroom.py`. `clean_local` releases local raws only after every file is verified on the Drive mount." D6 in `output-layer-design.md` — raw archive + team share, full raw dump to a Drive folder, precedented on a real event (BPO, 2026-06-09). ADR-0001's local-first substrate (SQLite + JSON export) underlies all of it. |

## Absent-by-design cells (not gaps — deliberate, cited)

These aren't coverage holes; they're scope boundaries the ADRs argue for explicitly. Listed
separately so they don't get mistaken for research targets.

| What's excluded | ADR | Why |
|---|---|---|
| Multi-tenant/SaaS, auth, billing, hosted substrate | ADR-0001 §Decision, ADR-0003 §2 | Solo/local is the market whitespace; hosting re-enters the crowded quadrant and re-imports the per-customer storage/GPU cost structure that killed comparables (Athenascope, Powder). |
| Per-player identity, auto-created team names | ADR-0002 §Adopted 1 | "The AI never creates a team or names a player — naming is human," carried verbatim from the photography-repo reference. Consent-gated if it ever ships. |
| Auto-publish to any platform | ADR-0005 §Decision | Review-then-approve is the compliance mechanism on 3 of 4 platforms (YouTube/TikTok policy requires express per-item consent + final user control), not a workflow limitation. |
| Consent model (per-player opt-out reaching PUBLISH) | ADR-0005 §"The consent gap, stated plainly" | Deliberately unbuilt — no club has reported an opt-out and the operator is currently sole publisher. Trigger named for when to build it. |
| Public build-provenance portal (as a marketing/evaluation surface) | ADR-0006 | Recommendation leans "retire" — the assumed `build-evaluator` actor has zero unprompted-viewer signal and the fleet has never once observed "deploy produces feedback." (Status: proposed, awaiting operator ratification — not yet actioned as of this read.) |

## Flagged: absent-unexamined cells (research targets)

Three stages have no repo evidence of ever being considered, as distinct from being considered
and deferred:

1. **Editorial planning** — no hero/support/fast-open-style role taxonomy or pre-render sequencing
   concept anywhere in the schema, PRD, or ADRs. Compilation ordering is explicitly disclaimed as
   a ranking problem the tool has already tried and failed at (AUC 0.546/0.552) — but that's about
   *which clips*, not *what order/role*. This is a different question the repo hasn't asked yet.
2. **Publish-queue governance** (worth vs. compliance) — the supervised publish chain and ADR-0005's
   consent-and-platform gates both answer "is this cleared to leave the machine," never "is this
   still worth posting now that time has passed." No staleness/aging concept exists.
3. **Platform-strategy maintenance** — the platform research (`research/platform-publishing/`) is a
   real, dated, primary-source snapshot, correctly load-bearing for ADR-0005. But there is no
   mechanism to notice when that snapshot goes stale as platforms change policy. This is a process
   gap, not a missing feature — worth naming because the one-time-research pattern that produced it
   is otherwise film-room's strongest research discipline (fetched-and-cited platform docs), and the
   same discipline has no re-check trigger.

## Notes on scope discipline

- The **clip-map interchange export** (manual-edit-handoff) and **rights/credits layer** are already
  in `prescription.yml` with cited evidence and JTBD anchors — they are prescribed, not unexamined,
  and are listed here as such rather than re-flagged as research targets.
- This map does not re-litigate ADR-0006 (portal disposition) — it's cited above under
  absent-by-design because the recommendation (retire) has not yet been ratified as of this read
  (`decisions/0006-portal-authority-exception-or-retire.md`, "Status: proposed").
