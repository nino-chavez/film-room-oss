# Design principles — film-room

**Stage 2 artifact** · 2026-07-16 · Every principle cites its evidence: Stage 1 research (`docs/content/research-comparables.md`) or same-day experiments on the operator's real footage (`experiments/exp1-rally-segmentation/exp1-results.md`, `experiments/exp2-vlm-ranking/exp2-results.md`). None is aspirational.

> **2026-09-25 status note.** Decision 0070 retired local vision analysis.
> DP-2, DP-3, DP-4, DP-6, DP-7, DP-8, DP-9, and the analysis-dependent Stage
> 3 inheritance below are historical mechanism evidence, not current product
> direction. Their citations remain intact.

## DP-1 — Own the substrate

Footage and event data live on operator hardware by default; everything exports (video, clips, event JSON). The inverse of the license-and-forfeit terms universal across Hudl/Balltime/Veo/Trace/BallerTV.
*Evidence:* research cross-cutting §1 (whitespace: local/owned unavailable at any price); ADR-0001; Exp 2 leg B proved local inference viable (Qwen-7B, ~18–35 s/clip, ≤16 GB, no crashes).

## DP-2 — Cascade economics, with measured role assignments *(historical — superseded by Decision 0070)*

No expensive inference on footage a cheap gate hasn't nominated. The cascade held up in practice, but the day's data assigned the tiers differently than the literature suggested:

| Tier | Signal | Status (measured) |
|---|---|---|
| Cheap gate | Operator's per-play trigger discipline | Primary — his finger already cuts clips (footage inventory) |
| Cheap gate | Motion (global luma-diff) | Nominator only: 74% boundary precision @±5 s but 17/47 rallies missed on oblique/far-court footage (Exp 1) |
| Cheap gate | Audio peaks/whistles | **Dead outdoors** (ρ = −0.14); untested indoors (Exp 2 leg C) |
| Mid tier | Court-masked motion, YOLO person-count | Next to test (Exp 1b) — must survive arbitrary angles (DP-7) |
| Expensive | VLM on candidate clips only | Works for describe/tag locally; ranking needs hosted/larger (DP-9). Never whole-match — hallucination territory (research P-5) |

## DP-3 — Queue, not verdicts *(historical — superseded by Decision 0070)*

Every detected/ranked moment ships as a reviewable candidate with explainable signals and operator override. Measured basis: no automated ranker earned unattended trust — excitement ranking overlapped the operator's picks 0/3; a corrected craft rubric reached 1/3 (Exp 2c). The operator's eye is the objective function; the tool approximates it and shows its work.

## DP-4 — Analysis is the substrate; outputs are renderers *(historical — superseded by Decision 0070)*

One event timeline (clip refs, rally spans, actions, scores, craft signals) in portable storage (files + SQLite, JSON export). Reels, 9:16 verticals, and copy are interchangeable consumers.
*Evidence:* research P-9 (metadata→copy is proven in creator tools, absent in sports); the operator's own footage strengthens the render side — 120 fps already-vertical originals make top-ranked clips natively social-ready slow-motion (footage inventory).

## DP-5 — Media-producer framing

The user produces, publishes, delivers. Verbs: Produce/Publish/Deliver — no anchor product models this buyer (research R-2: the whole competitive set's CTAs are Buy/Book/Join/Get). Deliverables are branded client assets, not recruiting artifacts or coaching film.

## DP-6 — Real footage before UI *(analysis mechanism historical — superseded by Decision 0070)*

Every pipeline stage must post a measured result on the operator's own footage before any interface work consumes it. Practiced same-day: Exp 1/2 ran on real clips before a single screen exists; both corrected core assumptions (audio dead outdoors; ranking objective wrong).

## DP-7 — Survive arbitrary capture *(analysis mechanism historical — superseded by Decision 0070)*

The operator does not control long-form camera angle ("assume no scoreboard"). No pipeline signal may depend on a fixed frame element — scoreboard OCR is out; court-masked motion and person-detection qualify because they're derived, not positioned.
*Evidence:* operator statement 2026-07-16; Exp 1's far-court failure shows angle sensitivity is the primary segmentation risk.

## DP-8 — The ranking objective is two-armed: beauty OR story *(historical — superseded by Decision 0070)*

A clip earns the reel through either arm:
- **Beauty (photographic craft):** subject proximity at apex action, isolation, frozen ball, clean background, cinematic motion. Largely cheap-CV-measurable — favorable to local-first.
- **Story (play value × visible emotion):** a high-value play (solo block, ace, huge dig) paying off in an intense celebration. Operator's verbatim rationale for C1870.

Generic "excitement" conflates and serves neither: drama-ranking scored 0/3 against the operator; craft-only 1/3; video-native craft 0/3. The story arm's failure was **recognition, not taste** — every model misread an intense celebration as dead time at ~200 px subject scale, and the one model that saw the block attributed the outcome backwards. Detector requirements this creates: celebration detection (post-rally group convergence, pose energy) and outcome attribution as first-class signals, alongside the craft features.
*Evidence:* Exp 2c + Leg D + operator validation and rationale (`exp2-results.md`, operator-validation section).

## DP-9 — Right-size the model to the role *(historical — superseded by Decision 0070)*

Local 7B VLMs describe and tag; they do not rank (flat 7s at 640 px; binary 3/5 at 896 px with anchored rubric; never scores the top of its own scale — Exp 2b). Ranking runs hosted (Gemini leg pending key) or on larger local models when hardware allows. Whole-match VLM input stays banned regardless of model size (research P-5).

---

## What Stage 3 (prototype) inherits *(historical — superseded by Decision 0070)*

1. **Build order:** Exp 1b (court-masked motion + person-count gate) and the hosted craft-ranking leg precede any UI. The first UI surface, when earned, is the DP-3 review queue over a real event timeline.
2. **Two ingestion modes, one pipeline:** per-play clips (primary — skip segmentation, go straight to rank) and continuous video (segment → same rank path). Confirmed by operator 2026-07-16.
3. **Storage discipline from day one:** ~40 GB/hr held HFR footage; proxy-then-archive (footage inventory).
