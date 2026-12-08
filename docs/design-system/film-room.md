# Film Room design-system reference

Status: v0.2. The visual foundation is release-normative and source-complete;
dynamic and signed-package machine evidence passes; assistive, clean-install,
and cold-human evidence remains explicit in `look-and-feel-closure.md`, the
component catalog, and the visual manifest.

## Product and reader

Film Room is an event-footage operations tool for a solo sports-media operator.
Its interface should feel like a calm local workstation: dense enough for a long
review session, explicit enough for event-day pressure, and restrained enough
that footage and decisions remain dominant.

Every surface must make five things locally understandable: where the operator
is, the job at hand, the next action, what that action changes, and how to recover.
Internal pipeline names, experiment codes, founder paths, and model vocabulary
are not interface language.

## Foundation tokens

The canonical palette is the generated D-series “Cutting Room” scheme in
`packages/design-tokens/css/desktop.css`, sourced from
`packages/design-tokens/tokens.json`. Production pages load `/ui.css`; the
release staging step carries the exact generated desktop token file with the
pipeline so source, staged-browser, and packaged-app runs share one scheme.
Pages may alias `--surface` to `--panel` and `--raised` to `--panel2`, but must
not embed a second palette.

| Role | Canonical token | Use |
|---|---|---|
| Canvas | `--bg` | App background and anchored shell areas |
| Surface | `--surface` / local `--panel` | Cards, steps, drawers, document callouts |
| Raised/input | `--raised` / local `--panel2` | Fields, secondary controls, nested surfaces |
| Divider | `--line` | Boundaries; never the only status cue |
| Primary text | `--text` | Labels, values, headings |
| Secondary text | `--dim` | Descriptions and metadata, not critical errors |
| Focus/action | `--accent` | Focus ring, active navigation, links |
| Highlight | `--pick` | Highlight decision and success with text reinforcement |
| Keep | `--keep` | Keep decision with explicit selected text |
| Warning | `--story` | Pending, recoverable warning, story signal |
| Failure/reject | `--reject` | Failure and Reject with explicit labels |

The shared component layer exposes the five-step operational `--fs-*` type
scale, a separate three-step `--fs-doc-*` reading scale, `--sp-*` spacing
rhythm, native UI/mono stacks, layout widths, a control-height floor, and named
radius/surface/focus tokens. Production pages do not declare raw colors or
numeric font sizes. Numbers that must scan in columns use tabular figures.

## Layout and density

- Primary window: 1440×900. Supported minimum: 800×600.
- Main working surfaces may expand to 1600px; setup is capped at 1120px and
  long-form Help and Release Information at 780px.
- Primary work belongs in the main scroll container. The Activity strip may be
  anchored, but it must not obscure the last reachable control.
- At 800px wide, a single-column task is preferred over squeezed parallel panels.
- Use an 8px-derived rhythm: 4px for tight metadata, 8–10px inside control groups,
  14–20px between related blocks, and 28px at page boundaries.
- The semantic spacing scale is 4/8/12/16/24px. Existing 6/10/14/18/20/28px
  values are local optical/container geometry, not additional reusable roles.
- Media keeps its source ratio; letterboxing is preferable to crop ambiguity.

## Visual hierarchy

1. Surface/job name and current scope.
2. One primary action, or an intentional two-way first-run fork.
3. Consequence and progress in plain language.
4. Supporting metadata and advanced detail on demand.

Empty screens are states, not blank versions of populated screens. Hide controls
that cannot be valid yet and provide a short explanation plus the next action.

## Components

- Buttons are native buttons. Links navigate or download. A styled `div` or
  `span` is never the only interaction surface.
- Inputs keep a visible label; placeholders are examples, not instructions.
- Every focusable control uses the 2px accent focus ring with the D-series
  `--focus-off` offset.
- Inline status sits beside the action that caused it and uses `role="status"`
  with an appropriate live region for asynchronous updates.
- Cards express a single clip or task. Selected/decided states use text plus
  border/fill; color alone is insufficient.
- Disabled controls must have a visible prerequisite in the same context.
- Long-running work reports durable state in Activity and the originating card.
- Recoverable failures stay inline. Modal confirmation is reserved for actions
  with serious, difficult-to-reverse consequences.

## Language contract

The public decision vocabulary is exactly **Keep**, **Highlight**, and **Reject**.
`pick` is a backward-compatible database/API value and must never be rendered as
operator copy. Prefer verbs that name the output: “Render highlight reel,” “Open
Ingest,” and “Export clip map.” Avoid “run,” “process,” or “submit” without an
object and consequence.

Film Room must state that footage remains local, no upload or post happens
automatically, and ordinary review does not delete source footage. File deletion,
publishing, and external transfer require specific labels and confirmation.

## Motion and iconography

Motion is functional: progress, expansion, or spatial continuity. It must never
delay a decision and must respect reduced-motion preferences when animation is
introduced. Use text labels for unfamiliar actions; symbols may reinforce but
not replace “Activity,” “Open folder,” “Log,” or decision names.

## Evidence and change control

Any new production component or state updates
`component-state-catalog.md`, the visual manifest, and deterministic checks.
Aesthetic divergence is acceptable only when it improves the current job while
preserving these tokens, interaction rules, and language contract.

The complete foundation/comparable disposition and every remaining evidence or
deliberate-defer boundary are recorded in `look-and-feel-closure.md`.
