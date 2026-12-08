# Exp 2 — VLM clip ranking on real footage: results

**Date:** 2026-07-16 · **Corpus:** 14 operator-shot clips (men's outdoor grass volleyball tournament, 2026-06-07; 1080×1920 vertical @ 120fps XAVC, 6–26.5 s each) — see `research/current-state/footage-inventory.md`
**Question (from `technical-feasibility.md` §6):** can a VLM rank clip excitement and describe plays without hallucinating, and can it run locally?

## Setup

- `prep.sh` → 30fps 720p proxies (audio kept), per-clip volumedetect stats, 12-frame contact sheets. All in `derived/`.
- **Leg A** — Claude (hosted-class) reading 12 frames/clip @ ~1000px → `derived/claude-frame-read.{json,md}`
- **Leg B** — Qwen2.5-VL-7B-Instruct-4bit via mlx-vlm 0.1.27, LOCAL on this Mac, 8 frames/clip @ 640px (native `--video` blocked by a generation regression in mlx-vlm 0.6.4) → `derived/qwen-local-read.json`, `qwen-local-timing.md`
- **Leg C (audio)** — per-clip max/mean dB vs Leg A excitement.
- **Leg D (hosted Gemini)** — RUN (same day, after operator supplied a fresh key → vaulted as `Google film-room`, round-trip verified). `gemini_leg.py`, video-native via Files API, dual-axis prompt (excitement + craft as explicitly independent axes). Model: gemini-3.5-flash (3 clips), rest after 503-storm with retry/backoff. ~11–17 s/clip hosted; **~22k input tokens for all 14 clips ≈ $0.01–0.02 — hosted per-clip analysis is economically trivial; the local-vs-hosted tradeoff is capability/privacy, not cost.** → `derived/gemini-hosted-read.json`

## Results

| Signal | Result | Verdict |
|---|---|---|
| Local inference viability | 14/14 clips processed, ~17.7 s/clip steady, ~34.5 tok/s, 11 GB peak, no crashes (graceful degradation under memory pressure) | **Local runs. DP-1 survives contact with hardware.** |
| Local description quality | Plausible play-by-play on easy clips; hallucinations on hard ones ("frisbee", "catching"); 2/14 needed repetition-penalty retry | Draft-grade, not trust-grade |
| **Local ranking power** | **excitement = 7 on all 14 clips — zero variance, Spearman vs Leg A undefined** | **Useless as a ranker in this config** |
| **Local ranking, Exp 2b rerun** (896px, 8fr, anchored rubric, rep-penalty; `qwen-local-read-2b*.json`) | Variance appeared but collapsed to a **binary 3/5 split** (six 3s, eight 5s); never uses 1 or 7–10 even when its own description names spikes/dives; per-clip scores unstable across configs (C1921: 7→7→5). Prompt lesson: a bare "N = …" anchor list makes a 7B echo the anchors back as a list — phrase as "MUST be a single integer". ~34.5 s/clip at 2× resolution. | **Local-7B is a tagger/describer, not a ranker — points the ranking leg to hosted or larger models** |
| Frame-read (hosted-class) ranking | Full 3–9 spread, defensible top-4 (C1918, C1935, C1893, C1927) with peak-frame identification; 1 low-confidence clip | Frame-sampling triage works at frontier-model class |
| **Audio peak as excitement signal** | **Spearman ρ = −0.14 vs Leg A excitement** (loudest clips C1893/C1979 are mid/low-ranked; top clip C1918 peaks at −22 dB) | **Rejected for outdoor grass.** The 89%-from-audio literature result (arXiv:2501.16100) came from indoor/broadcast conditions; it does not transfer — wind + neighboring courts + no whistles |
| rally_complete detection | Leg A conservative (12/14 true, boundaries inferred not observed); Leg B stuck false on all 14 | Weakest field in both legs — rally structure needs motion/tracking, not sampled frames |

## Confounds (honesty section)

1. **Leg A is a model-judgment baseline, not human ground truth.** The operator has not yet validated the ranking — his eye is the actual target variable. Spot-check needed: does the C1918/C1935 top-2 match his pick of reel-openers from these 14?
2. **Legs A and B are not apples-to-apples:** 12 frames @ 1000px vs 8 frames @ 640px. The ranking-power gap is confounded between model class and input fidelity. Exp 2b isolates it (below).
3. Single shoot day, single venue, outdoor only. Audio rejection applies to THIS condition; indoor gym footage may resurrect the whistle/crowd trigger.

## What this changes

- **The cascade architecture stands, but leg assignments shift for outdoor corpora:** audio drops out of the cheap-gate tier; the operator's per-play trigger discipline + motion/pose heuristics carry gating; ranking needs either a frontier hosted VLM (est. $0.01–0.05/clip at Gemini Flash prices — still ≈$1–2 per shoot day) or a materially improved local config.
- **The 80/20 path for THIS footage mode (per-play clips) skips segmentation entirely:** rank staged clips → pick top-N → render. Segmentation (Exp 1) only matters if/when continuous match footage exists.
- **120fps + already-vertical framing** means the render step is nearly free: top-ranked clips are natively social-format slow-motion material.

## Operator validation (2026-07-16) — the objective function was wrong

Operator's reel picks from the 14: **C1870, C1964, C1955.**

| Ranker | Its top picks | Overlap with operator |
|---|---|---|
| Claude frame-read (excitement) | C1918, C1935, C1893, C1927 | **0/3** (C1870 was its BOTTOM pick, excitement 3) |
| Audio peak | C1893, C1979, C1943 | **0/3** (C1955 4th — near miss) |
| Local Qwen (640px) | none — flat 7s | n/a |
| Claude frame-read (craft rubric, Exp 2c) | C1964, C1943, C1927, C1918 | **1/3** — best of all rankers; found C1964 as #1 |
| **Gemini video-native (craft axis, Leg D)** | C1918, C1935, C1979, C1911 | **0/3** — craft scores shadow its excitement scores despite explicit axis separation; video input regressed to drama (C1964 scored 4) |

**Reading (verified against the sheets):** the operator selects on *photographic craft of the peak moment* — subject size/proximity, isolation against clean background, ball visible/frozen in frame, light, shallow-DOF separation (C1964 opens on a hero frame: server isolated against sky, ball frozen). The models scored *gameplay drama* — dives, rally completeness — which lives in distant, cluttered frames. "Excitement" was the wrong objective. The right one: **"would a photographer open a reel with this moment?"**

**Exp 2c (craft-rubric re-rank, same day):** rescoring the 14 sheets on a photographer rubric (proximity/isolation/frozen-action/background, drama weighted zero) lifted operator-overlap from 0/3 to **1/3-in-top-4** — C1964 rose mid-pack → #1 ("ball frozen against clean sky — the best frame in the corpus"). C1955 stalled mid-pack; C1870 stayed last. Two named gaps remain (`derived/claude-craft-read.json`):
- **Proximity confound:** `subject_proximity` rewards pre-serve staging — the server is closest to camera while doing the least interesting thing, floating static server-portraits into the top tier. Fix: gate proximity on apex-action frames.
- ~~Motion-craft invisible in stills~~ — **hypothesis killed by the operator (2026-07-16):** C1870 made his reel because it shows "a solo block (high value play) with an intense celebration after the play." His selection function is two-armed — **beauty OR story**: photographic craft (C1964, C1955) or high-value play + emotional payoff (C1870). Forensics on C1870 across legs: Gemini *detected* the block but attributed the outcome backwards ("attacker spikes past the block") and filed the celebration under "walk around during dead time"; Claude stills couldn't resolve the block at all; every leg misread the celebration as dead time at ~200 px subject scale. **The story arm failed on recognition (outcome attribution + emotion detection at distance), not on aesthetics or taste.**

**Consequences:**
1. ~~Re-prompt with craft rubric~~ — done (Exp 2c). ~~Video-native craft leg~~ — done (Leg D): **video input did not rescue motion-craft; it regressed to drama.** Semantic VLM ranking in every flavor tried today (local/hosted, stills/video, drama/craft rubrics) fails to capture the photographer's eye; best result remains stills+craft at 1/3.
2. Next candidates, updated after the operator's C1870 rationale: **(2d) few-shot exemplar prompting** with the rationale attached to each exemplar ("this one: solo block + intense celebration"), not just the clips; **(2e) measured CV features for BOTH arms** — craft arm: bbox area at apex, frozen ball, background complexity; story arm: **celebration detection** (post-rally group convergence, raised-arms pose energy — already in the action-tag vocabulary, never scored) and outcome attribution (which side the ball lands on, rally-end direction); **(2f)** ~~ask operator why C1870~~ — answered: solo block + intense celebration.
2. The craft criteria are largely *measurable with cheap CV*: person-bbox area (subject size), ball-detection near peak, background complexity. The ranker may need less semantics and more photography than assumed — a better fit for the local-first stack, not worse.
3. DP-3 (queue, not verdicts) is now evidence-backed, not just principled: no automated ranking earned unattended trust, and the operator's eye is the objective function being approximated.
4. n=3 picks on n=14 clips from one shoot day — directional, not definitive. Repeat the validation each time a new corpus lands.

## Exp 2d — few-shot exemplars with operator rationales (leave-one-out)

Protocol: 3 folds; each holds out one operator pick, gives the other two as video exemplars (C1870 with operator-verbatim rationale; C1964/C1955 with observed characteristics — NOT operator quotes), scores the remaining 12 candidates individually (Gemini 3.5 Flash video-native, 36 calls, `exp2d_fewshot.py` → `derived/fewshot-2d.json`).

| Held out | Result | Note |
|---|---|---|
| C1964 | **top-2 of 12 (score 6, tied 1st)** | Primed by exemplars, the model FOUND the story arm in it ("net attack + fist-pump celebration") |
| C1870 | top-2 by table, **tie-luck in truth** — score 3 in a pack of ten 3s | Still can't see the distant celebration even when told to look for one: "too far away… no emotional payoff" |
| C1955 | **rank 11/12 — miss** | "Distant, standard play, low-intensity celebration"; the exemplar text for C1955 in other folds was orchestrator observation, possibly mischaracterized — operator rationale for this pick is still unknown |

Recurring false positive: C1979 (scored 8 in one fold; also Gemini-craft's #3 earlier) — consistently reads reel-worthy to Gemini, consistently unpicked by the operator.

**Verdict: best VLM method so far (~2/3 directional vs 0/3 and 1/3), and it validates the mechanism — encoding taste as exemplars-with-reasons beats describing it as rubrics. Not yet trustworthy: compressed scores (mostly 3–4), tie-muddled ranks, one persistent false positive, and the C1870-style distant-celebration recognition failure survives priming. Next lever: operator rationales for C1955/C1964 to replace observed-characteristic exemplar text; then 2e's measured celebration/outcome detectors to fix what prompting cannot.**

## Next actions

1. **Exp 2b (local, no cost):** re-run Qwen at 896–1024px frames, 12 frames/clip, repetition penalty baked in, and an anchored excitement rubric in the prompt ("10 = diving save or match point + celebration; 5 = clean rally, no drama; 1 = walking/dead time"). If variance stays ~zero, local ranking is dead until a bigger/newer local model; if it spreads, re-compute Spearman vs Leg A.
2. **Leg D:** mint a Gemini API key (aistudio.google.com), store it as a 1Password item, then run: `cd experiments/exp2-vlm-ranking && GEMINI_API_KEY=$(op read "op://<vault>/<item>/<field>") uv run --with google-genai python3 gemini_leg.py` — the cost-per-shoot-day number makes the local-vs-hosted tradeoff concrete.
3. **Operator validation (5 min):** Nino ranks his own top-4 of the 14 staged clips; compute agreement with Leg A. This converts the baseline from model-judgment to ground truth.
4. **Exp 1 stays parked** until continuous match footage exists (or is deliberately captured at the next indoor event — which would also test whether audio triggers work indoors).

## Exp 2d-v2 — few-shot rerun on aspect-correct proxies

Exp 2e discovered the original proxies were SAR-squashed (see 2e §proxy bug); Legs B/D and 2d scored distorted video. Rerun of 2d, identical protocol/prompts/exemplars, on `derived/proxies-2e/` (`exp2d_v2_fewshot.py` → `derived/fewshot-2d-v2.json`).

| Held out | 2d (distorted) | 2d-v2 (correct) |
|---|---|---|
| C1870 | 2/12 (tie-luck, score 3) | **5/12, score 3** — still "too far from the action… cluttered background"; celebration STILL unrecognized on clean video |
| C1964 | 2/12 (score 6, tied 1st) | **4/12, score 6** — three clips now outscore it |
| C1955 | 11/12 | **9/12** — still bottom third |

Score distributions decompressed (folds now use 2–9 instead of clustered 3–4), and C1979 hardened as the false positive (9, "exceptionally tight… clean sky").

**Verdict: the aspect distortion was NOT why VLM ranking fails.** On corrected video Gemini got *more confident* and *less aligned* with the operator (picks at 5/4/9 vs 2/2/11 — the earlier "~2/3 directional" was partly tie-luck on compressed scores). The distortion likely explains description-level artifacts (Qwen's "frisbee"-class hallucinations deserve a local re-check someday), but the ranking failure is genuine: taste-by-prompting has now plateaued on clean inputs too. This strengthens 2e's conclusion — the path is measured per-arm features + operator review queue (DP-3), with operator rationales as the missing input, not better VLM prompting.

## Exp 2e — measured CV features for both arms

**Date:** 2026-07-16 · **Question:** DP-8 claims the operator's two-armed selection function is "largely measurable with cheap CV." Measure the features directly (no VLM, no trained model) and build a transparent scorer. Scripts: `exp2e_prep.sh`, `exp2e_features.py`, `exp2e_score.py` → `derived/features-2e{-raw,}.json`, `derived/verify-2e/`.

### Found first: the analysis proxies were geometrically mangled — and three prior legs consumed them

The originals are 1920×1080 + rotation=90 side-data (display 1080×1920 vertical). `prep.sh` ran `scale=1280:720` on the auto-rotated vertical input, squashing 9:16 into 16:9 — players ~3× too wide, the ball an ellipse (see `derived/verify-2e/_aspect-check-{oldproxy,original}.jpg`). **Blast radius: Leg B (Qwen), Leg D (Gemini video-native), and Exp 2d (few-shot, the best VLM result) all scored aspect-distorted video.** `qwen-local-timing.md` shows orientation was verified ("net horizontal, sky on top") but aspect was not — the squash preserves orientation. Leg A/2c/craft-rubric read contact sheets built from originals and are unaffected. Leg B's "frisbee" hallucination now has a candidate mechanical cause: a squashed volleyball is literally an ellipse. Exp 2e built aspect-correct proxies (`derived/proxies-2e/`, 720×1280@30) and all 2e numbers use those. Cheap follow-up: re-run 2d on correct proxies (~$0.02) to see how much of Gemini's behavior was the distortion.

### Method

- 10 fps sampling; `yolo11n` (person + sports-ball, all frames) and `yolo11n-pose` (post-play frames), imgsz=1280, MPS — Exp 1b's proven config. **Whole 14-clip pipeline: ~31 s wall, local, $0. Deterministic across runs.**
- **Gate-check pattern paid for itself (Exp 1b discipline):** the first pass was visually audited on annotated frames before any scoring, and four defects were found and fixed (v2, documented in `exp2e_features.py`): (1) duplicate person boxes poisoned isolation — the "nearest other person" was the subject's own second detection (C1979, C1955); (2) "last motion apex" is a bad play/aftermath boundary in both directions — C1870's walk-toward-camera motion pushed the post-window past the celebration (celebration_energy read 0.0), C1927's mid-rally lull pulled in-play block reaches into "post-play" (celebration read 1.03, all fake); (3) beauty apex frames must be restricted to the play window or aftermath walk-offs claim them (the DP-8 proximity confound, aftermath form); (4) ball confidence saturates (~0.95 on all 14 clips) — zero discrimination; ball *area* varies 4× and is the real signal.
- **Play end = last airborne ball** (conf ≥0.4, center in upper 60% of frame — dead balls sit on the grass in the bottom third). This is the boundary fix for (2): ball detection is the one signal that is reliable on every clip. Post-play = after play end (+0.5 s margin); if <1 s remains, fall back to final 25% (flagged — see confounds). Apex = top-decile frame-diff motion among person-present frames within play (chosen over wrist velocity for robustness to pose-ID churn; handheld pan contributes — accepted).
- Features — beauty: median largest-person bbox area fraction at apex (`size`); median nearest-other-person distance / √(subject area), cap 5 (`iso`); max airborne-ball bbox area near apex, √-scaled at scoring (`ball`); median Canny edge density outside dilated subject bbox, inverted (`clean`). Story: mean raised-wrists-above-shoulder per post-play frame (`celeb`); mean pairwise centroid distance, first third − last third of post window (`conv`). **`outcome_attribution` not attempted:** attributing the rally outcome needs net/court-side localization, and no cheap detector here provides that on arbitrary handheld vertical framing (DP-7).
- Scoring: min-max to [0,1] across the corpus (preserves magnitude spacing for the audit table; rank-norm hides near-ties at n=14). Beauty = mean of its 4; story = mean of its 2; **final = max(beauty, story)** (DP-8 OR semantics).

### Results — equal weights (pre-registered)

| rk | clip | size | iso | ball | clean | celeb | conv | beauty (rk) | story (rk) | arm | mark |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | C1893 | 0.02 | 0.29 | 0.47 | 0.21 | 0.81 | 1.00 | 0.25 (13) | 0.90 (1) | story | *contaminated window* |
| 2 | C1921 | 0.22 | 0.34 | 0.63 | 0.55 | 0.93 | 0.77 | 0.44 (8) | 0.85 (2) | story | |
| 3 | C1898 | 0.30 | 0.21 | 0.24 | 0.25 | 1.00 | 0.48 | 0.25 (12) | 0.74 (3) | story | *contaminated window* |
| 4 | C1927 | 0.89 | 0.06 | 1.00 | 0.78 | 0.09 | 0.11 | 0.68 (1) | 0.10 (11) | beauty | |
| 5 | C1979 | 0.54 | 0.37 | 0.65 | 1.00 | 0.00 | 0.08 | 0.64 (2) | 0.04 (12) | beauty | **FP** |
| 6 | C1870 | 0.00 | 0.00 | 0.00 | 0.00 | 0.42 | 0.79 | 0.00 (14) | 0.60 (4) | story | **PICK** |
| 7 | C1943 | 0.09 | 1.00 | 0.72 | 0.59 | 0.00 | 0.05 | 0.60 (3) | 0.02 (13) | beauty | |
| 8 | C1964 | 0.51 | 0.03 | 0.74 | 0.86 | 0.24 | 0.89 | 0.54 (5) | 0.57 (5) | story | **PICK** |
| 9 | C1973 | 0.66 | 0.18 | 0.60 | 0.75 | 0.00 | 0.67 | 0.55 (4) | 0.33 (9) | beauty | |
| 10 | C1913 | 1.00 | 0.11 | 0.53 | 0.30 | 0.00 | 0.99 | 0.48 (6) | 0.49 (6) | story | |
| 11 | C1935 | 0.34 | 0.27 | 0.46 | 0.56 | 0.00 | 0.98 | 0.41 (10) | 0.49 (7) | story | |
| 12 | C1918 | 0.66 | 0.17 | 0.52 | 0.58 | 0.68 | 0.00 | 0.48 (7) | 0.34 (8) | beauty | |
| 13 | C1955 | 0.27 | 0.20 | 0.37 | 0.90 | 0.00 | 0.04 | 0.44 (9) | 0.02 (14) | beauty | **PICK** |
| 14 | C1911 | 0.28 | 0.06 | 0.61 | 0.27 | 0.00 | 0.43 | 0.30 (11) | 0.21 (10) | beauty | |

One hand-tune was spent (allowed once, **fitted-to-n=3, not validated**): drop `iso` from the beauty arm — justification measured, not rank-chasing: nearest-person distance *anti-correlates* with picks (picked C1964's hero apex scores iso 0.03 because blockers crowd the server in 2D; unpicked C1943 scores 1.00 — planar person distance is the wrong proxy for visual separation against sky/DOF). Fitted ranks: **C1964 #6 (beauty #3), C1870 #9 (story #4), C1955 #11 (beauty #7), C1979 still #5 (beauty #2)** — full table in `features-2e.json`. The tune restores C1964 to the beauty arm (DP-8's expectation) but does not float the picks; reported for what it is.

### Validation readout

| Clip | Equal-weight rank /14 | Arm carried | DP-8 expectation | Verdict |
|---|---|---|---|---|
| C1870 | **6** | **story** (0.60; story-#4, story-#2 after excluding the 2 contaminated windows) — beauty is literally the corpus minimum on all 4 features | story | arm right, rank mid |
| C1964 | **8** | story 0.57 ≈ beauty 0.54 (beauty-#5 equal, #3 fitted) | beauty | arm ambiguous→right when iso dropped; rank mid |
| C1955 | **13** | beauty by default (story-#14) | beauty | **miss on both arms** — 2d also ranked it 11/12; operator rationale still unknown; whatever he saw is in neither the VLM reads nor these 6 features |
| C1979 | **5** | beauty (beauty-#2) | (unpicked) | **FP persists in measured CV** — same clip every VLM floated |

**The C1979 false positive now has a measured mechanism:** its craft flaw — the jump serve is shot through a foreground pole (named by Gemini in 2d) — *raises* its `clean` score to 1.00, because a giant defocused pole has almost no Canny edges. Edge density cannot distinguish blur-clean from obstruction-clean. Its frame otherwise really is spectacular (subject huge, isolated, ball at hand): whatever keeps it off the operator's reel is either the obstruction or play-context — neither measured here.

**Where cheap CV beat every VLM: the C1870 celebration.** Every VLM leg (stills and video, primed and unprimed) filed the post-block celebration under dead time. The pose detector *saw it*: 0.25 raised-wrists/frame in the corrected post-window (norm 0.42) plus group convergence 0.060 (norm 0.79) — the huddle is visible in `verify-2e/C1870-post.jpg`. The story arm's recognition failure (DP-8: "recognition, not taste") is fixable with cheap CV at 10 fps where 7B–frontier VLMs failed.

### Confounds & feature failures (honesty section)

1. **Post-window fallback contamination:** C1893 and C1898 end <1 s after the rally — no aftermath exists to measure, so the fallback window overlaps play, and in-play arm raises (a reach for the ball, verified in `verify-2e/C1893-post.jpg`) score as "celebration." Ranks 1 and 3 (equal weights) are artifacts of this. Fix is structural: clips whose recording stops at the rally's end have no story-arm evidence — flag, don't score.
2. **Story arm = emotion only.** Without `outcome_attribution` (not attempted, above) the arm has no play-value multiplicand, so a routine high-five after an ordinary point (C1921, verified real) outranks C1870's block+celebration. DP-8's story arm is `value × emotion`; this measured half is `emotion`.
3. **Max ball-detection confidence near apex saturates** (0.92–0.97 on all 14 clips, first-pass measurement; the v2 JSON's `ball_conf` field records the confidence of the *largest* ball instead, 0.41–0.94) — a *positive* finding for the pipeline (the volleyball is reliably detectable on aspect-correct frames; the craft "frozen ball" signal exists on every clip) but the feature only discriminates through area.
4. Frame-diff motion confounds subject action with handheld pan; apex times were spot-audited on 5 clips but not all 14.
5. n=3 picks, one shoot day, one venue. Min-max normalization is corpus-relative — scores don't transfer across corpora without re-normalization.

### Verdict

**Ranking power: cheap measured CV ≈ few-shot VLM (2d), and neither is trustworthy** — 2d got 2/3 held-out picks to top-2 (one by tie-luck) with a false positive at 8/10; 2e equal-weights puts picks at 6/8/13 with the same false positive at #5. Read per-arm (the DP-3-native view — two queues, not one verdict), 2e is better than its combined rank: story queue holds C1870 at #2 among valid windows, beauty queue holds C1964 at #3 (fitted), and each score decomposes into six auditable numbers with verify frames — no VLM leg can show its work like this. **DP-8's "largely measurable" claim survives for the features, not yet for the function:** subject size, frozen ball, celebration, and convergence measure cleanly and locally (31 s/corpus, $0, deterministic); but two beauty proxies measure the wrong thing (planar isolation ≠ visual separation; edge density ≠ compositional cleanliness — the C1979 pole), the story arm is missing its play-value half, and C1955 is invisible to every method tried in Exp 2. The cheap-CV ranker is queue-sorter-grade for DP-3, not verdict-grade — and it is the only approach so far that fixed a recognition failure (C1870's celebration) rather than inheriting it.
