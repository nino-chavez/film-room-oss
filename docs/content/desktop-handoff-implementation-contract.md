# Desktop Handoff implementation contract

Status: normative production reference. Decision
[0046](../../decisions/0046-desktop-handoff-approved-direction.md) supplies
approved design authority; Decision
[0048](../../decisions/0048-desktop-handoff-production-implementation.md)
supplies bounded implementation authorization. This contract translates the
design into production package, source, versioning, job, recovery, and
editor-validation behavior. It does not approve a candidate or fulfill its
evidence gates.

## Reader and job

This is a reference for the engineer integrating Desktop Handoff. The job is
to package the current event's saved Review work for continued manual editing,
make the package's portability consequence explicit before work begins, build
it without changing sources or editorial decisions, and preserve a usable
prior package when an update fails.

Keep these terms distinct:

- a **Review decision** is the operator's saved Keep, Highlight, Reject, or
  Undecided state;
- a **media membership entry** is a Keep or Highlight clip included for
  continued editing;
- a **decision-map row** is a reviewed Keep, Highlight, or Reject record;
- **organization** is an optional, non-editorial view over included media;
- a **reference package** points to sources that remain on the same Mac;
- a **portable package** contains verified copies of the recorded originals;
- a **package manifest** is the immutable input snapshot bound to one job; and
- a **completed package** is a verified local folder bound to a successful job,
  not merely a folder that happens to exist.

Handoff derives from Review. It does not become another Review pass, a
timeline editor, an automatic edit, a publisher, an uploader, or evidence that
another editor received or opened the package.

## Scope

Implement only:

- the event-scoped Desktop Handoff workspace;
- **Continue on this Mac** and **Another editor** target modes;
- one exact editor package preview;
- Keep and Highlight media membership;
- the complete reviewed decision-map membership;
- optional Highlights, saved-match, and confirmed-tag organization;
- the versioned clip-map CSV, edit-plan JSON, and README;
- native destination selection;
- reference-package construction;
- original-media copy and SHA-256 verification;
- immutable package jobs and completed-package records;
- incomplete, stale, active, interrupted, failed, and complete states;
- retry, cancellation, Reveal, and Activity recovery;
- package-item preview and Handoff keyboard reference; and
- responsive, focus, and accessibility behavior for this task.

Do not redesign Ingest, Review, Deliver, Library, Activity, Settings, Help,
Hosted Review, Public Entry, the retired analysis boundary, distribution, publication,
or storage lifecycle. Do not add review proxies as a handoff medium, a
quality/transcode selector, FCPXML, EDL, a Premiere/Resolve/Final Cut/CapCut
project, an assembled timeline, or an editor-launch promise.

## Information architecture

### Persistent orientation

- Use the shared full-width operational task band beneath the global shell.
  It names **Handoff**, the working event, the immediate instruction, and exact
  Review completeness.
- Keep the shared working event synchronized with Review and Deliver.
- Name the task **Prepare work for an editor**.
- Keep the first material choice visible as **Editing continues**:
  **Continue on this Mac** or **Another editor**.
- Give the exact package the largest useful region. It shows package mode,
  media membership, decision-map membership, organization, map versions, and
  source consequence before the primary action.
- Keep package name, destination, organization exceptions, consequence, and
  the current action in a bounded utility region.
- Use the shell's contextual **Keys** control. Do not add a second Keys action
  to the task band.
- Put **Open Review** beside incomplete or prerequisite-empty Review state,
  not as permanent peer chrome.

Changing the target updates the source consequence, destination requirement,
and action label. It does not start work, change package membership, clear the
package name, or reset organization choices.

### Primary encounter

The production loop is:

```text
Choose where editing continues → inspect exact package
→ adjust organization → build or copy → recover if needed
→ reveal the completed package
```

Entering Handoff, changing events, changing targets, selecting a package item,
previewing media, changing organization, or returning from another screen
performs no build, export, link, copy, repair, Reveal, or editor launch.

### Empty and prerequisite states

- With no current event, state that Handoff begins with saved Review work and
  offer the event/Review recovery already owned by the shell.
- With no latest non-Undecided Review decisions, offer **Open Review** and hide
  package settings and build actions.
- With reviewed rows but no Keep or Highlight media, name the counts and offer
  **Open Review**. Do not present a media package action.
- With some Undecided clips and at least one usable media entry, name the exact
  Undecided count, state that those clips are excluded from media and maps, and
  allow the operator to build the currently reviewed package intentionally.

## Exact package contract

The visible package shape is:

```text
<package-name>--<package-id>/
  Media/
    <recorded source entries>
  Selections/
    Highlights/
      members.csv
    By match/
      Match 01/
        members.csv
      Between matches/
        members.csv
    Confirmed tags/
      <confirmed-tag>/
        members.csv
  <event-slug>-clip-map-v<interchange-version>.csv
  <event-slug>-edit-plan-v<interchange-version>.json
  README.txt
```

An omitted organizational view and an empty group are omitted from the folder
tree. `Media/`, both versioned maps, and `README.txt` are required.

### Membership boundary

1. Take the latest saved `reel` Review state for every clip in the current
   event.
2. Media membership contains Keep and Highlight clips only.
3. Decision-map membership contains the latest Keep, Highlight, and Reject
   rows.
4. Undecided and clips with no Review row are excluded from both memberships.
5. A Reject row never adds rejected media.
6. An organization exception never adds or removes media, changes a Review
   decision, or changes decision-map membership.
7. Counts distinguish clip membership from unique source files. If two clip
   entries reference one recorded original, the UI shows both the clip-entry
   count and the deduplicated file-copy count rather than calling them equal.

For the approved `jpo` evidence, this yields 116 media entries from 104 Keep
plus 12 Highlight decisions and 138 decision-map rows including 22 Reject
rows. Those counts are evidence for that event, not constants.

### Recorded originals, not proxies

Portable Handoff copies the original media recorded by `sources.path` after
normal `resolve_stored_path` resolution. It never substitutes a Review proxy,
thumbnail, rendered clip, graded derivative, or recompressed trim.

Saved trim and correction remain structured instructions in the maps. The
original bytes remain original. Copy each unique recorded source file once
into the central `Media/` directory, even when several clip entries or
organizational groups refer to it.

Preserve a source basename when it is unique. Resolve basename collisions with
a deterministic source-identity directory below `Media/`; do not overwrite or
silently rename one source over another. The job manifest and each
`members.csv` row carry the resulting package-relative media path.

### Versioned decision maps

- Generate the CSV and JSON from the immutable package manifest, not from a
  second live database read during the job.
- Use `export_clipmap.CONTRACT_VERSION` and the existing 25-column CSV contract.
  The CSV version remains in its filename. The edit-plan JSON carries
  `contract_version`.
- Preserve the latest saved decision, operator rationale, trim, operator-marked
  moment where present, correction, confirmed teams and tags, capture facts, rights,
  footage credit, role, and approved-copy state where the substrate records
  them.
- Keep identity fields blank unless operator-authored.
- Keep the direction of truth substrate-to-export. This work adds no import
  path and never writes external editor changes back into Review.
- A contract-version change remains governed by Decision 0009 and its golden
  interchange baseline; Handoff must not fork an unversioned package-only
  variant.

### Non-duplicating organization

Every organization leaf contains a UTF-8 `members.csv` with the fixed columns:

```text
clip_id,media_path
```

`media_path` is a package-relative POSIX-style path into `Media/`. These files
are simple membership references, not a new editor interchange format and not
copies of media. They allow one media entry to appear in Highlights, one match,
and multiple confirmed-tag groups without duplicating bytes.

Highlights derive only from latest saved Highlight decisions.

Confirmed-tag folders derive only from `action_tag` records classified as
operator-confirmed by the production tag boundary. The current
`mine_rationales` provenance qualifies because it deterministically normalizes
the operator's own saved rationale and retains the originating Review row.
Detector provenance, `detector-fires.json`, and `*-detected` names never
qualify. A future explicit confirmation may qualify only after it records
operator provenance. Folder names use validated taxonomy tokens and a
path-safe deterministic normalization; unsafe or unknown values remain in the
versioned maps but do not become paths.

### Authoritative match organization

Match organization uses the append-only `match_boundary` stream recorded by
Review:

1. Read only the latest boundary record for each clip.
2. A latest payload with `on: false` contributes no boundary.
3. A positive match number begins that match at the marked clip, inclusively.
4. Match `0` begins **Between matches**, inclusively.
5. Legacy operator marks with `on: true` and no explicit number use the current
   sequential-number rule; the package builder must share that one helper
   rather than reimplement it.
6. Iterate clips in stable event capture order. Label order is a fallback only
   where capture order is unavailable.
7. Media before the first positive match mark belongs to **Between matches**.
   Media after a positive mark stays in that match until another authoritative
   boundary changes it.
8. If the event has no active operator boundary, omit **By match** rather than
   inventing Match 01.

Only included Keep and Highlight media appears in match membership lists. A
clip belongs to exactly one match or Between-matches group. No detector,
opponent inference, athlete identity, score inference, or time-gap heuristic
creates a match boundary.

### README

`README.txt` records:

- event and package ID;
- completion time;
- reference or portable mode;
- exact package root;
- media-entry and unique-file counts;
- Keep, Highlight, Reject, and excluded-Undecided counts;
- interchange version;
- included and omitted organization;
- whether `Media/` contains symlinks or verified original files;
- the same-Mac mounted-source consequence or portable-copy consequence;
- the fact that selections are relative membership lists, not duplicate media;
- source immutability;
- no timeline/project-file claim;
- no upload, send, editor-open, or recipient-receipt claim; and
- the recovery/rebuild rule.

## Target contracts

### Continue on this Mac

- Default the destination parent to configured `workbench_dest`; a native
  folder chooser may select another writable local parent.
- `Media/` contains symlinks to resolved original source files.
- Symlinks are the only allowed media materialization in this mode. Do not
  silently degrade to hardlinks or copies.
- Resolve and validate every included source before activation. If any source
  is unavailable or a symlink cannot be created, refuse or fail with the named
  source and offer source recovery or **Another editor**. Never label a
  hardlink/copy fallback a reference package.
- The package is usable only on that Mac while every referenced source path
  remains mounted. State this before action and in the README.

### Another editor

- Require a native choice of a writable local folder or attached drive for
  each portable package. Do not silently reuse a prior portable destination.
- Show exact destination, required bytes for not-yet-present unique originals,
  available bytes, media-entry count, unique-file count, and verification
  consequence before activation.
- Copy each unique recorded original once to `Media/`.
- For every file, copy to a dot-prefixed temporary file in the staging package,
  flush it, compute SHA-256 for source and temporary copy, and atomically
  promote it only on a match.
- A size match alone never qualifies as verified.
- The portable package is self-contained only after every required original,
  map, organization list, and README has passed final validation.
- Nothing uploads, sends, grants access, or mounts the package for another
  person automatically.

Both modes reject a destination that is a source path, lies inside a selected
source directory, resolves inside the application bundle, or cannot contain
all package paths safely. Portable mode also rejects insufficient free space
before creating a job row.

## Immutable manifest and package identity

Before activation, derive one package manifest containing:

- `handoff_schema_version`;
- package ID, sanitized display name, target mode, destination parent, exact
  final path, and staging path;
- event identity;
- ordered media clip IDs;
- deduplicated source IDs, recorded paths, resolved paths, basenames, sizes,
  and package-relative media paths;
- latest Review row IDs and decision values;
- adjustment, match-boundary, confirmed-tag, team, role, rights, and approved
  caption revision identities used by the maps;
- included organization options;
- interchange version;
- source and map counts;
- package-builder version; and
- a deterministic manifest digest.

Allocate the collision-free package ID and exact final path before the primary
action so the consequence can name them. Computing this manifest is read-only;
it creates no package folder.

Store the immutable manifest in the supervised job arguments or an equivalent
app-data sidecar whose digest is bound in the job row. The worker reads only
that snapshot. Later Review work changes the next manifest and marks an
existing package stale; it never changes a queued, running, failed, or
completed job.

Staleness is a manifest-digest comparison, not only a latest-decision
timestamp. A decision, trim, correction, confirmed tag, match mark, source
path, organization option, map version, or package mode change can make a
prior package stale.

## Versioned, atomic completion

- Build inside a uniquely named dot-prefixed staging directory located under
  the chosen destination parent, on the same filesystem as the final path.
- Never delete or overwrite a completed package before building its update.
- Finalize maps and README from the snapshot, validate the complete staging
  tree, flush required files, then atomically rename the staging directory to
  the allocated versioned final path.
- Only after that rename succeeds may the job become `done` and the new
  package become the event/mode's current package.
- Preserve every prior completed package on disk and in Activity history.
  Handoff does not automatically delete old editor work.
- A failed, cancelled, partial, or orphaned staging directory never replaces
  the last completed package.
- A path collision at final promotion is a recoverable refusal. Do not merge
  folders or overwrite an unrelated or prior package.

A completed package is promoted in the UI only when a successful job is bound
to the final path and the package's required files, counts, package ID, and
mode agree with the manifest. A stray folder, a `done` row without the folder,
or a folder without matching job provenance is not a completed package.

## Durable work and recovery

Use the existing supervised-job lifecycle. Add separate reference-build and
portable-copy behavior behind one Handoff package job contract; do not keep
the existing visit-triggered `workbench` rebuild.

| State | Required Handoff behavior |
| --- | --- |
| Ready | exact mode, package, destination, counts, organization, source availability, and named primary consequence |
| Review incomplete | exact Undecided count, exclusion consequence, **Open Review**, and intentional reviewed-package action |
| Stale | prior completed package remains Reveal-able; exact changed revision/count is named; update action creates a new version |
| Queued | prevent duplicate activation; retain immutable manifest and exact destination |
| Building references | show completed/total entries and current source; state that no media is copied |
| Copying | show completed verified/total unique files, current filename, bytes where known, destination, and preserved-work consequence |
| Partial or interrupted | name retained verified files and staging work; offer Resume/Retry from the same immutable safe inputs |
| Failed | name the source/file and cause; preserve prior package, verified copies, staging ledger, Review work, and sources |
| Complete | promote **Reveal package in Finder**, exact path, mode, counts, size/reference consequence, and completion time |

The staging directory keeps a machine-readable internal progress ledger while
work is active. For each unique source it records expected identity, package
path, source digest once known, destination digest once known, and verified
state. It is recovery state, not part of the final visible package.

Retry or Resume creates a new auditable job row linked to the prior row. It may
reuse a staged portable file only after verifying it against the current
source digest recorded for the immutable manifest. A same-name or same-size
file without a digest match is recopied. A dot-prefixed partial file is
removed and recopied.

If a source is unavailable before activation, do not create a job row. Name
the source and preserve the configured package. If it disappears after
activation, fail or become partial at that file, preserve already verified
files and the last completed package, and offer:

- reconnect or remount the recorded source and Retry;
- reveal the recorded source parent where available; or
- return to Review/Ingest only when the source record itself needs correction.

Do not substitute a different same-named file. A replacement source requires a
separately authorized source-relink workflow outside this contract.

Closing Handoff or the app does not erase durable work. On restart, the jobs
system marks uncertain work honestly and Handoff reconstructs recovery from
the job manifest, staging ledger, and last completed package. Cancellation
uses the supervised process contract and preserves verified files; the UI must
not claim a file-boundary cancellation unless the worker enforces it.

## Keyboard and focus

| Context | Key | Result |
| --- | --- | --- |
| Target rail | `Up` / `Down` | move between same-Mac and portable targets and select the focused target |
| Package contents | Arrow keys | move through package items |
| Media or Highlights item | `Space` | open or toggle the selected source preview without changing Review |
| Handoff | `Command-Return` / `Control-Return` | activate the current package action outside editable controls |
| Handoff | `?` | open the complete Handoff keyboard reference |
| Dialog or preview | `Escape` | close and restore focus to its invoker |
| All controls | `Tab` / `Shift-Tab` | conventional visible reading order |

Editable fields and native controls own their keystrokes. A preview uses
available proxy media for inspection only; its use does not change which
original is packaged.

After activation, focus the durable job status. After failure, focus the
recovery heading. After completion, focus **Reveal package in Finder**.
Returning from Review, Settings, Activity, or a destination chooser restores
the current event, target, package draft, selected package item, and useful
focus.

Keep, Highlight, Reject, Undecided, rationale, trim, correction, and match-mark
commands remain Review actions and are not advertised as Handoff commands.

## Responsive contract

| Effective viewport | Required composition |
| --- | --- |
| 1440×900 | bounded target rail, largest central exact-package region, bounded settings/action utility |
| 800×600 | compact horizontal target rail; package remains primary; settings follow and remain reachable by vertical scroll |
| 720×450 | horizontal target rail and vertically reflowed package/utility; mode, membership, consequence, recovery, and primary action remain reachable |

No supported state may introduce page-level horizontal overflow. Horizontal
scrolling inside the compact target rail is allowed. Package item selection
never changes the geometry of neighboring items. At 200 percent native zoom,
source consequence, failure recovery, complete keyboard reference, and the
primary action remain reachable.

## Reuse and replacement map

Retain:

- `start=handoff` and shared working-event behavior;
- latest Review, rationale, trim, adjustment, role, rights, capture, match, and
  confirmed-tag substrate;
- `export_clipmap` and its versioned CSV/JSON contract after filtering
  Undecided rows and detector-only asserted tags as required above;
- `resolve_stored_path` and source immutability;
- the supervised jobs table, process-tree cancellation, retry history, logs,
  and Activity;
- the configured `workbench_dest` as the default same-Mac destination parent;
- native folder selection, safe Reveal, zoom, and focus contracts; and
- file-manager-only completion action.

Replace:

- automatic workbench launch when Handoff is entered;
- the three peer actions for clip map, editor folder package, and source
  references;
- detector-derived compilation pools and `*-detected` editor folders;
- destructive delete-and-rebuild of the event workbench;
- hardlink/copy fallback hidden beneath a same-Mac reference claim;
- live-database map generation after a job begins;
- stale detection based only on the newest decision timestamp;
- generic workbench completion without an immutable package manifest; and
- any editor-launch, timeline, project, upload, send, or recipient claim.

The historical workbench and its completed folders are preserved. Migration
does not delete or silently relabel them as packages produced under this
contract.

## First real-editor validation

The first recipient-utility gate is a **portable-package CapCut Desktop
encounter on a second Mac that has no access to the original source paths**.
CapCut is the current documented manual-edit destination for the workflow; the
encounter does not make CapCut project files part of the product contract.

Using one exact completed package, a human editor must:

1. attach or locally copy the portable package without mounting the original
   Film Room sources;
2. import the central `Media/` files into a new CapCut project;
3. use the Highlights and match/tag membership lists to locate representative
   clips without repeating the full Review pass;
4. use the clip-map CSV and edit-plan JSON to recover at least one saved
   decision, rationale, trim, and correction instruction;
5. confirm that Reject rows remain inspectable in the maps while rejected
   media is absent;
6. create and export a short manual sequence without a missing-media relink;
   and
7. record friction, ambiguity, manual remapping, unsupported fields, and time
   spent.

Separately run the current reference consumer against the package CSV and
golden contract, and parse the JSON at its declared version. That mechanical
check does not substitute for the human CapCut encounter. Passing this gate
claims only that the generic folder, CSV, JSON, and README were useful in that
observed workflow; it does not claim native CapCut interchange, general NLE
compatibility, or recipient delivery.

## Required evidence

Before calling the production candidate implemented:

1. exact prototype fingerprints and operator design approval remain recorded;
2. source contracts prove the approved target-first IA and no work on entry;
3. manifest tests prove event scope, latest-decision membership, Reject versus
   media separation, Undecided exclusion, source deduplication, and immutable
   job inputs;
4. map tests preserve the golden CSV/JSON contract (v1.3 since Decision 0070) and exclude
   detector-only organization;
5. match tests cover explicit matches, explicit `0`, pre-first-match footage,
   removed boundaries, no-boundary events, and stable capture order;
6. reference tests prove symlink-only construction, unavailable-source
   refusal, and no hardlink/copy fallback;
7. portable tests prove original selection, destination safety, free-space
   refusal, temporary copy, SHA-256 verification, deduplication, collision
   handling, and unchanged sources;
8. versioning tests prove staging, atomic promotion, stale detection by
   manifest digest, path-collision refusal, and preservation of the prior
   complete package;
9. durable-job tests exercise queued, running, partial, orphaned, failed,
   cancelled, retried, and complete states with preserved verified work and
   history;
10. browser tests exercise both targets, every package item, organization
    exceptions, incomplete Review, stale and failure recovery, keyboard
    navigation, media preview, destination return, and completion Reveal;
11. 1440×900, 800×600, and 720×450 encounters have no page-level horizontal
    overflow and keep consequence, recovery, and primary action reachable;
12. existing Ingest, Review, Deliver, Library, Activity, Settings, Help,
    interchange, jobs, native-picker, safe-Reveal, and package-stage contracts
    remain green;
13. the exact staged and packaged Tauri candidate is inspected separately; and
14. the bounded second-Mac CapCut encounter above is recorded against the exact
    package ID and app revision.

Synthetic, browser, and package checks can establish mechanical conformance.
Only the operator or receiving editor can approve the production composition,
native feel, or editor usefulness.
