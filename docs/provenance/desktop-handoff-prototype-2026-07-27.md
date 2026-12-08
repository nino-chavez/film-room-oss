# Desktop Handoff prototype evidence

Status: mechanically verified and operator-approved design evidence,
2026-07-27. Decision
[0046](../../decisions/0046-desktop-handoff-approved-direction.md) records the
exact design approval. This record is not production implementation
authorization, a real media-copy receipt, native Tauri result, editor-import
result, accessibility result, or release-readiness claim.

## Authority and scope

The candidate tests the next screen after Desktop Deliver under:

- the current [product baseline](../product-baseline.md);
- Decision
  [0033](../../decisions/0033-shared-event-scope-and-output-ownership.md),
  which assigns clip maps, source references, and editor folder packages to
  Handoff;
- the [interaction contract](../design-system/interaction-contract.md);
- the versioned clip-map and edit-plan contract in
  `pipeline/export_clipmap.py`; and
- the current `pipeline/workbench.py` and production Handoff encounter as
  capability evidence.

The operator asked to proceed to the next screen and return to review at the
end. Production Handoff was therefore not changed.

## Operator disposition

The operator inspected the exact fingerprinted candidate in the live browser
and stated “approved” on 2026-07-27. The approval closes the design question
for the target-aware same-Mac/portable split and the unified package shown by
the prototype.

The approval does not establish that production conforms, that any media was
copied or verified, that the CSV or JSON is useful in a real editor, or that
the encounter is accessible, native-feeling, distributable, or release-ready.
Production remains unchanged while the remaining deferred screen candidates
are reviewed.

## Current production findings

Read-only repository and live inspection found useful substrate but an
ambiguous encounter:

- the current page presents Clip map, Editor folder package, and Source
  references as three peer cards, followed by four permanently expanded
  organizational regions;
- entering Handoff may automatically launch a workbench rebuild when saved
  decisions are newer than the folder tree;
- the workbench package uses symlinks where possible, then hardlinks or copied
  files as platform fallbacks;
- the visible copy describes an external editing desk even though symlinks to
  local source paths are not a portable handoff to another machine;
- the CSV is independently current from saved decisions while the folder tree
  can be stale or rebuilding;
- detector fires are merged into workbench compilation pools and distinguished
  only by a `-detected` suffix;
- the implemented CSV and JSON carry reviewed decisions, trims, rationale,
  measured windows, capture facts, confirmed facts, rights, and approved-copy
  state where recorded; and
- no FCPXML, EDL, Premiere project, Resolve project, Final Cut project, or
  assembled editor timeline is currently implemented.

The real `jpo` event supplied these read-only facts:

| Fact | Value |
| --- | --- |
| Reviewed decisions | 138 |
| Keep | 104 |
| Highlight | 12 |
| Reject | 22 |
| Keep + Highlight media | 116 |
| Confirmed action-tag groups | 3 |
| Included confirmed-tag memberships | 63 |
| Saved match-boundary marks | 23 |
| Full source folder | 20 GB |
| Included Keep + Highlight source media | 16.52 GB |

These measurements inform the prototype. They are not copied into production
state.

## Candidate direction

The prototype makes the first material handoff choice explicit:

1. **Continue on this Mac** builds a lightweight reference package and explains
   that recorded source folders must remain mounted.
2. **Another editor** copies each included media file once to a chosen local
   folder or attached drive, verifies the copy, and keeps the maps and
   organization beside it.

Both targets present one exact package before work begins:

```text
Media/                         116 Keep + Highlight entries
Selections/Highlights         12 operator-marked clips
Selections/By match           saved match organization
Selections/Confirmed tags     operator-confirmed tags only
jpo-clip-map-v1.2.csv         138 reviewed decision rows
jpo-edit-plan-v1.2.json       structured edit facts
README.txt                    mode, paths, and consequences
```

The central distinction is explicit:

- media membership is 104 Keep plus 12 Highlight;
- decision maps retain all 138 reviewed rows, including 22 Reject records;
- Reject records never add rejected media;
- Undecided clips are excluded until reviewed;
- omitting package organization never changes media membership or Review
  decisions; and
- detector-only grouping is excluded from authoritative editor organization.

Opening the candidate performs no build, copy, export, repair, download,
upload, send, or editor launch.

## Exact candidate

The checkout was dirty before this work, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the mechanically inspected
prototype:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-handoff/index.html` | `271f1086ab6c6560e0800d780ee807b7d80e202bddf70700b908edb7d3f128db` |
| `prototype/desktop-handoff/styles.css` | `433ded9b139ee8e0e52299da740f9069e1c203fc920cbd71be7c4a1fa9205d85` |
| `prototype/desktop-handoff/app.js` | `10118b344d5a8df09dc729b5ca5e3262bc6d644766c672666c13555a7caa6ef1` |
| `prototype/desktop-handoff/BRIEF.md` | `678f601d16d4da19a6f53962a77d1c6e9a6a576a12eb21d4bfa0dc9c40d921f0` |
| `prototype/desktop-handoff/README.md` | `0c6c897e260532dc9cf33d4d27e640d0b0aae072e85b4767e94c2be3118b0bbb` |
| `prototype/desktop-handoff/playwright.config.mjs` | `4b31a204be4655fd568a5c0db1a6bd6cb0af3d662e575285336d7a7a711ec00c` |
| `prototype/desktop-handoff/prototype.spec.mjs` | `2a1eda0930c29a2bd7232b9ef91016e5d3b287ec806be3169c4ff0ffab48cec7` |

## Mechanical evidence

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check prototype/desktop-handoff/app.js` | passed | JavaScript parse integrity |
| `npx playwright test --config prototype/desktop-handoff/playwright.config.mjs` | 12 passed | Orientation, local/portable consequences, exact membership, organization exceptions, analysis boundary, keyboard preview, incomplete/stale/active/failed/complete states, primary keyboard action, interchange honesty, and responsive containment |
| `git diff --check -- prototype/desktop-handoff prototype/DESIGN.md` | passed | Patch whitespace integrity |

The responsive checks cover 1440×900, 800×600, and a 720×450 effective
viewport for 200 percent zoom. Each reported no page-level horizontal overflow
and kept the current package and primary action reachable.

Agent visual inspection at 1440×900 confirmed a bounded three-column
composition: target choice at left, exact package as the largest central
region, and package settings at right. At 800×600 and the available compact
in-app viewport, targets became a horizontal choice, package contents remained
bounded, and settings plus the primary consequence followed vertically.

This is synthetic and agent-observed evidence. It does not establish that an
operator understands, trusts, or prefers the composition.

## Remaining questions before implementation

The operator disposition resolves the first-choice and unified-package design
questions. A normative implementation contract must still decide:

1. whether portable Handoff carries original media, review proxies, or an
   explicit operator choice;
2. how unavailable sources and partial verified copies recover;
3. how stale-package replacement retains or versions prior packages;
4. how confirmed tags and saved match boundaries map to package paths,
   including between-match footage; and
5. which real editor encounter validates CSV, JSON, and folder utility before
   any timeline-format renderer is considered.

No production implementation should start until the remaining screen
dispositions are reconciled, the bounded implementation contract exists, and
the operator explicitly authorizes that production work.
