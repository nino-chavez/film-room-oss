# Decision 0030 — close corroborated native-macOS leaks

Status: accepted for the isolated native-polish candidate based on exact
evidence parent `3b700c1fe472583df9e9daa8064cfa76e81f1cb2` and product parent
`fe59311e9e3ebb45e050974f6d02411cb326a0b1`.

## Context

A second Claude Code synthetic encounter compared Film Room with Finder menu
structure, sampled rendered colors and type, and probed the tag selector,
right-click behavior, and native folder panel. It described the product as
mostly native and identified several remaining browser-wrapper tells.

The encounter did not record an exact reviewed product revision in its durable
report. Its headline finding that Command-comma does nothing is contradicted by
the exact `fe59311` native observation, where **Settings…** exists in the app
menu and Command-comma opened `/setup`. The report therefore remains heuristic
input, not evidence about the current candidate.

Source inspection still corroborates four bounded findings:

- non-editable right-clicks expose the WebView's Back/Reload menu;
- **Reload** and Command-R ship in View even though reload is only a recovery
  mechanism;
- **Close** sits in Window rather than File, and Import lacks Command-O; and
- review/caption text areas show browser resize grips while Shot date is an
  untyped text field.

## Decision

1. Suppress the browser context menu on non-editable app chrome, media, and
   controls. Preserve the platform editing menu for input, textarea, and
   contenteditable values. Film Room does not invent a clip context menu until
   every exposed command has a tested app action and keyboard equivalent.
2. Retain reload as bounded local recovery, rename it **Refresh Film Room**,
   remove Command-R, and place it after the operating guides in Help. It is no
   longer a normal View action.
3. **Import Camera Card…** uses Command-O and opens the same authorized native
   folder panel as the visible Choose action. A plain-browser development
   surface retains typed-path focus.
4. Put the predefined platform Close item in File and leave Window for native
   window-state commands.
5. Use the platform date-input semantics for Shot date and remove browser
   resize handles from bounded text areas.
6. Preserve **Settings…** and Command-comma; they are already repaired.
7. Preserve native content zoom and its shortcuts. Exact 200-percent
   accessibility evidence outweighs an analogy to timeline zoom in products
   with different scope.
8. Preserve the Cutting Room palette, SF type, and native titlebar. The palette
   is operator-selected and mechanically contrast-validated; the titlebar is
   real system chrome. Neither is replaced from a synthetic screenshot
   preference.
9. App-icon design, VoiceOver, light mode, real mouse/trackpad behavior, and a
   cold human native-feel comparison remain separate human or brand gates.

## Verification

Require source contracts for menu names, accelerators, placement boundary,
targeted context-menu suppression, editable-menu preservation, date semantics,
and resize behavior. Exercise contextmenu cancellation and preservation in a
staged browser, keep the native zoom contract green, format and test the Rust
shell, and build/start/stop the exact unsigned package. Native Command-O and
visual feel remain a fresh packaged-window observation.

## Rollback

Revert this decision and its product/test commit. No stored event, operator
configuration, source media, schema, output, or interchange data changes.
