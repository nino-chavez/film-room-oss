# Golden master — same-outcome contract for portability remediation

Captured before the portability work (portability-audit.md remediation, ADR-0003
midstream) so every seam extraction is proven against a recorded baseline
instead of a parallel second build. One codebase, refactored in place; this is
the regression net.

## Layers

- `<event>/substrate.json` — full-event selection contract: every kept clip
  (latest reel decision keep|pick) with content hash, dimensions, duration.
  Any diff means selection logic changed.
- `<event>/render-baseline.json` — `deliver_album --grade` manifest for a
  fixed 10-clip subset (first 8 keeps by label + the two 4K keeps for the
  scale path), plus full-file sha256 and an env snapshot (ffmpeg, platform,
  git rev).
- `<event>/interchange-baseline.json` — the F10 clip-map export snapshot
  (infrastructure item I-1). Full-event: all 25 CSV columns per row plus the
  edit-plan JSON sidecar. This is the gate ADR-0009 §6 requires — no export
  code change ships without it passing.

## Contract vs informational

Contract (a diff fails `check`): settings block, brand-asset hashes, per-clip
frame dims, output duration (±0.15s), mid-clip luma (±3 — follows the
console-build grade acceptance of channel-mean ≤ 2.7/255), overlay choice,
grade mode, substrate rows.

For the interchange layer, contract means `contract_version`, the column set
and its order (ADR-0009 §2: schema deviations are contract changes, not silent
edits), row membership, every structural column value byte-exact, and the
serialized CSV with free text blanked — the last one so a change to `to_csv`
that drops the header row or alters the line terminator cannot pass green (the
reference consumer reads row 1 as the header with no tolerance).

`notes` is split rather than classified whole: it is prose, but it is also the
CSV's only carrier of the decision, since the adopted schema has no decision
column. The decision token and the `tags:` segment are contract; only the
operator's rationale is informational. Without that split, dropping the
`"<decision> — "` prefix would ship the desk 138 rows with no decisions on
them and still pass — the exact duplicate-review failure ADR-0009 exists to
prevent.

Informational (reported, never fails): full-file sha256 — x264/ffmpeg builds
produce different bytes for the same structural output, and the second-laptop
cold walk must not fail on that. On the interchange layer: the free-text
columns `notes`, `footage_tone`, `caption_action`, and the edit plan's
`rationale` + `caption_draft`. Those carry human or drafted prose, which is
expected to churn without the contract having moved.

## Usage

```
python3 tools/capture_golden.py capture --event jpo   # (re)record baseline
python3 tools/capture_golden.py check   --event jpo   # diff current code vs baseline
```

Renders land in `data/golden*/` (gitignored). Raws stream from the Drive
archive mount; the mount must be up.

The interchange layer is DB-only — no renders, no Drive mount — so an exporter
change can be gated on its own in a second:

```
python3 tools/capture_golden.py check --event jpo --layer interchange
```

`--layer render` runs the original two layers. Default is `all`.

## Cross-machine cold walk

The repo is the sharing mechanism: `tests/golden/fixtures/` carries the DB snapshot
(substrate state the baseline was captured from) and the two brand PNGs
(hash-identical to the baseline's pinned assets). On a fresh clone:

```
bash tools/bootstrap_golden.sh     # fixture DB + brand config + dependency doctor
python3 tools/capture_golden.py check --event jpo
```

Bootstrap covers TEST TRANSPORT only. The pipeline's own machine couplings
(absolute source paths in the DB, Drive mount path embedding username+email,
device pins) are intentionally left exposed — surfacing them is the cold
walk's purpose. Findings flow through GitHub issues, one comment per
friction point, classified per portability-audit taxonomy
(CONFIG / SEAM / PACKAGING / PLATFORM / CUT).

## Known gaps

- All jpo keeps render vertical (1080x1920 — the raws carry rotation
  side-data, so DB dims 1920x1080 are pre-rotation). The vertical-watermark
  path is fully baselined; the HORIZONTAL corner-bug path is not. Add a
  golden entry for the first event with true-horizontal keeps.
- Baseline captured with the letspepper `watermark-reel.png` restored from
  letspepper git history (`7e786af^`) — the 2026-07 story-assets restructure
  deleted it while film-room's `config/brand-assets.json` still pointed there,
  which had silently broken the entire jpo-style render path. Decide its
  permanent home (re-commit to letspepper or fold into the brand-kit seam)
  before the brand-kit remediation lands.
