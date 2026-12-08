# Decision 0039 — bound the selected-clip temperature preview

Status: accepted after the operator stopped the 2026-07-24 shipment on the
exact `af24160` native candidate.

## Observed failure

At a modest `6200K`, the selected-clip responsive preview turned ordinary
footage into cyan, purple, and inverted-looking false color. The numeric
temperature remained within the supported range, but the preview did not
afford a plausible white-balance correction.

The cause was deterministic: every value below neutral `6500K` applied a fixed
CSS `hue-rotate(180deg)`, even when the difference was only 100K. A small sepia
component could not make that discontinuity safe. Values above neutral also
used a fixed hue angle rather than a response proportional to the requested
temperature.

The ffmpeg output path was not using this CSS transform. Truth frames and
delivery renders use the declared `colortemperature` filter and remain the
accuracy reference.

## Decision

1. Exposure, saturation, and contrast remain responsive CSS filters.
2. Temperature uses a separate, pointer-transparent soft-light tint layer.
3. The tint selects the generated warm or cool design token and scales
   continuously from zero at `6500K` to a maximum opacity of `0.20` at either
   slider extreme.
4. No selected-clip preview may use a fixed hue rotation or sepia transform.
5. **Show original** removes both the numeric CSS filters and the temperature
   tint.
6. The rendered ffmpeg truth frame stays above the approximation layer and
   remains the visible contract for exact output.

## Evidence

The native-editor browser encounter must set `6200K`, prove the preview has no
sepia or hue rotation, observe a low-opacity cool tint, prove **Show original**
removes it, then restore the saved adjustment and render the existing truth
frame through ffmpeg.

The operator's fresh native check remains the shipment gate.

## Rollback

Revert this decision, the tint element/style, and the focused preview
assertions. No saved adjustment, database, or media migration is required.
