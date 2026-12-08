# Desktop shell and visual-system prototype evidence

Status: mechanically verified working design candidate, 2026-07-27. It has no
operator disposition. This record is not a design approval, production
implementation authorization, native Tauri result, accessibility result,
approval of any placeholder screen interior, or release-readiness claim.

## Authority and scope

The candidate responds to the operator's explicit cross-screen questions about
color, typography, global navigation, layout, and common desktop components.
It is bounded by:

- the current [product baseline](../product-baseline.md);
- the [interaction contract](../design-system/interaction-contract.md);
- Decisions
  [0042](../../decisions/0042-product-and-desktop-review-rebaseline.md),
  [0043](../../decisions/0043-desktop-review-direct-board-implementation.md),
  [0044](../../decisions/0044-desktop-ingest-source-preparation.md),
  [0045](../../decisions/0045-desktop-deliver-manifest-workspace.md), and
  [0046](../../decisions/0046-desktop-handoff-approved-direction.md);
- Decision
  [0033](../../decisions/0033-shared-event-scope-and-output-ownership.md)
  for shared working-event ownership; and
- historical Studio Graphite material as evidence of the inherited production
  token and shell system, not as current composition authority.

Library, Activity, Settings, and Help remain unapproved working candidates.
Their interiors are represented only by neutral placeholders. Approved Review,
Ingest, Deliver, and Handoff interior boundaries are not reopened or
recomposed.

Production was not changed.

## Cross-screen findings

The read-only audit found recurring vocabulary but no approved integrated
desktop system:

- the newer prototypes independently repeat an internal titlebar, FR mark,
  section label, scope, task strip, status surface, and local CSS;
- those repetitions are not one shared component or four independent shell
  approvals;
- the approved Review candidate uses a warm graphite palette and one amber
  interaction accent while the other prototypes inherit the historical
  Studio Graphite blue token set;
- current token names overload editorial Highlight, operational attention,
  failure, destructive action, selection, and primary action meanings;
- the inherited white-on-blue and white-on-red combinations do not meet the
  4.5:1 normal-text target at the sizes where they are used;
- the current prototypes each pass responsive containment in isolation, but
  none composes full global navigation plus the Activity strip at the required
  sizes; and
- compact production hides Settings and Help from the in-window navigation
  while depending on the native menu, leaving compact discoverability open.

These findings required an exact shell candidate rather than a silent shared
CSS refactor.

## Candidate direction

The prototype tests one bounded shell hierarchy:

1. **Workflow** — Ingest, Review, Deliver, and Handoff remain the ordered
   event workflow.
2. **Reference** — Library is visibly separate and owns fixed **All events**
   scope.
3. **Utilities** — Settings, Help, and the complete keyboard reference remain
   labelled and secondary.
4. **Activity** — an ambient textual disclosure expands over the originating
   screen and closes with focus restored to its invoker.

Scope behavior is explicit:

- Ingest shows **New event · draft**;
- Review, Deliver, and Handoff share one preserved working-event control;
- Library shows **All events** without changing that event;
- Settings and Help name and return to the preserved origin; and
- Activity expansion leaves the originating screen and context intact.

The visual contract uses graphite neutrals, one amber interaction/focus accent
with dark on-accent text, and separate positive, attention, and danger roles
only beside explicit state words. It adds no shell-level editorial decision
colors. The approved Review interior stays isolated from shell token
inheritance.

The type contract uses the native system UI stack, 11 / 13 / 15 / 20 pixel
operational roles, and 15 / 20 / 30 pixel document roles. Mono is restricted
to keys, time, paths, identifiers, and logs.

The internal layout wraps from one toolbar row to two compact rows while
keeping workflow, Library, current scope, Keys, Settings, Help, and Activity
labelled and keyboard-reachable. It does not draw fake traffic lights or claim
to replace the real macOS title bar and menus.

## Exact candidate

The checkout was dirty before this work, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the mechanically inspected
prototype:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-shell/index.html` | `d4e80ceb8f826204a1cccd57efb04049948655316f35a429a3ff7f39709011f3` |
| `prototype/desktop-shell/styles.css` | `6c1768f0c5f829dde0278ab23e4b5139258b85ad2220d9f797634e88bc8309aa` |
| `prototype/desktop-shell/app.js` | `f6190a42dfa4c319803ed9bff1d4a240e21d9b3024e17f6eb79154b9b7555063` |
| `prototype/desktop-shell/BRIEF.md` | `baa499e6b6e88c33321df8dab4241f51769f5f73b3f9cd4f60fa5b3ceec7f7f6` |
| `prototype/desktop-shell/README.md` | `aa5b8f0d3753ff0f0b0c95182d3104534fa928bee4c43e756b5512eb4b085043` |
| `prototype/desktop-shell/playwright.config.mjs` | `3d397912371f43f369534426bfde41c16d4d9b7edb0462eb684e84f2dbfb5c90` |
| `prototype/desktop-shell/prototype.spec.mjs` | `d6e72b6a813c3c2ce78b5ecab5a7d1e3bd8b0757a3e91302cd55b2a12cd009bf` |

## Mechanical and visual evidence

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check prototype/desktop-shell/app.js` | passed | JavaScript parse integrity |
| `npx playwright test --config prototype/desktop-shell/playwright.config.mjs` | 13 passed | Orientation, workflow/reference separation, shared and fixed scope, contextual return, destination focus, keyboard navigation and editable-control guards, Activity disclosure and focus restoration, text-plus-state behavior, token-derived contrast, and responsive containment |
| `git diff --check -- prototype/desktop-shell` | passed | Patch whitespace integrity |

The responsive checks cover 1440×900, 800×600, and a 720×450 effective
viewport for 200 percent zoom. They report no page-level horizontal overflow
and keep the four workflow destinations, Library, Settings, Help, Activity,
the current scope, and current task reachable.

The contrast check derives colors from the exact rendered candidate. It
requires 4.5:1 for declared normal-text pairs and 3:1 for the accent focus
boundary against each permitted shell surface.

Agent visual inspection at all three required sizes found and corrected:

- a redundant **Scope / Event** label in the wide toolbar;
- unused vertical workspace area at 1440×900;
- an Activity prototype-control state that remained **Expanded** after the
  panel closed; and
- a compact view that hid the explicit **Event** label.

The corrected wide layout gives the neutral interior all remaining work height.
At 800×600 and 720×450 the toolbar becomes two labelled rows, the work region
owns the remaining scroll path, and the Activity strip remains outside that
scroll region. A compact in-app browser encounter also exercised Review,
expanded Activity, and contextual Settings.

This is synthetic and agent-observed evidence. It cannot establish operator
comprehension or preference, native menu parity, native feel, VoiceOver
quality, packaged 200 percent behavior, or accessibility completion.

## Required operator decisions

Operator review must decide:

1. whether four workflow destinations plus separate Library matches the
   product's global navigation;
2. whether Settings, Help, Keys, and Activity have the right prominence and
   placement;
3. whether one shared event control for Review, Deliver, and Handoff is
   sufficiently visible without dominating the current job;
4. whether Ingest draft, Library All events, and contextual utility scopes are
   clear;
5. whether the amber shell accent should become the shared interaction/focus
   accent while the approved Review interior remains unchanged;
6. whether the native system font roles and compact density remain legible for
   sustained use;
7. whether the two-row compact toolbar preserves enough hierarchy at the
   effective 200 percent size;
8. whether the ambient Activity strip and bounded expanded panel match the
   expected interruption level; and
9. whether the compact task strip adds necessary orientation without becoming
   page-like explanatory chrome.

No production shell, token, navigation, Activity, Settings, Help, or screen
implementation should start from this candidate until the operator explicitly
disposes the exact fingerprints and a normative shell implementation contract
records the accepted behavior.
