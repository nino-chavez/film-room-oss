# Decision 0043 — approve the direct Review board for implementation

Status: accepted by the operator on 2026-07-27. The operator subsequently
approved the fingerprinted production encounter on the same date. This closes
the Desktop Review design and production-encounter gates for the exact
candidates identified here and in the implementation provenance. It does not
certify native-shell behavior, accessibility, distribution, or release
readiness.

## Context

Decision [0042](0042-product-and-desktop-review-rebaseline.md) replaced peer
Grid and Detail modes with one direct, aspect-aware Review board and an
optional Inspect workspace. Several operator encounters then refined Inspect:

- the selected clip became the primary component;
- Nearby became a bounded seven-clip rail;
- Clip Work stopped stretching with the window;
- portrait media became height-led instead of stopping at 500 CSS pixels; and
- trim boundaries moved from masks over the picture into the playback
  timeline.

After inspecting that revision in the live browser prototype, the operator was
asked whether the exact Desktop Review candidate—Review board, Inspect
allocation, and timeline-based I/O markers—was approved for production
implementation. The operator replied, “approved. next”.

## Exact approved candidate

Approval applies to the prototype served at:

```text
/prototype/desktop-review-direct-grid/?review=20260727-timeline-trim-v2
```

The checkout was intentionally dirty, so a repository commit cannot identify
the candidate precisely. These SHA-256 fingerprints do:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-review-direct-grid/index.html` | `7830813b627364af5b48aefdbd30b9c2e35c8c76bdfe23b673da62e4b21b3c00` |
| `prototype/desktop-review-direct-grid/styles.css` | `fd343004d5cc57f61036a6256b87d4fbefa4edd61cd9cbc4f1658c3b4091ee33` |
| `prototype/desktop-review-direct-grid/app.js` | `818dc3dcd4be17c89f921789adbbe152233cea53bc06b2a73122acb3d4df11f8` |
| `prototype/desktop-review-direct-grid/prototype.spec.mjs` | `c66c4eec17dd4c4f57287c772618ff60c0eacbe5ab831ba1cf528ca15eacc053` |

The approval encounter exercised 1440×900, 800×600, a 720×450 effective
viewport for 200 percent zoom, and a tall 1920×1200 window. Eleven prototype
interaction and containment checks passed. Those checks support the
implementation handoff; they are not the operator approval itself.

## Decision

1. Desktop Review has one primary **Review board**. It is not split into peer
   Grid and Detail modes.
2. The Review board is a working surface, not a contact sheet:
   - cards preserve the footage aspect ratio;
   - the selected card can play in place;
   - Keep, Highlight, Reject, and optional rationale remain available there;
   - a saved decision advances to the next undecided clip; and
   - Inspect is visible but optional.
3. **Inspect** is the secondary precision workspace:
   - it stays open while the operator moves between clips;
   - Escape returns to the same card and Review scroll position;
   - portrait media is uncropped and height-led;
   - Nearby is a bounded rail, hidden when the viewport cannot support it;
   - Clip Work stays within a useful reading measure; and
   - no `Clip`, `Nearby`, or `Adjust` focus modes are added.
4. Trim boundaries appear as `I` and `O` markers plus a delivery span in the
   playback timeline. Trim state never masks, dims, or crops the picture.
5. The approved interaction map includes:
   - Review arrows for spatial movement;
   - `Enter` to open Inspect and `Escape` to return;
   - Inspect `Up` / `Down` for previous / next clip;
   - Inspect `Left` / `Right` for frame step;
   - `Space`, `J`, `K`, and `L` for playback and shuttle;
   - `P`, `H`, `X`, `U`, `N`, standard undo, `T`, `I`, `O`, `M`, and `?`
     with the meanings in the implementation contract.
6. Operator rationale remains editable and separate from the read-only
   explanation, **Why this clip is here**.
7. Production implementation is authorized only for Desktop Review and the
   shared persistence, playback, and adjustment behavior it already owns.
   Ingest, Hosted Review, Public Entry, Library, Deliver, Handoff, product
   naming, analysis methodology, packaging, and distribution are unchanged.
8. Stored match-boundary evidence may be preserved and shown as context. This
   decision does not invent new production Capture block or Match mutation
   semantics from the prototype's synthetic grouping data.

## Implementation boundary

The normative handoff is
[`docs/content/desktop-review-implementation-contract.md`](../docs/content/desktop-review-implementation-contract.md).
Implementation must separate reusable behavior in the dirty checkout from
Decision 0040's superseded Grid/Detail composition.

A production candidate still requires source, browser, packaged-window, and
operator evidence. “Implemented” may be claimed only for code and mechanical
checks actually completed. “Approved” in this decision refers only to the
fingerprinted prototype design.

## Implementation status

The fingerprinted production source and exact Tauri release-stage files passed
the bounded source, browser, persistence, responsive, failure, and integration
contracts recorded in
[`docs/provenance/desktop-review-implementation-2026-07-27.md`](../docs/provenance/desktop-review-implementation-2026-07-27.md).
That evidence supports a mechanically implemented production candidate. After
inspecting that production encounter, the operator stated: “the new review
redesign is approved for production. next.” This is the human approval receipt
for the production Review composition and interaction loop. An actual
Tauri-window inspection, accessibility encounter, and release evidence remain
separate; none is implied by this approval. The subsequent audit-only Tauri
inspection recorded in the implementation provenance passed at 100 and 200
percent zoom. That is agent evidence, not a second operator or release
approval.

## Rollback

Before production adoption, revert the new Desktop Review composition and this
authorization while leaving stored events, reviews, rationales, adjustments,
match events, source media, and outputs untouched.

After production adoption, restore the prior Review renderer and key routing
without reversing the append-only `undecided` migration or deleting any
operator history. A rollback must never reopen a version-2 database with code
that cannot interpret Decision 0041's schema.
