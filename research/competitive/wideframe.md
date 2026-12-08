# Wideframe — analogous comparable (added 2026-07-16, post-Stage-1)

**Source:** https://try.wideframe.com/ (fetched 2026-07-16). Added after the operator surfaced it — Stage 1 missed it; category is "AI assistant editor," which none of the sports-platform or creator-clipping search paths crossed.

**What it is:** a native Mac (Apple Silicon) desktop app positioned as "an AI Assistant Editor that lives on Mac." Indexes footage libraries (local drives or cloud storage, "all codecs") with "fast, frame-accurate media analysis"; natural-language search over the corpus; assembles results into editable Premiere Pro `.prproj` projects — "every frame in your edit comes from your actual footage library." Non-destructive; source files untouched. $100/month after a 7-day trial, no usage limits. Not sports-specific.

## Why it matters to film-room (three findings)

1. **Commercial validation of the architecture thesis.** This is a shipping, priced product whose pitch is film-room's ADR-0001/DP-1 stack: local-first, on-device analysis of footage you own, analysis-as-substrate, solo professional buyer. The Stage 1 whitespace claim ("nobody is local/self-hosted") remains true **within sports video** — but the broader framing should acknowledge that the local-first-analysis category now has a commercial proof point at $100/mo. Strengthens, not weakens, the pilot: someone is paying for this shape.

2. **Not a substitute for the pilot's job.** Overlap is the indexing/search layer only. Wideframe has no volleyball semantics (rally segmentation, play value, celebration/story detection, kit/team identity), no operator-taste model, and its output is a *project file for an editor seat* (Adobe ecosystem, $100/mo) — the pilot's output is *finished deliverables* (ranked reels, 9:16 renders) with no editing seat required. Different job: Wideframe accelerates editors; film-room replaces the edit for its deliverable class.

3. **One idea worth adopting: timeline export as a renderer.** `.prproj` assembly is a strong expression of "analysis is the substrate; outputs are renderers" (DP-4). A `render-timeline` renderer emitting FCPXML/EDL from picked clips (consumable by Resolve/Premiere/FCP) would serve the cases where the operator *does* want a hand edit — same substrate, one more consumer. Candidate for the renderer backlog behind render-reel; also a natural third portability seam.

**Also noted:** natural-language search over the event substrate ("solo blocks with celebrations") is already implied by the action-tag lane; Wideframe demonstrates the interaction pattern works commercially for footage corpora.
