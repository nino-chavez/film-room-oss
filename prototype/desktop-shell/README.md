# Desktop shell working candidate

This directory contains a bounded, runnable shell-only candidate. Production
is unchanged, and the candidate is not approved.

The candidate will test shared navigation, scope, utilities, Activity, type,
color, contrast, keyboard behavior, and responsive containment around neutral
placeholder interiors. It will not redesign or approve an interior.

In particular:

- Library, Activity, Settings, and Help remain unapproved working directions;
- Review keeps its approved appearance and is not silently recolored;
- Ingest, Deliver, and Handoff retain their current product dispositions; and
- fixture interactions will remain in memory and reset on reload.

Read [`BRIEF.md`](./BRIEF.md) before implementing or reviewing the candidate.

## Planned review route

The prototype entrypoint is:

```text
/prototype/desktop-shell/
```

It must expose exactly these fixtures:

| Fixture | Required state |
| --- | --- |
| `ingest-draft` | Ingest with `New event · draft` |
| `shared-event` | Review, Deliver, and Handoff sharing `Event One 2026` and preserving fixture changes |
| `library-all-events` | Library with fixed `All events` |
| `contextual-return` | Settings and Help naming and returning to their origin/context |
| `activity-attention` | Activity collapsed, expanded, and textual **Needs attention** over its originating screen |

The intended query form is:

```text
?fixture=ingest-draft
?fixture=shared-event
?fixture=library-all-events
?fixture=contextual-return
?fixture=activity-attention
```

## Keyboard reference

| Command | Destination or behavior |
| --- | --- |
| `Command-1` / `Control-1` | Ingest |
| `Command-2` / `Control-2` | Review |
| `Command-3` / `Control-3` | Deliver |
| `Command-4` / `Control-4` | Handoff |
| `Command-5` / `Control-5` | Library |
| `Command-,` / `Control-,` | Settings |
| `Command-?` / `Control-?` | Help |
| Tab / Shift-Tab | Conventional visible reading order |
| Escape | Close Activity and restore its invoker |

Shortcuts must not fire inside editable controls. Visible labels remain primary,
and native-menu parity remains a later production requirement.

## Visual contract

- Graphite neutral surfaces.
- One restrained amber interaction accent.
- Dark text on the amber accent.
- Named positive, attention, and danger edges or text beside explicit state
  words; no status-colored competing actions.
- Native system UI typography.
- Mono only for keys, times, paths, identifiers, and logs.
- Operational sizes of 11, 13, 15, and 20px.
- Document sizes of 15, 20, and 30px.
- Token-derived 4.5:1 normal-text and 3:1 essential-boundary checks.

Review must remain isolated from shell-level color or type overrides.

## Evidence boundary

When implementation exists, mechanical checks should cover all fixtures,
keyboard routing, editable-control guards, focus restoration, shared-event
state, contrast, and 1440×900, 800×600, and 720×450 containment.

Those checks will be synthetic evidence only. They will not constitute operator
approval, native-shell evidence, accessibility approval, production
authorization, or approval of any placeholder interior.

## Mechanical check

From the repository root:

```text
npx playwright test --config prototype/desktop-shell/playwright.config.mjs
```

The suite checks navigation, shared and fixed scope, contextual return,
keyboard routing and editable-control guards, Activity focus restoration,
text-plus-state behavior, role-derived contrast, and containment at 1440×900,
800×600, and 720×450.
