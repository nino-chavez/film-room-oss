# Exp 4 — rungs 2-3 results (VLM constrained tagging + fusion)

Executes `exp4-spec.md` rungs 2 (hosted-VLM constrained tagging) and 3 (fusion).
Scoring follows the same **salience-truth** protocol as rung 1: recall is a raw
fraction over a tag's known-positive clips; a VLM fire on a clip that does *not*
carry the tag is **unverified** (may be a real unmentioned action), listed for
spot-check, never silently a false positive; decision-value = pick-rate among
firing clips read as distance from the **40.7% base** (46/113 picked) in either
direction.

Universe: the same 113 proxy clips (`data/proxies/bell-pepper-2026/C*.mp4`),
ground truth the 139 mined-rationale events over 107 of them.

## Headline verdict

**Both pick-prediction gates FAIL, and the failure is informative, not a harness
artifact.** A hosted VLM (claude-sonnet-5) shown 8 apex-anchored stills per clip,
primed with the operator's own reel policy, produces a pick_probability whose
standalone AUC is **0.552** — statistically indistinguishable from the rung-1
equal-weights baseline (0.546) and from chance (0.5). Fusing the VLM tags with
the rung-1 reject detectors adds **no lift**. The reason is legible in the tags:
the VLM reliably reads **clip-level state** (there is a rally, the camera is
clean) but does **not localize the discrete instant** the operator picks on — the
block, the serve, the in/out landing, the floor bounce. Crediting *any*
same-family tag as a hit, block events are detected **1/12** and serve events
**1/12**; on the misses the VLM falls back to `pass_set_kill` + `clean_camera`,
i.e. it never perceived the event to begin with.

This is the same class of failure as rung 1 (`sky_ball`, `was_it_in`, `ace_serve`
all missed) reached from the opposite direction: rung-1 kinematics were confounded
by the ball-tracking camera (DP-7); rung-2 stills are too sparse in time to catch
sub-second events. Neither rung reaches the pick gate; the pick signal lives in
categories that need **continuous motion**, not stills or single-frame kinematics.

| Metric | Value | Baseline | Gate | Verdict |
|---|---|---|---|---|
| pick_probability AUC (standalone, zero fit) | **0.552** | 0.546 (chance 0.5) | ≥ 0.75 | **FAIL** |
| pick_probability precision@20 | **11/20** | 11/20 | ≥ 14/20 | **FAIL** |
| fusion logistic AUC (leave-one-out) | 0.348 | 0.546 | ≥ 0.75 | **FAIL** |
| fusion logistic precision@20 (LOO) | 6/20 | 11/20 | ≥ 14/20 | **FAIL** |

The **cleanest number is pick_probability alone (0.552)** — no model, no fitting,
zero leakage; it is the VLM's own direct, policy-primed answer to the exact
target. The fusion LOO AUC of 0.348 is *below* chance but must not be read as an
inverse signal: at n=113 with a lightly-regularized logistic (effective L2 ≈
0.009), the model fits noise and generalizes worse than random. In-sample fusion
is 0.578 (optimistic); the honest LOO number reflects *no signal to fuse*, not
anti-informative features.

## Cost (actual, measured)

| | Value |
|---|---|
| Model | claude-sonnet-5 via OpenRouter, temperature 0 |
| Frames per clip | 8 (see justification below) |
| Frame resolution | 1024 px long edge (≈576×1024) |
| **Total measured spend, 113 clips** | **$1.99** (OpenRouter `usage.cost`, not the fallback estimate) |
| Input tokens | 915,936 (≈8,106 / clip) |
| Output tokens | 15,975 (≈141 / clip) |
| Per-clip cost | $0.0176 |
| Throughput | ≈0.64 clips/s wall at concurrency 4 |
| Retries (invalid-tag / parse) | 3 of 113, all recovered to valid output |

Projected from the 3-clip probe: $1.87. Actual: $1.99. Hard cap was $5; the run
cleared it with margin, so no frame reduction was needed. Cost was measured from
OpenRouter's `usage.cost` field on every call (the null-cost trap — a null field
silently reading as $0 and clearing the cap — is guarded: the tagger falls back
to a list-price token estimate and flags it if `usage.cost` is ever absent).

## Frames-per-clip decision (8) and its justification

Fixed **8 frames/clip**, placed as 2 context bookends (≈5 % = serve/receive,
≈95 % = aftermath/celebration) + 6 frames spread across `apex_times_s` (the
top-decile motion instants from `features-raw.json`), with uniform fill when a
clip has fewer than 6 apex times. Rationale:

- **Fixed count → predictable per-clip cost** across 2.5–23 s clips (cost scales
  with frame count, not duration).
- **Bookends** cover the temporally-distinct category cues the operator picks on
  — the serve at the start, the celebration at the end.
- **Apex anchoring** targets exactly what rung 1 could not localize (DP-7): send
  the VLM the peak-action frames and let it judge ball height / landing from the
  visible court instead of from kinematics.
- 8 kept the 3-clip probe projection well under the $5 cap ($1.87), so no
  cost-driven reduction was needed.

**With hindsight, 8 apex-anchored frames is the proximate cause of the instant
misses** (see below). This is a genuine finding, not a regret: it isolates
*which* categories need denser or motion-based input, and the failure is
consistent across categories, so more of the same sampling would not have moved
the gate (see "why not just add frames").

## Per-tag verdict (VLM vs rung-1 where both attempted)

Strict per-tag recall (VLM emitted that exact tag on the clip). `R_r1` is the
rung-1 detector recall for the same tag where one exists.

| Tag | pos | R_vlm | R_r1 | VLM fires | pick-rate firing (base 41 %) | Note |
|---|---|---|---|---|---|---|
| pass_set_kill | 41 | **37/41** | — | 82 | 38 % (−3 %) | VLM's default state tag; over-fires, decision-neutral |
| clean_camera | 5 | **5/5** | 5/5 | 98 | 41 % (±0 %) | fires on 87 % of clips — property, no signal |
| rally | 11 | 7/11 | **11/11** | 29 | 41 % (+1 %) | rung-1 kinematics stronger; decision-neutral either way |
| sky_ball | 4 | 2/4 | 2/4 | 4 | 50 % (+9 %) | tie with rung 1 — caught only when a frame lands on the apex |
| ace_serve | 7 | **0/7** | **5/7** | 3 | — | rung 1 *better*; VLM tags serves as `pass_set_kill` |
| was_it_in | 5 | **0/5** | 2/5 | 1 | — | rung 1 better; landing instant not sampled |
| service_error | 3 | **0/3** | **3/3** | 1 | — | rung 1 far better; the standout rung-1 reject signal |
| bounce_kill | 2 | 0/2 | 2/2 | 0 | — | rung 1 better |
| camera_issues | 2 | 1/2 | 2/2 | 6 | 17 % (−24 %) | rung 1 better |
| unusable | 7 | 1/7 | 1/7 | 2 | — | tie — holistic residual neither rung resolves |
| celebration | 4 | 1/4 | fail | 8 | 62 % (+22 %) | VLM adds a weak celebration read rung 1 lacked |
| solo_block | 5 | **0/5** | — | 0 | — | not attempted at rung 1; VLM blind (see family analysis) |
| block | 2 | 0/2 | — | 2 | — | " |
| block_touch | 4 | 0/4 | — | 1 | — | " |
| humor | 6 | 1/6 | — | 1 | — | temporal/social read; stills insufficient (expected) |
| defensive_play | 2 | 1/2 | — | 4 | — | |
| point_on_error | 5 | 0/5 | — | 6 | 50 % (+9 %) | VLM fires but not on the operator's clips |
| player_error | 2 | 0/2 | — | 4 | 75 % (+34 %) | unverified fires, none on ground-truth clips |
| joust / broken_play / setter_play / one_handed_set / lowlight / slow_mo / b_roll / compilation_cut / net_violation / too_short / serve_receive_error / missed_block / team_coverage | 1–3 each | 0/n (joust 0/1, broken_play 0/2, …) | mostly — | 0–3 | — | rare classes; VLM near-blind from stills |

Full per-tag machine output in `derived/rung2-results.json`.

### Salience-credited family recall (the fairer perception test)

The operator names one decisive category; a VLM that tags `block` on a
`solo_block` clip *saw the event* but didn't resolve the sub-type. Crediting any
same-family tag:

| Event family | detected | interpretation |
|---|---|---|
| **block** (solo_block / block / block_touch / missed_block, 12 clips) | **1/12** | 11 of 12 got *state-only* tags (`pass_set_kill`/`rally`/`clean_camera`) — the block was not perceived, not merely mis-granularized. A recall-oriented prompt cannot conjure an event the model never fired any tag for. |
| **serve** (ace_serve / service_error / serve_receive_error, 12 clips) | **1/12** | Same: 11 of 12 read as `pass_set_kill`. The one hit (C1859) is a service_error the VLM called `ace_serve` — it saw "serve" but flipped the outcome. |

This is why the negative result is robust rather than under-powered: the misses
are genuine perception failures (state-only fallback), not the model hedging on
uncertain calls. A denser / more decisive prompt would raise strict tag-recall
by construction but has nothing to grip on where the model fired zero
event-family tags.

## Honest failure rows

- **ace_serve 0/7, service_error 0/3, was_it_in 0/5, bounce_kill 0/2, block-family
  1/12** — the VLM defaults to `pass_set_kill` + `clean_camera` on the instant
  categories. The decisive frame (serve contact, ball landing on/near the line,
  block contact, floor bounce) is a sub-0.5 s event that 8 stills usually miss.
- **sky_ball 2/4** — no better than rung 1. Caught (C1848, C1849) only when an
  apex frame happens to land on the high point; missed (C1850, C1853) otherwise.
- **humor 1/6, lowlight 0/3** — as the spec predicted, these are temporal/social
  reads; single frames don't carry them.
- **pick_probability ≈ chance (0.552)** — the VLM's holistic pick estimate does
  not separate picks from rejects. It reads most clips as "clean rally," which is
  true and useless: the operator's picks are *rare events inside* clean rallies.

## Fusion (rung 3) and the service_error guard

Features were chosen by **a-priori taxonomy structure only** (no peeking at which
tags correlate with picks across the 113): pick_probability, four grouped
binaries — one per taxonomy.py section (play-shape / moment-story / errors /
craft-routing) — and three rung-1 reject detectors whose lean was established
independently (service_error, too_short, camera_issues). L2-logistic, leave-one-out
for the headline.

| Fusion variant | AUC | P@20 |
|---|---|---|
| pick_probability alone (headline, zero fit) | 0.552 | 11/20 |
| logistic, leave-one-out (honest) | 0.348 | 6/20 |
| logistic, in-sample (optimistic) | 0.578 | 12/20 |
| rule-based, transparent (guard baked in) | 0.524 | 11/20 |

Fusion adds nothing: there is no signal in the VLM tags for the rung-1 rejects to
combine with. The LOO number below chance is the small-n / low-signal regime, not
an inverse predictor.

**Guard result (report, not fix).** The spec's guard — the reject-side
service_error derank must not sink the two celebration/solo-block picks it also
fires on — **could not engage**, and the reason is itself a finding:

| Clip | operator tag | VLM tagged | r1 service_error | LOO fusion rank |
|---|---|---|---|---|
| C1824 | celebration + solo_block (pick) | `joust`, `clean_camera` | fires | 112 / 113 |
| C1843 | solo_block (pick) | `pass_set_kill`, `clean_camera` | fires | 113 / 113 |

The override keys on the VLM emitting `celebration`/`solo_block`; the VLM emitted
neither (it tagged `joust` and `pass_set_kill`). So the guard had nothing to
trigger on and both picks sank to the bottom. This is not a guard bug — it is
direct evidence that a derank-override is moot when the upstream tagger misses the
override categories, which reinforces the recall story. (Predicted in advance:
the guard only works if the VLM actually tags those clips with the pick-side
categories.)

## What this means for next-event ingest

**Do not wire a sparse-still VLM tagger as the pick ranker.** On this footage it
adds essentially nothing over the 0.546 equal-weights baseline. The productive
wiring is the rung-1 conclusion, unchanged: use the cheap, full-recall rung-1
pre-filters (`rally`, `camera_issues`, `service_error`, `too_short`) for
compilation queries and reject-side auto-derank, and treat the pick ranker as an
open problem that needs **continuous motion**, not stills.

**Cost + wall-clock per 100 clips (if a VLM tagging pass is still wanted for
state tags / compilation seeding):**

- **Cost:** ≈ **$1.76 / 100 clips** at 8 frames, claude-sonnet-5, 1024 px.
- **Wall-clock:** ≈ **2.5–3 min / 100 clips** at concurrency 4 (≈0.64 clips/s).
- **Cheap win at scale:** ≈8.1 k input tokens/clip, but the vocabulary block is a
  fixed ~2 k-token prefix identical on every call. Prompt-caching that prefix
  (OpenRouter/Anthropic `cache_control`) would cut ~20–25 % of input cost at
  volume; the 8 per-clip images (~6.3 k tokens) dominate and cannot be shared.

**Why not just add frames (the tempting next step, deliberately not taken):** the
instant misses are consistent — block-family 1/12, serve-family 1/12, was_it_in
0/5 — and on the misses the VLM fired *state-only* tags, meaning it did not
perceive the event rather than mis-time it. Denser stills of the same kind are
unlikely to move a full-universe gate, and a subset-only denser re-run is
unscoreable for AUC/precision (the missed categories are almost all picks, so the
subset has no reject balance). The real levers are **short video clips** (or a
burst of frames straddling each detected contact) so the decisive sub-second
event is actually in the model's input, and a **motion-aware sampler** — apex
frames are top-*motion* instants, but in/out landings are *low-motion* at the
decisive moment, so they are systematically the frames we don't send. Those are
next-experiment questions (Exp 5 lane), not a rung-2 retune.

## Methodology note (probe caught a prompt bug)

The 3-clip probe first returned `unusable` on all three clips with pick_prob ≈
0.02: the prompt, inherited from exp1c, described an "indoor gym / high-school
match," but bell-pepper-2026 is **outdoor grass-court recreational volleyball**.
The VLM correctly flagged the subject mismatch and rejected everything. Fixing
the setting description (and adding an explicit "this casual outdoor setting is
normal, do not treat it as wrong-subject/unusable" guard) restored sane tagging
on the same 3 clips before the paid full run — exactly the probe-as-validation-gate
the spec calls for.

## Files

- `exp4_rung2_tag.py` — VLM tagger: taxonomy-imported vocabulary (drift-asserted),
  apex-anchored frame sampling, per-clip JSONL checkpointing (resumable), null-cost
  guard, secret read from env only.
- `exp4_rung2_score.py` — salience-truth scoring + tie-corrected rank-sum AUC.
- `exp4_rung3_fuse.py` — a-priori-feature logistic (LOO) + rule-based fusion + the
  service_error guard check.
- `derived/rung2-raw.jsonl` / `derived/rung2-raw.json` — verbatim per-clip model
  outputs (auditability).
- `derived/rung2-results.json` — per-tag P/R + AUC (this doc's source).
- `derived/rung3-results.json` — fusion numbers + guard verification.
