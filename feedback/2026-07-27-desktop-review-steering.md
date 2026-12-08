# Desktop Review operator steering

Status: current accepted feedback; the exact revised Review and Inspect
candidate and its fingerprinted production encounter were approved.

Date: 2026-07-27

Evidence class: direct operator review of the bounded Desktop Review
prototypes. This is a concise disposition record, not a reconstructed
transcript.

## Observations

- A dense contact-sheet Grid is too small for reliable human judgment and loses
  the original Film Room grid's direct-review utility.
- A landscape-first Detail monitor wastes the window around predominantly
  portrait footage.
- Direct, aspect-aware work in the Review board should remain the primary
  repeated loop.
- A more detailed workspace is still needed for frame-accurate playback, trim,
  correction, rationale, grouping context, and analysis explanation.
- In Inspect, the selected clip must be the primary component. Nearby clips and
  controls must not grow while media remains fixed or smaller.
- The first bounded media-first revision still capped the portrait frame at
  500 CSS pixels, leaving useful height and width idle in a tall browser
  window. A Tauri shell may recover browser-toolbar height, but cannot repair
  that CSS allocation by itself.
- Trim in and out points belong in the playback timeline. Overlay masks and
  marker labels must not obscure the frame being judged.
- Grouping, operator rationale, and “Why this clip is here” remain useful.
  Existing operator-authored match boundaries may remain visible context, but
  the synthetic prototype does not invent new production grouping semantics.
- `Clip`, `Nearby`, and `Adjust` focus presets are not accepted product modes.

## Disposition

Accepted into [`../docs/product-baseline.md`](../docs/product-baseline.md) and
Decision
[`0042`](../decisions/0042-product-and-desktop-review-rebaseline.md).

The operator approved the exact candidate on 2026-07-27 after being asked
whether its Review board, Inspect allocation, and timeline-based I/O markers
were approved for production implementation. The reply was “approved. next”.
Decision
[`0043`](../decisions/0043-desktop-review-direct-board-implementation.md)
records the exact source fingerprints and authorizes Desktop Review
implementation against the
[implementation contract](../docs/content/desktop-review-implementation-contract.md).

After inspecting the fingerprinted production encounter, the operator stated:
“the new review redesign is approved for production. next.” This closes the
production UI and interaction gate for Desktop Review. Native-shell,
accessibility, distribution, and release-readiness evidence remain separate.
