# Review Grid WebKit containment repair — exact candidate receipt

Date: 2026-07-24

Product revision:
`55678e9eaf4fc7b7bd43bc84f67052e53d03b330`

Branch: `codex/film-room-review-grid-webkit-repair`

Artifact:
`apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

## Preserved failure

The operator opened product `b37ce28` against the existing 138-clip `jpo`
event. In the native WKWebView, Review Grid cells collapsed into overlapping
vertical image strips and no longer afforded discrete clips. The private
operator screenshot remains outside the repository and is not treated as
support for the repaired candidate.

## Repair

Decision 0037 makes the grid own `max-content` rows, makes each clip button an
explicit block-sized grid item, and absolutely positions each thumbnail inside
its aspect-ratio wrapper. The regression fixture now contains 99 clips with
portrait-shaped poster images instead of three friendly clips.

## Exact artifact

- unsigned executable SHA-256:
  `5e7f4fe28561732fd07f1b8c4f15f3e786407c3fe05d39c74d0fe2990552ac2c`
- release build manifest SHA-256:
  `854251f3d377dff822a6514f33c88714b25f79e4cf255459f44ec35e5120f631`
- unsigned application tree SHA-256:
  `8d01b7ab8f9d9fc2030b4b946a37a5165614d2108571e12da744914896b716de`
- bundled pipeline tree SHA-256:
  `bd209c8331f5d051f363b6ac83698e1d19da2caa345bdb7206d818cc3ee328b9`

The bundle contains 35 staged pipeline files. It is intentionally unsigned at
this candidate boundary.

## Verification

- source contract for WebKit grid sizing: pass;
- 99-clip Chromium geometry at 1440×900 and 800×600: pass;
- stable media ratios and cell heights, visible metadata, non-overlap, vertical
  overflow, and zero horizontal overflow: pass;
- selected clip continuity across Grid → Detail → Grid: pass;
- native WKWebView encounter using the exact executable and bundled pipeline,
  a derived bundle identity, ad hoc signature, `FILMROOM_NATIVE_TEST_ROOT`, and
  a disposable 99-clip synthetic profile: pass;
- exact package `/api/doctor`, clean listener teardown, lifecycle restore,
  startup diagnostics, and dynamic work-state matrix: pass; and
- staged first-run, setup recovery, IA, accessibility, minimum-window, Help,
  Release Information, and visual-system matrices: pass.

The native encounter is mechanical evidence, not a human approval. It did not
access the operator's footage, decisions, configuration, or Application
Support state.

## Open human and distribution gates

- operator approval of the repaired Review Grid;
- rerun the existing `jpo` grid on the exact repaired product;
- VoiceOver and high-contrast perception;
- a cold second-operator workflow;
- uninterrupted real-footage completion; and
- signed, notarized, stapled DMG cold-install verification.

Signing and distribution remain paused until the operator approves the repaired
native surface.
