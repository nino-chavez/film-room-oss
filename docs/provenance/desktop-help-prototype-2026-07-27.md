# Desktop Help prototype evidence

Status: mechanically verified working design candidate, 2026-07-27. Operator
review is intentionally deferred. This record is not a design approval,
production implementation authorization, real download, backup validation,
restore result, local-data deletion result, support interaction, accessibility
result, or release-readiness claim.

## Authority and scope

The candidate tests the bounded Help and Data & recovery utility under:

- the current [product baseline](../product-baseline.md);
- the [interaction contract](../design-system/interaction-contract.md);
- the [component state catalog](../design-system/component-state-catalog.md);
- the current [privacy and data contract](../launch/privacy-and-data.md);
- the current [support policy](../launch/support-policy.md);
- Decisions
  [0018](../../decisions/0018-look-and-feel-closure.md),
  [0021](../../decisions/0021-exact-package-readiness-closure.md), and
  [0023](../../decisions/0023-assisted-beta-launch-kit.md); and
- current Help, lifecycle APIs, exact-package tests, and release documents as
  capability and truthfulness evidence rather than composition authority.

The operator asked to continue through the next screens and return to review at
the end. Production `pipeline/help.html`, lifecycle APIs, local data, and
support documents were therefore not changed.

## Current production findings

Read-only repository, runtime-contract, test, and visual-evidence inspection
found:

- the current Operator guide is one long document that mixes the four-step job,
  analysis explanation, event scope, decision terms, first run, glossary,
  recovery, readable export, backup, restore, destructive exit, keyboard
  reference, and branding prerequisites;
- the same document still teaches superseded Grid / Detail keys, a practice
  clip in Settings, and camera-card-first language;
- Help and Release Information already share a reading-width document grammar;
- the readable JSON export includes database tables and non-secret
  configuration but does not copy source video;
- a restorable backup contains a checksummed SQLite snapshot, non-secret
  configuration when present, and readable JSON;
- backup excludes source footage, brand PNG files, proxies, thumbnails,
  renders, handoff links, and logs;
- restore validates archive size, safe paths, inventory, hashes, JSON, SQLite
  integrity, and required tables before replacement;
- restore creates a pre-restore rollback, blocks while queued or running work
  exists, and requires restart;
- local-data exit requires a finished-work destination outside app data, writes
  and verifies a restorable package first, then removes only known Film
  Room-owned state;
- source footage, archive contents, brand PNG files, finished-work files, and
  the exit package are never exit targets;
- restore and exit both require exact typed confirmations;
- startup diagnostics and job logs can contain private local paths and event
  details and are never sent automatically; and
- the current closed beta truthfully has no dedicated support channel or
  response commitment.

These findings preserve the lifecycle safety substrate and exact beta truth.
They do not approve the current long-document composition.

## Candidate direction

Help becomes one task-first local guide. The operator may search using product
language or choose one of eight tasks:

1. Start & move through Film Room;
2. Review & Inspect controls;
3. Deliver or editor handoff;
4. Find clips across events;
5. Fix interrupted work;
6. Files, privacy & sharing;
7. Compatibility & beta limits; and
8. Data & recovery.

Contextual Help preserves and names the originating event, clip, task, or
workspace and provides a visible return. Reading Help remains read-only. The
Review article uses the approved Decision 0043 key map and does not restore
peer Grid / Detail commands.

Recovery guidance routes durable-work failures to Activity and local tool or
path warnings to Settings before exposing raw logs. It states the actual
closed-beta support boundary and tells the operator to inspect diagnostics
before sharing them and not to send source footage by default.

Data & recovery is a protected topic, not another settings group. Its overview
begins with readable export and restorable backup. Restore and local-data exit
open as separate tasks with different scopes, prerequisites, exact phrases,
active-work blocking, confirmation, failures, success states, and restart
consequences.

Restore distinguishes a validation refusal that confirms current state is
unchanged from an uncertain rollback failure. Local-data exit distinguishes
package verification failure before deletion from successful scoped removal.
Neither task uses a bare single-key shortcut.

At wide size, a bounded topic rail and one reading-width article occupy the
useful center. At 800 pixels, search and horizontally scrollable topics form a
two-row compact header above the article. At a 720×450 effective viewport, the
same structure becomes one scroll path without hiding the contextual return or
protected action.

## Exact candidate

The checkout was dirty before this work, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the mechanically inspected
prototype:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-help/BRIEF.md` | `883df2a095468f4755399450b21cd7d29989475751668611fd12562ced947f8c` |
| `prototype/desktop-help/README.md` | `26204582c9268302c821a4af3f85b89ee1c0e27936029b98bd0d836ce466889e` |
| `prototype/desktop-help/app.js` | `49f25cca693e581701f395362c476c1df0e0c07fc4e81a7b660ff206a66fa531` |
| `prototype/desktop-help/index.html` | `fd70a3b7f0fce8f52a577a004fcade98c4e85cc1acd056755cabee862441504a` |
| `prototype/desktop-help/playwright.config.mjs` | `ffb1b5dd13ee5aeb8f3b3aecafdf5698995cb3b3f1ddf76136944433b9b3b0e1` |
| `prototype/desktop-help/prototype.spec.mjs` | `33e0b8a9c7f60cf8d52bbbaabf584be0d6838fe1e3f811a21264dd4de965fff6` |
| `prototype/desktop-help/styles.css` | `649722472ad24661e126075b35a30103376d6ee1a2fbb5fb0b1884ac2c74f86b` |

## Mechanical and visual evidence

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check prototype/desktop-help/app.js` | passed | JavaScript parse integrity |
| `npx playwright test --config prototype/desktop-help/playwright.config.mjs` | 19 passed | Task orientation, contextual return, search and no-results, exact Review keys, recovery routing, beta/support truth, privacy, export/backup consequences, restore/exit confirmation and focus, active-work blocking, failure/success states, keyboard behavior, and responsive reachability |
| `git diff --check -- prototype/desktop-help prototype/DESIGN.md docs/product-baseline.md docs/provenance` | passed | Patch whitespace integrity |

The responsive checks cover 1440×900, 800×600, and a 720×450 effective
viewport for 200 percent zoom. Each reports no page-level horizontal overflow
and keeps search, current topic, contextual return, protected action, and
confirmation reachable.

Agent visual inspection found a calm wide Help home: the topic rail stays
bounded, the article retains reading width, and Data & recovery is visible
without dominating ordinary questions. The first compact pass was rejected
because Topics, Search, and the horizontal topic strip competed in one row.
The corrected 800- and 720-pixel composition uses full-width Search followed by
one horizontal topic strip and a single article scroll path.

This is agent-observed and synthetic evidence. It does not establish that an
operator can find the right answer, trusts the lifecycle copy, understands the
support boundary, or prefers the composition.

## Required decisions before implementation

Operator review must decide:

1. whether the visible surface should be named **Help**, **Operator guide**, or
   another current product term;
2. whether task-first search should replace the long document as the default;
3. which workspaces require contextual Help and how much exact state the return
   context should name;
4. whether Data & recovery belongs inside Help or should be a separate native
   utility reached from Help;
5. whether readable export and backup belong together in the first protected
   overview;
6. whether typed phrases plus a second confirmation dialog are proportionate
   for restore and exit;
7. whether **Remove Film Room data from this Mac** is clearer than “leave
   safely” or “local-data exit”;
8. whether compatibility and release information remain Help topics or a
   separate exact-build document;
9. whether Help should expose app version and a prepared diagnostic summary;
   and
10. how the product should behave until a real monitored support channel and
    response commitment are designated.

No production Help or lifecycle-composition implementation should start until
the exact candidate receives an explicit operator disposition and a bounded
implementation contract.
