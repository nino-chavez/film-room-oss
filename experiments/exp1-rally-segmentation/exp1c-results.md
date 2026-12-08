# Exp 1c — VLM boundary refinement of exp1b candidate windows (rung 4)

**Date:** 2026-07-17 · **Same corpus, same blind `labels.json`, UNCHANGED scoring logic.**
**Question:** can a hosted frontier VLM, shown timestamp-burned frames around each exp1b candidate, refine start/end to true rally boundaries — recovering the IoU the cheap tier gives away — without losing coverage?

## Method

- **Input:** the 41 non-degenerate exp1b candidates (`derived/segments-exp1b.json`; the zero-length `[779.75, 779.75]` entry skipped).
- **Frames (`exp1c_extract.py`):** per candidate, `[start−6s, end+6s]` clamped to video bounds, ~1.5 fps capped at 40 frames/candidate (fps lowered on long windows, floor 0.89 fps), scaled to 512 px, absolute timestamp burned top-left via ffmpeg drawtext pts-offset (`t=943.250000s`). 1510 frames total; burn accuracy spot-verified against known frame times.
- **Models (via OpenRouter, picked from the live `/models` list 2026-07-17):** `openai/gpt-5.6-sol` (OpenAI flagship), `anthropic/claude-sonnet-5` (frontier sonnet-class), `google/gemini-3.5-flash` (newest flash, harness-consistency reference). Temperature 0, `reasoning effort: low`, max_tokens 3000, strict-JSON prompt.
- **Response shape:** `{"rallies": [{start_s, end_s, confidence}]}` — multi-rally allowed (a padded candidate can span 2 true rallies; forcing one span would either re-extend or silently drop coverage) — or `{"no_rally": true}`.
- **Guardrails (`exp1c_refine.py`):** refined spans must lie in the padded window (0.5 s slack, then clamped), each ≥ 2 s, ≤ 4 per window; unparseable after 1 retry → keep the ORIGINAL exp1b window (coverage never lost to harness failure); `no_rally` → drop, tracked separately. Post-process: sort + merge overlapping spans (adjacent pads overlap; no gap-merge — gap-merging would re-extend into dead time).
- **Scoring:** `exp1c_score_wrapper.py` = score.py's logic replicated verbatim with a parameterized input path (score.py untouched); **verified to reproduce exp1b's published numbers exactly** (IoU 0.15/0.13, ±3s 0.50/0.37, ±5s 0.78/0.59) before any exp1c number was read. Coverage via the existing `exp1b_coverage.py` (already takes a path argument). Diagnostics in `exp1c_analyze.py`.
- **Budget guard:** 1-candidate × 3-model pricing run projected ~$5.5 total (< $10 guard) → full run at full resolution/fps. Actual: **$5.91** including the estimate pass.

## Results (all vs the same `labels.json`, 47 rallies)

| Metric | exp1b baseline | gpt-5.6-sol | claude-sonnet-5 | gemini-3.5-flash |
|---|---|---|---|---|
| Segments emitted | 42 | 39 | 38 | 37 |
| Segment IoU≥0.5 P/R | 0.15 / 0.13 | 0.16 / 0.13 | **0.19 / 0.15** | 0.09 / 0.06 |
| Boundary ±3s P/R | 0.50 / 0.37 | **0.58 / 0.43** | **0.58 / 0.43** | 0.53 / 0.37 |
| Boundary ±5s P/R | 0.78 / 0.59 | **0.85 / 0.63** | 0.82 / 0.60 | 0.79 / 0.56 |
| Truth rallies covered | **42/47** | 27/47 | 33/47 | 23/47 |
| Mean coverage / rally | **0.605** | 0.300 | 0.391 | 0.270 |
| Play-time (true 41%) | 58.1% | 29.8% | 40.5% | 30.0% |
| Purity (pred-time inside labeled play) | 0.43 | 0.41 | 0.39 | 0.38 |
| API cost (41 candidates) | — | $2.17 | **$0.71** | $2.93 |
| Unparseable/garbage | — | 0 | 0 | 0 |
| Fallbacks to orig window | — | 1* | 0 | 0 |
| no_rally drops (real-rally / correct-rejection) | — | 1 / 2 | 1 / 1 | 2 / 1 |

\* not model garbage: a coherent 1.6 s answer, twice, rejected by our own ≥2 s guardrail (cand 5).

Harness reliability: **0 unparseable responses in 123 calls**; strict JSON held everywhere; burned timestamps were read correctly (no response referenced an out-of-window time). Wall time ~2 min/model at concurrency 4.

## Reading: the scores say "worse"; the evidence says "the labels are now the instrument error"

Taken literally, the table fails the experiment: no model reaches IoU ≥ 0.35, and coverage collapses (42→33 best). But three independent findings say the *cadence-estimated labels*, not the models, dominate the disagreement:

1. **Cross-model agreement dwarfs model-label agreement.** Pairwise segment match rate (same greedy IoU≥0.5): gpt↔flash **0.77/0.81**, sonnet↔flash 0.61/0.62, gpt↔sonnet 0.51/0.53 — vs 0.06–0.18 against labels. Three models from three vendors at temperature 0 independently place the same boundaries and independently disagree with the labels in the same stretches.
2. **Frame-level spot checks side with the models (both of two checked).**
   - Disputed window ~943–948s (labels: rallies [936,942] + [950,958]; all three models: one rally ≈943–948): frames show serve setup at ~943, spread live formations 945–947, players converging by 949, walking by 951. **Models right, labels phase-shifted.**
   - Disputed window ~335–348s (labels: [324,336] + [346,356]; all three models: ≈335.5–347): frames show transition/serve-prep at 336–339, live play 343, bench celebrating a point at 346.4, dispersal at 349. **Models right, labels phase-shifted.**
   These are exactly the "cadence-estimated boundaries in continuous play" the labeler flagged (labels.json `_meta`, exp1 §4): rally *phase* was guessed at typical cadence, so a tight-but-correct window can score zero overlap against a label slot that is one half-cadence off.
3. **Where a model locks the right rally, refinement is good:** matched-pair mean IoU 0.36–0.38 with near-zero boundary bias (gpt start −0.05 s / end −0.55 s mean). exp1b scored *better* on coverage partly because 58% play-time padding is robust to label phase error; tight windows are not. Purity staying flat (~0.40) while models cut prediction time in half is the same artifact: against phase-noisy labels, correct trimming and random trimming are indistinguishable.

**What this does NOT excuse** (real failure patterns, from the worst refinements):

- **Premature ball-dead calls (gpt, direction: ends too early).** Cand 22 ([582.75,617.5], 35 s): gpt found serve starts matching the labels (584.8 vs 586; 604.1 vs 606) but ended both rallies after ~3 s (−10.1 s, −4.2 s vs label ends). At ~1 fps a far-court mid-rally frame — players set, ball in flight and invisible at 512 px — reads as "stopped". Several 2–3 s slivers ([278.1,280.2], [293.3,295.9]) share the signature. More frames near tentative ends (or 2-pass refinement) is the obvious fix.
- **Short nominated slivers get no_rally'd.** Cand 16 ([408,411], 3 s, real rally [408,424]): all three models dropped it — the padded window held only the first ~9 s of the rally. Policy fix for the pipeline: never no_rally-drop a candidate below ~5 s; fall back to the original window instead.
- **Under-refinement of long windows (sonnet).** Cand 20 ([469.75,516], 46 s, spans two labeled rallies): gpt split it into two rallies (correct behavior); sonnet returned one barely-trimmed 39 s span at confidence 0.6. Sonnet hedges where gpt commits — also visible in sonnet's start bias (−1.67 s mean: includes serve prep).
- **Warmup drills pass as rallies.** Cands 01–04 (20–117 s, labeled warmup): models mostly *refined* these nominator false positives instead of rejecting them (gpt no_rally'd 2 of 4, sonnet/flash 1). The prompt's "this window is a nominated rally" framing induces compliance; a "this may be warmup" hint or a downstream is-this-a-rally check (exp2 territory) would catch it.
- **Flash is the worst on every axis and nearly the most expensive.** Latest starts (+1.0 s bias), most real-rally drops (2), lowest IoU/coverage — and its image tokenization (~1,135 tokens/frame vs ~200 for the other two) made it cost 4x sonnet. "Flash = cheap" does not survive many-image workloads.

## Verdict

- **Against the current labels, no model clears the bar (IoU ≥ 0.35 at ≥ 40/47 coverage) — but the bar itself is unmeasurable at this label quality.** The experiment's binding constraint is exp1's rung 5, now proven rather than suspected: cross-model consensus at 0.5–0.8 vs label agreement at 0.06–0.18, and 2/2 manual frame checks, show the ±2 s+ cadence-phased labels can no longer measure a refiner that is plausibly *more* accurate than they are.
- **Quality-per-dollar: claude-sonnet-5, decisively.** Best IoU (0.19/0.15) and coverage (33/47) of the three, play-time nearly exactly the true 41%, zero harness failures, at **$0.71 per set (~$0.017/candidate)** — 3x cheaper than gpt-5.6-sol, 4x cheaper than gemini-3.5-flash. gpt-5.6-sol is the boundary-precision pick (±5s P 0.85, splits multi-rally windows correctly) if cost is secondary.
- **Is rung 4 buildable? The harness, yes — the conclusion, not yet.** Extraction → burned timestamps → strict JSON → guardrails ran 123 calls with zero garbage at ~$0.7–2.9 per set and ~2 min wall. What's missing is measurement: **get ~5 minutes of operator-precise boundary labels (exp1 rung 5) and re-score these exact segment files** (`derived/exp1c-segments-*.json`, no new API spend) before any further model or prompt iteration. Tuning against the current labels would optimize toward their phase noise.
- Pipeline notes for Stage 2 regardless of re-scoring: keep multi-rally responses (long candidates genuinely span rallies), never no_rally-drop sub-5 s candidates, and expect the cheap-tier padding (58%) to be the right *input* shape for this refiner — padded-but-present survived; exp1b's design trade is vindicated.

## Files

- `exp1c_extract.py` — frame extraction (1510 frames → `derived/exp1c-frames/`, `derived/exp1c-manifest.json`)
- `exp1c_refine.py` — OpenRouter refinement harness (guardrails, retries, cost capture)
- `exp1c_score_wrapper.py` — score.py logic verbatim, parameterized input (verified against exp1b before use)
- `exp1c_analyze.py` — no_rally audit, boundary bias, worst-refinement listing
- `derived/exp1c-raw-{gpt56sol,sonnet5,gemini35flash}.json` — full responses + usage
- `derived/exp1c-segments-{gpt56sol,sonnet5,gemini35flash}.json` — score-able refined sets
- Existing artifacts (`segment.py`, `score.py`, `exp1-results.md`, `segments*.json`, labels) untouched.
