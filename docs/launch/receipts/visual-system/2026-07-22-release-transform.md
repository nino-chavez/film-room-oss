# Visual-system audit receipt — release transform

Date: 2026-07-22
Result: automated/rendered audit pass; release gate remains open
Candidate: dirty worktree based on `7ed37ae6bb49f72233aacbf16c078c60915b3d85`
Observer: primary product/release agent; this is not a cold-operator receipt

## Evidence boundary

The first-run, adversarial-data, and accessibility-proxy receipts use the exact
output of the production `stage-release.py` transform, including the approved
sample and bundled Python/FFmpeg runtime. Earlier deterministic state-matrix
captures use the same production transformation through
`tests/stage_visual_shell.py`, with explicit non-package fixtures for states that
cannot yet be produced through live jobs. The browser evidence was collected at
1440×900 and 800×600; the static shell failure page was inspected at its
760×560 initial size.

This receipt proves the exact staged web experience and the broader transformed
state matrix. It does not prove native Tauri/WebKit behavior, a signed app, disk
image, Gatekeeper path, assistive-technology behavior, or a clean-account install.

## Observed journey results

- First-run states the product job, offers sample versus real footage, exposes a
  visible disabled Installing state, and lands directly in Review with the
  six-second sample playable and the practice instructions still visible.
- The encounter test found that `?tour=sample` was ignored at boot and that the
  landscape sample was forced into a portrait card. The repaired path honors the
  route, uses a 16:9 single-card layout, accepts `p` for Keep, displays saved
  feedback, and leaves Publish and Ingest named as next moves.
- A saved setup returns as “settings and machine check” with editable local paths
  and explicit next moves.
- Empty Review, Library, Publish, and Handoff explain what creates content and
  expose one recovery path without invalid downstream controls.
- Populated Review exposes four distinct Triage decisions with named missing-media
  placeholders. Curate exposes only Highlight or leave as Keep; pressing `x` on
  a focused Curate card did not change its decision.
- Populated Library gives every filter an accessible name, renders broken posters
  as named tiles, distinguishes filtered zero from an empty library, and restores
  Search focus after Clear filters.
- A separate 128-clip seed places long event/clip labels and markup-shaped values
  into events, labels, tags, rationales, captions, provenance, and jobs. The
  transformed shell rendered them as literal text, created no injected DOM or
  event, loaded the remaining eight clips on request, and preserved the direct
  Library-to-focused-Review path.
- Library, Review, Publish, Handoff, and Activity reported zero document-level
  horizontal overflow with that seed at 1440×900 and 800×600. Native scope
  selectors wrap within the frame, long clip identity wraps or truncates inside
  its component, and the full Activity record remains available from the strip.
- Publish renders partial and cancelled job state as text. A missing source during
  truth-frame generation produces a local live error, preserves grade controls,
  and hides raw ffmpeg output.
- Handoff retains group membership, clip identity, and caption controls when a
  source is missing. It states that drafts do not post automatically.
- Activity distinguishes failed, done, orphaned, cancelled, and partial jobs as
  text; a failed/orphaned/partial latest job changes the strip to “attention.” A
  refused rerun preserves the prior record and outputs. Escape from a drawer
  action closes the drawer and restores focus to the strip.
- Ingest at 800×600 keeps the primary action and stage sequence visible without
  horizontal overflow. A missing card path preserves the entered path/event and
  reports the correction beside Analyze.
- The startup-failure page states data preservation and orders reopen, reinstall,
  and diagnostic-sharing recovery.
- Local filenames, event/clip labels, rationales, captions, paths, and job details
  now cross one escaped rendered-data boundary; class names and artifact links
  are constrained. Inline event handlers were removed and CSP now allows only
  the exact shipped inline-script hashes.
- Help renders backup, restore, and destructive exit as separate consequences;
  exact phrases gate state replacement/deletion. The release-information page
  keeps compatibility, local processing, data locations, and accepted beta limits
  inside the app rather than only in launch collateral. It also names FFmpeg 8.0.1,
  x264, and vid.stab and exposes the exact installed source-evidence path.

## Mechanical results

- `python3 tests/test_visual_system.py`: PASS after the final capture set.
- `python3 tests/test_rendered_data_boundary.py`: PASS for contextual escaping,
  constrained class/URL values, no inline event handlers, exact inline-script
  hashes, and a script-free Tauri fallback surface.
- `tests/capture_visual_stress.cjs`: PASS in headless Chrome against a pristine
  exact staged release shell. Its machine receipt is
  `tests/visual/receipts/library-large-adversarial.json`; the exact-size captures
  are `library-large-adversarial-1440x900.jpg` and
  `library-large-adversarial-800x600.jpg`.
- `tests/capture_accessibility_proxy.cjs`: PASS for 135 named browser
  accessibility controls with no unnamed button/link/textbox/combobox, visible
  focus through the workflow navigation and Library filters, reduced-motion CSS,
  and zero overflow on five surfaces at a 720×450 effective-width proxy for 200%
  zoom. Its receipt explicitly does not claim packaged VoiceOver or actual Tauri
  zoom evidence.
- `python3 tests/run_first_run_visual.py`: PASS against the exact staged release
  with the approved sample. Its four captures cover sample-ready, installing,
  first decision, and saved decision; the machine receipt records direct Review
  landing, six-second media, `p → keep`, and a 222 ms install-to-Review path.
- `python3 tests/test_lifecycle.py`: PASS, including loopback API confirmation,
  backup hash/SQLite validation, restore rollback, preserved source sentinel, and
  exit package surviving app-data deletion in a disposable profile.
- `python3 tests/test_launch_information.py`: PASS for canonical compatibility,
  privacy, known-issues, pre-release-note, and support-policy consistency. Its
  `--gate` remains blocked on a real support contact/schedule and remaining
  distribution evidence.
- `python3 apps/shell/scripts/verify-ffmpeg-compliance.py`: PASS for four pinned
  source inputs, applicable license texts, recipe/manifest/receipt integrity,
  arm64 sidecar hashes, system-only dynamic links, and the required libx264,
  vidstab, and color-temperature capabilities. This is technical evidence, not
  legal or patent clearance.
- `cargo fmt --check --manifest-path apps/shell/src-tauri/Cargo.toml`: PASS.
- `TAURI_CONFIG='{"bundle":{"resources":null}}' cargo check ...`: PASS. This
  override validates Rust source without pretending the absent vendored Python
  runtime exists.
- The owned FFmpeg resource, full pinned Python/analysis runtime, approved sample,
  exact unsigned app build, and bundle verifier all pass their local gates. This
  does not substitute for Developer ID signing, notarization, or cold installation.
- Token contrast assertions cover text, dim text, accent, success, warning, and
  failure colors on their permitted dark backgrounds at WCAG AA normal-text
  threshold.
- `tests/visual/manifest.yml` records source/baseline hashes, actual JPEG
  dimensions, capture profile, observed assertions, and all missing evidence.

## Remaining release evidence

The visual-system gate stays fail-closed pending real running/resume transitions,
native packaged startup/resize and lifecycle receipts, screen-reader and actual
200% zoom checks, a signed-DMG cold install, and an uncoached second-operator
comprehension walk.
