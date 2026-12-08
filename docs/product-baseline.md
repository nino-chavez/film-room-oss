# Cutting Board product baseline

Status: current product baseline. Desktop Review is implemented and approved
for production use; the Desktop Ingest production encounter remains open; and
the Desktop Deliver prototype is approved and its production candidate is
mechanically verified with the operator encounter still open. The exact
Desktop Handoff design direction is approved under Decision 0046, bounded
implementation is authorized under Decision 0048, and its current candidate
is mechanically exercised with the operator production encounter and
real-editor validation still open.
Desktop Library and the cross-screen desktop shell and visual-system direction
are approved for a real native review candidate under Decision 0047.
Desktop Settings and Help are authorized as native secondary utilities under
Decision 0049 and have a mechanically verified implementation candidate.
Decision 0062 adds an explicit, recoverable completed-event cleanup action to
Settings; Library remains All events for everything the operator retains.
Desktop Activity remains a working prototype awaiting operator review.
Decision 0070 retires local vision analysis and the Cutting Board Vision
program: Review opens in capture order, the operator marks the moment that
posters and the reel key on, the Decision 0058 feedback surfaces are removed,
and the analysis stage leaves the Mac and Windows builds. Decisions 0050–0054,
0056–0058, and 0060–0061 are historical provenance. No Cutting Board-trained
weights exist, and none will be produced. The implementation candidates await
the operator's own encounter before production adoption.
The current macOS DMG is the Cutting
Board notice-repair rebuild from source `b97eec6`: Developer ID signed,
Apple-notarized, and stapled. The current Windows x64 installer is unchanged
from source `ee46629` and still carries the Film Room name; it is structurally
verified and unsigned, and no Windows code has run. Decision 0064 set up these
direct, hash-bound downloads, and Decision 0068 made the page public without
changing its alpha status or adding a support channel. The Windows page copy
identifies its lack of Authenticode signing and its narrower evidence. The
older exact artifacts and decisions remain historical provenance.

Read this before planning, prototyping, or implementing product work. It
reconciles the original operator intent, durable Blueprint constraints, and the
operator steering that followed the first Desktop Review approval.

The operator first approved the fingerprinted direct Review board and Inspect
prototype, then approved the fingerprinted production encounter on 2026-07-27.
That second approval closes the bounded Desktop Review production UI and
interaction gate; it is not a native-shell, accessibility, distribution, or
release-readiness receipt.

## Current goal

Cutting Board is a local-first assistant editor for a solo sports or event video
creator. It should turn owned video footage from a camera card or any chosen local
folder into:

1. every clip in capture order, with review copies and posters;
2. a fast, operator-controlled review session;
3. bounded, nondestructive trims and corrections;
4. organized local media, reels, reports, and editor handoff files; and
5. a reusable record of the operator's decisions and rationale.

Cutting Board reduces repetitive production work without becoming a full nonlinear
editor.

## Operator contract

The operator:

- chooses the event and remains oriented to it;
- sees enough footage to make a human editorial judgment;
- personally marks every clip Keep, Highlight, Reject, or Undecided;
- may record a concise rationale in their own words;
- decides when a clip needs frame-accurate inspection, trim, or correction;
- marks the moment that the reel and poster key on, which also makes the clip a Highlight;
- can repeat the review loop without a pointer after choosing an event; and
- owns the sources, decisions, adjustments, and outputs.

Under Decision 0070 there is no analysis stage: nothing orders the clips but
capture order, and nothing marks the moment but the operator. Cutting Board
does not decide what is good, identify an athlete, coach a player, infer
editorial taste, or publish anything.

## Product boundaries

### Cutting Board includes

- local video-footage ingest from a camera card or chosen folder;
- event-scoped clip review;
- capture ordering and the operator-marked moment;
- operator-authored decisions and rationale;
- bounded grouping that reorganizes the same event-scoped clips;
- playback, shuttle, frame step, trim, and useful corrections or presets;
- local deliverables, reports, and editor handoff; and
- provenance sufficient to explain what the product and operator did.

### Cutting Board does not become

- a coaching, recruiting, athlete-identification, or tactical-analysis tool;
- a hosted owner of the media substrate;
- a still-photo importer, culling tool, RAW developer, or Lightroom replacement;
- an automatic editor or publisher;
- a full timeline editor;
- a dashboard of analysis badges and scores; or
- a generic dark AI SaaS interface.

## Analysis, model, and training boundary

Under Decision [0070](../decisions/0070-retire-local-vision-analysis.md)
Cutting Board has no analysis stage. Review opens in capture order. The
operator marks the moment in Inspect (`A`), which also makes the clip a
Highlight if it is not one; the reel's
slow-motion window and the poster key on it, and before a moment is marked the
poster comes from an early frame of the clip. Historical `apex`, `play_end`,
`post_window`, and feature rows written by the retired analysis remain
readable and are never rewritten.

The Cutting Board Vision program is retired with it. Its records — the private
v2 corpus of 1,008 local frames, the local and hosted 30-frame workspaces, the
hosted calibration campaign with one completed operator seat, and the YOLOX and
Core ML mechanism receipts — are retained as research provenance. No second
reviewer seat is sought, no training will run, and no Cutting Board-trained
weights will be produced. Decisions 0050–0054, 0056–0058, and 0060–0061 are
historical.

Third-party transfer of footage, frames, and annotations remains denied; the
only completed transfer boundary is the historical Decision 0061 30-frame
workspace. Operator-authored text (rationale, captions) is a separate question.
The operator stated on 2026-09-24 that the local-only constraint existed for
speed, not privacy; that statement is recorded here as direction. A hosted
text service in the product needs its own decision naming the data, the
provider chain, purpose, retention, and expiry, and updated privacy copy in
`pipeline/release-info.html` and `pipeline/help.html`, before it ships.

## Desktop Review: current working direction

Desktop Review has one primary repetitive workspace and one optional precision
workspace.

### Review board

Review is the default and persistent place where the operator works directly
through clips.

- Cards are aspect-aware, large enough for judgment, and playable in place.
- Selecting a card preserves its representative poster and every card
  dimension. A decoded video frame appears only after an explicit playback or
  shuttle action; selection emphasis never participates in layout.
- Moving between visible cards preserves the Review pane's scroll position and
  leaves unaffected cards mounted. The pane scrolls only when the destination
  is outside its usable viewport; global shell and task-band geometry do not
  move.
- Keep, Highlight, and Reject remain available without leaving the board.
- Decisions save before the selection advances.
- Review opens and stays in capture order (Decision 0070).
- Optional grouping reorganizes the same clips. It does not create a new pass,
  queue, role, or output collection.
- A one-line operator rationale is optional and stays with the clip.

The board must retain the utility of the original Cutting Board grid: an operator
can review and decide the corpus there, rather than using it only as a contact
sheet for finding a clip.

### Inspect

Inspect remains necessary as a secondary, optional workspace for:

- a larger and more reliable view of the selected clip;
- frame-accurate playback and shuttle;
- trim in and out;
- bounded color or correction controls;
- operator rationale;
- grouping context when it helps the current decision; and
- marking the moment (`A`, which also makes the clip a Highlight), which the reel's slow-motion
  window and the poster key on (Decision 0070).

Inspect stays open while the operator moves between clips and returns to the
same Review position when closed.

Clip movement inside Inspect must be visually and structurally stable: the
shell, workspace columns, media, timeline, transport, and Clip Work do not
shift, and overlapping Nearby items remain mounted. Returning to Review syncs
changed clip state into the existing board without rebuilding its cards,
posters, or representative frames.

Inspect replaces the Review board below the persistent application shell. It
does not cover or reproduce product identity, workflow navigation, event
scope, contextual Keys, Settings, Help, or ambient Activity. A separate
viewer-only fullscreen command may contain the selected media, trim timeline,
and transport; leaving it returns to Inspect.

The selected clip is the primary component in Inspect. A nearby-clip region or
control panel may use otherwise wasted width, but neither may dominate the
media or expand merely because the window is wide. Portrait footage is
height-led and uncropped.

Trim boundaries belong to the playback timeline. Setting `I` or `O` must not
mask, dim, crop, or otherwise obscure the footage being judged.

The complete playback timecode remains visible beside the media controls.
Opening Trim & Color is an explicit disclosure but must preserve the current
Clip Work scroll position. At compact effective viewports, the media viewport,
timeline, timecode, and transport remain visible before Clip Work.

The fingerprinted proportions and responsive transformations in Decision 0043
are approved for implementation. `Clip`, `Nearby`, and `Adjust` focus presets
are not part of the approved design.

### Stable interaction behavior

The following behavior survives the superseded Grid/Detail composition:

- `P`, `H`, and `X` mean Keep, Highlight, and Reject;
- `U` returns the current clip to Undecided;
- `N` selects the next undecided clip;
- standard `Command-Z` or `Control-Z` undoes the latest saved decision;
- `Space`, `J`, `K`, and `L` control playback and shuttle;
- `Left` and `Right` frame-step where frame accuracy is available;
- `I` and `O` set bounded trim points;
- `A` marks the moment while in Inspect and makes the clip a Highlight if it is
  not one, without advancing (Decision 0070);
- `F` toggles the viewer-only fullscreen mode while in Inspect;
- `Enter` opens Inspect, and `Escape` returns to the same Review card;
- Review arrows move spatially, while Inspect `Up` / `Down` change clips and
  `Left` / `Right` frame-step;
- decisions persist before progress or selection advances;
- a failed save leaves the operator on the clip and explains the retry;
- changing clips stops the previous shuttle;
- editable text fields own their keystrokes;
- a complete current keyboard reference is available on request; and
- source footage remains unchanged.

The former peer-view `G` / `D` commands are removed. The complete exact map is
normative in the
[Desktop Review implementation contract](content/desktop-review-implementation-contract.md).

## Desktop Deliver: approved working direction

Desktop Deliver is one manifest-first output-preparation workspace:

```text
Choose output → inspect exact manifest → adjust by exception
→ generate locally → recover if needed → reveal files
```

The five output contexts are Reviewed clips, Highlight reel, Event report,
Caption drafts, and Generated files. Choosing one replaces the central
manifest and bounded settings region. Deliver does not present every renderer,
transfer, publication, storage, policy, and history capability as permanent
peer controls.

Saved Review decisions, trims, corrections, confirmed tags, and event facts
derive each manifest. The operator may exclude a clip from one output without
changing its Review decision; no second editorial pass is introduced. Source
files remain unchanged, and generation never implies upload, publication,
sending, recipient receipt, or delivery.

Incomplete Review remains explicit: Undecided clips are excluded, and the
operator may intentionally generate the currently reviewed manifest or return
to Review. Durable work keeps progress, the current file, completed work,
recovery, and the resulting local artifact at the point of action.

Source preparation remains Ingest. Clip maps, source references, and editor
packages remain Handoff. Global job history remains Activity. The exact
composition, responsive behavior, and keyboard map are governed by Decision
[0045](../decisions/0045-desktop-deliver-manifest-workspace.md) and the
[Desktop Deliver implementation contract](content/desktop-deliver-implementation-contract.md).

## Desktop Handoff: authorized implementation, production approval open

Handoff must package saved Review work for continued manual editing without
repeating Review or misrepresenting local references as a portable external
handoff.

The current working prototype tests one material first choice:

- **Continue on this Mac** creates a lightweight package that references
  recorded source paths; or
- **Another editor** copies and verifies the included media into a chosen local
  folder or attached drive.

Both targets present one exact package containing Keep and Highlight media,
operator-confirmed organization, the versioned clip-map CSV, the structured
edit-plan JSON, and a README. Media membership and decision-map membership are
not collapsed: the `jpo` package contains 116 usable media entries while its
maps retain all 138 reviewed decisions, including 22 Reject records that do
not add rejected media.

Entering Handoff performs no work. Detector-only grouping is excluded from
authoritative editor organization. No timeline, editor project, upload, send,
or recipient receipt is claimed.

The operator approved this exact composition on 2026-07-27. Decision
[0046](../decisions/0046-desktop-handoff-approved-direction.md) fingerprints
the candidate and governs the same-Mac/portable split, unified package,
membership boundary, and honest interchange claims.

Decision
[0048](../decisions/0048-desktop-handoff-production-implementation.md)
separately records bounded implementation authorization under the
[Desktop Handoff implementation contract](content/desktop-handoff-implementation-contract.md).
That authorization is not approval of the resulting production UI, native
feel, accessibility, real-event package, receiving-editor utility,
distribution, or release readiness. The design candidate remains recorded in
the
[Desktop Handoff prototype provenance](provenance/desktop-handoff-prototype-2026-07-27.md);
the mechanically exercised implementation candidate is recorded separately in
the
[Desktop Handoff implementation provenance](provenance/desktop-handoff-implementation-2026-07-28.md).

## Desktop Library: approved for a native review candidate

Library is the persistent **All events** reference workspace for events the
operator retains. Its primary job is to find and reopen clips across events,
not to repeat Review at smaller scale. It does not automatically prune older
events. The explicit, backed-up completed-event cleanup action belongs in
Settings → Data & recovery under Decision 0062.

The current working prototype tests this loop:

```text
Search or choose scope → narrow with facets → select and preview
→ explicitly open the clip in Review
```

Events and operator-saved searches provide durable scope. Decision, confirmed
tag, shot date, media availability, capture block, and lens are query facets;
the lower-use controls disclose only when requested. Saved searches preserve a
named query and facet state. They do not select clips, create output
collections, or convert analysis hints into operator truth.

Selecting a result exposes an uncropped, bounded preview plus event, saved
decision, confirmed tags, and operator rationale. Selection and playback are
read-only. Only **Open in Review** sets that clip's event as the working event,
and the consequence is stated before navigation. Missing media retains the
same clip identity and editorial record.

This direction was approved by the operator on 2026-07-28 for integration into
a real native review candidate. Its exact candidate and evidence are recorded
in Decision
[0047](../decisions/0047-desktop-shell-library-native-review-candidate.md) and
the
[Desktop Library prototype provenance](provenance/desktop-library-prototype-2026-07-27.md).
Production adoption remains open until the operator inspects the exact Tauri
encounter.

## Desktop Activity: working question, not approved

Activity is the global, durable record of local background work. It stays
outside the four-step event flow and complements—not replaces—the current
progress and recovery shown in Ingest, Deliver, and Handoff.

The current working prototype tests two levels:

```text
Ambient strip → expand recent Activity → choose a record
→ inspect consequence → recover or return to its originating screen
```

The strip names active work first, otherwise a textual needs-attention or idle
state. Expanded Activity prioritizes failed, partial, and interrupted work,
then queued/running work and recent done/cancelled history. Each record keeps
event, operation, state, stage or current file, recorded progress, timestamps,
and a route back to the owning surface.

Queued cancellation records that no child process began. Stopping running work
names supervised-process termination and preserved completed work. Retry
creates a new queued record without rewriting the earlier attempt. Raw local
logs disclose only after readable cause, preservation, and recovery copy.
Activity does not launch new work, perform segmentation QA, or acquire
editorial controls.

The existing API returns a bounded newest-first window, so the candidate says
**Recent activity** rather than claiming complete history. Pagination or
another explicit older-history route remains a production requirement.

This direction is a mechanically challenged question, not current composition
authority. Its exact candidate and evidence are recorded in the
[Desktop Activity prototype provenance](provenance/desktop-activity-prototype-2026-07-27.md).
Production Activity and its job runner remain unchanged, and operator review
is intentionally deferred.

## Desktop Settings: authorized native utility

Settings is the bounded machine-configuration surface, not a workflow
dashboard or first-run tutorial. Recurring Settings opens in a separate native
window while the current Cutting Board workspace remains visible and unchanged.
It has four sections:

1. Storage & media for local archive, finished-work, optional verified-copy,
   and filename-pattern configuration;
2. optional Delivery identity for paired transparent PNG roles; and
3. Machine check for textual local tool and configured-folder diagnostics; and
4. Data & recovery for readable export, restorable backup, Restore,
   event-scoped Library cleanup, and scoped removal of Cutting Board-owned local
   state.

Direct Settings shows existing values. First launch is a separate four-step
prerequisite assistant—Start, Footage, Finished work, Ready check—that asks
only for the two required locations and the default-or-edited camera filename
pattern. Optional brand identity, verified-copy storage, and Data & recovery
remain in recurring Settings. The assistant continues to Add footage without
choosing footage itself. Contextual entry from Add footage or Deliver opens the
exact relevant assistant step or Settings section and preserves the source,
transfer choice, event, output, and manifest that caused the repair.

Saving configuration does not inspect, move, copy, rename, prepare, or generate
media; change Review decisions; or modify existing outputs. Machine check does
not download tools, substitute paths, change configuration, or create a
durable job. Practice entry remains with first-run/Add footage.
Output-specific blockers remain in Deliver. Restore, completed-event cleanup,
and local-data removal remain collapsed, explicit, phrase-confirmed actions
governed by the lifecycle APIs. Completed-event cleanup writes a recovery
backup and leaves source footage, finished work, proxies, thumbnails, renders,
handoff links, and logs intact.

The original working prototype remains design history in the
[Desktop Settings prototype provenance](provenance/desktop-settings-prototype-2026-07-27.md).
Decision [0049](../decisions/0049-desktop-settings-help-native-utilities.md)
authorizes the recurring native utility composition; Decision
[0062](../decisions/0062-event-scoped-library-cleanup.md) authorizes the
additional lifecycle action. Its implementation
evidence is recorded in the
[Desktop Settings and Help utility provenance](provenance/desktop-settings-help-native-utilities-2026-07-28.md).
Configuration and lifecycle persistence contracts remain unchanged.

## Desktop Help: authorized native utility

Help is the bounded local answer surface, not a second workflow workspace or a
long manual with destructive actions embedded near ordinary guidance. It opens
in a separate native window while the originating workspace remains visible.

The operator guide uses task-first search and topic navigation for starting,
Review controls, Deliver versus Handoff, Library, interrupted work, privacy,
compatibility, and Data & recovery. Contextual entry names the originating
workspace and opens the relevant topic.

Recovery guidance routes durable work to Activity and machine or path warnings
to Settings. It uses the approved Review / Inspect key map, distinguishes
operator rationale from analysis guidance, and states the current closed-beta
truth: there is no dedicated support channel or response commitment.

Help explains Data & recovery and opens the exact Settings category. The
state-changing controls themselves stay in Settings, where Restore replaces
current library and Settings only after complete validation and a pre-restore
rollback, and removal writes and verifies a restorable package before removing
only known Cutting Board-owned state. Both block active work, require exact phrases
and confirmation, preserve source and finished work, and require restart after
success.

The original working prototype remains design history in the
[Desktop Help prototype provenance](provenance/desktop-help-prototype-2026-07-27.md).
Decision [0049](../decisions/0049-desktop-settings-help-native-utilities.md)
authorizes the native searchable guide composition. Its implementation
evidence is recorded in the
[Desktop Settings and Help utility provenance](provenance/desktop-settings-help-native-utilities-2026-07-28.md).
Lifecycle APIs, local-data ownership, and support policy remain unchanged.

## Desktop shell and visual system: approved for a native review candidate

No current decision authorizes one of the repeated prototype titlebars or the
historical Studio Graphite token set as the global foundation for every
screen. Review's exact approved candidate uses one restrained amber accent,
while the other screen prototypes inherit an older blue interaction system.
The individual responsive checks also do not demonstrate full navigation plus
the ambient Activity strip around one screen.

The shell-only working candidate tests:

- Ingest, Review, Deliver, and Handoff as the ordered event workflow;
- Library as a separate **All events** reference workspace;
- one shared working-event control for Review, Deliver, and Handoff;
- explicit Ingest-draft, Library, and contextual utility scope;
- labelled Keys, Settings, Help, and Activity access;
- Activity disclosure and focus return;
- graphite neutrals, one amber interaction/focus accent, and separate textual
  operational states;
- native system typography with named operational and document roles; and
- the complete composed shell at 1440×900, 800×600, and a 720×450 effective
  viewport for 200 percent zoom.

The operator approved this shell direction on 2026-07-28 as the foundation for
a real native review candidate. The standalone candidate's screen interiors
remain neutral placeholders and do not approve or redesign Activity, Settings,
Help, Review, Ingest, Deliver, or Handoff interiors. Library has its own
separate approval in Decision 0047. Exact fingerprints and bounded evidence
are recorded in the
[Desktop shell prototype provenance](provenance/desktop-shell-prototype-2026-07-27.md).
Production adoption remains open until the operator inspects the exact Tauri
encounter.

## Rebaseline disposition

| Disposition | What it means now |
| --- | --- |
| **Retained** | Local-first ownership, immutable sources, operator-authored editorial decisions, append-only decision history, direct Review-board work, optional Inspect, rationale/analysis separation, bounded edits, keyboard-first repetition, event orientation, one restrained accent, and the stable interaction behavior above. |
| **Superseded** | Desktop Review as peer Grid and Detail modes; Grid as a dense landscape contact sheet; Detail as a wide landscape monitor with portrait footage centered in black gutters; the older Triage/Curate pass model; and the first implementation authorization recorded by Decision 0040. |
| **Approved for production** | The fingerprinted Decision 0043 composition as implemented by the production provenance: direct aspect-aware Review, optional media-first Inspect, bounded Nearby and Clip Work, no focus modes, and timeline-based I/O markers that never cover footage. |
| **Authorized, not production-approved** | Desktop Ingest under Decision 0044, Desktop Deliver under Decision 0045, Desktop Handoff under Decision 0048, and native Settings/Help utilities under Decision 0049. Their exact implementation and evidence boundaries remain separate; no mechanical candidate substitutes for the operator encounter. |
| **Retired by Decision 0070** | Local vision analysis, the suggested order, the Decision 0058 feedback surfaces, and the Cutting Board Vision program (Decisions 0050–0054, 0056–0058, and 0060–0061). Their records remain historical provenance. The operator-marked moment replaces the measured apex for the reel's slow-motion window and the poster. |
| **Unresolved outside this slice** | Production grouping boundaries and mutation labels beyond stored match context; human native-feel and accessibility encounters; broader launch and support terms; and native Windows behavior. Decision 0064, as amended by Decision 0068, authorizes the current public-alpha downloads without changing those separate product questions. |

## Current checkout state

The distribution facts in this baseline were rebaselined on 2026-09-25 by
explicit operator approval.

The current Apple-silicon macOS DMG is Developer ID signed, Apple-notarized,
stapled, and recorded in the
[canonical 2026-08-12 signed receipt](provenance/receipts/macos-signed-notarized-cutting-board-notice-repair-2026-08-12.json).
The [2026-08-12 deploy record](launch/receipts/distribution/2026-08-12-notice-repair-deploy.md)
shows it on the public alpha page alongside the current unsigned Windows x64
installer. Their two source revisions, byte identities, and authenticated plus
public readback are recorded in the
[2026-08-12 publication receipt](provenance/receipts/cutting-board-notice-repair-publication-2026-08-12.json).
That receipt carries the Windows entry forward without re-reading it; the
[2026-08-11 publication receipt](provenance/receipts/cutting-board-artifact-publication-2026-08-11.json)
holds the Windows installer's last full readback.
The Windows artifact has structural-build evidence and no Authenticode
signature; it has not run on Windows. The August 10 and August 11 macOS and
publication receipts, the earlier August 2 signed receipt, and the July test
artifacts remain historical evidence; the register's
[correction note](provenance/README.md#2026-08-10-publication-receipt-and-deploy-record-rewritten-in-place-on-2026-08-11)
explains the two August 10 records rewritten on August 11.
The earlier retained macOS whole-app identity for its exact 2026-07-28 revision
is historical and remains consolidated in the
[Desktop integrated unsigned candidate](provenance/desktop-integrated-unsigned-candidate-2026-07-28.md).
Earlier component and correction records remain authoritative or evidentiary
within their bounded dispositions, findings, and regressions, but their
whole-app fingerprints identify historical candidates.

The current desktop and beta-site rebuild is checkpointed at `8f29e1f`.
Decision 0043's production implementation and tests remain present, along with
the independently useful append-only Undecided migration in Decision 0041.
Superseded Grid/Detail material is retained only behind explicit historical
archive boundaries.

It also contains the fingerprinted Decision 0045 Desktop Deliver prototype,
its implementation contract, and a fingerprinted production candidate. The
prototype is approved design authority and the implementation is mechanically
verified; neither is an operator production-approval receipt for the live
Deliver encounter.

The checkout also contains the fingerprinted, operator-approved Desktop
Handoff design prototype, Decision 0046, its normative implementation contract,
and Decision 0048's bounded production authorization. The current production
candidate has been mechanically exercised through package, supervised-job,
responsive browser, release-stage, and isolated packaged-Tauri checks. That
evidence does not approve the production encounter or prove a representative
real-event package, receiving-editor utility, second-Mac CapCut import,
accessibility, distribution, or release readiness.

The checkout also contains the fingerprinted, operator-approved Desktop
Library and cross-screen shell prototypes plus Decision 0047's bounded
authorization to build a real native review candidate. Production adoption
remains open. The exact implementation has now been staged, bundle-verified,
and opened in an isolated Tauri encounter recorded in
[the native candidate provenance](provenance/desktop-shell-library-native-candidate-2026-07-28.md).
That mechanical encounter does not substitute for the operator's inspection.

The checkout also contains a fingerprinted Desktop Activity working prototype.
It has mechanical and agent-observed visual evidence only. Production
Activity, its job API, and supervised worker behavior remain unchanged.

The checkout also contains the Decision 0049 recurring Settings and Help
utility implementation: two native secondary windows, contextual entry,
shared visual tokens, recurring Settings categories, searchable Help topics,
and lifecycle controls consolidated under Settings → Data & recovery. Its
mechanical and agent-observed visual evidence does not certify comprehensive
accessibility, human native feel, recovery against irreplaceable operator data,
distribution, or release readiness.

Production work must preserve persistence, playback, adjustment, focus, and
migration behavior only where it conforms to the approved implementation
contract. Preservation of an old artifact is not authority to restore its
Grid/Detail IA.

## What Blueprint contributed

Blueprint produced durable governance and evidence discipline:

- start from the operator's stated job and product boundary;
- keep requirements, design rationale, prototypes, decisions, and evidence
  inspectable in the repository;
- use the sequence requirements → UX foundation → click-through prototype →
  operator iteration → implementation;
- keep model or synthetic review separate from human observation and approval;
- preserve rollback, local ownership, source safety, and release evidence;
- distinguish a methodology stage cursor from actual product readiness; and
- require a fresh, exact-candidate encounter when the audience or release
  boundary changes.

Those contributions remain in force.

Blueprint did not select or approve the current Review composition, validate
grouping semantics, or supply a human readiness receipt. The operator approved
the exact Decision 0043 prototype and its fingerprinted production encounter;
native-shell, accessibility, and release receipts remain separate.

## Authority order

When repository artifacts conflict, use this order:

1. current operator direction recorded in this baseline and an accepted,
   newer decision;
2. the original operator intent and current product requirements;
3. active product decisions and interaction contracts;
4. the current bounded prototype as evidence for questions it actually
   demonstrates;
5. historical decisions, prototypes, audits, and feedback as provenance; and
6. generated Blueprint summaries or stage state.

A newer screenshot, agent review, or prototype does not become authority merely
because it is newer. Human approval must be explicit and bounded to the
candidate inspected.

## Implementation gate and next work

The Desktop Review design, implementation, and production-encounter gates are
closed by Decision 0043 and the
[production provenance](provenance/desktop-review-implementation-2026-07-27.md).
The approved implementation remains governed by
[`content/desktop-review-implementation-contract.md`](content/desktop-review-implementation-contract.md).

The exact staged Review has now passed an audit-only native Tauri inspection at
normal and 200 percent zoom. This is native mechanical and agent-observed visual
evidence; it does not certify human native feel, accessibility, distribution,
or release readiness.

The **Desktop Ingest** prototype gate is closed by Decision 0044. Its
source-general **Add footage** task, explicit removable-card transfer choice,
source-batch-to-event model, preparation recovery, and Review handoff are
authorized for production implementation under the
[Desktop Ingest implementation contract](content/desktop-ingest-implementation-contract.md).

The mechanically verified production candidate is recorded in the
[implementation provenance](provenance/desktop-ingest-implementation-2026-07-27.md).
Operator inspection of that exact production encounter remains open. The
operator's subsequent direction to continue authorized bounded Desktop Deliver
work; it did not approve production Ingest.

The **Desktop Deliver** prototype gate is closed by Decision 0045. Its
manifest-first five-output workspace, per-output exceptions, durable recovery,
local artifact history, and Ingest/Handoff ownership boundaries are authorized
for bounded production implementation under the
[Desktop Deliver implementation contract](content/desktop-deliver-implementation-contract.md).

The fingerprinted production candidate and its exact release-stage,
output-integrity, responsive, keyboard, and recovery evidence are recorded in
the
[Desktop Deliver implementation provenance](provenance/desktop-deliver-implementation-2026-07-27.md).
It is mechanically implemented, but production approval remains open until the
operator inspects and disposes that exact encounter. Do not propagate the
Deliver composition into Ingest, Review, Hosted Review, Public Entry, Library,
Handoff, publication, or storage lifecycle.

The **Desktop Handoff** design gate is closed by Decision 0046. Its
same-Mac/portable target split, unified package, exact membership distinction,
operator-confirmed organization boundary, and honest interchange claims are
current design authority.

Bounded production implementation is authorized separately by Decision 0048
under the
[Desktop Handoff implementation contract](content/desktop-handoff-implementation-contract.md).
The mechanically exercised candidate and exact evidence boundary are recorded
in the
[Desktop Handoff implementation provenance](provenance/desktop-handoff-implementation-2026-07-28.md).
The next Handoff gates are operator disposition of this exact packaged-Tauri
encounter and the contract's bounded second-Mac CapCut validation against one
exact package ID and app revision. Neither gate may be replaced by synthetic,
agent, browser, or package checks.

The **Desktop Library** and **Desktop shell and visual-system** prototypes are
approved under Decision 0047 for a bounded real Tauri review candidate. Their
implementation is now staged, bundle-verified, and open for operator review in
an isolated Tauri app. The exact source, release transform, bundle hashes,
mechanical checks, and encounter boundary are recorded in
[the native candidate provenance](provenance/desktop-shell-library-native-candidate-2026-07-28.md).
The first packaged encounter exposed spacing, toolbar alignment, task-header,
and text-wrapping defects. Those defects have been corrected and rebuilt as
[the current shell and Ingest layout revision](provenance/desktop-shell-ingest-layout-revision-2026-07-28.md).
The subsequent Review encounter exposed duplicate global and page-level
identity, event, and keyboard ownership. The redundant Review-local shell was
removed and the task hierarchy consolidated in
[the current Review shell revision](provenance/desktop-review-shell-consolidation-2026-07-28.md).
The following Inspect encounter exposed a remaining full-window modal takeover.
Inspect now replaces only the Review workspace while preserving the global
shell, and an explicit viewer-only fullscreen is separately bounded in
[the current in-shell Inspect revision](provenance/desktop-review-in-shell-inspect-2026-07-28.md).
The operator approved that exact in-shell composition on 2026-07-28. The next
encounter exposed an inconsistent Ingest task header plus Review poster and
card-geometry movement on selection. The bounded corrections and newest exact
candidate are recorded in
[the Ingest and Review visual-stability revision](provenance/desktop-ingest-review-visual-stability-2026-07-28.md).
The operator then clarified that Ingest consistency requires the compact task
header's band, background, and divider to span the full page beneath the global
shell while its inner text grid remains aligned to the bounded preparation
surface. Constraining the entire header to that surface is not the intended
composition.
The following whole-workflow click-through exposed a broader architectural
drift: Ingest, populated Review, Deliver, and Handoff each used a different
header width, role order, density, and copy model. The current correction gives
all four steps one full-width task-band skeleton with the same three positions:
current job and context, immediate instruction, and state or consequence.
Screen-specific content remains different; Review stays denser, while every
band shares the same page gutter and compact height. Redundant Deliver-local
Review and Keys controls were removed because the state banner and global
contextual Keys control already own those actions. At that shell-revision
point, Handoff's interior and implementation boundary remained unchanged and
only the Decision 0047 shared-shell task band was normalized. Decision 0048
now supersedes that historical limitation for the Handoff interior.
Operator disposition of that newest candidate remains open. The rebuilt native
window exposed a populated accessibility tree during this correction pass, but
that bounded observation does not close a comprehensive native accessibility
audit.
The next Review encounter exposed a smaller residual jump while moving
selection: the implementation still rebuilt the whole grid and invoked
document-level reveal behavior even though card dimensions were stable. The
current correction keeps card and poster nodes mounted, updates only the two
selection-dependent cards, and moves only the Review pane when an off-screen
destination must be revealed. Its exact source, regression evidence, bundle
identity, and native encounter boundary are recorded in
[the Review selection and scroll-stability revision](provenance/desktop-review-selection-scroll-stability-2026-07-28.md).
The subsequent Inspect-specific audit found five residual stability defects:
compact viewports hid transport, timecode was clipped, Previous and Next
replaced the Nearby list, Escape rebuilt Review, and opening Trim & Color
scrolled Clip Work. The bounded corrections and current native candidate are
recorded in
[the Inspect interaction-stability revision](provenance/desktop-review-inspect-stability-2026-07-28.md).
Operator disposition of this exact revision remains open.
The assembled Review, Ingest, Deliver, Handoff, shell, and Library bytes before
the Decision 0049 utility correction are bound by the
[integrated unsigned-candidate record](provenance/desktop-integrated-unsigned-candidate-2026-07-28.md).
Decision 0049 and the
[Settings and Help utility implementation record](provenance/desktop-settings-help-native-utilities-2026-07-28.md)
identify the newer utility source and bundle bytes. Review's existing approval
remains intact; Ingest, Deliver, Handoff, and the corrected utility production
encounters remain open; Activity remains unapproved; and accessibility,
real-media/editor, signed distribution, and release gates remain open.
Do not rename or migrate the saved-selection substrate or change source,
decision, adjustment, job, output, or configuration persistence.

The operator approved the fingerprinted
[Desktop Stylebook](provenance/desktop-stylebook-2026-07-28.md) on 2026-07-28
as the interactive documentation reference for this shared visual direction.
That approval does not independently approve Ingest, Deliver, Handoff,
Activity, Settings, or Help interiors and does not close the native,
accessibility, distribution, lifecycle, or release gates.

The **Desktop Activity** working prototype is mechanically verified, with
operator review deferred as requested. Do not implement it, change the jobs
API or supervised worker, or treat its ambient-strip/recent-ledger composition
as product authority until the operator inspects the exact candidate and a
later decision records the disposition.

The **Desktop Settings and Help** utility gate is authorized by Decision 0049.
Recurring Settings and Help open as native secondary windows without duplicate
workflow chrome; first-run setup remains inside Add footage; state-changing
Data & recovery controls live in Settings; and Help remains guidance with a
contextual route to those controls. The exact implementation and mechanical
evidence are recorded in the
[utility provenance](provenance/desktop-settings-help-native-utilities-2026-07-28.md).
Do not change configuration or lifecycle persistence, perform a real restore
or deletion against operator data, or treat mechanical evidence as human
native-feel, accessibility, distribution, or release approval.

The native candidate may propagate the approved amber interaction role,
native type roles, global navigation, shared scope control, utility placement,
ambient Activity disclosure, and compact toolbar. It must retain the current
real Activity behavior and the Decision 0049 Settings/Help boundaries. A
repeated component across unapproved prototypes remains evidence, not global
authority.

The **Cutting Board Vision program** is retired by Decision
[0070](../decisions/0070-retire-local-vision-analysis.md). Its mechanism
receipts under `research/vision-models/`, the hosted calibration campaign with
one completed operator seat, and Decisions 0050–0054, 0056–0058, and 0060–0061
remain historical provenance. No second reviewer seat is sought and no
training will run. The pipeline and packaging changes that remove the analysis
stage and add the operator-marked moment are governed by Decision 0070; their
implementation candidates are subject to the operator's own encounter before
production adoption.

The current Windows W2 cross-build and structural receipt is bound to source
`ee46629838cef3a019cc90413b34bfbc98e64708` in the
[2026-08-10 Windows receipt](provenance/receipts/windows-unsigned-w2-2026-08-10.json).
Decision 0064, as amended by Decision 0068, makes that exact unsigned x64
installer available through the public alpha page alongside the current signed
macOS DMG. The two artifacts no longer share a source revision: the macOS DMG
was rebuilt at `b97eec6` under Decision 0067, and the Windows installer still
carries the Film Room name until a Windows machine can rebuild it. No native
Windows run or Authenticode signature is claimed.
