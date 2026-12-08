# Exp 4 — Action-tag detection (spec)

**Question:** which of the operator's 31 selection categories can a machine detect, at which cost rung, and does detecting them predict pick/reject better than the score gradient did?

**Why this experiment:** the 113-clip review pass proved the equal-weights ranker is a coin flip (AUC 0.546, chance = 0.5) because the operator selects on *play categories* (rarity, story, craft, errors), not visual gradients. The mined rationales (`mine_rationales.py@v1`, 139 events) are the first tag ground truth. The next ranker is a classifier; this experiment measures which classes are reachable.

**Ground truth caveat — salience-truth, not presence-truth.** A rationale names what made the decision, not everything in the clip ("basic pass set kill" clips may contain unmentioned block touches). Protocol: precision/recall are computed against tagged clips; a detector firing on an *untagged* clip is "unverified", not a false positive — spot-check 10 such cases per detector by watching the clip, and report the verified rate separately. Do not silently count them either way.

## Detectability triage (all 31 tags)

Decision-value = how strongly the tag predicts the operator's decision (from the mined distribution).

| Tag | picks/rejects | Rung | Signal | Expectation |
|---|---|---|---|---|
| sky_ball | 4/0 | 1 | ball-trajectory apex height + hang time | easy — poster child |
| clean_camera / camera_issues | 5/0 · 1/1 | 1 | global-flow jitter variance, Laplacian focus variance, pan smoothness | easy, high value (clean_camera is 5-for-5 picks) |
| unusable | 0/7 | 1 | no court / no persons / no ball for clip duration | easy |
| too_short | 0/1 | 0 | clip duration threshold | trivial |
| celebration | 4/0 | 0 | existing celebration_energy — recalibrate threshold vs the 4 tagged clips | easy (already measured) |
| bounce_kill | 2/0 | 1 | post-contact downward ball velocity + floor bounce | moderate |
| rally | 5/6 | 1 | play duration + net-crossing count | moderate |
| was_it_in | 5/0 | 1+2 | landing position near court boundary (exp1b court calibration) + VLM confirm | moderate |
| ace_serve | 5/2 | 1+2 | serve first-contact then no clean return before floor | moderate — needs contact parsing |
| service_error | 0/3 | 1+2 | serve trajectory ends in net zone / out | moderate |
| serve_receive_error / player_error / point_on_error | 0/2 · 0/2 · 1/4 | 2 | last-touch side vs landing side | moderate-hard; error family is 12/13 reject (the exception was overridden by humor) |
| solo_block / block / block_touch / missed_block | 5/0 · 2/0 · 4/0 · 0/1 | 2 (+1 assist) | net-adjacent jump at ball interception; deflection continuing = touch | moderate-hard |
| pass_set_kill | 8/33 | 2 | three-contact side structure | moderate — highest-volume class |
| defensive_play | 2/0 | 2 | dig recognition | hard |
| setter_play | 1/2 | 2 | second-contact attack | hard |
| joust | 1/0 | 2 | simultaneous opposing contact at net | hard |
| one_handed_set | 1/0 | 2 | pose detail at contact | hard, expect miss |
| broken_play | 2/0 | 2 | out-of-structure scramble | hard |
| humor / lowlight | 6/0 · 3/0 | 2 (attempt) | VLM judgment | expect unreliable — measure, don't assume; operator-leaning |
| net_violation | 0/1 | — | referee call, mostly invisible | skip |
| team_coverage | 1/0 | — | needs team identity + posting history | operator-only; Exp 3 lane |
| slow_mo_candidate / b_roll / compilation_cut | 3/0 · 0/1 · 0/2 | — | routing judgments, not detections | skip |

## Rungs (DP-2: cheap before expensive)

**Rung 0 — recalibrate existing aggregates. $0, minutes.**
celebration_energy threshold vs the 4 celebration-tagged clips; duration vs too_short. No new extraction.

**Rung 1 — one local extraction pass + kinematic detectors. $0, ~30–60 min wall.**
Re-pass the 113 proxies (they exist in `data/proxies/bell-pepper-2026/`; pose weights in-repo) saving *frame-level* tracks this time: ball trajectory (exp2e's ball detector), pose boxes, global flow, focus variance. Persist tracks as npz sidecars (gitignored) so later rungs never re-extract. Then detectors for: sky_ball, camera pair, unusable, bounce_kill, rally, was_it_in, service_error/ace partials. Output: per-tag P/R vs ground truth + unverified-fire list.

**Rung 2 — hosted VLM constrained tagging. ~$2–4 est (measure actual), one run.**
claude-sonnet-5 via OpenRouter (exp1c winner) per clip: emit tags **constrained to `taxonomy.ACTION_TAGS`** — the prompt derives its vocabulary by importing taxonomy.py, never a hand-copied list (the drift lesson), plus a pick-probability. Measure per-tag P/R and standalone AUC.

**Rung 3 — fusion. $0.**
Rung 1 signals + rung 2 tags → simple rule set or logistic layer → pick/reject prediction. No deep models; the n is 113.

## Success gates

1. **Per-tag verdict table** with measured P/R — including honest "not detectable at this rung" rows. The triage above is hypothesis, not result.
2. **Pick prediction:** AUC ≥ 0.75 (baseline 0.546) or precision@20 ≥ 14/20 (baseline 11/20). Below that, the classifier lane needs a rethink, not a bigger model.
3. **Cost per event** reported, for the next-event workflow (pre-tagged queue on ingest).

## Product wiring on success

Tag chips on queue cards; next event ingests pre-tagged and pre-ranked; compilation queries (`bounce_kill`, `sky_ball`, `ace_serve`) populate from detectors without review; error-family auto-derank (12/13 reject) with humor as the documented override.
