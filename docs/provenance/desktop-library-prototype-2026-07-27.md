# Desktop Library prototype evidence

Status: mechanically verified working design candidate, 2026-07-27. Operator
review is intentionally deferred. This record is not a design approval,
production implementation authorization, human-comprehension receipt, native
Tauri result, accessibility result, or release-readiness claim.

## Authority and scope

The candidate tests the next screen after Desktop Handoff under:

- the current [product baseline](../product-baseline.md);
- Decision
  [0033](../../decisions/0033-shared-event-scope-and-output-ownership.md),
  which makes Library the persistent **All events** reference workspace and
  requires explicit event activation before Review;
- the [interaction contract](../design-system/interaction-contract.md); and
- the current search, facets, append-only saved selections, missing-media
  preservation, and Review-entry behavior in `pipeline/app.html`.

The operator asked to continue through the next screen and return to review at
the end. Production Library and its data were therefore not changed.

## Current production findings

Read-only repository and exact staged inspection found durable substrate inside
an over-compressed encounter:

- the staged Library contained 486 clips across four events;
- its saved decisions comprised 105 Keep, 58 Highlight, 89 Reject, and 234
  Undecided records;
- All clips, per-event scope, decisions, and append-only saved selections
  already existed in the left rail;
- event, shot date, decision, tag, capture block, lens, unresolved team,
  search, saved-selection application, saved-selection creation, and result
  count occupied one horizontally scrolling control strip;
- result cards used a 145-pixel minimum and a cropped 4:3 poster, which supported
  density but not reliable visual recognition;
- clicking a tile immediately set its event active and entered Review, leaving
  no read-only select/preview step;
- free-text search covered labels, tags, and operator rationale;
- missing media retained the clip, decision state, and navigation, but large
  missing-media sets became a wall of near-identical placeholders; and
- empty and filtered-no-results states already distinguished creation from
  recovery.

These findings preserve the underlying capability. They do not approve its
current composition.

## Candidate direction

The prototype gives Library one repeated loop:

```text
Search or choose scope → narrow with facets → select and preview
→ explicitly open the clip in Review
```

The composition has three bounded regions at wide sizes:

1. **Browse** contains All clips, events, and operator-saved searches.
2. **Results** keeps recognizable cards and the highest-use query controls.
3. **Selected clip** shows an uncropped preview, event, saved decision,
   confirmed tags, operator rationale, media availability, and the explicit
   Review action.

Decision, tag, and date stay in the first row. Media availability, capture
block, lens, and unresolved team status sit behind **More filters**. This
reduces permanent control density without deleting query capability.

Selection, arrow navigation, and Space preview are read-only. **Open in
Review** names the event that will become current. No decision, rationale,
trim, correction, source file, output, or saved working-event value changes
before that action.

Saved searches store the operator's query, event scope, and facets. The
prototype deliberately avoids calling them editorial collections. Missing
media keeps the same metadata and Review route and says that the source
reference—not the editorial record—is unavailable.

The synthetic catalog contains 486 entries with the staged event and decision
totals. It reuses existing local prototype media to exercise density and is not
a claim that every rendered poster is distinct production footage.

## Exact candidate

The checkout was dirty before this work, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the mechanically inspected
prototype:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-library/index.html` | `650486a5baa63d16d881078bad9db4f66ef6b8a5047dddecaf080c99b605fea5` |
| `prototype/desktop-library/styles.css` | `d9ea8e61266626b8a9afc6f179125c227fe4fb235a970b06fdeb3e65263032f6` |
| `prototype/desktop-library/app.js` | `0e942acdf8c7b3e7c32abe0e567c4fde61554800c0f78b4d383148ba37114661` |
| `prototype/desktop-library/BRIEF.md` | `552bde9a1f01a89843020bdd405bb666cb31baaf4373f3d9b3bf22d9f31aef30` |
| `prototype/desktop-library/README.md` | `4e82773fab1ef118f773aec12e210d92e7ad7ba73065a72274636831287713c2` |
| `prototype/desktop-library/playwright.config.mjs` | `be54185623c01f5d4c95f2afddb35bdb106eed8a4878227448ee5e160160a981` |
| `prototype/desktop-library/prototype.spec.mjs` | `8e5eb8f1546399fd431fd0455f1aee533e729cd444a99e3ea30ebef8d62e3be9` |

## Mechanical and visual evidence

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check prototype/desktop-library/app.js` | passed | JavaScript parse integrity |
| `npx playwright test --config prototype/desktop-library/playwright.config.mjs` | 12 passed | Orientation, read-only selection, explicit Review entry, search scope, visible and disclosed facets, saved searches, missing media, empty/no-results recovery, keyboard behavior, and responsive containment |
| `git diff --check -- prototype/desktop-library prototype/DESIGN.md docs/product-baseline.md docs/provenance` | passed | Patch whitespace integrity |

The responsive checks cover 1440×900, 800×600, and a 720×450 effective
viewport for 200 percent zoom. Each reports no page-level horizontal overflow,
keeps search and a result reachable, retains an explicit Review action, and
requires a result poster at least 100 pixels tall.

Agent visual inspection found and rejected an intermediate layout where CSS
grid tracks compressed result posters into narrow filmstrips. The corrected
candidate uses max-content result rows. At 1440×900 it presents four readable
result columns beside an uncropped selected preview. At 800×600 it presents
three result columns beside a smaller preview. The 720×450 compact composition
stacks the selected preview before scrollable results and retains the complete
vertical path.

This is synthetic and agent-observed evidence. It does not establish that an
operator understands, trusts, or prefers the composition.

## Required decisions before implementation

Operator review must decide:

1. whether Library's primary job is correctly limited to finding and reopening
   clips across events;
2. whether result cards are large enough for recognition without becoming a
   second Review board;
3. whether the always-present selected preview earns its width;
4. whether one click should select and preview while **Open in Review** alone
   changes event context;
5. whether **Saved searches** is clearer than the current **Saved selections**
   label without requiring a data migration;
6. whether date belongs in the permanent first row and whether capture block,
   lens, media availability, and unresolved team state are correctly
   secondary;
7. which ordering choices Library needs beyond the current catalog order; and
8. where source-reconnection recovery belongs when media is unavailable.

No production implementation or saved-selection migration should start until
the exact candidate receives an explicit operator disposition and a bounded
implementation contract.
