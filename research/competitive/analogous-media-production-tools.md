# Analogous: media-production tools — interaction grammar teardown

**Shared problem shape:** a solo operator moves through hundreds of media files per session — see one, judge it, act, advance — then assembles the survivors into a delivered output. This is film-room's M2→M3 spine. The tools below are the ones the pilot operator already runs daily (Lightroom, Premiere) or that set the speed/quality bar in his adjacent crafts. That makes their grammar a *personal-convention* reference in the strict Jakob's-Law sense: the user already has the muscle memory. Deviating from it costs him relearning; matching it is free fluency.

**Research date:** 2026-07-17. Scope: interaction grammar (what's on screen per file, what keys/gestures decide, what panels persist) — NOT feature lists. Load-bearing version-sensitive claims (current Lightroom module set, Resolve page set) web-verified and cited. Convention/adoption claims are tagged as such and are NOT design-quality verdicts — see the grading table's two-track split.

Grammar frame used per tool: **(a)** the per-file loop (see → judge → act → advance), **(b)** always-on vs. summoned chrome, **(c)** the selection/collection primitive, **(d)** background-work visibility, **(e)** adopt/reject for film-room, tied to a session mode (M1–M5) or audit finding.

---

## 1. Adobe Lightroom Classic — the module model (operator's daily tool)

Modules (verified current): **Library, Develop, Map, Book, Slideshow, Print, Web** — a persistent top-right module bar; the app is literally structured as "pick your job, the whole screen reconfigures for it." [primary, Adobe] https://helpx.adobe.com/lightroom-classic/help/workspace-basics.html

**(a) Per-file loop.** Grid (G) shows the corpus as a thumbnail wall; Loupe (E) fills the frame with one photo; Compare (C) pins two side-by-side; Survey (N) holds a small set. Judgment is single-keystroke and never leaves the keyboard: **P** = flag pick, **X** = flag reject, **U** = unflag; **1–5** = star rating; **6–9** = color labels. The image stays full-bleed; the verdict is a keypress; arrow advances. This is the exact see→judge→act→advance loop film-room's Review already imitates.

**(b) Always-on vs. summoned.** The **filmstrip** (bottom) persists across every module — the corpus is always one glance away regardless of what you're doing to the current file. Left/right panel groups (Tab hides both, Shift-Tab hides all chrome) are summoned. Principle transfer: the corpus strip is chrome that *earns* permanent residence; tool panels are toggle-away.

**(c) Selection/collection primitive.** Two-tier. **Collections** = manual saved sets. **Smart Collections** = saved *queries* (rule-defined membership, auto-updating). This is precisely film-room's "Selection (query over clips)" object — Lightroom proves the saved-query-as-collection pattern to a professional audience.

**(d) Background-work visibility.** A progress meter in the top-left identity plate shows import/preview-render/export activity with a cancel affordance, always in the same spot. Work is never invisible; it lives where the eye already rests.

**(e) For film-room.** ADOPT the module bar as the literal model for Library/Review/Deliver/Jobs (**U1**, and it de-risks the T1 nav because the operator already thinks in modules). ADOPT smart-collections-as-saved-query for Library's facet state → directly the missing **F12** selection primitive. ADOPT the export dialog's preset + **size/estimate summary** as the answer to **F09** (Lightroom's export dialog shows estimated file size before you commit — the exact field the mock's Deliver cards drop). ADOPT the top-left persistent activity meter as the U5 status-strip model (**F16/F18**). REJECT nothing — this is the closest whole-app analog film-room has.

## 2. Photo Mechanic — the speed-culling floor (M2 benchmark)

Why sports/news shooters cull here *before* Lightroom: Photo Mechanic reads the **camera-embedded JPEG preview** instead of decoding the RAW, so the next frame paints instantly — no 1:1-preview wait. Independent 2026 speed tests put it 2–3× faster for manual culling (a 4-hour Lightroom cull → ~90 min). [secondary/SEO, consistent] https://imagen-ai.com/valuable-tips/photo-mechanic-vs-lightroom-culling/ · What sports shooters have standardized on for the front of the workflow — an adoption/convention fact, not a design-quality award.

**(a) Per-file loop.** Arrow → tag → arrow, with zero perceptible render lag. The single variable that makes the loop faster than Lightroom's is **preview latency**, not fewer keystrokes. Tag (T), star, color-class — same verdict vocabulary as Lightroom, but the frame is *already there* when you arrive.

**(b) Always-on.** A contact-sheet grid; the current image; a caption/metadata panel. Minimal chrome by design — the tool does one job (ingest + select) and shows nothing that doesn't serve it.

**(c) Selection primitive.** Tags + color classes, then filter-to-tagged and ship the survivors. Selection is a *filter over ephemeral flags*, not a saved object — lighter than Lightroom's collections, appropriate for a throwaway cull.

**(d) Background-work visibility.** Ingest runs with a copy-progress dialog; the point of the tool is that *nothing else* is happening in the background — no catalog import, no preview build. Speed comes from doing less.

**(e) For film-room.** The load-bearing lesson for **M2** and **F23**: the review loop's speed ceiling is **poster/proxy paint latency**, not UI cleverness. The mock's virtualized grid (mount-on-approach) is the right instinct; the discipline is that the apex poster must be *already decoded* when the operator arrives, exactly as PM leans on the embedded JPEG. REJECT any Review redesign that adds per-card richness (scores, feature tables — the **F23** fidelity gap) at the cost of paint latency; render them, but never on the advance path's critical render.

## 3. Premiere Pro / DaVinci Resolve — transport grammar + the Deliver page (M5, M3)

Resolve's pages (verified current, Resolve 20): **Media, Cut, Edit, Fusion, Color, Fairlight, Deliver** — a bottom page bar; the pro NLE independently arrived at the same module model as Lightroom, and **literally names a page "Deliver."** [primary, Blackmagic] https://www.blackmagicdesign.com/products/davinciresolve · New-features guide: https://documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_20_New_Features_Guide.pdf

**(a) Per-file loop (the source monitor).** **J/K/L** transport — J rewind, K pause, L play, tap L repeatedly to shuttle faster — is the universal muscle memory of every editor (inherited from tape decks; both Premiere and Resolve honor it). **I** and **O** set in/out points; the marked span becomes a subclip. This *is* the rally-trim interaction: scrub with J/K/L, set I/O to bound the rally, the bounded span is the clip. The operator already owns this loop.

**(b) Always-on.** Source monitor + timeline + project bins persist. The **render/export queue** is a summoned panel (Resolve's Deliver page, Premiere's Media Encoder queue) — but once populated it shows every job's per-item progress.

**(c) Selection/collection primitive.** **Bins** (folders of clips) + **smart bins** (query-defined, Resolve) — the same saved-query pattern as Lightroom smart collections, from the opposite craft. Convergent evidence that query-as-collection is the professional norm (**F12**).

**(d) Background-work visibility.** The **render queue** is the canonical Jobs analog: a list of jobs, each with status (queued/rendering/done/failed) and a progress bar. This is exactly what film-room's Jobs surface should be — and what the mock's **F15/F16/F18** trust breaks fail to deliver (fabricated "3 reviewed", inert status strip). The render queue never lies about job state; that's its entire contract.

**(e) For film-room.** ADOPT J/K/L + I/O as the **M5** rally-trim grammar verbatim — it's the operator's daily transport, so Segmentation QA's trim loop should feel like Premiere, not a bespoke scrubber. ADOPT the render-queue-as-Jobs model to fix **F15/F16/F18**: jobs are rows with honest live state and per-job progress. ADOPT Resolve's "Deliver" as naming validation — the operator's own pro tool calls the output stage Deliver, so film-room's M3 destination name is convention-grounded, not invented (**U6**). Resolve's Deliver render settings also surface estimated output size — reinforces **F09**.

## 4. CapCut (desktop) — the complexity floor

What a consumer-grade editor strips and still ships: no bins/smart-collections, no J/K/L shuttle (drag-scrub only), no render queue (one export modal, one progress bar), no provenance. Judgment surface is a single timeline + a preview. It works because its job is *one short video at a time* — there is no corpus to manage, so the corpus-management grammar is correctly absent.

**(a) Per-file loop.** There isn't one in the cull sense — CapCut has no "hundreds of files to triage" mode. Its loop is *edit one timeline*, not *decide a corpus*. That absence is the finding.

**(e) For film-room.** This is the calibration reference, not an adopt target. It marks the floor: everything CapCut omits (bins, queue, provenance) is exactly what film-room needs *because* its job is corpus-scale (**M2/M4**), which CapCut's isn't. REJECT the temptation to match CapCut's minimalism on the Review/Library surfaces — the mock's **F20** 120-tile cap is a CapCut-scale assumption (no real corpus) leaking into a corpus-scale tool (event-03 = 234 undecided). Match CapCut's floor only on the single-output Deliver render modal, never on the triage surfaces.

## 5. Frame.io — per-clip decide-with-rationale grammar (M2)

The review-tool analog for "decide with a reason." 2016 Apple Design Award winner (iPhone app). [primary] https://blog.frame.io/2016/06/14/frame-io-iphone-2016-apple-design-award-winner/

**(a) Per-file loop.** Play the clip; **comments are timecode-anchored** — a note attaches to a specific frame, and the comment list is a persistent right-rail that doubles as a navigation index (click a comment → jump to its frame). Drawing/annotation overlays the frame directly. The verdict here isn't a binary flag; it's a *reasoned note bound to a moment*.

**(b) Always-on vs. summoned.** The player is central; the **comment panel is always-on right-rail** — the rationale lives beside the frame, never in a modal that covers the subject (**U3**). Annotation tools are summoned onto the frame.

**(c) Selection/collection primitive.** Review lists / share links — a curated set assembled for a specific viewer. The collection is defined by *who it's for*, which maps to film-room's Deliver destinations (album/highlight/compilation per recipient).

**(d) Background-work visibility.** Upload/transcode status per asset, shown inline on the thumbnail — the file tells you its own processing state.

**(e) For film-room.** ADOPT the timecode-anchored-rationale grammar for **M2**: the operator's decision rationale (the quick-rationale chips, the rationale box) is film-room's version of a Frame.io comment — bound to the clip, listed in a persistent rail, not hidden. This is the direct answer to **F23**: the Review card that dropped the rationale box should treat rationale the way Frame.io does — always-visible beside the frame, not summoned. ADOPT the comment-panel-as-persistent-rail so **U3** (nothing covers the subject) holds. REJECT Frame.io's cloud-collab model wholesale — film-room is single-operator local-first (ADR-0001); the *grammar* transfers, the *architecture* does not.

---

## Reference grading table

Two-track framing per methodology (`research-reference-grader`). **The convention argument here is stronger than the usual market-share form:** these are the *single pilot operator's own daily tools*, so Jakob's Law applies literally at n=1 where the n is the actual and only user. For a solo tool that is more load-bearing than population market share — the recognition is guaranteed, not probabilistic. Quality-track grades require a design award or design-press citation; adoption/reputation ("industry standard for sports") is convention evidence, not quality evidence, and is graded as such.

| Reference | Track | Evidence | Used for | Gate-status |
|---|---|---|---|---|
| Lightroom Classic | Convention (strong personal) | Operator's daily culling/edit tool → Jakob's Law literal; module set web-verified (Adobe helpx workspace-basics). No design-press/award citation found → NOT quality-graded. | Module model (U1), export size-estimate (F09), smart-collection = saved-query selection primitive (F12), persistent activity meter (F16/F18) | pass (Convention-only; correct for grammar-recognition cites) |
| Photo Mechanic | Convention (strong personal) | "Industry standard for sports/news photographers" = adoption/reputation, not a design award; 2–3× cull-speed via embedded-JPEG preview (independent 2026 tests). | Review paint-latency ceiling (M2), poster-decode discipline (F23) | pass (Convention-only; do not read the speed claim as a design-quality verdict) |
| Premiere Pro | Convention (strong personal) | Operator's daily NLE; J/K/L + I/O is the universal editor transport (tape-deck lineage). No design award cited → not quality-graded. | Rally-trim transport grammar (M5), render queue = Jobs (F15/F16/F18) | pass (Convention-only) |
| DaVinci Resolve | Both | Convention: same transport + page-bar the operator knows. Quality: HPA Engineering Excellence Award 2018 (Resolve 15) — engineering-craft, not interaction-design, so weight it for the render/queue engineering, not the visual grammar. Page set web-verified (Blackmagic). | "Deliver" page naming validation (U6, M3), render-queue-as-Jobs model (F15/F16/F18) | pass |
| CapCut (desktop) | Convention (population) | Mass-market consumer editor; convention argument is population-scale, NOT the operator's tool. No quality citation. | Complexity-floor calibration; what NOT to copy onto triage surfaces (F20) | pass (Convention-only; used as a floor marker, not a design target) |
| Frame.io | Both | Convention: category-standard review tool. Quality: 2016 Apple Design Award (iPhone app specifically — do not inflate to current desktop product). | Timecode-anchored decide-with-rationale grammar (M2, F23, U3) | pass |

Balance: 6 references, 2 Quality/Both, 4 Convention-only. Convention-heavy — but this is the *intended* posture for this leg: it is a personal-convention audit of the operator's own daily grammar (Jakob's-Law-literal), not a design-quality survey. No quality-claim language ("best-in-class", "canonical") is used to justify a design recommendation off a Convention-only reference; every recommendation below is a grammar-recognition argument, which Convention-track references validly ground.

## Grammar deltas — concrete presentation-layer changes for the four destinations

Each delta is a change the mock's Library/Review/Deliver/Jobs would adopt from the grammar above; audit finding ids named inline where they overlap.

1. **Module bar, not two-queue nav** (all four destinations). Lightroom's module bar + Resolve's page bar — persistent top/bottom destination switcher, whole screen reconfigures per job. The operator already navigates by module in both daily tools (**U1**; de-risks T1).
2. **Deliver cards carry an estimate summary** (Deliver → **F09**). Lightroom's export dialog and Resolve's Deliver settings both show estimated output size *before* commit. Add est. duration + est. size to every destination card, on the card itself — not deferred to a future manifest modal.
3. **Saved-query selection primitive** (Library → **F12**). Lightroom smart collections + Resolve smart bins: the Library facet state *is* a selection when named/saved. Give the four-facet AND-composition a "save as selection" affordance; that saved query is the Selection→Artifact edge the mock has zero UI for.
4. **Persistent activity meter + honest render queue** (Jobs → **F15/F16/F18**). Lightroom's top-left activity meter (always same spot, cancelable) for the thin status strip; Premiere/Resolve render queue (rows with live per-job state) for the Jobs table. The queue's contract is it never fabricates state — directly kills the "3 reviewed" fabrication and the inert strip.
5. **Poster-decode discipline on the advance path** (Review → **F23**, and the ceiling under **F20**). Photo Mechanic's embedded-JPEG lesson: the apex poster must be decoded before the operator arrives. Full-fidelity Review cards (scores, feature table, rationale) are fine to render — off the critical advance render, never on it. Corpus surfaces must page/virtualize past any fixed cap (**F20**'s 120-tile wall), because the operator's tools all assume tens-of-thousands-scale corpora.
6. **Rationale as a persistent beside-the-frame rail** (Review → **F23**, **U3**). Frame.io's timecode-anchored comment rail: the decision rationale lives beside the frame in an always-on rail, indexed and clickable, never in a modal that covers the subject. The mock's thinned Review card (dropped rationale box) restores it in this shape.
7. **J/K/L + I/O trim grammar for Segmentation QA** (Jobs/M5). Premiere/Resolve source-monitor transport verbatim for the rally trim loop — the operator's daily editor grammar, not a bespoke scrubber (**M5**; also weakens **F22**'s "misfiled under Jobs" objection, since trim-as-source-monitor is a job-adjacent editing gesture the operator already associates with a render pipeline).

**Sources:** [Lightroom Classic workspace/modules (Adobe)](https://helpx.adobe.com/lightroom-classic/help/workspace-basics.html) · [Photo Mechanic vs Lightroom cull speed](https://imagen-ai.com/valuable-tips/photo-mechanic-vs-lightroom-culling/) · [DaVinci Resolve (Blackmagic)](https://www.blackmagicdesign.com/products/davinciresolve) · [Resolve 20 new-features guide](https://documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_20_New_Features_Guide.pdf) · [Frame.io 2016 Apple Design Award](https://blog.frame.io/2016/06/14/frame-io-iphone-2016-apple-design-award-winner/)
