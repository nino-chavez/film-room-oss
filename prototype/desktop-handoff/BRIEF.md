# Desktop Handoff redesign brief

Status: working brief for a bounded prototype. The operator asked to proceed
to the next screen and defer review until the end. Production Handoff is
unchanged, and no Desktop Handoff composition is approved.

Authority:

- [`../../docs/product-baseline.md`](../../docs/product-baseline.md);
- Decision
  [`0033`](../../decisions/0033-shared-event-scope-and-output-ownership.md);
- [`../../docs/design-system/interaction-contract.md`](../../docs/design-system/interaction-contract.md);
- the clip-map contract implemented by
  [`../../pipeline/export_clipmap.py`](../../pipeline/export_clipmap.py);
- the current workbench implementation in
  [`../../pipeline/workbench.py`](../../pipeline/workbench.py); and
- the current production Handoff encounter as capability evidence, not the
  design foundation.

## Job

Package the current event's saved Review decisions, trims, corrections,
confirmed organization, and source media for continued manual editing. The
operator must first choose whether that work stays on the same Mac or travels
to another editor, inspect the exact package, then explicitly build or recover
it.

Within five seconds, the operator should know:

1. which event is being handed off;
2. whether the package is local-reference or portable;
3. which media and decision records it contains;
4. what is copied, what is referenced, and where it will go;
5. which organization is operator-confirmed;
6. what the primary action will do; and
7. what remains usable if the build is interrupted.

## Primary encounter

Desktop Handoff is one package-preparation task:

```text
Choose where editing continues → inspect exact package
→ adjust organization → build or copy → recover → reveal package
```

It is not a second Review pass, a grid for browsing every source, or a
dashboard of unrelated exports.

## Target is the first material choice

### Continue on this Mac

- Build a lightweight reference package.
- Media entries point to the recorded source files.
- Source media is not copied.
- The package remains usable only while those source paths are mounted and
  available.
- This is appropriate for the operator continuing in Premiere, Resolve, Final
  Cut, or another local editor.

### Another editor

- Build a portable package in a chosen local folder or attached drive.
- Copy the included media once and verify the copy.
- Keep the decision map, edit plan, organization, and README beside the media.
- Nothing uploads, sends, or grants recipient access automatically.

The current production label “external editing desk” is not sufficient when
the underlying package contains local symlinks. Reference and portable
packages have different storage, failure, and recipient consequences and
therefore cannot be one hidden mode.

## Exact package

One selected package contains:

```text
Jalapeno-Open-2026-editor-handoff/
  Media/                              116 Keep + Highlight sources
  Selections/
    Highlights/                      12 operator-marked Highlights
    By match/                        saved match organization
    Confirmed tags/                  operator-confirmed tags only
  jpo-clip-map-v1.2.csv              138 reviewed decision records
  jpo-edit-plan-v1.2.json            structured decisions, trims, windows
  README.txt                         package mode and source consequences
```

Media membership and decision-map membership are deliberately different:

- **Media** contains the 104 Keeps and 12 Highlights.
- **Decision maps** contain all 138 reviewed rows, including 22 Reject records,
  so another tool does not need to repeat the Review pass.
- Reject records never add rejected media to the package.
- Undecided clips are excluded from both until the operator reviews them.

The package may reorganize the same included media without duplicating media
bytes. The local mode can use references. The portable mode copies each media
file once and expresses selections as package organization or maps.

## Grouping and analysis boundary

- Highlights come from the operator's saved Highlight decisions.
- Match organization comes from saved operator match marks.
- Confirmed-tag organization comes only from operator-confirmed tags.
- Detector-only folders such as `rally-detected` are not included by default
  and are not represented as editor truth.
- The operator may omit an organizational view without removing its media,
  changing Review decisions, or rewriting the clip map.

## Interchange honesty

- The CSV and JSON contracts are named and versioned.
- The JSON edit plan carries structured decisions, rationale, trims,
  corrections, measured windows, capture facts, confirmed teams, rights, and
  approved-copy state where recorded.
- No FCPXML, EDL, Premiere project, Resolve project, or assembled timeline is
  claimed until a real renderer exists and is validated by an editor.
- “Open in editor” is not a package promise. Handoff reveals an organized
  package that the operator or editor imports deliberately.

## No work on entry

Opening Handoff never starts a folder build, copy, export, or repair. Entering
the screen is read-only. A stale package remains usable and visibly stale
until the operator explicitly builds an updated package.

This supersedes the current behavior that may start a workbench rebuild merely
because the operator entered Handoff.

## Durable states

### Ready

- Exact package contents, target, destination, storage consequence, and
  source availability precede the primary action.
- The primary label names references versus copied media.

### Review incomplete

- Undecided clips and counts are explicit.
- The operator may build the currently reviewed package or return to Review.

### Stale

- The existing package remains usable.
- Newer Review decisions are named.
- Building an update creates staged replacement work rather than first
  destroying the last usable package.

### Building or copying

- The current file, completed count, destination, and verification state stay
  visible.
- Closing the window does not erase the durable job or completed verified
  work.
- Cancellation does not claim to remove already copied files.

### Failed

- The exact unavailable or failed file is named.
- Completed verified media, the previous usable package, Review decisions,
  and source files are preserved.
- Retry creates new recorded work from safe inputs.

### Complete

- Promote the exact folder, mode, counts, size or reference consequence, and
  completed time.
- **Reveal package in Finder** becomes primary.
- Building another package remains secondary.

## Interaction

- Standard Tab, Shift-Tab, Enter, Escape, copy, paste, and undo behavior remain
  conventional.
- Up and Down move through package targets while that region owns focus.
- Arrow keys move through package contents.
- Space previews the selected media group without changing Review decisions.
- Command-Return or Control-Return activates the current package action when
  an editable field does not own the keystroke.
- `?` opens the complete Handoff keyboard reference.
- Focus moves to durable progress, recovery, or the resulting package action
  after the operator acts.

## Visual and responsive constraints

- Calm native workspace, one restrained accent, no hero, dashboard, badge
  collection, decorative status colors, or control-room theater.
- The exact package receives the largest useful region.
- Target choice and build settings remain bounded; neither stretches merely
  because the window is wide.
- At 800×600, targets become a compact horizontal rail and settings follow the
  package contents.
- At a 720×450 effective viewport for 200 percent zoom, event, target,
  package membership, consequence, recovery, and primary action remain
  reachable without page-level horizontal overflow.

## Prototype acceptance

The prototype must demonstrate:

1. same-Mac reference and portable-copy targets;
2. exact media versus decision-map membership;
3. operator-confirmed grouping without detector hints;
4. package-item navigation and media preview;
5. incomplete Review;
6. stale existing package;
7. active copy or build;
8. named-file recoverable failure;
9. completion into a recorded local package;
10. no automatic action on entry;
11. keyboard navigation and primary action;
12. 1440×900, 800×600, and 200 percent reflow; and
13. explicit source, copy, local, upload, and recipient boundaries.

Synthetic checks may challenge containment and state transitions. Operator
review is intentionally deferred and remains the only approval gate.
