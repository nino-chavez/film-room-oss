# Claude synthetic native-feel review

Status: accepted as heuristic design input; candidate identity and human feel
remain unverified

Review date: 2026-07-24

Current comparison product revision:
`fe59311e9e3ebb45e050974f6d02411cb326a0b1`

## Evidence boundary

Claude Code performed a second synthetic encounter focused on macOS convention.
It compared a menu dump with Finder on the same Mac, sampled pixels and type
from native-resolution captures, and probed the tags selector, a right-click,
and the native folder panel. It dismissed temporary UI with Escape and reported
that the seeded `EDITOR-002` decision remained unchanged.

The review used scripted interaction rather than a real mouse. It did not cover
hover, trackpad gestures, scroll feel, drag behavior, light mode, VoiceOver, a
clean account, or a cold human. It also did not preserve an exact product SHA.
Because it reports that Command-comma does nothing while exact `fe59311` native
evidence proves that command opens Settings, it cannot be treated as a current
candidate receipt.

## Result worth retaining

The synthetic reviewer described Film Room as an unusually well-behaved Mac
wrapper whose native wins already include:

- a real menu bar, About panel, folder panel, and native select menu;
- SF Pro UI type and SF Mono time values;
- native-looking sliders and numeric steppers;
- a genre-appropriate dark video-workstation surface; and
- working full-screen behavior.

Its remaining issues were browser commands exposed on right-click, web-oriented
reload/zoom labels, app-menu convention gaps, accent paint that differs from
Finder, titlebar and icon concerns, a text-area resize grip, and a plain date
field.

## Finding disposition

| ID | Synthetic finding | Current disposition | Response |
|---|---|---|---|
| CN-001 | No Settings keyboard route. | Contradicted on exact `fe59311`; likely stale candidate state. | Preserve tested **Settings…** Command-comma. |
| CN-002 | Right-click shows browser Back/Reload. | Corroborated by source. | Suppress it outside editable text while preserving normal text-editing context commands. |
| CN-003 | View exposes Reload Command-R and zoom looks like browser zoom. | Partially accepted. Reload placement is a web tell; content zoom is an accessibility feature with exact 200-percent evidence. | Move a renamed, shortcut-free recovery action to Help. Preserve Zoom In/Out/Actual Size and shortcuts. |
| CN-004 | Primary accent differs from Finder blue. | Observed preference, not an accepted defect. | Retain the operator-selected, contrast-validated Cutting Room palette pending human comparison. |
| CN-005 | Close sits in Window; Import and export lack shortcuts. | Partially corroborated. Import is a true Open task; Close placement is conventional debt. Export currently opens Handoff and does not immediately export, so Command-E would overpromise. | Put Close in File. Give Import Command-O and open the native panel. Do not add a misleading export shortcut. |
| CN-006 | Window menu lacks system tiling/window-list items. | Open platform limitation; low task impact. | Do not imitate unavailable system-owned commands with web UI. Revisit with a Tauri/AppKit capability change. |
| CN-007 | Left/dim title and generic icon reduce polish. | Mixed. The titlebar is real platform chrome; icon identity is a separate brand deliverable. | Keep native titlebar. Carry icon design as an open brand gate. |
| CN-008 | Textarea resize grip and plain Shot date look web-like. | Corroborated. | Remove resize grips and use a date input with platform semantics. |
| CN-009 | App feels native overall, but native feel needs real pointer/trackpad validation. | Accepted evidence limit. | Keep human native-feel, VoiceOver, light-mode, and gesture passes open. |

## Human follow-up

Give an uncoached creator the exact rebuilt package. Ask them to import a card
with Command-O and the visible Choose action, right-click app chrome and an
editable field, find Settings, recover with Refresh Film Room only if needed,
and work at normal and 200-percent interface size. Observe rather than teach.
That encounter—not this synthetic comparison—decides whether the remaining
wrapper tells are materially closed.
