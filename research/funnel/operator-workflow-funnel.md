# Funnel — operator workflow throughput (not an acquisition funnel)

**Honest reframe, stated up front**: this initiative is solo-first (ADR-0001); there is no acquisition/conversion funnel because there is no second user until the second-person trigger in ADR-0003 fires. Faking marketing-funnel stages here would be exactly the ceremony `persona-fit-reviewer` exists to kill. The funnel that *does* exist — and that the product lives or dies by — is the **throughput funnel from footage captured to content shipped**. Every stage below is observed from real events, with measured baselines and the drop-off that motivates the corresponding surface.

## Stages

| # | Stage | Persona · surface | Baseline (measured) | Drop-off today |
|---|---|---|---|---|
| 1 | Footage captured | solo-media-operator (upstream of the tool) | ~40 GB/hr held HFR; per-play clips primary, full matches secondary | Footage sits unanalyzed — the founding pain (`operator-intent.md`) |
| 2 | Ingested & processed | solo-media-operator · jobs | one command per event dir (F1, event-03); runs invisible in terminal | M1 has no surface — health/progress invisible to the app (tool-ux-design.md) |
| 3 | Corpus decided | solo-media-operator · review | 1–2h per ~113 clips pass 1; 234-clip pass keyboard-first (F2) | Largest time sink; ranking (F8) failed twice at cutting it (AUC 0.546/0.552 — honest negatives) |
| 4 | Segmentation verified | solo-media-operator · rally-qa | 42 rally candidates from the hs-match sample; trim round-trips | Misfiled as a top-level peer of Review; QA work interleaves with decide work |
| 5 | Deliverables rendered | solo-media-operator · deliver | one unscoped render button; 18.5-min render with no preview of what it would do | M3 drop-off: operator avoids the button he can't predict — manifest-before-render (F5) is the fix |
| 6 | Found again / reused | solo-media-operator · library | tag/event filters only; no free-text, no cross-event view | "All bounce kills" requires leaving the tool (F4 target: <30s inside it) |
| 7 | Published + copy | solo-media-operator (downstream; F9 queued) | manual captions/hashtags per platform | Blocked on platform targets (open question S4) |

## Machine-readable persona/surface pairs

For the mechanical funnel↔JTBD coherence check (each pair below must have a matching JTBD in `research/personas/solo-media-operator.md` — and does):

- persona: solo-media-operator · surface: jobs
- persona: solo-media-operator · surface: review
- persona: solo-media-operator · surface: rally-qa
- persona: solo-media-operator · surface: deliver
- persona: solo-media-operator · surface: library

## What the funnel buys Stage 2+

The design principles and the PRD's success measures are this funnel's stage-conversion metrics: (a) footage-in → decided corpus time, (b) decided corpus → shipped deliverable time, (c) fraction of deliverables produced without leaving the tool, (d) ranker precision ≥ 0.75 AUC before any ranking lane ships. Each JTBD in `research/personas/solo-media-operator.md` maps 1:1 to the stage whose drop-off it closes; a surface with no funnel stage would be vanity and should not be built.
