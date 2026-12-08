# Tool UX foundation — session modes, object model, IA, app design principles

> Historical/currentness note, 2026-07-27: retain this document for the object
> model, operator vocabulary, pipeline IA, and design principles. Its exact
> Triage/Curate passes, Review composition, and implementation sequencing are
> historical. [`../product-baseline.md`](../product-baseline.md) and Decision
> 0042 govern current Desktop Review.
> **2026-09-25:** Decision 0070 makes this document's analysis-derived ordering, detector, tag, and apex mechanisms historical; Review now uses capture order and the operator-marked moment.

**2026-07-17** · triggered by
`feedback/archive/2026/07/17/2026-07-17-tool-ux-never-designed.md` · class:
UX foundation (light run of the Blueprint S-B Foundation shape) · sits above
`output-layer-design.md`, which keeps ownership of the Deliver surface.

## Honest provenance of the current surface

The existing UI was never designed; it accreted. DP-3 made it a queue, DP-4 made it auditable, and six dogfood sessions patched friction (artifact badges, trim buttons, tag chips, keyboard loop). The top nav says "Reel queue / Rally queue" — pipeline internals (per-play ingest vs. continuous segmentation), not concepts a user thinks in. This doc runs the skipped steps. Inputs actually used: Stage 1 R-1/R-5 (anchor IA + first-value moments), Frigate's review-UI pattern (P-7), Wideframe/Jumper interaction patterns, and the operator's observed behavior across six sessions — the only usability data that exists.

## Session modes (from observed usage, not invented personas)

The user is the operator (media producer). His sessions with the tool fall into five modes, each with evidence:

| Mode | Job | Evidence | Today's answer |
|---|---|---|---|
| M1 Ingest & health | "new event in — processed? anything broken?" | Drive pull + analyze.py runs happen in the terminal, invisible to the app | none (terminal) |
| M2 Review | "decide the corpus, fast, with reasons" | the 113-clip pass; keyboard loop adoption | reel queue (good after v2) |
| M3 Curate & deliver | "make outputs from what I decided" | the 18.5-min render confusion — he hit the only button and couldn't tell what it did | one unscoped button |
| M4 Find | "all bounce kills; that one clip from Saturday" | compilation-cut rationales; his 'same team' and 'type of play' questions | tag/event filters only, no search, no cross-event view |
| M5 Segmentation QA | "did the segmenter cut the match right?" | rally-queue trim sessions | rally queue (misfiled as a peer of Review) |

The structural finding: **M1 and M3 have no surface, M4 is half a surface, and the nav presents M5 (a pipeline-QA task) as one of two top-level destinations.** The app's IA currently mirrors how it was built, not how it is used.

## Object model

```
Event ─┬─ Match (derived from operator marks, `g` in Review — added 2026-07-19.
       │         A mark ASSIGNS: bare `g` = new match live from here; `g`+digit =
       │         that match resumes (two-court interleaving); `g`+`0` = between
       │         matches. Runs need not be contiguous per match; team naming
       │         per match lands with the resolution slice)
       ├─ Clip ─┬─ Features (provenance-stamped)
       │        ├─ Tags (operator words · detector fires)
       │        ├─ Decisions (append-only reviews)
       │        └─ Team sightings → Teams (operator-resolved)
       ├─ Source files (owned, immutable)
       └─ Jobs (analyze runs, renders — the orchestrator's units)
Selection (query over clips) → Artifact (render/export + provenance sidecar)
```

Users navigate objects (events, clips, artifacts) and enter modes (review, deliver) *on* those objects. The IA must serve both; today it serves neither — there is no place that answers "what's in my library?"

## Navigation & IA

Four top-level destinations, named in the operator's vocabulary (U6):

- **Library** — the home object view. Events → faceted clip grid (facets: decision, tags, teams-when-resolved, event; free-text search over labels + rationale text). Default object per R-1: the ranked/facetable clip list, "produce" framing. Cross-event queries live here (M4). Entry point for everything else.
- **Review** — M2 as a *session*, not a place: "review the undecided of <event>" launched from Library (or directly from the nav, defaulting to the event with the most undecided clips, tiebreak newest `shot_date` — restated 2026-07-17 per audit F14: the earlier "newest event" rule was unimplementable because no recency field reached the API; `shot_date` is now exposed). The v2 keyboard loop is this mode's interior, unchanged.
- **Deliver** — M3, owned by `output-layer-design.md` (destination cards, manifests). Artifacts list with sidecars lives here — the render-confusion moment is the evidence this must be a *place*, not a toolbar line.
- **Jobs** — M1+M5. Pipeline runs with live state (the ADR-0003 job system's surface), plus Segmentation QA (today's rally queue) refiled here as a job-adjacent task. A persistent thin status strip (current job, progress) shows app-wide; the render button's fire-and-forget opacity is exactly what this kills. *Adjudication default (2026-07-17, audit F22, operator may override at the mock pass): QA stays under Jobs — the media-tool teardown adds grammar support (trim-as-source-monitor is a job-adjacent editing gesture), and the mock gives it the full jobrow treatment with J/K/L + I/O named.*

## Presentation layer — the media-tool grammar (added 2026-07-17)

The four destinations say *what jobs exist*; this section says *how each presents per file*. The idiom is the media-production tool family — the operator's own daily tools — not the sports-SaaS dashboard idiom the first mock accidentally inherited. Full teardown + reference grading: `research/competitive/analogous-media-production-tools.md`; the seven grammar deltas at its end are the revision list for the mock. The load-bearing why: these grammars are personal convention in the literal Jakob's-Law sense (the pilot operator runs Lightroom and Premiere daily), so matching them is free fluency and deviating costs relearning.

- **Module bar.** Library/Review/Deliver/Jobs presents as a persistent module/page bar (Lightroom modules, Resolve pages — Resolve literally names its output page "Deliver", validating U6). Whole screen reconfigures per destination.
- **The file is the interface, in three view modes.** Grid (survey) in Library; loupe (one clip full-bleed + filmstrip context) in Review; compare on demand. Metadata, scores, and features live in peripheral panels — the clip is never crowded off its own screen (U3).
- **Single-key verdicts on the loupe.** Pick/reject/tag quick-fills as single keystrokes, decide-and-advance (U2) — Lightroom P/X grammar; the v2 loop already proved it. The speed ceiling is poster paint latency, not keystroke count (Photo Mechanic's lesson): the next apex poster is decoded before the operator arrives, and nothing renders on the advance path's critical frame.
- **Controls are pass-scoped; verdicts live under the frame.** (Added 2026-07-19 from the operator's mid-jpo feedback: play → scroll → verdict was three separated mouse targets.) Each pass shows only its own inputs: triage = verdict cluster (keep `p` / highlight `h` / reject `r`,`x`) directly beneath the video, moment-looping playback so transport is never touched, and NO rank/arms/features (usability never consults a score); curate = the full evidence stack (arms, features, sorts, rationale). Triage is ternary, not binary — an obvious highlight is flagged at first sight (`h` writes `pick`), so curate refines instead of rediscovering. The first undecided auto-focuses on entry: the loop starts without a summons.
- **Rationale as a persistent rail.** Decision rationale sits beside the frame, indexed and clickable (Frame.io's timecode-anchored comment rail) — never in a modal covering the subject.
- **Selections are saved queries.** Library's facet state, named and saved, is the Selection object (Lightroom smart collections / Resolve smart bins). Deliver destination membership is itself a smart-collection rule ("decided AND not unusable, event-scoped") — one primitive serves find (M4), editor handoff, and destination membership.
- **Deliver is an export dialog.** Destination cards show est. duration/size and exact membership before any commit (Lightroom export dialog, Resolve Deliver settings) — manifest-before-render made native to the idiom.
- **Background work is ambient + an honest queue.** A persistent activity meter in a fixed spot (Lightroom's identity-plate meter) backed by a render-queue Jobs table whose contract is it never fabricates state (Premiere/Resolve). U5 in canonical form.
- **Trim is transport grammar.** Segmentation QA scrubs with J/K/L and bounds rallies with I/O (source-monitor grammar) — the operator's daily editor loop, not a bespoke scrubber.

## App design principles (the tool's own; distinct from product DPs)

- **U1 — One mode, one primary action per screen.** Review decides; Library finds; Deliver renders; Jobs monitors. No screen asks two questions.
- **U2 — Keyboard drives loops; mouse drives browse.** Any repeated-decision surface must be fully keyboard-operable (proven in v2); browse/facet surfaces are pointer-first.
- **U3 — The frame is the interface.** Video/posters carry the information; chrome recedes. Nothing covers the subject.
- **U4 — Provenance one gesture away, never in the way.** Every number expands to its evidence (feature tables, sidecars); no scores without decomposition (DP-3 inherited into UI).
- **U5 — No invisible work.** Every background process (analyze, render) is visible, progressing, and cancelable somewhere the operator already looks. The 18.5-minute surprise render is the counterexample this bans.
- **U7 — Personal software: absorb gestures, not tool categories.** (Operator, 2026-07-19: "i don't want to have to jump across apps… the point of using coding agents is that personal software and customizable just-in-time software is now a reality.") An app-hop in the workflow is a tax paid every event; with agent-built software the absorption cost is paid once. So the boundary question is never "does a pro tool own this category" but "does the operator's measured behavior include this gesture." Gestures he uses recur in-app (light grading: exposure/warm/sat/contrast — the BPO-measured inventory); gestures he has never used stay unbuilt until the day he uses one, at which point they are a session away. This supersedes any earlier tool-category fence (e.g. "grading stays in Premiere") while keeping its anti-bloat core: the inventory grows by evidence, not speculation.
- **U6 — The operator's vocabulary or nothing.** Nav, labels, and tags use his words ("was it in", "album", "compilation"), never pipeline internals ("exp1b-segmenter", "reel queue"). Refinement (2026-07-18, from the sort-label exchange — `final` → `combined` → `best arm` → `strongest`, three failed rounds): even within his vocabulary, a control's label names the **outcome it gives** ("strongest"), never the mechanism that computes it ("combined", "max of arms"). Mechanism belongs in the hover, one gesture away (U4).

## North star (2026-07-19) — the event-media console

**Evidence base**: the jpo event ran the full workflow end to end in one day (card dump → analyze → ternary triage + match marks → graded album render → Drive archive → dual-gallery publish → workbench handoff → gated disk release), with a session orchestrating the stages the app doesn't yet own. The operator's framing that settles the product's shape: *"do the batch automation stuff for me, then let me easily get to the stuff i need to do manually."* Combined with the media-tool teardown, the north-star IA follows Resolve's deepest pattern — **the page bar IS the pipeline**: pages in phase order, one phase per page, walked left to right per event.

**Pipeline pages** (nav order = workflow order, Jakob's-law borrowed from Resolve's Media→…→Deliver):

1. **Ingest** — M1 finally surfaced: point at a card dump, name event/date/venue, watch analyze stages progress. Kills the last terminal step.
2. **Review** — as shipped: ternary triage (`p/h/r`), moment-loop, match marks (`g`), curate mode over the keep pool. (F22 keeps Segmentation QA adjacent to Jobs-work for now; open to refile under Review as a third mode when the job system lands.)
3. **Publish** — Deliver evolved from cards into a supervised chain: one primary action ("Publish event") running graded-render → Drive archive → gallery upload → workbench → disk release, each stage manifest-before-commit (R3 generalized to the whole pipeline), each a job with the U5 contract, the credential boundary satisfied by the operator clicking on his own machine. The clean-local gates render as a literal checklist; the stream-map artifact row names its downstream consumer (the letspepper drip).
4. **Handoff** — the workbench as a page: highlights / compilation pools (detector-hinted, provenance-suffixed) / by-match / all-keeps as browsable grids with reveal-in-Finder + open-in-Premiere; S5 FCPXML/EDL export and R6 caption drafts live here because every artifact on this page is for a human's hands. Under U7 this page *shrinks over time*: each recurring gesture it hands off (light grading first — R8's in-app module; compilation assembly next, since drag-order manifests + straight 4x cuts are already the design) migrates in-app, and Handoff keeps only what the operator genuinely prefers doing in craft tools.

**Persistent, outside the pipeline order**: **Library** (the object home — cross-event find, selections, teams; where old events reopen; Lightroom's Library vs the flow modules), and an **ambient activity rail** (status strip → render-queue drawer). Jobs as a top-level destination demotes once every job launches from its home page — the Jobs page was v1's answer to invisible work; the north star's answer is work visible where you triggered it plus one global rail (Lightroom identity-plate meter, Resolve render queue).

**Ecosystem boundaries** (the console orchestrates, never absorbs): photography repo owns the gallery DB + upload rails (film-room invokes them); letspepper owns audience surfaces + the social drip (film-room hands it the stream-map); Drive is the raw archive (mount-verified, app-running precondition); Premiere is where manual craft happens (Handoff feeds it). film-room's identity: **the day-after-the-shoot console** — substrate, decisions, batch production, and organized handoff.

**Migration ladder from here**: T3/S2 job system → Publish chain (wiring the five proven CLI stages) → Ingest page → Handoff page → Jobs demotion to rail → S1 scoped renders → S5/R6 into Handoff. Each rung ships alone; the CLI stages stay the substrate of truth so the ladder never blocks an actual event.

## Current → target gap

Survives as-is: keyboard review loop, quick-rationale chips, tag chips + provenance titles, event filter, per-event ranks, virtualized grid, trim interaction. Changes shell, not soul: the two-queue nav becomes Library/Review/Deliver/Jobs; rally queue refiles under Jobs; render strip grows into Deliver. Net-new: Library facets + search, Jobs surface, artifacts list.

## Migration slices (incremental; no rewrite; sequenced against S1–S5)

- **T1 — Nav shell**: four destinations, current surfaces refiled (Review = today's reel queue interior; Jobs hosts rally queue + a static "runs" list first). Smallest honest step; kills the pipeline-jargon nav.
- **T2 — Library**: faceted grid + search over tags/rationales/labels (the substrate already answers all of it; SQL exists behind the API).
- **T3 — Jobs live**: the S2 job system's surface (jobs table + SSE from ADR-0003 addendum). T3 and S2 are the same slice seen from two docs.
- **T4 — Deliver**: per output-layer-design.md.
- S1 (scoped renders, CLI-level) is orthogonal and can land anytime.

**Sequencing note for right now:** the operator is about to run the 234-clip Event Three pass. Review v2 is validated and stable; T1's nav reshuffle before that pass adds risk with no review-speed payoff. Order: **234-pass on the current surface → T1+T2 → S1/S2(T3) → T4.**

*Superseded 2026-07-17 night, operator call:* the "current surface first" premise assumed habit worth protecting; the operator corrected that the v2 loop had been used exactly once — no muscle memory exists, and onboarding directly onto the target IA is strictly better. T1+T2 shipped that night as `pipeline/app.html` (served at `/`, smoke-gated, R1–R5 included since apex-anchored playback pays off *during* the event pass), with the two-queue surface preserved verbatim at `/classic` as the mid-pass escape hatch. The first event-day pass on this surface is the operator iteration of record.

## Still-missing research, named honestly

Anchor in-app IA is NOT OBSERVABLE (behind login) — R-1 covered public surfaces only; free-trial teardowns of Balltime/Tavo/Hylytr are the option if library IA needs external validation. The gap this left — presentation idiom defaulting to sports-SaaS dashboard shapes — was caught by the operator on 2026-07-17 and closed from the opposite direction: the media-production tool family (fully observable, and the operator's own daily grammar) is now torn down in `research/competitive/analogous-media-production-tools.md` and codified in § Presentation layer above. Usability data remains n=1 operator dogfood — sufficient at the working bar per the audience rule; the promotion trigger to a full design pass (signal-frontend-designer Triad, real design system) is the same second-person trigger as ADR-0003's PRD promotion. Until then this doc is the design authority for the tool surface.

*Trigger fired 2026-07-20; pass scheduled 2026-07-21.* The Club One director demo (`research/current-state/club-one-director-interest.md`) is the second-person showing this paragraph named. The design pass now runs as the D-series (`desktop-experience-plan.md`, ADR-0010). This doc remains the IA/interaction authority; on G1 approval the VISUAL authority transfers to the codified system (`packages/design-tokens` dark scheme + `pipeline/ui.css`). A second consequence of the G0 sheet: Segmentation QA refiles into Review as a third mode (triage / curate / QA) — ADR-0010 adjudication 1 supersedes the F22 default recorded in § Navigation & IA above and § North star item 2; the rail drawer keeps job history only.
