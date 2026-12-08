# Exp 4 — rungs 0-1 results (action-tag detection)

Executes `exp4-spec.md` rungs 0-1. Scoring follows the spec's **salience-truth**
protocol: recall is a raw fraction against a tag's known-positive clips; a
detector firing on a clip that does *not* carry the tag is **unverified** (the
clip may contain the action unmentioned — a mined rationale names what decided
the pick, not everything on screen), listed for spot-check, never silently
counted as a false positive. Decision-value = pick-rate among firing clips,
read as distance from the **40.7% base rate** in *either* direction (a
reject-predictor is as useful as a pick-predictor for queue ranking).

Universe: 113 proxy clips (`data/proxies/bell-pepper-2026/C*.mp4`). Ground truth:
139 mined-rationale events (`mine_rationales.py@v1`) over 107 of the 113;
46/113 picked.

## Headline verdict

| Tag | Rung | Recall | Fires/113 | Decision-value (base 40.7%) | Verdict |
|---|---|---|---|---|---|
| too_short | 0 | 1/1 | 1 | 0% pick (−41%) | **Detected** — trivial, exact |
| celebration | 0 | 4/4 only at fire-all | — | 41% (±0%) | **Failed** — feature uninformative |
| service_error | 1 | 3/3 | 9 | 22% (−18%) | **Detected** — "dead point" signature; strongest reject signal |
| camera_issues | 1 | 2/2 | 15 | 40% (−1%) | **Detected** — clean jitter/blur signal; ~6/7 spot-verified |
| rally | 1 | 11/11 | 43 | 47% (+6%) | **Detected** — but decision-neutral by design |
| clean_camera | 1 | 5/5 | 71 | 41% (±0%) | **Partial** — property, not preference; zero discriminative value |
| was_it_in | 1 | 2/5 | 25 | 48% (+7%) | **Partial** — horizontal proxy only; defer to rung 2 |
| bounce_kill | 1 | 2/2 | 74 | 47% (+7%) | **Partial** — positives don't separate; defer to rung 2 |
| ace_serve | 1 | 5/7 | 66 | 38% (−3%) | **Failed** — no rung-1 signal isolates the serve |
| sky_ball | 1 | 2/4 | 86 | 36% (−5%) | **Failed** — in-frame apex confounded by camera tracking |
| unusable | 1 | 1/7 | 1 | 0% pick (−41%) | **Failed** — holistic judgment, not empty-court |

**Two triage hypotheses are rejected by the data** (the spec flagged both as
"easy"): `sky_ball` (predicted poster child) and `unusable`. Both fail for the
same root cause — DP-7 (no fixed frame elements). See below.

**One detector predicts the operator's decision, and it's reject-side.**
`service_error` fires on 9 clips that pick at 22% (−18% vs base); 7 of the 9 are
rejects. It's the only rung-1 detector whose firing-clip pick-rate departs
materially from the 40.7% base — and it points the right way for the spec's
error-family auto-derank wiring. Every *pick-side* detector sits within ~7% of
base: rung-1 kinematics detect *play structure* (rally length, camera quality)
and *failure* (dead serve) but not the *positive category preferences*
(craft, story, rarity) the operator picks on. So the pick-prediction gate
(AUC ≥ 0.75) is not reachable from rung-1 signals alone — the pick side needs
rung-2 tags — but rung 1 already contributes usable reject-side prefilters
(`service_error`, `too_short`, plus the camera-quality gate).

## Rung 0 — recalibrated aggregates ($0, no extraction)

### too_short — detected, exact
C1892 (2.5 s) is the only tagged clip and the shortest in the corpus; clean gap
to the next shortest (C1824, 4.0 s). Threshold `duration ≤ 2.5 s` → recall 1/1,
zero other fires. Firing clip is a reject (pick-rate 0%), so the detector is a
perfect, if narrow, reject predictor. Ship as-is.

### celebration — failed, existing feature is uninformative
`celebration_energy` (exp2e post-window raised-wrist energy) does **not**
separate the operator's `celebration` tag. The 4 tagged clips score
{C1823: 0.053, C1824: 0.036, C1870: 0.25, C1916: 0.0} and rank **36, 57, 65, 95
of 113** — scattered through the middle and bottom of the distribution. The
highest `celebration_energy` clips are C1849/C1850 (sky-ball reaches) and C1873,
where arms-up *reaching for a high ball* reads as raised wrists. The only
threshold that recalls all 4 is 0.0 (fires on all 113; pick-rate = base rate =
no signal). Verdict: raised-wrist energy measures arm-raising, not celebration;
the operator's `celebration` is a post-rally social/emotional read the pose
proxy misses. Defer to a rung-2 VLM.

## Rung 1 — one extraction pass + kinematic detectors ($0)

### Extraction
`exp4_extract_tracks.py`: one pass, 113 clips, **282 s wall (~2.5 s/clip)**,
yolo11n person+ball at imgsz 1280 on MPS. **Sample rate: stride 2 = 15 fps**
(exp2e used 10 fps) — ball kinematics resolve better at 15 fps and the finer
rate cost only ~1 extra minute (warm inference ~9 ms/frame). Per-clip
frame-level tracks persisted as gitignored `.npz` sidecars in
`data/analysis/bell-pepper-2026/tracks/` (ball ≤3 candidates, person ≤16 boxes,
phase-correlation camera shift, mean-diff motion, Laplacian focus, per frame).
Resumable (skips existing `.npz`). Pose keypoints intentionally skipped — no
rung-1 detector needs them; `celebration` reuses exp2e's.

**Ball-detection quality (advisor's silent-failure check):** mean per-clip ball
rate 0.68 (median 0.70). Five clips < 0.30: C1856 (0.01), C1871 (0.06), C1824
(0.18), C1912 (0.22), C1827 (0.30) — the two lowest (C1871, C1912) are
genuinely empty/blurry `unusable` clips, C1824 is a celebration aftermath (no
ball in air). No sky-ball/bounce/ace positive was missed for lack of a track:
the four `sky_ball` clips have ball rates 0.98/0.85/0.86/0.51. So the kinematic
misses below are real detector limits, not tracking dropouts.

### Per-detector findings

**sky_ball — FAILED (2/4, 86 fires).** The poster-child hypothesis is wrong on
this corpus. Distribution rank of the 4 tagged clips by in-frame apex height:
**C1848 rank 105, C1849 rank 110, C1850 rank 16, C1853 rank 89 of 113** — three
of four are among the *lowest* in-frame apexes, the opposite of "ball reaches
the sky." Cause: **handheld cameras track the ball, keeping it roughly centred
regardless of its true height** (DP-7). In-frame apex measures where the
operator pointed the camera, not where the ball went. The detector also isn't
selective (86/113 fire), because most clips do have a ball crossing the upper
30% for ≥1 s. Real-world ball height needs a stabilised/horizon-relative frame
or a VLM — a rung-2 problem.

**clean_camera — PARTIAL (5/5, 71 fires, decision-value ±0%).** All 5 tagged
clips are recalled by "low jitter (≤3.5) AND in-focus (focus_min ≥150)", but so
are 66 others, and those 71 clips pick at *exactly* the base rate. "Smooth and
in focus" describes ~63% of the corpus and carries no decision signal at this
granularity. The operator's `clean_camera` tag (5/5 pick) marks a stronger
aesthetic ("clean single") than the kinematics resolve.

**camera_issues — DETECTED (2/2, 15 fires, ~6/7 spot-verified).** Both tagged
clips rank 6th and 8th of 113 by camera jerk — clean separation. Rule: jitter
≥5.5 OR focus_min ≤30. Spot-check of 8 fires (montage
`derived/camera_issues_spotcheck.png`, generated by `exp4_spotcheck.py`)
confirmed genuine problems in 6 of
6 unverified sampled: C1871 (grass, jitter 63), C1912 (blurred net, focus 17),
C1822 (motion-blurred legs), C1827 (soft), C1831 (foreground obstruction),
C1823 (ball fully defocused, focus 1). Only C1801 (in focus, moderate pan) was
marginal. Verified rate ≈ 6/7. **Shippable** as a quality flag.

**unusable — FAILED via presence (1/7), but see camera_issues.** Six of seven
`unusable` clips have person_frac ≈ 1.0 (ranks 29-84) and often a tracked ball —
they are *not* empty-court. "No court / no persons / no ball" (the triage
signal) catches only C1871 (the one genuinely empty frame, rank 1). **Key
redirect:** three of the seven unusable clips (C1871, C1912, C1831) were caught
by `camera_issues` instead — they're unusable *because* of blur/whip/obstruction.
At rung 1, "unusable" is better modelled as extreme camera_issues than as
absence; the residual (C1859, C1893, C1902, C1903 — present people, decent
focus, but rejected as unusable) is a holistic operator judgment for rung 2.

**bounce_kill — PARTIAL (2/2, 74 fires).** The salience-independent evidence:
the two tagged clips rank only **51st and 63rd of 113** by bounce speed — they
sit in the middle of the distribution, so the signal doesn't separate them from
the pack. (The 74 fires are consistent with that but aren't the basis for the
verdict — under salience-truth a high fire count alone isn't failure.) A ball
descending fast then reversing in the lower third happens in most rallies;
isolating the *kill* bounce from incidental floor contacts needs
rally-phase/contact parsing (rung 2).

**rally — DETECTED (11/11, 43 fires, decision-value +6%).** "Duration ≥10 s AND
≥15 ball direction-reversals" recalls all 11 tagged rallies; 10 of 11 rank in
the top 40 by duration. This is the cleanest full-recall detector at rung 1.
But `rally` is decision-neutral by construction (5 pick / 6 reject in ground
truth) and firing clips pick at 47% (~base) — useful for **compilation queries**
("show me the rallies") but not for pick/reject ranking. Matches the triage's
5/6 coin-flip expectation.

**was_it_in — PARTIAL (2/5), deferred to rung 2 as spec'd.** The cheap proxy
(ball landing point near the *horizontal* edge of the player-activity region)
catches the 2 clips where the ball lands at a side line (C1846 rank 8, C1955
rank 1) but misses the 3 where "was it in?" is about the *baseline/depth*
(C1801, C1830, C1872 land more centrally in x). Horizontal extent can't express
a depth call on handheld vertical framing without court calibration — which
exp1b derives from a long match's foot-turnover, unavailable per 2.5-23 s clip.
Rung 2 (VLM confirm) as the spec routes it.

**ace_serve — FAILED (5/7, 66 fires).** No rung-1 signal isolates a serve. A
serve is kinematically just a short point with an early tracked ball, and that
describes ~58% of the corpus. Rank of the 7 tagged clips by the serve proxy
(early ball rate) is scattered — **2, 18, 51, 84, 85, 99, 108 of 113** — no
separation, the same salience-independent tell as `sky_ball`. The 2 misses are
C1848 (34 reversals — it's the sky-ball+ace clip, a long point) and C1913
(ball not tracked early). Serve *contact* detection is inherently rung "1+2"
(needs net/side geometry the spec already flags); defer to a rung-2 VLM.

**service_error — DETECTED, reject-side (3/3, 9 fires, decision-value −18%).**
The standout rung-1 decision signal. Failed serves share a "dead point"
signature — the ball is barely rallied and the play collapses fast: the 3 tagged
clips rank **3rd, 8th, 16th of 113 by fewest ball direction-reversals**
(3/5/8 reversals), with low ball rate and short duration. Rule: reversals ≤8
AND ball_rate <0.45 AND duration <12 s → recalls 3/3 on just 9 fires, and those
9 pick at 22% (7 of 9 are rejects). This is exactly the error-family
auto-derank fuel the spec wants. **Caveat before wiring it to derank:** the
"dead point" signature also fires on two picks — C1824 (a celebration aftermath)
and C1843 — because celebration/lowlight clips are *also* low-activity. Guard
the derank with the celebration/humor override the spec already documents, or
the detector will wrongly sink those picks.

### Chosen thresholds and justification

Each cut was set against the 113-clip evidence distribution (`derived/evidence.json`)
to separate a tag's known positives with visible margin. With 1-7 positives per
tag every threshold is fit to those points, not a proven boundary — the ranks
above show the real separation (or its absence). Thresholds live in
`exp4_detectors.py::THRESHOLDS`:

| Detector | Rule | Set against |
|---|---|---|
| sky_ball | apex_frac ≤ 0.30 AND hang ≥ 1.0 s | positives don't separate; rule is principled, recall capped at 2/4 |
| clean_camera | jitter ≤ 3.5 AND focus_min ≥ 150 | ~p75 jitter / ~p25 focus; recalls 5/5 |
| camera_issues | jitter ≥ 5.5 OR focus_min ≤ 30 | ~p90 jitter; positives at rank 6/8 |
| unusable | person_frac < 0.35 AND ball_rate < 0.30 | catches only the truly empty (C1871) |
| bounce_kill | bounce_speed ≥ 45 px/f at cy > 0.62·H | recalls 2/2 but non-selective |
| rally | duration ≥ 10 s AND reversals ≥ 15 | ~p50/p45; recalls 11/11 |
| was_it_in | landing within 0.12 of person-region x-edge | recalls 2/5; horizontal only |
| ace_serve | duration ≤12 s AND early_ball ≥0.4 AND reversals ≤25 | recalls 5/7 but non-selective |
| service_error | reversals ≤8 AND ball_rate <0.45 AND duration <12 s | recalls 3/3 on 9 fires; ranks 3/8/16 |

## Success gates (spec §Success gates)

1. **Per-tag verdict table with measured P/R, including "not detectable" rows** —
   delivered (headline table + per-detector). Two triage hypotheses rejected.
2. **Pick prediction AUC ≥ 0.75** — *not reachable from rung 1 on the pick
   side.* No pick-side detector's firing-clip pick-rate departs from base by more
   than 7%. The one exception is reject-side: `service_error` (−18%). So rung 1
   yields reject prefilters, not a pick ranker. Deferred to rung-2 tags +
   rung-3 fusion. This is the spec's "classifier lane needs a rethink" branch,
   and the rethink is: the *pick* signal lives in positive *categories* (craft,
   story, rarity), which are VLM-reachable, not in kinematics.
3. **Cost per event** — rung 1 is **$0** (local YOLO), one-time **~2.5 s/clip**
   extraction, reusable `.npz`. On next-event ingest the marginal cost is the
   same 2.5 s/clip of compute, no API spend.

## What rung 2 should do differently

1. **Lead with the VLM, not more kinematics.** The decisive result is that
   rung-1 kinematics detect structure but not preference. `celebration`,
   `unusable` (the holistic residual), `humor`, `lowlight`, `pass_set_kill`,
   `broken_play` are category judgments; send the clip (or a few frames) to
   claude-sonnet-5 with the vocabulary imported from `taxonomy.ACTION_TAGS`.
2. **sky_ball and was_it_in need a stabilised or horizon-relative view.** Both
   failed on the same DP-7 confound: the frame moves with the ball. Either
   estimate a horizon/court reference (rung-2 geometry) or let the VLM judge
   "ball sent very high" / "ball landed in/out" directly from pixels — the VLM
   sees the ground and net that the kinematics can't localise.
3. **Fold "unusable" into a camera-quality gate.** Rung 1 already flags the
   camera-broken subset via `camera_issues`; rung 2 only needs to judge the
   *present-but-still-unusable* residual (wrong subject, too far, obstructed).
4. **Keep rally, camera_issues, service_error, too_short as free rung-1
   pre-filters.** They're full/near-full recall, selective, and $0 — rally and
   camera_issues pre-populate compilation queries and derank camera-broken clips;
   `service_error` and `too_short` feed error-family/duration auto-derank (guard
   `service_error` against celebration-aftermath picks, see above) before the VLM
   spends tokens.
5. **Serve compilations need the VLM, not the ace_serve proxy.** `ace_serve` is
   the compilation-query source the spec names, but the rung-1 proxy is
   non-selective (66 fires, scattered ranks) — a spot-check is moot for the same
   reason it was for sky_ball/bounce_kill (nothing to ship). The serve tag that
   *did* yield a shippable rung-1 signal is `service_error` (reject-side), whose
   9 fires were adjudicated by ground-truth decision (7/9 reject) rather than a
   still montage, since serve dynamics aren't legible in a single frame.
   `camera_issues` is the detector spot-checked visually here.

## Files
- `exp4_extract_tracks.py` — extraction pass (stride 2, resumable).
- `exp4_detectors.py` — deterministic thresholded detectors + evidence dump.
- `exp4_score.py` — salience-truth scoring; reads DB + fires + evidence.
- `exp4_spotcheck.py` — camera_issues spot-check montage generator.
- `derived/camera_issues_spotcheck.png` — 8-clip spot-check montage.
- `derived/evidence.json` — per-clip raw evidence (113 clips).
- `derived/detector-fires.json` — per-clip {fires, evidence} per detector.
- `derived/rung1-results.json` — machine-readable per-tag results (this doc's source).
- `data/analysis/bell-pepper-2026/tracks/C*.npz` — frame-level tracks (gitignored).
