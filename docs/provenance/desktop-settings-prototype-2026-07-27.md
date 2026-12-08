# Desktop Settings prototype evidence

Status: mechanically verified working design candidate, 2026-07-27. Operator
review is intentionally deferred. This record is not a design approval,
production implementation authorization, real configuration write,
native-picker result, machine-capability result, accessibility result, or
release-readiness claim.

## Authority and scope

The candidate tests the bounded machine-configuration utility under:

- the current [product baseline](../product-baseline.md);
- Decisions
  [0012](../../decisions/0012-first-run-real-footage-entry.md),
  [0014](../../decisions/0014-operator-config-onboarding.md),
  [0015](../../decisions/0015-operator-visible-continuity-and-task-hierarchy.md),
  [0029](../../decisions/0029-editor-discoverability-and-native-settings.md),
  [0033](../../decisions/0033-shared-event-scope-and-output-ownership.md), and
  [0044](../../decisions/0044-desktop-ingest-source-preparation.md);
- the [interaction contract](../design-system/interaction-contract.md); and
- current Settings fields, validation, contextual return, machine checks, and
  native menu behavior as capability evidence rather than composition
  authority.

The operator asked to continue through the next screens and return to review at
the end. Production `pipeline/setup.html`, configuration persistence, and
machine checks were therefore not changed.

## Current production findings

Read-only repository and visual-evidence inspection found:

- Settings currently combines first-run setup, a practice-clip entry,
  required local folders, camera filename patterns, optional verified
  originals, optional delivery marks, and a persistent machine-check rail in
  one long form;
- the current analysis-readiness contract requires a footage archive,
  finished-work folder, and camera filename patterns;
- verified originals is optional except when the operator explicitly chooses
  the removable-media copy path in Add footage;
- the two delivery marks are optional but must be configured together;
- folder and PNG pickers already preserve typed-path fallbacks;
- validation already requires absolute paths and nonrecursive filename
  patterns;
- Settings already accepts contextual return targets and preserves the
  originating workflow state;
- a successful contextual save already needs to focus the return action;
- `Command-,` is the standard native Settings command; and
- backup, restore, and destructive local-data exit belong to Help or a bounded
  Data & recovery surface rather than machine setup.

These findings preserve useful fields and interaction constraints. They do not
approve the current mixed onboarding/settings composition.

## Candidate direction

Settings becomes one bounded **This Mac** workspace with three sections:

1. **Storage & media** — footage archive, finished-work folder, optional
   verified-originals folder, and accepted filename patterns;
2. **Delivery identity** — optional paired transparent PNG roles for outputs
   that explicitly request branding; and
3. **Machine check** — textual local capability and configured-folder checks.

Direct Settings opens Storage & media with existing values visible. First run
configures the required local settings and continues to Add footage; it does
not choose footage or install a practice clip. An Add footage repair opens the
exact required setting while preserving source, transfer choice, and event. A
Deliver repair opens identity while preserving event, output, and manifest.

Saving records future configuration only. It does not inspect, copy, move,
rename, delete, prepare, or generate media; change Review decisions; or alter
existing outputs. Machine check is diagnostic: it does not download tools,
substitute paths, modify configuration, or start durable work.

Validation focuses the first invalid field and retains every entered value. A
save failure retains both the previous settings and the unsaved input. A
picker failure leaves the prior value unchanged and focuses the typed-path
fallback. Successful save focuses the destination-aware return action.

At wide size, a bounded section rail and one editor occupy the useful center
without stretching fields across the display. At 800 pixels, the section rail
becomes horizontal. At a 720×450 effective viewport, the task, current
section, scrollable form, and save action form one vertical path.

Practice entry remains with first-run/Add footage. Output-specific blockers
remain in Deliver. Review, manifests, Activity, Handoff, publication policy,
backup, restore, and destructive data lifecycle do not move into Settings.

## Exact candidate

The checkout was dirty before this work, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the mechanically inspected
prototype:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-settings/BRIEF.md` | `bc2b11868d0851b5f5d54a9526d1f1819047f2eaaaca55d84bd6fd3bccd569ef` |
| `prototype/desktop-settings/README.md` | `37b281b801ebdfc955b3e8a7d98c0120a1689188733b13e58351039a33dc128f` |
| `prototype/desktop-settings/app.js` | `036156d00924be0bfe28d2943446fa4a5de3df237c20230fd09fa77cefca78d7` |
| `prototype/desktop-settings/index.html` | `350cf9fd7156a79367c289fa35866f5a9fe0afd75c4755a78ac688d52471cd29` |
| `prototype/desktop-settings/playwright.config.mjs` | `e7f691a92c19b238e1f1eabb0288cea5290884d65caca9bac224865d3f60b697` |
| `prototype/desktop-settings/prototype.spec.mjs` | `04fd6b58237e925ede589afde861d83d387a85440d3f95ba9baf5e1163d216ce` |
| `prototype/desktop-settings/styles.css` | `203dc2bdb7753742d2ff9a43ec4a02dd1007fc39ab9bb3ed5a4f98991aed8550` |

## Mechanical and visual evidence

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check prototype/desktop-settings/app.js` | passed | JavaScript parse integrity |
| `npx playwright test --config prototype/desktop-settings/playwright.config.mjs` | 14 passed | Direct and contextual orientation, first-run handoff, field contract, paired identity, validation focus, save and picker failure preservation, machine diagnostics, keyboard behavior, and responsive reachability |
| `git diff --check -- prototype/desktop-settings prototype/DESIGN.md docs/product-baseline.md docs/provenance` | passed | Patch whitespace integrity |

The responsive checks cover 1440×900, 800×600, and a 720×450 effective
viewport for 200 percent zoom. Each reports no page-level horizontal overflow
and keeps the current section, contextual return, required validation, and save
action reachable.

Agent visual inspection found a bounded, calm wide workspace with the settings
editor receiving the useful width. At 800×600, sections become a compact
horizontal switcher and the editor owns the remaining scrollable height. At
720×450, task framing and save remain visible while the form scrolls in one
path. This is agent-observed evidence. It does not establish that an operator
understands, trusts, or prefers the composition.

## Required decisions before implementation

Operator review must decide:

1. whether the visible screen should remain named **Settings** while its scope
   is described as **This Mac**;
2. whether first-run save should continue directly to Add footage;
3. whether footage archive remains required now that ordinary local folders
   may be analyzed in place;
4. which Deliver outputs, if any, should request the paired identity;
5. whether Machine check merits a peer section or a lower-use disclosure;
6. whether explicit `Command-S` save is preferable to native-preference
   auto-save;
7. whether a later Tauri build should use a separate native Settings window;
   and
8. whether Help is the durable home for backup, restore, and destructive local
   data controls or should route to a separate Data & recovery surface.

No production Settings implementation should start until the exact candidate
receives an explicit operator disposition and a bounded implementation
contract.
