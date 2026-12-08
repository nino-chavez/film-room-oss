---
stage: 4
status: verified-mechanical
date: 2026-07-16
sources:
  - docs/content/demo-storyboard.md
  - docs/design-principles.md (DP-1..DP-9)
  - decisions/0001-solo-first-local-first.md
  - decisions/0002-photography-repo-reference.md
  - experiments/exp1-rally-segmentation/exp1-results.md (incl. Exp 1b)
  - experiments/exp2-vlm-ranking/exp2-results.md (incl. 2c/2d/2d-v2/2e)
---

# Stage 4 Fact-Check — film-room

Mechanical re-derivation of every load-bearing claim from Stages 1–3 against the artifacts on disk, run 2026-07-16. Method per the solo-initiative degrade-path: each claim below was re-computed from raw data or re-executed — **not** re-read from the document that asserts it. Two probes initially failed to reproduce and turned out to be extraction bugs in the probe, not the claim (documented below — that distinction is the point of this exercise).

## Disclosure of limitation

Solo initiative, no second-operator reviewer. This pass is bounded to **mechanical claims** (counts, metrics re-derived from raw JSON/CSV, behavior re-executed). **Judgment claims carry forward** (§ end) to their ratification gates; the reviewer of record for prototype-fitness claims is the next consumer — the operator using the review queue on the next real shoot.

## Prototype claims (demo-storyboard.md)

| Claim | Verification (re-executed) | Pass? |
|---|---|---|
| Timeline: 15 sources / 56 clips / 238 events / 196 features / 3 reviews | `sqlite3 data/filmroom.db` counts | ✓ exact |
| Ingest idempotent | Re-ran both ingests; counts unchanged (15/56/238/196/3) | ✓ |
| JSON export (portability seam) | `data/export/timeline.json` table counts match DB incl. `team_sightings` | ✓ |
| Proxies aspect-correct (SAR bug fixed at substrate) | ffprobe all 14 `proxies-2e/`: uniform `720,1280,1:1` | ✓ |
| Content-hash dedupe | Copied C1870.MP4 under a new name → ingest reused existing source id, printed dedupe notice (temp DB) | ✓ |
| Taxonomy drift check | Negative test: injected bogus event type → init hard-fails naming the missing term | ✓ |
| Review write-path incl. trim spans | POST trim on scratch DB copy → adjusted 45.0–51.5 persisted and read back | ✓ |
| Versioned provenance | All feature provenance matches `<script>@v1` (2 distinct values, 0 unversioned) | ✓ |
| Teams/sightings empty (no fabricated data) | `teams`=0, `clip_teams`=0, `team_sightings`=0 | ✓ |
| Evidence screenshots exist | `docs/content/assets/review-queue-{reel,rally}.png` (194KB/380KB) | ✓ |
| Queue live-drive | browse-tool session (Stage 0 assertion): 14 cards, 42 rows, picks C1870/C1964/C1955 present, C1964/C1955 flagged rationale-pending | ✓ (recorded assertion) |

## Experiment claims (exp1/exp2 results docs, cited by DP-2/DP-8/DP-9 and the storyboard)

| Claim | Re-derivation | Pass? |
|---|---|---|
| Exp 1b: 42/47 rallies covered, mean coverage 0.605 | `exp1b_coverage.py` re-run: 42/47, 0.605; 5 uncovered windows listed | ✓ exact |
| Exp 1b: boundary ±5s P/R 0.78/0.59; ±3s 0.50/0.37; IoU 0.15/0.13 | unchanged `score.py` re-run at tol 3 and 5 | ✓ exact |
| Exp 2e ranks: picks #6/#8/#13, false-positive C1979 #5, C1870 beauty-rank 14 (pure story pick) | recomputed from `features-2e.json` equal_weights | ✓ exact |
| C1870 celebration measured (0.25 raised-wrists/frame) | `features-2e.json` C1870 celebration_energy = 0.25 | ✓ |
| Local Qwen: excitement 7 on ALL 14 (zero ranking power) | parsed `qwen-local-read.json` raw outputs: value set = {7}, n=14 | ✓ |
| Audio rejected outdoors: Spearman ρ = −0.14 vs frame-read excitement | recomputed from `audio-stats.csv` max_db × `claude-frame-read.json`, tie-handled ranks, n=14 → −0.14 | ✓ exact |
| Claude frame-read spread 3–9 | recomputed: [3..9], n=14 | ✓ |
| Gemini leg cost "~22k input tokens ≈ $0.01–0.02" | summed `gemini-hosted-read.json` tokens: 21,812 in / 3,225 out ≈ $0.015 at Flash pricing | ✓ |

**Probe-bug disclosure:** the Qwen flat-7 and audio-ρ probes first returned empty/−0.00 — the probe guessed wrong field names (`excitement` lives inside `raw_output` JSON; the CSV column is `max_db`) and used tie-naive ranking. Corrected probes reproduce both claims exactly. No claim was adjusted to fit.

## Research claims (Stage 1)

Mechanical bound: the citations exist and are internally consistent (e.g., Balltime acquired by Hudl Feb 2025 appears in `research/competitive/balltime.md` and `hudl.md` with cross-references; trace.md carries its own "verify — may have pivoted" flag). External market truth was verified against public sources at research time (2026-07-16) and is **not** re-verified here; re-check before any Stage 5 document quotes a competitor fact older than a quarter.

## Judgment claims — carried forward, not self-attested

1. **"Nominator-grade" (Exp 1b verdict)** — the numbers are verified; whether 58% play-time padding is acceptable depends on the window-refiner that consumes it. Ratifies when rung 4 (VLM boundary refinement) posts numbers.
2. **DP-8 two-armed objective** — n=3 picks, one shoot day. Ratifies against the growing `reviews` table.
3. **Review-queue UX fitness** — self-judged only as "renders and round-trips." Ratifies on first real-shoot use by the operator.
4. **Exp 1b far/near band choice saw the test labels** (no held-out set) — inherited caveat, closes only with fresh continuous footage.
