# Native-editor workspace and light-editing audit

Status: implemented and mechanically verified; the discoverability follow-up
is verified on exact unsigned product candidate
`fe59311e9e3ebb45e050974f6d02411cb326a0b1`; fresh cold-human discovery remains
open

Audit date: 2026-07-23

Product base:
`311b8f0b60d207b422aeb46ad858932fd7dea7aa`

Native-editor product candidate:
`d0852ef072af59dc27bcb017baadf44a210c82b8`

Editor-discoverability candidate:
`fe59311e9e3ebb45e050974f6d02411cb326a0b1`

## Operator finding

The current app still looks and feels like a web application inside a desktop
shell. It also does not reveal how to make the intended light edits: exposure,
color correction, and trimming the start and end of a video.

This finding reopens the prior look-and-feel closure at the holistic
composition and interaction level. It does not invalidate the implemented
palette, typography, spacing scale, focus system, component states, native
titlebar, native folder panel, zoom, or minimum-window work.

## Exact-candidate audit

| ID | Severity | Finding | Exact source/evidence | Required response |
|---|---|---|---|---|
| NE-001 | P1 | Review is a centered responsive page with explanation bands and a card grid, not a spatially stable media workspace. | `pipeline/app.html`; `review-sample-decision-native.png` | Stable clip browser, source monitor, and inspector inside the existing workflow map. |
| NE-002 | P1 | One clip occupies the left side of a wide page and leaves an unowned right canvas. | Current 1440×900 and native Review evidence | The selected clip owns the center; editing controls own the right; queue context owns the left. |
| NE-003 | P1 | The browser's video controls own playback, so Film Room has no consistent media-tool transport or input grammar. | `mountVideo()` sets `video.controls = true`; D4 remains unimplemented | Owned transport with visible controls, timecode, scrub, J/K/L, arrows, Space, I/O, and semantic names. |
| NE-004 | P1 | Reel trim is unavailable in the normal Review job. A different rally-QA queue exposes raw numeric fields and explicitly says keyboard trim is not built. | `rallyRow()` and Review key reference | Put delivery in/out on the selected normal clip and keep segmentation QA semantically separate. |
| NE-005 | P1 | Exposure/color controls are hidden in Publish and read as render configuration, not selected-footage correction. | `gradeModuleHTML()` | Selected-clip Adjust inspector with neutral reset, before/after, and exact truth frame. |
| NE-006 | P1 | Existing grade parameters are event-wide and transient until a render job is launched. | `gradeState` and `deliver_album --grade-params` | Persist per-clip corrections; label the existing batch setting honestly as Event look. |
| NE-007 | P1 | Album delivery renders full source files even though the substrate says the latest reel trim is the cut. | `deliver_album.keeps()` and `render_one()` versus `filmroom.clip_bounds()` and Decision 0009 | Resolve exact in/out for each album member and prove ffmpeg cuts that span. |
| NE-008 | P2 | Prior “native look” closure equated native chrome and semantic controls with native workspace character. | `look-and-feel-closure.md`; operator observation | Distinguish platform integration from desktop-editor composition and require a human feel/discovery gate. |

All eight product responses are implemented. Decision 0029 follows the first
synthetic black-box encounter by naming **Trim & Color**, exposing its current
values from Decision, defining the camera-card/event relationship at Ingest,
and adding native **Settings…** at ⌘,. The remaining boundary is whether an
uncoached person experiences the result as a coherent desktop media workspace
and discovers the bounded edits.

The second synthetic native-feel pass did not preserve an exact product SHA and
incorrectly repeated the already-repaired Settings finding. Decision 0030
therefore treats it as heuristic input only. Source-confirmed follow-up removes
the non-editable browser context menu, moves bounded refresh out of View and
off Command-R, makes **Import Camera Card…** a Command-O native-panel task,
places Close in File, and removes the remaining resize/date-field web tells.
The operator-selected palette, real native titlebar, and accessibility zoom
remain unchanged. Exact-package and human feel evidence for this follow-up are
still open.

## Comparable implications

The existing live encounters are sufficient to establish the structural
direction:

- **Traktor** provides spatial confidence through a persistent collection,
  stable decks/transport, selected-object identity, and job-specific density.
- **Lightroom Classic** uses durable source browsing, a dominant selected
  image, and a right-side adjustment inspector without becoming a timeline.
- **DaVinci Resolve** keeps its page/job map stable while media, transport, and
  inspector regions retain predictable locations.
- **CapCut** makes the media bin, viewer, inspector, and timeline relationship
  immediately visible, though Film Room should not inherit its effects-first
  pressure or inaccessible custom canvas.

Film Room should adopt the spatial grammar, not the feature volume. The correct
analogy is a focused assistant editor with a source monitor and inspector—not a
small nonlinear editor.

The exact-candidate recheck used the installed apps without changing their
workspace layouts. Traktor still establishes spatial confidence with a dense,
fixed deck/transport/library map. Lightroom's Grid and Detail views still make
selection, dominant media, filmstrip, and the edit rail persistent. Film Room's
new clip rail, source monitor, owned transport, and selected-clip inspector now
use that grammar at a deliberately lower density appropriate to its narrower
job. It does not copy Traktor's mixer skeuomorphism or Lightroom's catalog and
tool volume.

## Target job model

```text
┌ Event and pass ────────────────────────────────────────────────────────┐
│ clips / status │ selected source monitor        │ selected inspector  │
│                │                                 │ Decision | Trim & Color │
│ thumbnail      │ footage                         │ verdict             │
│ thumbnail      │ scrub + in/out                  │ trim                │
│ thumbnail      │ transport + time                │ light/color         │
│                │                                 │ save/reset/truth    │
└───────────────────────────────────────────────────────────────────────┘
```

The source monitor and inspector appear only when reviewable media exists.
Empty and recovery states retain the lower-density guidance already verified.

## Correction semantics

- **Trim**: per clip; latest selected-clip in/out, with existing reel-review
  trims as a backward-compatible fallback; used by delivery render, highlight
  render, and interchange.
- **Color & exposure correction**: per clip; exposure, temperature, saturation, and
  contrast; local and reversible; applied before an optional event look.
- **Event look**: optional batch treatment in Publish; applied consistently to
  all delivery members after clip correction.
- **Preview**: a responsive approximation for interaction plus an explicit
  local ffmpeg truth frame for accuracy.

No source file is overwritten. No edit is uploaded or posted automatically.

## Exact-candidate evidence

- Browser encounters at 1440×900 and 800×600 prove the three-region workspace,
  zero horizontal overflow, pointer and keyboard trim, correction persistence,
  rendered truth-frame loading, and the minimum-window inspector.
- The earlier exact unsigned native app proves the macOS window, menu bar,
  saved edited state, adjustment inspector, and a visible truth frame rendered from the midpoint
  of the saved trim when playback is parked at the end.
- The exact `fe59311` package proves bundled source identity, child startup,
  lifecycle restore, and resource diagnostics. A disposable derived-identity
  copy with the exact executable and pipeline proves the native accessibility
  tree, named **Trim & Color** destination, edit-summary button, and ⌘, routing
  to Settings without touching the operator profile.
- The exact bundled renderer cuts a six-second fixture to 1.25–4.25 seconds,
  writes a 3.00-second 1920×1080 output, and applies the saved exposure,
  temperature, saturation, and contrast before the optional event look.
- Package startup, clean child teardown, backup/restore, and resource-failure
  diagnostics pass on the same product revision.
- The app is still unsigned/ad-hoc. This evidence is not a Gatekeeper,
  notarization, clean-account installation, VoiceOver, real-footage, or
  cold-human comprehension receipt.

## Human gates

After automated and packaged verification, a fresh operator encounter must
answer:

1. Does the app now read as a desktop media workspace rather than a web page?
2. Can the operator select a clip, play/scrub it, and identify the current
   time and saved in/out without coaching?
3. Can the operator discover **Trim & Color**, understand whether
   exposure and color correction
   it affects one clip or the event, compare before/after, and reset safely?
4. Do Traktor/Lightroom-like spatial cues improve confidence at both the normal
   and minimum supported window?
5. Do VoiceOver, actual native zoom, and visible keyboard focus preserve the
   same job model?
