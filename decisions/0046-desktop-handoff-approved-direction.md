# Decision 0046 — approve target-aware Desktop Handoff direction

Status: accepted by the operator on 2026-07-27. This closes the Desktop
Handoff prototype design gate for the exact candidate fingerprinted below. It
does not authorize production implementation or claim a real media copy,
editor import, native-shell encounter, accessibility result, distribution
result, or release readiness.

## Context

Production Handoff exposed Clip map, Editor folder package, and Source
references as peer actions. It also described an external editing desk while
the current workbench could use symlinks to source paths on the same Mac. That
made the package's portability and exact contents difficult to understand
before work began.

The revised prototype made the first material consequence explicit:

- **Continue on this Mac** creates a lightweight package that references
  recorded source paths; or
- **Another editor** copies and verifies included media in a chosen local
  folder or attached drive.

Both targets use one exact editor package rather than asking the operator to
understand separate clip-map, folder, and source-reference actions. After
inspecting that exact candidate in the live browser, the operator stated:
“approved”.

## Exact approved prototype

Approval applies to the prototype served at:

```text
/prototype/desktop-handoff/
```

The checkout was intentionally dirty, so these SHA-256 fingerprints identify
the approved candidate:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-handoff/index.html` | `271f1086ab6c6560e0800d780ee807b7d80e202bddf70700b908edb7d3f128db` |
| `prototype/desktop-handoff/styles.css` | `433ded9b139ee8e0e52299da740f9069e1c203fc920cbd71be7c4a1fa9205d85` |
| `prototype/desktop-handoff/app.js` | `10118b344d5a8df09dc729b5ca5e3262bc6d644766c672666c13555a7caa6ef1` |
| `prototype/desktop-handoff/BRIEF.md` | `678f601d16d4da19a6f53962a77d1c6e9a6a576a12eb21d4bfa0dc9c40d921f0` |
| `prototype/desktop-handoff/README.md` | `0c6c897e260532dc9cf33d4d27e640d0b0aae072e85b4767e94c2be3118b0bbb` |
| `prototype/desktop-handoff/playwright.config.mjs` | `4b31a204be4655fd568a5c0db1a6bd6cb0af3d662e575285336d7a7a711ec00c` |
| `prototype/desktop-handoff/prototype.spec.mjs` | `2a1eda0930c29a2bd7232b9ef91016e5d3b287ec806be3169c4ff0ffab48cec7` |

Twelve synthetic prototype checks passed. They covered orientation,
same-Mac and portable consequences, exact membership, organization
exceptions, analysis boundaries, keyboard preview, incomplete and stale work,
active, failed, and complete states, primary keyboard action, interchange
honesty, and responsive containment. Those checks challenge the candidate;
the operator statement above is the design-approval receipt.

## Decision

1. Desktop Handoff prepares saved Review work for continued manual editing. It
   does not become a timeline editor, automatic edit, publisher, uploader, or
   recipient-delivery surface.
2. Before any work begins, the operator chooses the material target:
   - same-Mac editing uses lightweight source references and names that the
     recorded source folders must stay mounted; or
   - another-machine editing copies included media once to a chosen local
     folder or attached drive and verifies the copy.
3. Entering Handoff performs no build, copy, export, repair, download, upload,
   send, or editor launch.
4. Both targets present one exact package before the primary action:
   - Keep and Highlight media;
   - operator-confirmed organization;
   - a versioned clip-map CSV;
   - a structured edit-plan JSON; and
   - a README naming mode, paths, and consequences.
5. Media membership and decision-map membership remain distinct:
   - 104 Keep plus 12 Highlight decisions produce 116 included media entries
     for the inspected `jpo` event;
   - all 138 reviewed decisions remain in the maps;
   - 22 Reject records add no rejected media; and
   - Undecided clips remain excluded until reviewed.
6. Highlights, saved match organization, and operator-confirmed tags may
   organize the package without changing media membership or Review decisions.
   Detector-only grouping is not authoritative editor organization.
7. The package names incomplete Review, unavailable sources, stale prior
   packages, active work, failures, preserved completed work, and the local
   recovery or reveal action at the point of consequence.
8. The interchange claim is bounded to the documented folders, CSV, JSON, and
   README. This decision does not claim FCPXML, EDL, a Premiere, Resolve, or
   Final Cut project, an assembled editor timeline, or verified usefulness in
   a real editor.

## Implementation boundary

This approval establishes composition and interaction direction only.
Production Handoff remains unchanged during the deferred screen-review
sequence.

Before implementation, write a normative Desktop Handoff implementation
contract that maps the approved package to current workbench, clip-map,
edit-plan, job, copy-verification, path, and recovery behavior. That contract
must resolve:

- whether a portable package copies original media, review proxies, or an
  explicit operator choice;
- how unavailable sources and partial verified copies recover;
- how stale packages are versioned or replaced without destroying prior work;
- which saved match boundaries are authoritative, including between-match
  footage;
- how confirmed-tag organization maps to paths without treating detector
  hints as operator facts; and
- which real editor encounter will validate the folder, CSV, and JSON utility.

Implementation requires a separate explicit operator authorization after the
remaining screen dispositions are reconciled. That authorization is bounded
to Desktop Handoff and the minimum substrate required by the normative
contract; it does not redesign Ingest, Review, Deliver, Library, Activity,
Settings, Help, Hosted Review, Public Entry, analysis methodology,
distribution, publishing, or storage lifecycle.

## Rollback

Because this decision changes no production code, rollback before
implementation means returning Handoff to an open design question while
preserving this exact prototype and operator disposition as historical
evidence.

Any later production rollback must preserve sources, saved Review decisions,
rationale, trims, corrections, confirmed facts, job history, completed
packages, maps, and copied media. It must never present a same-Mac reference
package as portable or claim that an editor, recipient, upload, or send
succeeded without separate evidence.
