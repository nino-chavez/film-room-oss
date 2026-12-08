# Film Room prototype design contract

Status: current Stage 2 entrypoint. Product authority starts at
[`../docs/product-baseline.md`](../docs/product-baseline.md).

The original 2026-07-17 `/mock` contract is preserved in the
[provenance archive](../docs/provenance/archive/stage-2-design-contract-2026-07-17.md).

## Purpose

A Film Room prototype answers one bounded product or interaction question
before production code changes. It is a deliberation surface, not a readiness
receipt or a parallel implementation.

## Required rules

1. **Start from current authority.** Name the product-baseline section and
   active decision the prototype tests.
2. **Bound the surface.** Do not redesign adjacent jobs, navigation, packaging,
   naming, or methodology unless explicitly authorized.
3. **Make footage and the current operator task primary.** Analysis and
   secondary controls recede until their current job requires them.
4. **Use operator language and authority.** Analysis may guide attention; it
   never supplies the editorial decision or rationale.
5. **Demonstrate the full repeated loop.** Include focus, keyboard behavior,
   persistence consequences, failure/recovery, and the next state—not only the
   populated visual.
6. **Exercise supported containment.** Inspect 1440×900, 800×600, and the
   effective viewport created by 200 percent zoom.
7. **Keep evidence honest.** Synthetic checks can challenge or reject a
   candidate. Only the operator can approve comprehension, comfort, or
   editorial usefulness.
8. **Archive superseded candidates.** Move rejected or replaced prototypes
   under `prototype/archive/`, preserve their evidence boundary, and update all
   references.

## Current Desktop Review disposition

The exact candidate in
[`desktop-review-direct-grid/`](desktop-review-direct-grid/). Its direct,
aspect-aware Review board is the approved implementation direction. The prior Inspect
allocation was rejected because Nearby and controls outweighed the selected
clip.

The active revision now keeps portrait media height-led without the prior
500-pixel media ceiling, limits Nearby to a seven-clip rail, caps the utility
stack, and keeps trim markers in the playback timeline rather than over the
footage. It remains bounded without adding focus modes. That exact composition
was approved by the operator and fingerprinted in
[Decision 0043](../decisions/0043-desktop-review-direct-board-implementation.md).
Production implementation is authorized only against that decision and the
[Desktop Review implementation contract](../docs/content/desktop-review-implementation-contract.md).
The prototype remains design evidence; production conformance, native feel,
accessibility, and release readiness require separate evidence.

## Current incremental Vision feedback disposition

The working candidate in
[`desktop-vision-feedback/`](desktop-vision-feedback/) tests whether an
operator can correct analysis during ordinary Inspect work without turning
annotation into a fifth desktop workflow or confusing editorial judgment with
Vision ground truth.

The candidate retains the approved Review/Inspect hierarchy. One restrained
entry beside **Why this clip is here** separates **Order wasn’t useful**
from **Correct what Film Room saw**. The latter opens a focused exact-frame
sheet, saves only a local candidate, and exposes a bounded package review.
Nothing uploads. The package excludes full clips, editorial decisions and
rationales, unrelated media, validation material, and locked-test material.

This candidate is synthetic and unapproved. It does not write a correction,
create a package, alter production Review, authorize transfer, satisfy human
calibration, or weaken the existing training exporter. Production work must
wait for an explicit operator disposition under Decision 0057.

## Current Desktop Ingest disposition

The exact candidate in [`desktop-ingest/`](desktop-ingest/) replaces
camera-card-only entry with one source-general **Add footage** task. It
distinguishes a source batch from an event, uses ordinary local folders in
place, makes verified removable-card copying explicit, promotes active work and
recovery only when needed, and completes into the approved Review loop.

The operator approved that exact composition and Decision
[0044](../decisions/0044-desktop-ingest-source-preparation.md) fingerprints it.
Production implementation is authorized only against that decision and the
[Desktop Ingest implementation contract](../docs/content/desktop-ingest-implementation-contract.md).
The prototype files retain their pre-approval status text unchanged so their
recorded SHA-256 approval fingerprints remain valid. Production conformance,
real-card behavior, native feel, accessibility, and release readiness require
separate evidence.

## Current Desktop Deliver disposition

The exact candidate in [`desktop-deliver/`](desktop-deliver/) reorganizes
Deliver around one selected recipient output: choose the output, inspect its
exact derived manifest, adjust membership only by exception, generate locally,
recover if needed, and reveal the recorded files. It covers Reviewed clips,
Highlight reel, Event report, Caption drafts, and Generated files without
turning them into a page of peer pipeline controls.

The candidate retains manifest-before-generation, saved Review decisions,
source immutability, durable job recovery, and the boundary that nothing
uploads, posts, or sends automatically. Source preparation remains Ingest;
clip maps and editor packages remain Handoff. Drive synchronization, gallery
publication, disk release, platform-policy maintenance, and global Activity
history are intentionally absent from this bounded composition.

The operator approved that exact composition and Decision
[0045](../decisions/0045-desktop-deliver-manifest-workspace.md) fingerprints
all seven candidate files. Production implementation is authorized only
against that decision and the
[Desktop Deliver implementation contract](../docs/content/desktop-deliver-implementation-contract.md).
The prototype files retain their pre-approval status text unchanged so their
recorded SHA-256 approval fingerprints remain valid. Production conformance,
native feel, accessibility, recipient usefulness, distribution, and release
readiness require separate evidence.

## Current Desktop Handoff disposition

The exact candidate in [`desktop-handoff/`](desktop-handoff/) makes one
material handoff choice before any work begins: editing continues on the same
Mac through lightweight source references, or on another machine through a
verified portable media copy. Both modes expose one exact package containing
media, operator-confirmed organization, the versioned clip map, the structured
edit plan, and a README.

The candidate makes media membership distinct from decision-map membership:
Keep and Highlight provide 116 `jpo` media entries, while all 138 reviewed
decisions—including 22 Reject records—remain available to prevent a duplicate
Review pass. Reject records never add rejected media. Detector-only groupings
are excluded from authoritative organization, and entering Handoff performs no
automatic build or copy.

The operator approved that exact composition and Decision
[0046](../decisions/0046-desktop-handoff-approved-direction.md) fingerprints
all seven candidate files. This closes the design gate only. Production
Handoff remains unchanged; a normative implementation contract and explicit
production authorization are still required after the deferred screen
dispositions are reconciled. Real media copying, editor import, native feel,
accessibility, distribution, and release readiness require separate evidence.

## Current Desktop Library disposition

The working candidate in [`desktop-library/`](desktop-library/) tests Library
as a persistent cross-event finder rather than a second Review workspace. It
places search first, keeps events and operator-saved searches as durable scope,
shows only high-use facets in the first row, and uses readable result cards plus
a bounded, uncropped selected-clip preview.

Selecting or previewing a clip is read-only. The working event changes only
through the explicit **Open in Review** action, which names that consequence.
Saved searches store the current query and facets; they are not editorial
collections. Missing media keeps clip identity, event, decision, rationale,
tags, and the Review route.

This candidate is unapproved. Production Library remains unchanged, and no
implementation authorization, human-comprehension claim, or migration of the
existing saved-selection substrate is made. Operator review is intentionally
deferred until the end of the current screen sequence.

## Current Desktop Activity disposition

The working candidate in [`desktop-activity/`](desktop-activity/) tests
Activity as a durable local work ledger with two levels: an ambient strip for
the current active or attention state, and an expanded recent-history
workspace for progress, recovery, and logs. Activity remains outside the
four-step event flow and does not become a second place to launch Ingest,
Deliver, or Handoff work.

Expanded Activity groups **Needs attention**, **Active**, and **Recent
history** records. A selected record names event, operation, state, current
stage or file, progress when recorded, local consequence, and its originating
screen. Failed, partial, and interrupted records name cause, preserved work,
and the operator-owned fix before retry.

Queued cancellation and running-process termination have different
confirmations. Retry creates a new queued record and keeps the earlier attempt
unchanged. Logs disclose on request. The ledger is called **Recent activity**
because the current API returns a bounded newest-first window; production
needs pagination or another explicit route before claiming complete history.

This candidate is unapproved. Production Activity and the durable job runner
remain unchanged. No implementation authorization, supervised-process result,
or human-comprehension claim is made. Operator review is intentionally
deferred until the end of the current screen sequence.

## Current Desktop Settings disposition

The working candidate in [`desktop-settings/`](desktop-settings/) tests
Settings as one bounded **This Mac** configuration workspace rather than a
long mixed onboarding, diagnostics, storage, and identity page. It has three
explicit sections: Storage & media, optional Delivery identity, and Machine
check.

Direct entry shows existing configuration. First run configures required local
settings before continuing to Add footage, without choosing footage or
installing a practice clip. Contextual entry from Add footage or Deliver opens
the exact relevant section, states what source, event, output, or manifest is
preserved, and focuses the return action after a successful save.

Saving does not inspect, move, copy, prepare, or generate media; change Review
decisions; or alter existing outputs. Machine checks remain diagnostic.
Practice entry stays with first-run/Add footage, and backup, restore, and
destructive data lifecycle remain Help or future Data & recovery concerns.

This candidate is unapproved. Production Settings, configuration persistence,
and machine checks remain unchanged. No implementation authorization,
native-picker result, real configuration write, or human-comprehension claim is
made. Operator review is intentionally deferred until the end of the current
screen sequence.

## Current Desktop Help disposition

The working candidate in [`desktop-help/`](desktop-help/) tests Help as a
task-first local guide rather than one long manual that also happens to contain
destructive lifecycle controls. Search and eight operator tasks lead to one
reading-width article. Contextual entry preserves and names the originating
workspace and return.

Ordinary recovery routes durable work to Activity and local tool or path
warnings to Settings. The candidate uses the approved Review / Inspect key map,
states the actual closed-beta support boundary, and tells operators to inspect
diagnostics before sharing them.

Data & recovery is a protected topic. Readable export and restorable backup
precede separate Restore and Remove local data tasks. Those tasks name
different scopes, block active work, require exact phrases and confirmation,
preserve external footage and finished work, and distinguish safe refusal from
uncertain failure.

This candidate is unapproved. Production Help, lifecycle APIs, local data, and
support policy remain unchanged. No implementation authorization, real
download, restore, deletion, support, or human-comprehension claim is made.
Operator review is intentionally deferred until the end of the current screen
sequence.

## Current Desktop shell and visual-system disposition

The working candidate in [`desktop-shell/`](desktop-shell/) tests only the
shared cross-screen frame: four-step workflow navigation, Library as separate
All-events reference, one shared working-event control, labelled utilities,
Activity disclosure and focus return, native system typography, one restrained
amber interaction accent, named operational state colors, and compact
responsive transformation.

Every interior is a neutral placeholder with an explicit non-approval label.
The candidate preserves the approved Review appearance as a bounded interior
and does not infer approval of Library, Activity, Settings, or Help from their
repeated titlebar and token patterns.

This candidate is unapproved. Production shell, tokens, navigation, scope,
Activity, Settings, Help, and native menus remain unchanged. No implementation
authorization, native-feel claim, accessibility result, packaged 200 percent
result, or interior approval is made.

## Exit

A prototype exits this stage only when its exact inspected revision, operator
disposition, unresolved questions, and implementation boundary are recorded in
a decision. Rejection or partial approval is a valid result.
