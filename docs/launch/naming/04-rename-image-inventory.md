# Rename image inventory — phase 5 of Decision 0067

**Date:** 2026-08-11. **Method:** OCR over every tracked image, not inspection by
eye and not a filename search. `tesseract` was run across 115 live images —
excluding the 15,680 experiment crops, which are 17×32-pixel colour swatches
with no type, and the provenance archive, which is not rewritten.

**Result: 70 of 115 images render the old name.**

This is the layer the earlier passes could not reach. Text search found the
words, and it found nothing here, because the name is pixels.

## Live and user-visible — fix first

| Asset | Referenced by the page | State |
|---|---|---|
| `apps/portal/public/beta/cutting-board-review-current.jpg` | **yes — the hero image** | **Recaptured 2026-08-11** against the renamed build, from 99 disposable synthetic clips on a throwaway profile. OCR confirms zero occurrences of the old name. The superseded file is removed. |
| `apps/portal/public/og-current.png` | yes — the social card | Rebuilt 2026-08-11. Clean. |
| `apps/portal/public/og.png` | no | Superseded social card. Shows the old name. |
| `apps/portal/public/beta/film-room-ingest.jpg` | no | Superseded screenshot. Shows the old name. |

The two unreferenced assets are removed, and the hero was recaptured on
2026-08-11: a throwaway profile seeded with 99 synthetic portrait clips derived
from the bundled sample, served from the renamed build, captured at 1440×900 and
verified by OCR. The profile was deleted afterwards; no private footage was
involved at any point.

That recapture also exposed the monogram again. The app's own chrome still
rendered `FR`, as did setup, the hosted review lab, and ten prototypes —
fourteen live sites in total, none of which the earlier portal-only fix
touched.

## Test baselines — 57 files, blocked on the visual verdict

Every baseline under `tests/visual/baselines/` and `tests/visual/native/` that
contains app chrome shows the old name, because the chrome is where the product
name renders.

These are **not** repainted here. The visual bundle is already unbound pending
the operator's screenshot verdict, and re-hashing a manifest to make a gate go
green asserts a capture that never happened. They join that pending batch and
are recaptured when the renamed app is built in phase 6.

## Archive — left alone deliberately

Three images under `feedback/archive/2026/07/22/` show the old name. They are
historical records of a cold-walk session that happened under that name.
Decision 0067 does not rewrite history to match a later rename.

## What this method is worth repeating for

A rename has three layers: words, initials, and baked pixels. Only the first is
greppable. The `FR` monogram was caught by the operator's eye; these 70 were
caught by OCR in about a minute. **Any future rename should run the OCR pass
before declaring the sweep complete**, because the alternative is finding them
one at a time, in public, after someone else notices.
