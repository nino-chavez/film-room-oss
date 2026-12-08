# Exp 3 — team-identity sightings via jersey-color clustering: results

**Date:** 2026-07-16 · **Corpora:** (1) indoor HS match `footage/matches/match-set1.mp4` (1207 s 1080p30, the 42 exp1b rally clips from `data/export/timeline.json`), (2) 14 grass per-play proxies `experiments/exp2-vlm-ranking/derived/proxies-2e/C*.mp4` (720x1280).
**Question:** can cheap local CV cluster people-in-clip by kit color well enough to (a) separate the two uniformed teams indoors and (b) say something honest about casual grass footage?
**Contract:** detectors emit SIGHTINGS only (color/confidence/provenance) — no team naming, per ADR-0002. `jersey_text` is null throughout: at full-court 1080p framing, jersey numbers are ~8–20 px tall (far-court players 70–120 px total) — below any OCR floor; number reading is a later rung requiring tracking + close crops.

## Ground truth, established from frames before building (not from the brief)

The brief described the match as "dark vs light" teams. The frames say otherwise: **both teams wear white jerseys with dark shorts** during live play (verified at t=210/505/1100; `derived/verify-3/_check_*.jpg`). The navy/gold tops visible at t=100 are pre-match warmups (scoreboard 0-0, timer running). The visibly dark kits on court during play are the **liberos** (black/navy with gold lettering) — a legitimate third kit class per team in volleyball, not noise.

## Two passes, one failed gate (provenance of every artifact)

| Artifact | Produced by | Status |
|---|---|---|
| `derived/torsos-{match,grass}.jsonl`, `derived/crops/` | pass 1 (`exp3_color.py`, `exp3_match_torsos.py`, `exp3_grass_torsos.py`) | kept for comparability; FAILED visual gate |
| `derived/sightings-3-pass1.json`, `per-clip-summary-pass1.txt`, `verify-3/pass1-*.jpg` | pass 1 (`exp3_cluster.py`, `exp3_sheets.py`) | superseded |
| `derived/torsos3b-*.jsonl`, `crops3b/`, **`sightings-3.json`** (the deliverable), `per-clip-summary.txt`, `verify-3/*-3b-*.jpg`, `verify-3/annot3b_*.jpg` | **pass 2 (`exp3b_*.py`), end-to-end** | current |

Provenance strings distinguish the passes: pass 1 `exp3_cluster@1`, pass 2 `exp3b_cluster@2`. `sightings-3.json` is exp3b end-to-end — no pass mixing.

### What the visual gate caught (pass 1 → pass 2)

Pass 1's per-clip clustering looked clean numerically (silhouettes 0.53–0.75, two clusters in 41/41 clips) and was substantially wrong. Contact sheets + cluster-colored frame annotations (`verify-3/_annot_t505*.jpg`) showed the "26%-of-corpus black kit" was mostly artifact:

1. **Floor-reflection-stretched boxes.** The polished gym floor mirrors players; yolo11n merges player+reflection into boxes up to ~2x true height, so a height-fraction torso band slides off the jersey onto shorts/reflection. High-confidence boxes (0.83) did this — confidence filtering does not touch it (dark fraction 0.264 at conf≥0.35 vs 0.275 at conf≥0.5).
2. **Ref stand / net post** (navy structures) inside loose boxes.
3. **Bench leak in the exp1b court mask.** The mask's right edge includes the home-bench lane; seated bench players were sampled as court players. *Cross-experiment implication: exp1b's person-count gate also counted these — its "persons in court" signal is inflated by ~3–5 mostly-static bodies. Flagged to the orchestrator; does not invalidate exp1b (its thresholds were distribution-derived on the same inflated signal) but matters if the count is ever used absolutely.*
4. **Corpus-level chaining drift.** Pass 1's greedy agglomeration updated a weighted-mean center on each join and chained from the white kit (L≈50) to a phantom "charcoal L≈44" corpus color.
5. **Exposure**: the footage is underexposed — the visibly-white kit sits at raw L 45–53 (corpus torso-L p95 = 59), so absolute naming produced "charcoal" for white jerseys.

### Pass 2 fixes (each measured; rejected attempts kept)

- **Width-capped torso band** (`exp3b_color.py`): y ∈ [y1+min(0.18h, 0.65w), y1+min(0.52h, 2.0w)]. Shoulder width is immune to vertical reflection stretch. Behavior identical on well-proportioned boxes.
- **Stillness filter**: drop boxes with best-IoU ≥ 0.80 vs the previous 1 fps frame. Measured separation: bench/spectators 0.83–0.99, live court players 0.00–0.58 (one waiting player at 0.84 = stated cost). Removed 2784/8212 records (34%) — the actual bench fix. Generalizes to any camera angle.
- **Sitting filter** (height-vs-depth median model, drop < 0.62×expected): yield only 62 records — seated torsos stay upright (~0.76 of standing height). Kept because free; NOT the bench fix.
- **Seed-anchored agglomeration**: joins compare against fixed seed centers; no drift.
- **Exposure-anchored naming**: `team_color_name` computed at corpus gain g = 90/L(lightest major corpus cluster), clamp [1.0, 2.5] (match g=1.81, grass g=1.23); `team_color_hex` stays raw pixels; `hex_lit` carries the gain-applied swatch. Stated assumption: the lightest major kit cluster is near-white fabric (visually true on both corpora).
- **REJECTED — mask erosion** (1 cell): guts the thin trapezoid (449→207 cells), drops 48% of all records, yet the measured bench box survives. Wrong tool.
- **REJECTED — static-box key-frequency filter**: bench sitters jitter across quantized keys (scores ~0.2), ref-stand detection is pose-intermittent (0.03). Does not separate.

## Match results (41 clips; `rally-0779` is a zero-length clip in timeline.json — start_s == end_s == 779.75 — and correctly yields no sightings; flagged upstream)

| Measure | Value |
|---|---|
| Torso samples | 5366 (from 711 decoded frames, court-filtered, stillness/sitting-filtered) |
| Per-clip clusters | 2 in 39/41 clips, 3 in 2/41; silhouettes 0.55–0.73 |
| Corpus candidates | M0 white (raw #7c7472 / lit #e9e0de), M1 black (raw #19171d), M2 gray (2 clips) |
| **Consistency rate** | **M0+M1 both present in 41/41 clips with sightings (100%)** |
| M0 purity (visual, 180-crop sample) | ~85–90% genuine white-kit torsos; residue = shorts/skin fragments, a few seated frames |
| M1 purity (visual, 180-crop sample) | **~10–15% genuine dark kits (liberos)**; ~60% navy wall/structure patches, rest shorts/fragments |
| White-split probe (near vs far half of M0) | ΔE(medians)=9.29, of which chroma Δ=2.24; nearest-median balanced acc 0.734 |

**Two-team separation verdict: color CANNOT separate these two teams — both wear white.** The white-split probe's 0.734 accuracy is almost entirely a lightness gradient (far court is lit differently), and side/team/lighting are fully confounded within a set (teams don't switch sides). The measurable, honest signal on this corpus is **kit-class separation**: field-player white vs libero dark, found in every clip — with the caveat that M1's member counts are inflated ~7x by box artifacts (treat as support-for-existence, not size; embedded in `corpus_notes`).

What WOULD separate these teams: trim/design (Lisle's gold sleeve stripe + "LISLE" lettering vs the opponent's navy-trim whites are clearly visible in the M0 contact sheet) — a texture/secondary-color rung, not dominant-color medians. Not attempted here.

## Grass results (14 clips, 1051 samples)

| Measure | Value |
|---|---|
| Per-clip silhouettes | 0.40–0.63 (vs 0.55–0.73 indoors) |
| Corpus candidates | 11 for 14 clips; top candidate (G0 "gray" = skin+gray smear) present in only 9/14 |
| Sheets | G0 mixes shirtless skin, gray/white tanks, red shirts — individuals' clothing, not teams |

**Verdict: clean negative.** No consistent team kits exist in casual grass play (shirtless, unmatched clothing, pinnies on some); per-clip clusters encode individual outfits. A grass-specific artifact worth noting: the net's yellow "SPECTRUM" tape and teal top band cross far-side players' torsos at chest height and contaminate patches. Team sightings on this corpus should not be ingested as team evidence; the per-clip records remain useful only as dominant-clothing descriptors.

## Confounds and limitations (stated honestly)

1. **Box-quality ceiling.** Every remaining contamination class traces to yolo11n boxes that don't tightly bound one person (multi-person boxes, person+structure, partial-body, reflections). Color medians inherit box errors 1:1. The next rung is instance segmentation (yolo11n-seg) or tracker-smoothed boxes — not more color-space cleverness.
2. **Purity numbers are visual estimates** from 180-crop samples of each cluster sheet, not labeled ground truth.
3. **k-selection favors lightness splits.** With chroma crushed by underexposure (corpus chroma p99 = 14.6), silhouette-chosen k merges chromatic minorities into light/dark: the navy/gold warmup shirts in pre-set clips (the set starts between t≈100 and t≈210; earliest ~6 "rally" clips overlap warmup drills) were absorbed rather than split out. Gold liberos still land in M1 (dark).
4. **One match, one gym.** White-vs-white may be common (HS teams both bring white) or not; the pipeline must expect the two-team-separation question to be per-match contingent.
5. **Sheet-verified, not operator-verified.** The gate-check was mine (agent), consistent with exp1b/2e practice; the operator's eye remains the objective function downstream.

## Schema-payload findings for ingestion (beyond {team_color, confidence})

`team_sightings(clip_id, team_color, jersey_text, confidence, provenance)` is missing, in measured order of importance:

1. **`corpus_cluster` link** (M0/M1/G0…): the single most valuable field for operator resolution — resolve once per corpus candidate, propagate to all member clips, instead of 41 independent resolutions. Could live in payload JSON or a separate `sighting_groups` table.
2. **`n_members` + per-clip `n_torso_samples`**: support and denominator; confidence alone hides whether a sighting is 3 samples or 300.
3. **`hex` + `hex_lit` + corpus `exposure_gain`**: raw pixel color vs exposure-anchored swatch; raw hex on underexposed footage reads two shades too dark for human resolution UI.
4. `corpus_notes` (corpus-level strings): carries flagged readings (white-vs-white, libero inflation) without letting the AI name teams.

## Verdict

- **Indoor match**: qualified GO. Sightings are pipeline-ready at kit-class granularity (white field kits + dark libero kits, 100% cross-clip consistency, corpus-cluster links for one-shot operator resolution) — but on this match color does NOT answer "which of two teams", because both teams wear white. That is a property of the corpus, measured and embedded in the sightings, not a method failure.
- **Grass**: NO-GO for team sightings — measured negative, no consistent kits to sight.
- Do not trust `n_members` of dark sightings as size (7x artifact inflation, documented); next accuracy rung is segmentation masks, not color work.

## Derived crops are not in the tree

The torso crops under `derived/crops/` and `derived/crops3b/` and the 53 sheets under
`derived/verify-3/` left the tree on 2026-12-01: 15,733 JPEG files, 50.3 MiB. They are output.
`exp3_match_torsos.py`, `exp3_grass_torsos.py` and `exp3b_extract.py` write them from
`footage/matches/match-set1.mp4` and the exp2 proxies. That footage was not in this checkout on
2026-12-01, so a re-run needs it back first. The JSON and JSONL results stay. The last
commit that holds the crops is `05f76f42`; decision 0065 counted them there.

