# Editor controls and temperature preview — exact candidate receipt

Result: **PASS for the approved native repair candidate and synthetic package
evidence; cold-operator completion remains open**

## Candidate

- Exact product revision:
  `7948f9ec19a7c4497b98d80daf66eb46659fc544`
- Playback repair parent:
  `af24160b700ef96942ad615df37dd68f31a46861`
- Decisions:
  `0038-editor-playback-keyboard-contract.md` and
  `0039-bounded-temperature-preview.md`

This candidate follows the approved Review Grid repair and closes two
maintainer-observed editor defects:

1. Space/J/K/L playback behavior did not consistently match the visible
   transport contract after focus and clip changes.
2. A temperature value below 6500K applied a fixed 180-degree CSS hue rotation,
   producing a false cyan/magenta preview rather than a bounded approximation
   of the render chain.

## Product behavior

The playback contract now:

- restarts at the clip boundary and plays at 1x when Space is pressed;
- uses K to stop and reset shuttle speed;
- advances repeated L presses through 1x, 2x, 4x, and 8x;
- provides continuous reverse J shuttle with the same speed ladder;
- continues to work after transport controls receive focus; and
- stops a prior clip's shuttle when selection changes.

The temperature preview now keeps exposure, saturation, and contrast on the
video element while applying temperature through a separate, pointer-transparent
bounded tint layer. It uses no fixed hue rotation or sepia transform. Show
Original clears the tint, and the rendered truth frame remains above the
responsive approximation.

## Verification

- Native source and runtime editor contracts: pass.
- Browser encounter at 1440×900 and 800×600: pass.
- Review Grid and Detail selection continuity: pass.
- Trim and Color visibility and edit-summary continuity: pass.
- Playback boundary, shuttle, focus, and clip-switch assertions: pass.
- 6200K responsive preview contains no hue rotation or sepia and remains within
  the bounded tint strength: pass.
- Show Original and ffmpeg truth-frame paths: pass.
- Full Python suite: 26 passed.
- Astro typecheck: 0 errors, warnings, or hints.
- Portal build and release build: pass.
- Rust formatting and tests: pass.
- Exact unsigned package child, lifecycle, startup diagnostics, and dynamic
  work-state matrix: pass.

The current browser/package evidence is captured in:

- `tests/visual/baselines/native-editor-discoverability-decision-1440x900.jpg`
- `tests/visual/baselines/native-editor-discoverability-decision-800x600.jpg`
- `tests/visual/baselines/native-editor-grid-1440x900.jpg`
- `tests/visual/baselines/native-editor-workspace-1440x900.jpg`
- `tests/visual/baselines/native-editor-workspace-800x600.jpg`
- `tests/visual/receipts/package-dynamic-work-state-matrix.json`
- `tests/visual/receipts/package-lifecycle-restore.json`
- `tests/visual/receipts/package-startup-resource-diagnostics.json`

The package dynamic-state images and receipt were regenerated from exact
revision `7948f9e` using disposable synthetic data. Their filenames retain
historical `publish-ready` wording where that is part of the established
evidence path; the shipped operator-facing stage is **Deliver**.

## Human evidence boundary

The maintainer inspected the rebuilt native application, approved the playback
repair, then inspected the exact final candidate at 6200K with the responsive
preview and local ffmpeg truth frame available. The maintainer explicitly said
`ship` after that encounter.

This is release authorization from the maintainer. It does not prove a
first-time recipient understands the controls, a VoiceOver operator can use
them, or a second operator completes a representative event. Browser captures,
package fixtures, and agent inspection remain synthetic evidence and do not
replace those human gates.
