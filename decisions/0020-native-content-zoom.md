# Decision 0020 — make desktop content zoom an operable native command

Status: accepted for the isolated native-zoom candidate based on exact product
commit `463bf0be40cdd55c78cdc0f3bd9d6f8f3d6a4b38`.

## Context

The first authorized native encounter of the dynamic-state candidate passed
first-run launch, exposed named controls in the macOS accessibility tree,
installed the synthetic lesson, saved a keyboard `p → Keep` decision, and
showed its one-file Publish consequence. It also demonstrated that the existing
“actual 200 percent zoom” gate could not be performed:

- Film Room's View menu contained destination navigation and Reload, but no
  content-zoom commands.
- The Window menu's platform “zoom” action maximized the window; it did not
  enlarge WebView content.
- The 720px browser proxy therefore described likely reflow without giving a
  packaged-app operator any way to invoke or reset that state.

After the native command was added, the first actual 200 percent Review
encounter exposed a second defect that the proxy had missed: the open fixed
keyboard-reference panel covered the editorial task at the effective compact
width. Its collapsed affordance was also a pointer-only container.

## Decision

1. View owns three standard native commands:
   - **Zoom In** — `Command+=`;
   - **Zoom Out** — `Command+-`; and
   - **Actual Size** — `Command+0`.
2. The shell applies zoom through Tauri's WebView API rather than CSS mutation.
   Ten discrete factors from 50 to 300 percent include exact 100 and 200 percent
   states. Actual Size always returns to 100 percent.
3. Zoom state is process-local. It does not silently persist a magnification
   choice across operators or profiles.
4. When the effective layout crosses the existing 800px compact boundary,
   Review collapses the fixed keyboard reference before it can cover the
   decision surface.
5. The collapsed reference is a named native HTML button, remains visible as
   **? keys**, participates in keyboard focus, and reopens the complete current
   key grammar. Leaving compact mode does not override the operator's open or
   closed choice.
6. Exact-factor instrumentation is emitted only under the existing validated
   `FILMROOM_NATIVE_TEST_ROOT` boundary. It proves the packaged shell applied a
   command and factor; it does not claim visual comprehension or VoiceOver.

## Evidence

- Rust unit tests prove four Zoom In steps reach exactly 200 percent, stepping
  back leaves it, and both ends of the factor table are bounded.
- Runtime-path/source contracts require all three commands, standard
  accelerators, the WebView `set_zoom` call, scoped native receipt, responsive
  auto-collapse, and keyboard-operable reopen button.
- The exact release-stage accessibility pass at a 720×450 effective viewport
  reports zero horizontal overflow, an initially collapsed reference, and a
  named `BUTTON` reopen control.
- A fresh packaged native encounter invoked View → Zoom In four times. The
  scoped receipt recorded `zoom_factor: 2.00` and `zoom_percent: 200` at an
  observed 1248×1007 logical window and 2× display scale.
- At actual 200 percent, first-run setup reflowed to one column; the synthetic
  lesson opened Review; the reference became the visible **? keys** button
  rather than an overlay; and the editorial controls remained in the macOS
  accessibility tree.

## Remaining gates

This decision closes the missing actual packaged content-zoom affordance and
the observed 200 percent overlay defect. It does not close VoiceOver, high
contrast perception, founder real-event completion, cold second-operator
comprehension, Developer ID signing, notarization, DMG/Gatekeeper, or support.

`blueprint-native.yml`, Blueprint receipts, the active Blueprint observation
branch, and `main` are not changed or relabeled by this decision.

## Rollback

Revert this decision with the View-menu commands, zoom state and scoped
instrumentation, compact keyboard-reference behavior, focused tests, native
visual/receipt evidence, and audit updates. Preserve all prior product,
founder, visual, launch, and Blueprint evidence histories.
