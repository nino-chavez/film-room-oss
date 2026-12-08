# Demo storyboard — film-room Stage 3 prototype

**Stage 3 gate artifact** · 2026-07-16 · Everything below ran against the operator's real footage; every number is measured, not projected. Code: `pipeline/` (data-model DDL, CLI, queue server + page). Evidence screenshots: `assets/review-queue-reel.png`, `assets/review-queue-rally.png`.

> **Screenshot note, 2026-08-10.** Both evidence screenshots were replaced with
> synthetic-sample captures of the same surfaces ahead of source publication
> ([Decision 0065](../../decisions/0065-no-buyer-posture-and-agpl-publication-path.md)).
> The originals showed real event footage and identifiable people. The measured
> numbers below are unchanged and still describe the real run.

> **2026-09-25:** Decision 0070 retired the analysis and ranking mechanisms demonstrated below; this remains a historical Stage 3 record.

**Demo thesis:** one event timeline (DP-4) ingests both footage modes, and the first product surface is the DP-3 review queue — the tool nominates and shows its work; the operator decides.

## Scene 1 — Ingest, both modes, one substrate

```
$ python3 pipeline/filmroom.py ingest-clips
ingest-clips: 14 clips with Exp 2e features, 3 operator picks seeded
$ python3 pipeline/filmroom.py ingest-match
ingest-match: 42 rally candidates (42 new) from match-set1.mp4 (1207s)
```

- **Per-play mode (primary):** 14 operator-shot vertical 120fps clips from the 2026-06-07 grass tournament. The operator's trigger finger already segmented them — they enter as clips directly (skip segmentation, per design-principles §Stage 3 inheritance).
- **Continuous mode (required):** the 20-minute HS match. The Exp 1b segmenter (far-court masked motion × person gate, court region auto-derived per DP-7) nominates 42 rally candidates — measured at 42/47 true rallies covered, boundary ±5s precision 0.78.
- Resulting timeline: 15 sources, 56 clips, 238 events, 196 features — every feature row carries provenance (which script measured it).
- Idempotent CLI, SQLite at `data/filmroom.db`, full JSON export via `filmroom.py export` (the ADR-0001 portability seam).

## Scene 2 — Reel queue: ranked, auditable, corrigible

`python3 pipeline/serve.py` → http://127.0.0.1:8765/

The 14 clips arrive ranked by the Exp 2e measured features (equal weights, both DP-8 arms). Each card:

- plays the aspect-correct proxy (the SAR bug Exp 2e caught is fixed at the substrate level),
- shows beauty and story arm scores as bars, with the winning arm named,
- expands to the raw feature table — subject size at apex, ball confidence, celebration energy, group convergence — so any rank decomposes into numbers the operator can audit (DP-3: no verdict without shown work),
- takes pick/reject with a one-line rationale field. The seeded state demos the loop: C1870 displays its verbatim operator rationale; C1964 and C1955 display **"rationale pending (the ranker needs it)"** — the tool itself surfaces the open validation input.

Demo beat: expand C1870 (#6 by equal weights). Its beauty features are the corpus minimum but celebration_energy and group_convergence carry it — the story arm the VLMs couldn't see, measured locally for $0.

## Scene 3 — Rally queue: nominate, don't decide

The 42 match candidates list with spans and durations. Opening one lazy-loads the match video at the candidate's window (`#t=start,end` over Range-serving). The queue header states the known bias honestly: boundaries over-extend (~58% predicted play-time vs 41% true), so **trim is a first-class decision** alongside accept/reject — adjusted spans persist as `reviews.adjusted_start_s/end_s`.

## Scene 4 — Decisions are the flywheel

Every decision appends to `reviews` (never overwrites — corrections accumulate). That table is the ground truth each future ranker generation is validated against, replacing today's n=3 picks. This is DP-3 made structural: the operator's eye is the objective function, and using the tool grows the training signal.

## Scene 5 — The substrate pays: `render-reel`

```
$ python3 pipeline/filmroom.py render-reel
render-reel: data/renders/reel.mp4 — 76.1s, 1080x1920 @ 30.0fps, 3 picks (rank order)
```

The renderer is a pure consumer of the timeline: picked clips, windowed by their **measured events** (2s before the last apex, through play-end +2.5s, extended through the post-play window when the clip has measurable celebration energy — the rule C1870's verbatim rationale demanded), retimed 4x from the 120fps originals into 30fps slow motion, 9:16, silent (music belongs to the edit that consumes this). A sidecar `reel.json` records exactly which spans rendered and why — same provenance discipline as the database. Copy generation reads the same substrate next (P-9). Team identity already has its tables (`teams`, `clip_teams`) and they are intentionally empty until jersey-color clustering earns its numbers — no fabricated data in the demo.

## Honest limits of this prototype

1. Ranking is measured-but-not-trusted (Exp 2e: picks at #6/#8/#13) — which is exactly why the surface is a review queue and not an auto-reel.
2. Rally candidates carry the Exp 1b caveats: no held-out set; 4 short rallies missed.
3. Single operator, single machine, localhost only — by design (ADR-0001).
