# Research comparables — film-room

**Stage 1 synthesis** · 2026-07-16 · pilot: `solo-media-operator` (see `research/current-state/operator-intent.md`)

Corpus (each file carries its own URL citations; claims below cite the corpus file and inline the headline URL where load-bearing):

- `research/competitive/hudl.md`, `balltime.md`, `veo.md`, `trace.md`, `ballertv.md`
- `research/visual-voice-motion-research.md` (R-1..R-5 across the five anchors)
- `research/competitive/analogous-creator-clipping.md`, `analogous-esports-highlights.md`, `analogous-local-video-analytics.md`
- `research/current-state/technical-feasibility.md`

---

## Patterns by category

### A. Ingest & footage ownership

**P-1 — Arbitrary-upload ingest.**
*What:* analyze any video file regardless of capture hardware. *Who:* Balltime (any iPhone/GoPro/camcorder file), Hudl. Veo and Trace structurally cannot — analysis is tied to their cameras (Veo's own feature board has non-Veo ingest as an open, unfulfilled request; `veo.md`). *Maps:* the pilot shoots his own gear; ingest is the first partition of the field. *Recommendation:* **adopt as hard requirement.** Any pipeline stage that assumes a specific capture device is disqualified.

**P-2 — Hosted-only, license-and-forfeit terms.**
*What:* uploads live on the vendor's servers under a broad content license, with delete-on-cancel / loss of download access when payment stops. *Who:* all five anchors; Hudl worst-in-set, and Balltime now inherits Hudl's terms post-acquisition (Feb 2025; `balltime.md`, `hudl.md`). *Maps:* this is the pain the pilot named ("local or independent") — verified as universal, not incidental. *Recommendation:* **reject wholesale.** Local-first with full export (video, clips, AND event data) is the initiative's reason to exist.

### B. Moment-detection architecture

**P-3 — Two-stage cascade: cheap deterministic gate → expensive inference only on candidates.**
*What:* a near-free filter (motion, audio, triggers) nominates candidate segments; ML/VLM runs only on nominees. *Who:* Frigate NVR (OpenCV motion gate before object detection — what makes 24/7 local video tractable; `analogous-local-video-analytics.md`); Medal.tv (event trigger → clip; `analogous-esports-highlights.md`); independently converged on by SVHighlights (June 2026) per `technical-feasibility.md`. *Maps:* volleyball's gates are whistle/cheer audio (audio alone locates 89% of highlights — arXiv:2501.16100), scoreboard OCR, rally motion boundaries. *Recommendation:* **adopt as the core architecture.** Strongest convergent finding across all three research legs.

**P-4 — Trigger-first detection, ML as second-pass ranker.**
*What:* deterministic, explainable event triggers as the primary detector; learned models only re-rank or refine. *Who:* Medal.tv thrived on it; Athenascope and Powder — pure-ML end-to-end highlight companies — died on cost structure, not accuracy (`analogous-esports-highlights.md`). *Maps:* volleyball has no game API, but whistles, scoreboards, and crowd peaks are its trigger analogs. *Recommendation:* **adopt.** End-to-end highlight ML is rejected at solo-operator economics (P-6).

**P-5 — Whole-match VLM event timeline.**
*What:* point a video VLM at 90 minutes of footage and ask for an event timeline. *Who:* nobody credible; temporal grounding is ~50 mIoU on Charades-STA and hour-long input breaks clip-trained models — it hallucinates spikes (`technical-feasibility.md` §2). *Recommendation:* **reject.** VLMs enter only at the clip level (P-7).

**P-6 — End-to-end learned highlight detection.**
*What:* train/fine-tune a model to emit finished highlights from raw match video. *Who tried:* Athenascope (dead), Powder (dead) — both financially unsustainable even funded (`analogous-esports-highlights.md`). *Recommendation:* **reject.** The graveyard is the evidence.

### C. Ranking & operator review

**P-7 — Explainable ranked candidate queue; operator has the last word.**
*What:* auto-detected moments ship as a ranked queue with visible signals (audio peak, rally length, score context), not as a finished reel or an opaque score. *Who:* Frigate's review UI (events on a timeline, human confirms); the inverse anti-pattern is creator-clipping "virality scores" — ~70% of auto-clips need manual cleanup and Opus Clip itself frames the score as a ranker, not a guarantee (`analogous-creator-clipping.md`). VLMs are reliable at exactly this granularity: rank excitement + draft copy on short candidate clips (`technical-feasibility.md` §2). *Recommendation:* **adopt the queue; reject the black-box verdict.** The tool drafts, the operator directs.

### D. Output & content production

**P-8 — Ball-centered auto-reframe to 9:16 verticals.**
*What:* track the ball/action, crop long-form horizontal into social verticals. *Who:* Balltime (hosted); proven locally by `asigatchov/fast-volleyball-tracking-inference` (OSS, Mar 2026) — rally extraction + ball-centered 9:16 reels at 141 FPS on CPU (`technical-feasibility.md` §1, §4). *Recommendation:* **adopt;** proven-OSS, on the critical path to the pilot's named outputs.

**P-9 — Moment metadata → per-platform copy generation.**
*What:* structured event data (rally, score-at-time, action, player, set) fuels captions/titles/hashtags per platform. *Who:* Vizard in creator-clipping (`analogous-creator-clipping.md`); **no sports anchor does it** (`visual-voice-motion-research.md`). *Maps:* directly serves the pilot's "driving online content and copy." *Recommendation:* **adopt.** This is where "analysis is the substrate" pays out — copy is just another renderer over the event timeline.

**P-10 — Brand templates / client-deliverable pipeline.**
*What:* reusable brand kits (club colors, lower-thirds, intro/outro) applied to output assets for a client. *Who:* standard in creator tools (Opus Clip brand kits); absent from every sports anchor — Balltime's verticals are the athlete's own promo, not a vendor's deliverable (`balltime.md`). *Recommendation:* **adopt (later slice).** Whitespace confirmed; not needed to prove the pipeline.

**P-11 — Pluggable detector backends.**
*What:* a detector interface with swappable backends (Frigate: Coral/OpenVINO/TensorRT/CPU; `analogous-local-video-analytics.md`). *Maps:* answers the open hardware question — Apple Silicon now, cloud GPU later ($0 vs ≈$0.07–0.13/match-hour; `technical-feasibility.md` §5) — without rewrite. *Recommendation:* **adopt as an interface seam,** not as day-one multi-backend engineering.

### E. Analytics depth

**P-12 — Hudl-grade tactical analytics (per-touch taxonomy, jersey re-ID, positional data).**
*What:* the coach-facing statistical layer. *Who:* Hudl/Balltime (partly human-in-the-loop via Assist). *Feasibility:* assemble-from-parts to research-grade for a solo builder (`technical-feasibility.md` §1). *Maps:* not on the critical path to reels, verticals, or copy — and the coach pilot is explicitly out of scope. *Recommendation:* **defer.** Do not build it to ship reels.

### F. Time-to-value

**P-13 — Partial results while processing.**
*What:* surface detected moments as they're found instead of after a full-match batch. *Who:* nobody — the observed floor is ~1 hr processing wait (Balltime) or a capture round-trip (Veo/Trace) (`visual-voice-motion-research.md` R-5). *Recommendation:* **adopt as a differentiator, sequenced after the pipeline proves out** on real footage. Untested territory ≠ slice 1.

---

## Cross-cutting patterns

1. **Ingest partitions the field; ownership is the moat nobody sells.** Camera-tied anchors (Veo, Trace) are disqualified outright; upload-capable anchors (Hudl, Balltime) take a license to your content and delete on cancel. *(Restated after the 2026-07-16 gap sweep — `competitive/2026-07-16-gap-sweep.md`: the defensible form is "**every sports-capable option is hosted; every local option is sports-blind**." Sports AI exists as rented cloud services — Tavo/VS Next/SportsVisio/Hylytr for clubs and parents, TwelveLabs as API, Magnifi/WSC for leagues; local footage-AI exists sports-blind — Wideframe, Jumper, Adobe's in-box Media Intelligence, Axle. The intersection — local + owned + sports understanding + solo producer + branded deliverables — remains unoccupied. Corollary: NL search over footage is commoditizing on-device and can never be the moat; Balltime's independent void is refilling fast, cloud-only, and `balltime.md` is historical — balltime.com now redirects into Hudl.)*
2. **Cheap-signal-gates-expensive-inference appeared independently in all three legs** — Frigate's motion gate, Medal's triggers, SVHighlights' segment-first design, and the 89%-from-audio-alone result. When three unrelated domains converge on one architecture, that architecture is the design principle.
3. **Every anchor's UX serves coach (study) or parent (belonging).** CTA verbs across the set: Buy / Book / Join / Get. None says Produce / Publish / Deliver (`visual-voice-motion-research.md` R-2). The media-producer is a buyer no one models — account shape, not just feature gap.

## Distinctive to one anchor

- **Balltime** — the capability ceiling: volleyball-native action taxonomy + auto verticals from arbitrary uploads. The escape target; replicate its outputs, not its hosting model.
- **Frigate** — the only sustainable local-first OSS shape in evidence: cascade + plugin detectors + review UI + retention policy, usable by non-ML operators.
- **Medal.tv** — proof that trigger-based clipping economics survive where end-to-end ML died.
- **fast-volleyball-tracking-inference** — proof the hardest-looking output (ball-tracked 9:16 reels) already runs faster-than-realtime on CPU, locally, today.

## Recommended design principles

- **DP-1 Own the substrate.** Footage and event data live on operator hardware by default; everything exports (video, clips, event JSON). The exact inverse of Hudl's license-and-forfeit.
- **DP-2 Cascade economics.** No expensive inference on frames a cheap gate hasn't nominated. Order: audio/motion/scoreboard triggers → tracker/classifier on candidates → VLM only on cut clips.
- **DP-3 Queue, not verdicts.** Every detected moment carries explainable signals and an operator override. Drafts, never finished truths.
- **DP-4 Analysis is the substrate; outputs are renderers.** One event timeline (rally, score, action, player) is the durable asset. Reels, verticals, and copy are interchangeable consumers of it.
- **DP-5 Media-producer framing.** The user produces, publishes, delivers. Deliverables are branded client assets — not recruiting artifacts, not coaching film.
- **DP-6 Real footage before UI.** Rally-segmentation precision/recall on the operator's own match footage and clip-level VLM hallucination rate gate all downstream build (per `technical-feasibility.md` §6: Exp 1 + Exp 2, an afternoon and a few dollars).

## Stage-2 handoff

Feasibility verdict: **partially yes — the named outputs are buildable locally from proven OSS; the risk is concentrated in rally segmentation on continuous single-camera amateur footage** (no broadcast cuts, variable audio — where prior repos stalled). Two de-risk experiments precede any design or UI work:

1. **Exp 1:** rally-segmentation stage only, on one real match the operator shot; measure boundary precision/recall vs hand-labeled truth.
2. **Exp 2:** 10–15 hand-cut clips through hosted (Gemini Flash) and local (Qwen3-VL) VLMs; measure hallucination rate + ranking correlation vs operator judgment.

Cost envelope if both pass: ~$0/match-hour local (30–90 min wall-clock per match on M-series) or ~$0.05–0.35/match-hour hosted-VLM for clip ranking (`technical-feasibility.md` §5).
