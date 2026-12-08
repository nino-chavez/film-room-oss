# Missing-asset fallback restored in Handoff and Deliver

Date: 2026-08-11
Result: **NOT A PASS.** This document records a product repair, the browser
check that proved it, and one real staged capture that re-derives clean. It is
not a shipping verdict: the packaged (`--package`) capture of the same surfaces
is still owed, `tests/visual/manifest.yml` is untouched and still unbound, and
`scripts/release-check.sh visual-system` still fails for reasons that predate
this work. Do not cite it as evidence for a shipping decision.

Read [2026-07-27-evidence-bundle-drift.md](2026-07-27-evidence-bundle-drift.md)
and [2026-08-11-rename-unbinding.md](2026-08-11-rename-unbinding.md) first. The
bundle was already unbound before this work and remains so after it.

## What was wrong

When a thumbnail file cannot be resolved, Library and Review replace the image
with a styled `asset missing — LABEL` placeholder (`pipeline/app.html:7106`,
`:2454`). Handoff and Deliver painted the browser's own broken-image glyph
instead.

The treatment was lost when those two surfaces were extracted out of
`app.html` into `pipeline/handoff-v2.js` and `pipeline/deliver-v2.js`. This is
not a new feature; it is a regression that reached the operator.

Three `<img>` sites had no fallback:

| File | Site | Surface |
|---|---|---|
| `pipeline/handoff-v2.js:526` | `mediaPreview` package tiles | Handoff |
| `pipeline/deliver-v2.js:632` | `clipCard` manifest tiles | Deliver |
| `pipeline/deliver-v2.js:722` | `renderCaptions` row thumbnails | Deliver |

An operator hits this whenever a thumbnail is absent — cleared cache, moved
media, an ingest that stopped before `make_thumbs` ran.

## The surface names in the original report were wrong, and it matters

The report that opened this work named `deliver-v2.js` as "the Handoff tiles"
and cited `tests/visual/baselines/dynamic-handoff-ready-1440x900.jpg` as the
evidence. Both halves are real; they are not the same surface.

`deliver-v2.js` owns `#publish`, whose nav entry reads `03 Deliver`.
`handoff-v2.js` owns `#handoff`, `04 Handoff`. The READY-01 and READY-02 glyphs
in that baseline are Handoff's — `tests/capture_dynamic_states.cjs:285` focuses
`nav button[data-v="handoff"]` and waits on `#handoff-state` before the shot.
Repairing only the two reported lines would have left the surface in the cited
screenshot untouched. All three sites are repaired here.

## The gate that should have caught it was pinned to dead code

`tests/test_visual_system.py` required `asset missing — ${label}` in
`pipeline/app.html` under the name "Handoff broken media". That string is real
and it is unreachable: `drawHandoff()` returns into
`window.filmRoomHandoff.render()`, `handoff-v2.js` loads unconditionally at
`app.html:1954`, and `grep -c 'id="h-groups"'` over `app.html` returns 0. The
element the handler is attached to does not exist in the page.

So the gate has been checking a written record rather than a running surface —
and passing — for as long as the v2 extraction has been in place. The requires
now read `handoff-v2.js` and `deliver-v2.js`. The dead `#h-groups` body in
`app.html` is left in place; removing it is a separate change.

## What the repair does

The placeholder is assigned after `innerHTML`, not as an inline `onerror=`
attribute: `serve.py`'s `_inline_script_csp` blocks inline event handlers by
design. It re-wires on every render because each render replaces the subtree.

The caption row's thumbnail column is 46px wide and already prints the clip
label beside it, so the placeholder there reads `asset missing` with the full
sentence in `title`, clamped by a scoped rule in `pipeline/deliver-v2.css`.

## The fixture blessed the glyph, and now does not

`tests/run_dynamic_state_visual.py` seeded `proxy_path` rows and wrote no proxy
or thumbnail files, so every tile in the `ready` baselines resolved to nothing.
Two consequences, both recorded before this session:

- The baselines photographed the browser's broken-image glyph as the normal
  look of a ready Handoff.
- Capture was nondeterministic. `tests/capture_dynamic_states.cjs:82-89` records
  two shots of the same build differing by whether the placeholder had landed;
  the `img.complete` wait exists to absorb that. It was absorbing a fixture
  defect.

The fixture now writes one real 36x64 JPEG for READY-02 and deliberately none
for READY-01. A stub would have been a silent no-op — the synthetic `.MP4`
bytes work because nothing decodes them, but a thumbnail is decoded, and a
zero-byte or text `.jpg` still fires `onerror`. Verified through the product's
own route rather than by listing the file:

```
/media/data/thumbs/Ready%20Event/READY-01.jpg -> HTTP 404
/media/data/thumbs/Ready%20Event/READY-02.jpg -> HTTP 200  image/jpeg  301B
```

Keeping READY-01 without a thumbnail is the point: it holds the only live
coverage of the degraded path in these baselines. Giving both clips thumbnails
would return the missing-asset rendering to source-string assertions only.

## What was checked, and how

A disposable copy of the dynamic fixture, served by the staged release pipeline
under `FILMROOM_PROFILE=release`, driven with Playwright at 1440x900. No
maintainer footage or Application Support state was accessed. Nothing was
written under `tests/visual/`.

| Container | Result |
|---|---|
| Handoff `.handoff2-preview-clip` | `asset missing — READY-01`, 81x145, READY-02 shows the real thumbnail |
| Deliver `.deliver2-card-media` | `asset missing — READY-01`, 190x275, READY-02 shows the real thumbnail |
| Deliver `.deliver2-caption-row` | `asset missing`, 46x62, no overflow, `title` carries `asset missing — READY-02` |

The caption row was exercised by removing READY-02's thumbnail file from the
running fixture — the operator's own "moved media" case — because that surface's
one draft belongs to the Highlight clip.

## The staged capture was re-run, and four baselines moved

`python3 tests/run_dynamic_state_visual.py` — the staged release transform, not
the packaged app. Result: `dynamic work-state browser matrix: PASS`.

Twelve `dynamic-*` baselines are rewritten by that run. Eight came back
**byte-identical**, which is worth as much as the four that changed: it says the
capture environment still reproduces the images already on disk, so the four
that moved moved because the product moved.

| Baseline | Why |
|---|---|
| `dynamic-handoff-ready-1440x900.jpg` | READY-01 now reads `asset missing — READY-01`; READY-02 shows a real thumbnail |
| `dynamic-publish-ready-1440x900.jpg` | same two tiles in the Deliver manifest |
| `dynamic-publish-running-800x600.jpg` | same |
| `dynamic-publish-done-1440x900.jpg` | same |

`tests/visual/receipts/dynamic-work-state-matrix.json` is rewritten by the same
run and re-derived clean afterwards: all 13 source hashes and all 9 capture
hashes match the files on disk.

**The capture added no drift.** Measured, not assumed. Four of the artifacts it
rewrote are bound in `manifest.yml` — the three `dynamic-publish-*` baselines
and `dynamic-work-state-matrix.json` — and all four were **already** drifted at
`b8fc360`, before any of this work. Re-deriving every bound artifact against its
recorded hash gives the same number on both sides:

| Revision | Bound artifacts drifted |
|---|---|
| `b8fc360` — session start | 48 / 81 |
| after this capture | 48 / 81 |

So this replaced four stale drifted artifacts with four fresh drifted ones that
depict the current product. It moved nothing from bound to unbound.
`dynamic-handoff-ready` is in neither the bound baselines nor
`current_candidate_capture_paths`, so it is outside that count entirely.

**`tests/visual/manifest.yml` is untouched by this change.** Re-hashing it to
match would assert a bundle-wide capture that did not happen. The 48 stand where
[2026-08-11-rename-unbinding.md](2026-08-11-rename-unbinding.md) left them.

## The receipt was binding the wrong sources

`tests/capture_dynamic_states.cjs` recorded `source_hashes` for `app.html`,
`jobs.py`, and `serve.py` only. Handoff and Deliver are `<script src>` and
`<link rel=stylesheet>` off `app.html` (`:1953-1954`, `:10-14`), so this repair
moved four baselines while **every hash the receipt bound stayed identical**. A
reader checking the receipt would have found it consistent and the pictures
changed.

The binding now covers all eleven pipeline files the served page loads, plus the
two test files. That gap is why the eight-unchanged result above is checkable at
all; before this, it would not have been.

## What this still owes, and the measured reason it is not done here

`package-dynamic-handoff-ready-1440x900.jpg` and its three
`package-dynamic-publish-*` siblings still show the pre-repair glyphs.
`run_dynamic_state_visual.py --package` captures them, and it requires the built
unsigned app at
`apps/shell/src-tauri/target/release/bundle/macos/Cutting Board.app`. There is
no `target/` in this worktree at all, so that is a cold build.

The build was attempted and is blocked one step earlier, at
`apps/shell/scripts/fetch-vendor.sh`. The pinned CPython fetched fine; the
pinned ffmpeg did not, because `ffmpeg.org` is unreachable from this
environment:

```
ffmpeg.org: 000 (connection timed out after 15s)
github.com: 200 in 0.40s
```

Three curl retries at 20s each, all timeouts, so it is the host and not a
transient. The tarball is pinned by URL **and** sha256, which is exactly why
substituting a different mirror is not an available workaround — it would void
the pin the build manifest depends on.

So the `--package` capture is owed and is blocked on network access to
`ffmpeg.org`, not on a decision. Until it runs, the `package-*` baselines and
the staged ones disagree about the same four surfaces, and the `package-*` set
is the stale half. Whoever runs it needs only `bash
apps/shell/scripts/build-release.sh` followed by
`python3 tests/run_dynamic_state_visual.py --package` on a machine that can
reach that host; the `source_hashes` widening above applies to that run
automatically, since both paths share `capture_dynamic_states.cjs`.

## Also observed, not repaired

`scripts/release-check.sh visual-system` currently fails before it reaches the
manifest drift report, at `tests/test_visual_system.py`'s
`checks["shared_type_scale"]` assertion:
`tests/visual/receipts/look-and-feel-documents.json` records `"title": ""` where
the gate expects `"30px"` — an empty measurement in a recorded receipt. This is
pre-existing and unrelated; it reproduces on a clean checkout of `b8fc360`. It
is noted because it means the unbound-artifact count that
[2026-08-11-rename-unbinding.md](2026-08-11-rename-unbinding.md) tracks cannot
be measured until it is fixed.
