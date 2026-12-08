# film-room — consolidated requirements (BRD/PRD-class spine)

> Currentness note, 2026-07-27: this remains the broader requirements spine.
> Read [`../product-baseline.md`](../product-baseline.md) first. That rebaseline
> governs where later operator steering conflicts with statuses, sequencing, or
> the older Desktop Review model recorded here.
>
> 2026-09-25: Decision 0070 supersedes the analysis-dependent requirements
> below. Review now opens in capture order, and the operator marks the moment
> on Highlight clips; historical requirements remain in place as provenance.

**2026-07-17** · This is the navigable requirements spine the initiative previously lacked as a *single document*. Honest provenance: the BRD/PRD-class **content** existed and passed Stage gates, but distributed — problem/audience in `research/current-state/operator-intent.md`, market case in `docs/content/research-comparables.md` + the gap sweep, product principles in DP-1..9, slice requirements in `output-layer-design.md` and `tool-ux-design.md`, decisions in ADRs 0001–0003. No single doc played the PRD role; this one does, by reference rather than duplication. Depth is deliberately PRD-lite per ADR-0003 §5; the promotion trigger (first second-person product showing → midstream run + full PRD) is unchanged.

## 1. Business context (BRD-class)

- **Problem.** The operator (solo media producer; shoots volleyball for Club One/letspepper as a subcontractor) owns his footage but not his tooling: every sports-capable analysis product is hosted, takes a content license, and serves coach/recruiting jobs — not content production. Manual culling and cutting is hours per event.
- **Audience.** Pilot: the operator himself (`operator-intent.md`, verbatim). Future: video creators and media producers with the same shape. No coach, parent, or recruiting persona — ever (non-goal).
- **Whitespace (verified twice).** "Every sports-capable option is hosted; every local option is sports-blind." The intersection — local + owned + sports semantics + producer framing + branded deliverables — is unoccupied (`2026-07-16-gap-sweep.md`).
- **Economics.** **Historical — superseded by Decision 0070:** local analysis ≈ $0/event compute; hosted VLM spend to date measured in single dollars per experiment. Storage is the real cost line.
- **Success measures (tracked, not invented targets).** (a) Time from footage-in to decided corpus per event (baseline: ~1–2 h per ~113 clips, pass 1); (b) time from decided corpus to shipped deliverable set; (c) fraction of deliverables produced without leaving the tool; (d) **Historical — superseded by Decision 0070:** ranker precision against operator decisions (baseline AUC 0.546 = chance; gate for any successor: ≥0.75).
- **Non-goals.** Still-photo ingest, photo culling, RAW development, or replacing Lightroom; coach scouting/tactical stats (P-12 deferred); recruiting artifacts; live streaming; SaaS hosting of the substrate; auto-publish.

## 2. System shape (decided)

Event-timeline substrate (SQLite + JSON export) + renderers over it; local-first, portability seams (ADR-0001). Local web app; view = browser, orchestration = local server; native shell and full PRD are trigger-gated (ADR-0003 + addendum). **Historical — superseded by Decision 0070:** two-layer identity where detectors sight and only the operator names.

## 3. Feature requirements

Status legend: ✅ shipped/validated · 🔨 designed, building · 📋 designed, queued · 🧪 research lane.

| # | Feature | Requirement | Acceptance | Status |
|---|---|---|---|---|
| F1 | Event ingest pipeline | one command per event dir → proxies, posters, queue-ready. **Superseded by Decision 0070:** the features, scores, and detector-tag stages. | `analyze.py <dir>` on a fresh event lands it fully in the app with no manual steps (proven: event-03, incl. graceful degenerate-clip skip) | ✅ |
| F2 | Review loop | keyboard-first decide-with-rationale; append-only; auto-advance; operator vocabulary quick-fills | 234-clip pass completes in one sitting without mouse dependence; decisions land append-only with rationale coverage ≥ pass 1 | ✅ v2 (pass 2 pending) |
| F3 | Tags & derank | **Superseded by Decision 0070:** operator rationales mined to tags; detector ingest and error-family derank. Replaced by operator-authored decisions and the operator-marked moment; nothing tags or orders clips. | **Superseded by Decision 0070:** detector/tag acceptance. | Historical |
| F4 | Library (find) | faceted grid + free-text search over labels/tags/rationales, cross-event | operator answers "all bounce kills" / "that clip from Saturday" inside the tool in <30s | 🔨 T2 (mocked at /mock) |
| F5 | Deliver destinations | D1–D5 routing derived from decisions+tags; manifest-before-render; per-destination windows; provenance sidecars | no render without a previewed manifest; artifacts listed with sidecars; requirements R1–R7 in `output-layer-design.md` | 🔨 S1 next, T4 (mocked) |
| F6 | Jobs / orchestration | every background process visible, progressing, cancelable; pipeline runs + renders as jobs | no invisible work (U5): any running job discoverable in ≤1 click with live progress | 📋 T3/S2 |
| F7 | Team identity | **Superseded by Decision 0070:** detector-staged sightings and cluster resolution. No product analysis now identifies or tags clips. | **Superseded by Decision 0070:** detector-based team-query acceptance. | Historical |
| F8 | Pick ranking | **Superseded by Decision 0070:** predict operator picks and rank the queue. Replaced by capture order and the operator's editorial decisions. | **Superseded by Decision 0070:** AUC ≥ 0.75 versus operator decisions. | Historical |
| F9 | Copy drafts | per-pick captions/hashtags per platform from operator-confirmed metadata; drafts only. **Superseded by Decision 0070:** the VLM state description. | operator edits, never auto-posts; blocked on platform targets (S4) | 📋 |

## 4. Method chain for UI slices (the order this initiative now follows)

Requirements (this doc) → UX foundation (`tool-ux-design.md`) → **click-through prototype** (`/mock` — iterate here, nothing writes) → operator iteration → implementation (T1–T4) → dogfood feedback (`feedback/`) → back into this spine. The prototype step was skipped once (feedback
`archive/2026/07/17/2026-07-17-tool-ux-never-designed.md`); it is now
mandatory for any new surface.

## 5. Open questions (all operator-owned)

1. Letspepper album ingestion shape (blocks S3/F5-D2).
2. Platform targets + caption constraints (blocks S4/F9).
3. Compilation pacing (4× default stands until vetoed).
4. **Superseded by Decision 0070:** Event Three review pass (funds F8's ground truth and the rally-detector recalibration).

## 6. Document map

| Owns | Document |
|---|---|
| Problem & persona (verbatim) | `research/current-state/operator-intent.md` |
| Persona + JTBD (canonical Stage-1 leg) | `research/personas/solo-media-operator.md` |
| Workflow funnel (throughput stages + baselines) | `research/funnel/operator-workflow-funnel.md` |
| Stage 2 design contract (five rules, testing baseline, invariants) | `prototype/DESIGN.md` |
| Methodology learnings (audit trail) | `METHODOLOGY-AMENDMENTS.md` |
| Market case & patterns | `docs/content/research-comparables.md`, `research/competitive/*` |
| Product principles | DP-1..9 (research-comparables §recommended) |
| Architecture decisions | `decisions/0001..0003` |
| Output layer (Deliver) | `docs/content/output-layer-design.md` |
| Tool UX (IA/modes/principles) | `docs/content/tool-ux-design.md` |
| Evidence for claims | `docs/content/validation-script.md`, experiment results docs |
| This spine | `docs/content/product-requirements.md` |

## 7. North-star addendum (2026-07-21, ADR-0008)

The commercial shape is adjudicated: **the Decided-Substrate Hub** — film-room owns decisions and automated production, composes with editors through versioned interchange (ADR-0009), never becomes the editor. Features F10–F19 + I-1/I-2 are specced in `docs/content/north-star-feature-plan.md`; `prescription.yml` carries them in gate-checkable form. New JTBD: J7 publish-readiness, J8 backlog worth-judgment, J9 renewal proof (persona file, with encounter citations).

BRD-class lines this addendum makes binding:

- **Positioning:** "the decision system your whole content pipeline runs on — and your editor keeps their editor."
- **Honest-scope:** footage-derived recap is ~15–20% of a club's content volume ("fully automate your media" is not a supported claim).
- **Interchange treadmill budget:** vendor-agnostic formats only; vendor-specific requires a named paying customer's contract; kill trigger armed (ADR-0008 §Triggers 9).
- **Bundling:** captions, graded renders, reports ship as substrate byproducts — never metered add-ons.
- **Pricing (proposal, NOT validated):** $1,500–1,800/yr platform + $350–500/event; self-serve tier only after club #2 converts. WTP evidence is still one anecdote; memo open question 4 owns the final card.
- **Sequencing:** signing → notarization → DMG stays the critical path; no F10–F19 work may preempt it.
