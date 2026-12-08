# Decision 0069 — retire the hash-bound visual evidence bundle

Date: 2026-08-11
Status: accepted by explicit operator direction, 2026-08-11.
Supersedes the evidence-binding mechanism established under
[0035](0035-native-workstation-visual-direction.md),
[0042](0042-product-and-desktop-review-rebaseline.md), and
[0050](0050-film-room-vision-and-windows-rebaseline.md). Those decisions' *visual
direction* stands; only the binding mechanism is retired.

## Decision

Delete the committed visual evidence bundle — 65 baselines, 17 receipts, and
`tests/visual/manifest.yml` — and remove the sha256 binding that compared them.

Screenshots are still produced. `tests/run_*_visual.py` and the `capture_*.cjs`
scripts are unchanged, and their output directories are now gitignored. Captures
become review material that a person looks at, not artifacts a gate hashes.

## Why

**The gate had been red for two weeks and things shipped anyway.** It reported 110
unbound artifacts at `1f6e3c6`, before the 0067 rename touched anything, and 116
after. A gate that is permanently red is not gating; it is a number people learn
to step over, and its own docstring conceded it did "not claim the visual-system
gate is complete."

**Exact-hash comparison fails on things that are not defects.** Getting 61 of 63
captures byte-identical required fixing five separate nondeterminism causes. One
surviving artifact — an `<img loading="lazy">` swapping in an onerror placeholder
mid-shutter — manufactured a plausible bug report and cost an investigation into a
product race that did not exist.

**The value was never in the hashes.** On 2026-08-11 the operator opened the
recaptured baselines and spotted that Handoff painted the browser's raw
broken-image glyph where Library degraded gracefully. That was a real defect, and
it was found by a person looking at a picture. The hash gate said only "116
unbound" — it could not distinguish that defect from an antialiasing difference,
and did not.

## What was kept, and why the file did not simply go

`tests/test_visual_system.py` was 1,064 lines, of which roughly 400 were the
evidence machinery. The rest are copy and property contracts that have nothing to
do with hashing: the Ingest and Setup picker-recovery copy, the startup-error
title and quit instruction, and the `CONFIRM_WIPE` check that asserts every wipe
phrase rendered in `setup.html` or `help.html` equals the phrase the app accepts.

That last one is worth naming because it was improved during the 0067 sweep from a
pinned literal to a property, and verified by falsification. Deleting the file
wholesale to remove the gate would have discarded it. The file is now 666 lines
and passes.

## What this costs, stated plainly

There is now **no mechanical check that a screen still renders correctly**. The
app is HTML and CSS in a webview; nothing else in the suite can see it. A CSS
regression that does not break a copy assertion will reach a build, and the only
thing standing in front of it is someone looking at a capture.

That trade was made deliberately. The previous mechanism did not catch such
regressions either — it caught every change, defect or not, and reported them
identically.

## What replaces it, if anything

Nothing yet, and that is a real gap rather than a solved problem. A perceptual
comparison that fails on content and tolerates rendering noise remains the
recommended shape. It is not built here because building it is a project, not a
cleanup, and shipping a weaker gate that *looks* authoritative would be worse than
having none.

Until then: `run_*_visual.py` produces captures, and a person reviews them before
a release. The absence of a gate should be read as an absence, not as a
lighter-weight gate.

## What deliberately does not change

- The capture scripts and runners, unchanged.
- The visual direction of 0035, 0042, and 0050.
- `docs/launch/receipts/visual-system/` — the historical receipts, including the
  2026-07-27 drift record and the 2026-08-11 rename-unbinding record. Those
  document what the bundle was and why it came apart, and they stay for the same
  reason `decisions/` keeps the old product name.
