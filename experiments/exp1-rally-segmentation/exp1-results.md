# Exp 1 — rally segmentation on continuous match footage: results

**Date:** 2026-07-16 · **Corpus:** `footage/matches/match-set1.mp4` — one full HS set (ACC at Lisle, 2021-08-26), 1207 s, 1080p30 landscape, single oblique camera, indoor gym. Supplied by operator as the continuous-footage sample; per-play clips remain the primary workflow (`research/current-state/operator-intent.md`, update 2026-07-16).
**Question (Stage 1's biggest identified risk):** does cheap deterministic segmentation (motion + whistle-band audio, no ML) find rally boundaries on real single-camera footage?

## Method

- `extract_signals.sh`: 16 kHz mono audio; frame-difference luma (4 fps, 160×90 gray); 21 labeling contact sheets (1 frame/2 s).
- `segment.py`: median-filtered motion threshold (auto), gap-merge, min-length, boundaries snapped to whistle-band (2–4.5 kHz ratio) peaks. **Zero ML, zero tuning iterations — first-shot cheap gate.**
- Ground truth: blind agent labeling from the sheets (`labels.json`, 47 rallies, 492 s play). Labeler blind to machine output. **Known label slop:** boundaries in continuous-play stretches were cadence-estimated at 2 s frame resolution (labeler's own flag); sheets needed contrast enhancement to be readable at all.
- `score.py`: segment IoU ≥ 0.5 + boundary tolerance metrics, uncertain zones excluded.

## Results (machine: 42 candidates, 449 s play)

| Metric | Value |
|---|---|
| Rally count | 42 predicted vs 47 labeled (ballpark right) |
| Play-time fraction | 37% vs 41% labeled |
| Segment IoU ≥ 0.5 | precision 0.28 / recall 0.23 |
| Boundary ±3 s | precision 0.40 / recall 0.31 |
| Boundary ±5 s | **precision 0.74** / recall 0.50 |
| Truth rallies overlapped by ≥1 prediction | **30/47 (64%)** |
| Mean fraction of each rally covered | **0.37** |
| Start/end offset (overlapping pairs) | median +0.2 s / −0.8 s (no systematic lag) |
| Fragmentation | 3/47 rallies split across predictions |

## Reading

1. **The aggregate rhythm is right, the per-rally signal is not.** Count, play-fraction, and boundary-neighborhood precision (0.74 @ ±5 s) say the cheap gate "hears the cadence" of the set. But 17/47 rallies produce no supra-threshold motion at all, and covered rallies are only 37% covered.
2. **Likely dominant failure: far-court + oblique camera.** Players are ~200 px against a bright reflective floor (labeler's observation); frame-difference luma from far-end rallies barely moves. A global motion threshold can't serve both court ends from this angle.
3. **The Stage-1 risk call is CONFIRMED, with precision.** Rally segmentation is genuinely the hard stage — not because boundaries are misplaced (offsets ~0) but because cheap global signals miss whole rallies on real footage. This is exactly where the abandoned-OSS graveyard stalled (`technical-feasibility.md` §4).
4. **Confound, stated honestly:** ground truth itself carries ±2 s+ slop (cadence-estimated boundaries, 2 s frames). The IoU numbers understate true performance somewhat; the 17 fully-missed rallies do not — a rally with zero overlapping prediction is a real miss regardless of label slop.

## Next rungs (in cascade order, cheapest first — no ML training, all inference-only)

1. **Court-masked, court-end-normalized motion** — crop to court region, normalize far/near halves separately. Pure ffmpeg/numpy, hours of work. Expected to recover most far-court misses.
2. **Player-count gate:** YOLO person-detect at 1 fps on the court region (proven-OSS, runs locally per Exp 2 leg B infra); "≥8 people in play formation" is a strong live-rally prior; combines with motion for hysteresis.
3. ~~Scoreboard OCR~~ — **ruled out by operator 2026-07-16**: "assume no, since I don't always control the angle of recording for long form videos." The pipeline cannot depend on any in-frame element the operator doesn't control; this generalizes to a design constraint (see DP note below).
4. **VLM boundary refinement** on candidate windows only (never whole-match) — consistent with P-5/P-7.
5. **Better ground truth before tuning further:** 5 minutes of operator-labeled precise boundaries beats another agent pass; label noise is now a measurement floor.

**Design-principle note for Stage 2:** the scoreboard answer implies a broader constraint — long-form capture angle is NOT operator-controlled (school/venue cameras, hand-off recordings). Segmentation signals must survive arbitrary angles: court-masked motion and player-count gating qualify; anything anchored to a fixed frame element (scoreboard, net position assumptions) does not.

## Status

Cheap-gate v0 is a **useful nominator, not a segmenter**: it localizes the set's structure but cannot yet be trusted to hand clips downstream. Rung 1 + 2 are the next experiment (Exp 1b) before any conclusion about needing heavier machinery.

---

# Exp 1b — person-gated, court-masked rally segmentation

**Date:** 2026-07-16 · **Same corpus, same blind `labels.json`, UNCHANGED `score.py`.** Rungs 1+2 from above: person detection + court-masked motion. New code in `exp1b_*.py`; `segment.py`/`score.py` untouched for comparability. Exp 1 baseline numbers were re-derived from `derived/segments-exp1.json`, not copied from the table above (they reproduce exactly).

## Method

- **Detection (`exp1b_detect.py`):** ultralytics `yolo11n` at 1 fps (`vid_stride=30`), `imgsz=1280`, person class only, MPS device. 1207 sampled frames → `derived/persons.jsonl`. ~20 persons/frame (12 court players + refs + bench + some spectators). **Gate check passed:** annotated verify frames confirm the detector resolves far/mid-court players (~67 px at this imgsz) with 0.4–0.9 confidence — the premise (person detection recovers the far-court signal Exp 1's global motion lost) holds before any downstream work.
- **Court derivation (`exp1b_court.py`), DP-7-safe:** for each 96×54 grid cell, count **turnover** = empty→occupied foot-point transitions across frames. The bench is dense but *static* (players never leave) → near-zero turnover; the court floor has constant turnover. `play_score = log1p(turnover)` (log compresses the heavy right-skew), **Otsu** threshold on nonzero cells (distribution-derived, no hand tuning), largest-**area** connected component (no center bias). Yields a 449-cell trapezoid tracking the oblique floor (foot-y 0.41–0.78), bench and stands excluded — verified in `derived/court_overlay.png`. Near/far split at the density-weighted median foot-row (0.556) — depth proxy: far court sits higher in the frame.
- **Masked motion (`exp1b_motion.py`):** 4 fps / 480×270 gray frame-diff, averaged **only over court cells**, split near/far, each half self-normalized `(x−p20)/(p90−p20)` (segment.py's own idle/active split, applied per half).
- **Person signal (`exp1b_person_signal.py`):** persons-in-court count + formation spread, interpolated to the 0.25 s grid.
- **Segmentation (`exp1b_segment.py`):** `evidence = far-court masked motion × person-presence gate`; hysteresis (on `>p20+0.50·(p90−p20)`, off `<p20+0.25·(p90−p20)`); whistle-snap / min-rally 4 s / merge-gap 2 s **identical to segment.py**. All thresholds distribution-derived and **committed before scoring** — Exp 1's zero-tuning discipline preserved.

**Why far-court motion, not `max(near,far)`:** the first fusion (`max` of both halves) over-covered at 62% play-time. Signal-vs-label diagnostic (`exp1b_diagnose.py`) showed why — the near/**foreground** band is the substitution-walking lane, *anti*-correlated with live play (separation −0.03); the far/**mid-court** band is the only band positively associated with play (+0.13). Dropping the near half is a structural fix (foreground contamination, also visible as the near band reaching toward the bench in the overlay), not a threshold nudge. Every per-frame signal is weakly separable at best — this is the honest ceiling of the cheap tier (see confounds).

## Before / after (all metrics, same score.py + same coverage convention)

| Metric | Exp 1 | Exp 1b | Δ |
|---|---|---|---|
| Rally count (vs 47 labeled) | 42 | 42 | — |
| Play-time fraction (vs 41%) | 37% | 58% | over-covers |
| Segment IoU≥0.5 P/R | 0.28 / 0.23 | **0.15 / 0.13** | ↓ worse |
| Boundary ±3 s P/R | 0.40 / 0.31 | **0.50 / 0.37** | ↑ both |
| Boundary ±5 s P/R | 0.74 / 0.50 | **0.78 / 0.59** | ↑ both |
| **Truth rallies covered by ≥1 pred** | 30/47 | **42/47** | **+12** |
| **Mean coverage fraction / rally** | 0.37 | **0.605** | **+0.24** |

Coverage convention verified to reproduce Exp 1's 30/47 and 0.370 exactly (`exp1b_coverage.py`): all predictions counted, single-best-overlap fraction.

## Which of the 17 Exp-1 misses recovered

**13 of 17 recovered** (now covered by ≥1 prediction): `214-228, 300-312, 562-576, 624-636, 684-696, 766-778, 950-958, 966-972, 984-996, 1006-1018, 1026-1032, 1044-1056, 1086-1092`.

**4 still missed** — all short rallies: `726-732 (6s), 786-792 (6s), 844-854 (10s), 936-942 (6s)`. Hypothesis: brief far-court motion bursts don't clear the hysteresis onset (`thr_hi`) for long enough to survive the 4 s min-rally after erosion. A shorter min-rally or a lower onset would catch them but would further inflate play-time — the same precision wall.

**1 new miss** (covered in Exp 1, lost in Exp 1b): `864-876`. Net coverage change +12.

## Confounds (stated honestly)

1. **Precision bought with padding.** IoU dropped (0.28→0.15) because play-time rose to 58% (vs 41% true): candidates over-extend into dead time. The far-court band separates live/dead only weakly (median separation 0.13), so the segmenter localizes rallies well (coverage) but pads their edges. For a *nominator* feeding a downstream window-refiner (VLM on candidate windows, P-5/P-7), padded-but-present beats tight-but-absent — but this is explicitly a coverage-over-precision trade, not a free win.
2. **No held-out set.** The far-vs-near band selection consulted `labels.json` via the separability diagnostic. With one labeled set that is also the scoring set, that decision technically saw the test data. The *thresholds* were distribution-derived and committed before scoring, but a truly blind read needs fresh footage. This is the single biggest caveat.
3. **Label slop unchanged.** Ground-truth boundaries still carry ±2 s cadence-estimated error (Exp 1 §4); IoU and boundary-±3 s understate true performance somewhat. Coverage counts (a rally covered or not) are robust to it.
4. **Weak per-frame separability is the real finding.** Person-count, spread, and masked motion all separate live/dead by ≤0.13 IQR. Cheap per-frame signals cannot cleanly cut rally from reset in *continuous* volleyball because dead time is nearly as active as live time (players resetting, serving, subbing). Masking + far-court gets coverage up by concentrating the average and killing dilution — not by finding a clean live/dead boundary.

## Verdict

**Exp 1b clears "nominator-grade": 42/47 rallies covered (up from 30), boundaries within 5 s at 0.78 precision / 0.59 recall (both up).** The cheap person-gated tier is now a *good* nominator — it localizes nearly every rally with boundaries mostly inside snapping distance — at the cost of 58% play-time padding, which a downstream window-level refiner is expected to trim. It is still **not** a finished segmenter (segment IoU fell); the next lever is tightening candidate edges (VLM boundary refinement on windows, rung 4), not more cheap per-frame signal — that ceiling is now measured at ~0.13 separation.
