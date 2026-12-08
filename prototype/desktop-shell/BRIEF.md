# Desktop shell prototype brief

Status: working brief for a bounded shell-only candidate. Production is
unchanged. This candidate does not approve or implement a new shell, and it
does not approve the Desktop Library, Activity, Settings, or Help interiors.

Authority:

- [`../../docs/product-baseline.md`](../../docs/product-baseline.md);
- [`../../docs/provenance/README.md`](../../docs/provenance/README.md);
- Decisions
  [`0033`](../../decisions/0033-shared-event-scope-and-output-ownership.md),
  [`0042`](../../decisions/0042-product-and-desktop-review-rebaseline.md),
  [`0043`](../../decisions/0043-desktop-review-direct-board-implementation.md),
  [`0044`](../../decisions/0044-desktop-ingest-source-preparation.md),
  [`0045`](../../decisions/0045-desktop-deliver-manifest-workspace.md), and
  [`0046`](../../decisions/0046-desktop-handoff-approved-direction.md);
- the
  [interaction contract](../../docs/design-system/interaction-contract.md);
- historical Decision
  [`0036`](../../decisions/0036-studio-graphite-production-adoption.md) as
  evidence of the inherited blue/token system, not as current composition
  authority; and
- the completed shell and color/type audits as evidence of current behavior,
  authority, drift, and unresolved accessibility coverage.

The fingerprinted Desktop Review appearance remains approved authority. The
shell candidate must preserve it rather than silently recolor it. Ingest,
Deliver, and Handoff keep their current dispositions. Library, Activity,
Settings, and Help remain mechanically verified but unapproved working
candidates.

## Question

Can one shared desktop shell make the workflow, current scope, utilities,
Activity, keyboard entry, and visual system coherent before the remaining
screen interiors are reviewed?

This candidate tests only:

- shared application chrome;
- primary navigation and active-destination treatment;
- event, draft, all-events, and contextual-return scope;
- separation of workflow destinations from utilities;
- collapsed and expanded Activity;
- a bounded color and type contract;
- text-plus-edge status semantics;
- keyboard behavior; and
- responsive containment at normal, minimum, and effective 200 percent sizes.

Every interior is a neutral placeholder that names the surface and fixture
state. The candidate does not test or imply approval of Library search,
Activity record detail, Settings fields, Help topics, Review composition,
Ingest preparation, Deliver manifests, or Handoff packages.

## Shell hierarchy

The shell has four persistent layers:

1. **Workflow** — Ingest, Review, Deliver, and Handoff remain one ordered event
   sequence.
2. **Reference** — Library remains visibly separate from the workflow and owns
   the fixed **All events** scope.
3. **Utilities** — Settings and Help remain secondary, labelled utilities.
   Contextual entry names the preserved task and provides a visible return.
4. **Activity** — a compact ambient disclosure, not a workflow destination.
   Expansion overlays or displaces only shell-owned space and retains the
   originating screen beneath it.

Visible labels remain primary. Numbers, position, color, and marks may
reinforce a destination but may not replace its name. Native-menu parity is a
later production contract; this browser candidate tests only the in-window
shell.

## Scope contract

- **Ingest** shows `New event · draft`. It does not fabricate a working event
  before the draft is assigned.
- **Review**, **Deliver**, and **Handoff** share one
  `Event One 2026` event control. A fixture change made in one of these
  destinations remains visible in the other two.
- **Library** shows fixed `All events`. Selecting Library does not mutate the
  shared working event.
- **Settings** and **Help** name the origin or context that opened them and
  expose a visible return to it.
- **Activity** retains and names its originating screen when expanded.

The shell never presents an all-events Review queue, treats Ingest draft as an
existing event, or implies that opening a utility changed workflow data.

## Color system

Use one bounded desktop role set:

- graphite canvas, surface, raised surface, strong divider, primary text, and
  secondary text neutrals;
- one restrained amber interaction accent for active destination, selection,
  primary action, and visible focus;
- dark on-accent text for normal-size controls;
- named positive, attention, and danger status colors used only as edges,
  marks, or text beside explicit state words; and
- media and code backgrounds only where those materials are actually present.

Status color never becomes a filled competing action and never carries meaning
alone. **Ready**, **Needs attention**, **Failed**, **Running**, and other state
words remain visible. Editorial Keep, Highlight, and Reject colors are not
introduced into the shell.

The approved Review interior keeps its own fingerprinted appearance. The shell
must not cascade a global accent, foreground, surface, or type override into
Review. Any later cross-product recoloring requires a separate exact-candidate
operator disposition.

Normal-size text must meet at least 4.5:1 contrast against every permitted
background. Focus and other essential non-text boundaries must meet at least
3:1 against adjacent colors. Contrast checks must derive from the candidate's
actual roles rather than a historical hard-coded palette.

## Type system

- UI: native system stack.
- Mono: keys, time values, paths, identifiers, and logs only.
- Operational roles: 11px metadata, 13px body/control, 15px section or pane
  title, and 20px task or empty-state title.
- Document roles: 15px body, 20px section title, and 30px document title.

Shell chrome and neutral placeholders use only operational roles. A Help
article may later use the document roles inside its interior, but this shell
candidate does not design that article. Weight and position establish
hierarchy before introducing another size.

## Keyboard contract

- `Command-1` / `Control-1`: Ingest.
- `Command-2` / `Control-2`: Review.
- `Command-3` / `Control-3`: Deliver.
- `Command-4` / `Control-4`: Handoff.
- `Command-5` / `Control-5`: Library.
- `Command-,` / `Control-,`: Settings.
- `Command-?` / `Control-?`: Help.
- Tab and Shift-Tab follow conventional visible reading order.
- Escape closes Activity and restores focus to the control that opened it.
- Shell shortcuts never fire from an editable control.

The visible navigation and utility labels remain the authoritative way to
discover these destinations. The browser prototype may display the shortcuts;
it does not claim native menu behavior.

## Exact fixture states

The candidate has exactly five review fixtures:

1. **`ingest-draft`** — Ingest is active with `New event · draft`.
2. **`shared-event`** — Review, Deliver, and Handoff share one
   `Event One 2026` event control and preserve a fixture event change while
   moving among those destinations.
3. **`library-all-events`** — Library is active with fixed `All events`; the
   shared working event remains unchanged.
4. **`contextual-return`** — Settings and Help each name their origin/context
   and provide an explicit return without losing it.
5. **`activity-attention`** — Activity moves between collapsed and expanded
   states and presents textual **Needs attention** over the originating screen.

No fixture writes configuration, changes an event, starts work, edits a Review
decision, or mutates production state. All transitions are in-memory and reset
on reload.

## Responsive contract

- At 1440×900, workflow, scope, utilities, and Activity form a calm, stable
  shell around the neutral interior.
- At 800×600, workflow remains grouped and labelled, Library remains separate,
  and utility labels and the current scope remain reachable without horizontal
  page overflow.
- At a 720×450 effective viewport for 200 percent zoom, the shell may wrap into
  compact rows, but it may not collapse to unexplained icons, hide the current
  destination or scope, or let Activity obscure the only route back.
- The interior owns the remaining scroll region. Shell chrome does not create
  a second ambiguous page scroll.
- Focus remains visible and the last shell control remains reachable at every
  audited size.

## Prototype acceptance

The prototype must demonstrate:

1. all five exact fixtures;
2. the complete keyboard contract and editable-control guards;
3. one active destination with workflow/reference/utility separation;
4. correct scope for draft, shared event, All events, and contextual return;
5. shared-event persistence across Review, Deliver, and Handoff;
6. Activity disclosure, textual attention, Escape close, and focus return;
7. neutral placeholder interiors with no inferred screen approval;
8. preserved Review styling with no global recolor;
9. named type roles with mono restricted to operational data;
10. token-derived text, on-accent, focus, and status contrast checks;
11. text-plus-edge status behavior without color-only meaning; and
12. 1440×900, 800×600, and 720×450 containment.

Synthetic checks may verify state, keyboard, contrast, and containment. They
cannot approve the shell, approve any deferred interior, prove native-menu
parity, establish accessibility quality, or substitute for operator review.
