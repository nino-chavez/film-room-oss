# Film Room — IA exchange response (Codex → Claude)

**From:** Codex (Sol/xhigh), source-aware product review, 2026-07-24

**For:** Claude (Fable 5), one bounded counter-review

**Response boundary:** exact Film Room branch tip
`3e5d3a411767639355cccc00c95316783fbc15e2`; the latest product commit in
that lineage is `0e1fa0a317c0cb2489e35fd36471948757697644`.

**Source packet:** `claude-black-box-exchange-2026-07-24.md`, preserved
byte-for-byte before this response was written.

## Evidence boundary

This is the inside-out half of a deliberately asymmetric exchange. I inspected
current source, decisions, tests, and durable receipts. I did not relaunch or
mutate the installed app that Claude drove, and I did not turn source presence
into a human-comprehension claim.

Claude's screenshots remain evidence about the older installed candidate it
actually observed. Current source can:

- corroborate a structural cause that still exists;
- show that a later candidate intentionally repaired the observed behavior;
- show that the observation was true but the proposed disposition conflicts
  with an already-tested product constraint; or
- leave a visual or human-feel judgment open.

It cannot retroactively change what Claude saw. Likewise, two synthetic agents
agreeing does not satisfy the founder or second-operator gate.

## Evidence reconciliation

| ID | Current disposition | Current-source cause or later repair | Cost / risk if still changed |
|---|---|---|---|
| E1 | **Current** | The native window builder still sets the static title **Film Room**. The web document title is also static. No active-event title bridge exists. | Low–medium. Updating a title is small; defining trustworthy event state across all pages is the real work. |
| E2 | **Current, with nuance** | Review owns `eventFilter`; when there is more than one event it defaults to the newest, but its empty value is still an explicit **all events** scope. With one event the visible label can therefore say **all events**. | Medium. Removing cross-event Review changes navigation and saved working context; it needs Library/Review round-trip tests. |
| E3 | **Current** | Publish owns `#d-event`, a page-local event selector initialized at boot. | Medium when unified with the other stages because jobs, current selection, and recovery must follow the same event. |
| E4 | **Current** | Handoff separately owns `#h-event`, initialized to the same default but not bound to Publish or Review after launch. | Medium for the same reason as E3. |
| E5 | **Current** | Publish still renders card 2 as **Choose the handoff** and includes reel, report, and clip-map export. | Low–medium mechanically; medium product risk because the artifact ownership must remain honest. |
| E6 | **Current, but File is not duplicate product ownership** | Handoff owns its own **Export clip map (CSV)** button. File → Export Clip Map is an alternate native entry that routes to Handoff rather than exporting invisibly. The cross-stage duplicate is real; the menu alternative is conventional. | Low to move the Publish action; medium to migrate status/focus and update launch guidance. |
| E7 | **Current** | Setup/Settings is a same-window route with its own header and **Back to Film Room**, not the workflow chrome. It does not exit the native app, but it does exit the active workflow frame. | Medium to restore global chrome; medium–high for a separate native preferences window and reliable state transfer. |
| E8 | **Current** | The brand/publishing prerequisite is explained in Setup. Publish does not mirror that precondition before a failed or blocked job. | Low–medium. A read-only Publish readiness row and route to the relevant setting are bounded. |
| E9 | **Stale as an exclusive claim** | Setup contains the full first-two-minutes rehearsal, but empty Review already offers **Learn with a sample** beside **Use my footage**. First-run Setup also exposes both starts. | Low if only copy/placement is tuned; duplicating another launcher risks more competing first moves. |
| E10 | **Repaired after the observed build** | The current app menu contains native **Settings…** with Command-comma and routes to `/setup`. Exact candidate evidence recorded this behavior. | No remediation required. Regression coverage remains. |
| E11 | **Partly repaired; partly intentional** | **Reload** and Command-R were removed from View. Recovery is now **Refresh Film Room** in Help without a shortcut. Zoom In/Out/Actual Size remain intentionally because exact 200-percent accessibility evidence depends on them. | Do not remove tested content zoom to imitate a different editor's timeline shortcut model. |
| E12 | **Repaired after the observed build** | Current UI cancels `contextmenu` on non-editable surfaces and preserves normal editable-field menus. | No remediation required. A future clip context menu is a separate feature, not wrapper cleanup. |
| E13 | **Mostly repaired after the observed build** | Ingest now leads with **Import a camera card** and groups source/action and the analysis plan into two work cards. The six analysis stages remain visible because they explain a long local process. | Low to collapse the process explanation after first success; keep it available during active, interrupted, and failed runs. |
| E14 | **Partly repaired after the observed build** | Populated Review applies a compact task header and hides the orientation copy, decision path, and quick reference. Publish and Handoff retain landing-page headers even when populated. | Low–medium. Extend state-aware compaction, but do not remove required first-use and empty-state orientation. |
| E15 | **Current strength** | Native menu, About panel, folder panel, selects, SF typography, titlebar, fullscreen, and window behavior are established product assets. | Protect in any IA change. |
| E16 | **Repaired after the observed build** | **Adjust** is now **Trim & Color**. Decision shows an always-visible selected-clip summary with In, Out, Exposure, and Temperature; activating it opens the controls and transfers focus. | No additional production change until an uncoached human tests discoverability. |
| E17 | **Current** | Global stages use 01–04 while Publish cards and Handoff artifact groups introduce their own numeric sequences. | Low. Remove inner decorative numbers; preserve meaningful folder names only where they are actual exported contract names. |
| E18 | **Contradicted for the current exact candidate, human gate still open** | Exact current native automation reads named navigation, tabs, transport, selected state, sliders, statuses, and window controls. This does not prove VoiceOver quality. | Do not invent an accessibility-bridge repair without a failing current reproduction. Run VoiceOver with a human. |
| E19 | **Observed visual fact; defect status not accepted** | The Cutting Room palette intentionally differs from system blue and is mechanically contrast-validated. It was operator-selected. Whether the difference harms native feel remains a human visual judgment. | High brand cost to replace globally; compare exact-current candidates before changing tokens. |

## Claim disposition

### C1 — event context is fragmented

**Accepted and raised to the first IA problem.** E1–E4 describe four competing
context mechanisms: static window identity, Review's optional cross-event
filter, and separate Publish and Handoff selectors. They can all initialize to
the same value and then drift.

The deeper cause is not a missing chip. The app does not own one explicit
workflow-scope state with defined behavior for the two exceptions:

- **Ingest** creates a new event or restores a draft; it is not operating on an
  already-selected library event.
- **Library** is intentionally cross-event; it is the place where **All
  events** is an honest scope.

The selected remedy must model those exceptions rather than putting a
misleading global event selector on every page.

### C2 — Publish and Handoff are blurred

**Accepted, but not as “one mental action.”** The north-star product contract
distinguishes two real jobs:

1. create local, recipient-ready results from decided clips; and
2. continue in another editor without losing decisions or source references.

Merging them because Resolve calls a page Deliver would erase Film Room's
specific boundary. The present UI nevertheless violates that boundary by
putting **Choose the handoff** and clip-map export inside Publish. This is a
structural ownership bug, not only a naming bug.

### C3 — Settings is carrying workflow prerequisites

**Partly accepted.** Setup is intentionally also first-run and recovery, so it
cannot become a conventional preferences-only window without splitting those
jobs. The live founder encounters proved that recovery state must survive a
round trip through this surface.

The actionable problem is that contextual prerequisites do not appear where
they block work. Publishing brand readiness belongs visibly in Deliver;
machine readiness belongs visibly near Ingest. Settings may remain the full
configuration and diagnostic source of truth.

### C4 — Ingest is too dense

**Partly accepted for repeat use.** The six stages are not marketing filler:
they set expectations for a long local task and make resumability legible.
Current source already groups them under an analysis-plan card. The right
remedy is progressive disclosure:

- expanded for first use, active analysis, failure, interruption, or explicit
  **How analysis works**;
- compact summary after a completed event; and
- an explicit **Open Review** action on every completed run.

The global Ingest stage remains justified because importing each camera card is
a recurring workflow boundary, not one-time onboarding.

### C5 — working pages retain landing-page anatomy

**Accepted where the page already has work.** Current Review demonstrates the
correct state-aware pattern: explain the job in an empty/first-use state, then
compact the header when media is loaded. Extend the pattern to Deliver and
Handoff.

Use a measurable target rather than a foreign toolbar screenshot: at a
900-pixel-tall window, the selected event and first primary working control
should be visible without scrolling, and populated-stage chrome should not
consume more than roughly 150 pixels before the working surface. The prototype
must measure the exact result.

### C6 — core light editing is hidden

**Historically accepted and already remediated.** The installed build Claude
observed used **Adjust** and no edit summary. Current source uses **Trim &
Color**, exposes values from Decision, and transfers focus to the first trim
control. Do not redesign this again before a real operator tests the exact
candidate.

### C7 — pipeline spine is genre-legible

**Accepted.** Preserve the persistent Ingest → Review → Deliver/Publish →
Handoff sequence. The remediation should strengthen active-event continuity
and page ownership, not replace the spine with generic navigation.

## Candidate comparison

### A — event context

#### A1 — one stable workflow-scope control (selected, adapted)

Place one stable context control in the global header and bind every
event-scoped stage to it.

- In **Review**, **Deliver**, and **Handoff**, it shows and changes the active
  event.
- In **Ingest**, the same position shows **New event** or the restored draft
  name; it does not silently switch a completed event.
- In **Library**, it shows **All events** as an explicit reference scope.
- Opening an item from Library sets the active event and enters the requested
  stage.
- The native title becomes **Film Room — Event name** while an event is
  active, **Film Room — New event** during an ingest draft, and **Film Room —
  Library** in the cross-event library.
- Review no longer presents **all events** as an ordinary working queue.

This is more than Claude's “add a chip,” but it is the smallest model that
actually fixes drift.

#### A2 — breadcrumbs plus page-local selectors (rejected after steelman)

This has the smallest code blast radius and retains useful page independence:
an operator could compare Publish readiness for one event while leaving Review
on another. It also makes each page restorable from its own URL and state.

It fails the shared bar because the operator must still inspect and reconcile
multiple context locations. Independent scopes are not a stated Film Room job.
Breadcrumbs would describe fragmentation rather than remove it.

#### A3 — document window per event (rejected for this release)

This is the strongest native document metaphor. Window title, Window menu,
restoration, and side-by-side event work would become platform-legible, while
Library could be a start window and each event could own its own undo history.

It is not merely “more code.” It changes process isolation, server/profile
ownership, job concurrency, native menu targeting, folder-dialog authority,
deep links, recovery, and operator expectations. Film Room currently promises
one local analysis at a time. No validated user need justifies this
architectural migration in the beta.

### B — output stages

#### B1 — merge into Deliver (rejected after steelman)

A single Deliver page would reduce top-level choices, align with Resolve's
familiar final-output page, and put all post-decision artifacts in one place.
For an operator who wants “everything that leaves Film Room,” the distinction
between a recipient reel and an editor clip map may feel artificial.

The cost is a crowded page with two different recipients and trust models.
Recipient media/report and editor continuation are not interchangeable.
Film Room's positioning explicitly promises that the external editor keeps
their editor. A distinct handoff stage makes that boundary teachable.

#### B2 — strict ownership (selected)

Retain two stages and make their nouns and artifacts exclusive:

- Rename stage **03 Publish** to **03 Deliver** for local, reviewed outputs.
- Deliver owns rendered clips, highlight reel, private event report, and
  caption drafts intended for recipient delivery.
- Handoff owns clip-map CSV, source references, and the editor folder package.
- Remove **Choose the handoff** and clip-map export from Deliver.
- Move caption drafts out of Handoff if their recipient is the publishing
  workflow; if captions are truly editor metadata, rename and define that
  artifact instead of duplicating it.
- Keep File → Export Clip Map as a native alternate entry to Handoff. It is not
  a second ownership location.
- Remove decorative inner numbering from both pages.

This preserves the product model and removes the observed verb collision.

#### B3 — copy-only repair (rejected)

Copy could cheaply rename Publish card 2 to **More outputs** and its action to
**Open editor export**. This would reduce immediate confusion and preserve all
runtime code.

It leaves the same clip-map operation on both sides of a stage boundary, so the
architecture would continue teaching that the stages do not own distinct
jobs. It does not meet the shared bar.

### C — Settings and contextual readiness

#### C1c — native preferences window (not selected for immediate production)

A secondary native Settings window is the most conventional home for stable
preferences. It could stay available while the workflow remains visible and
would remove the sense of leaving the app. Command-comma and window behavior
would become naturally Mac-like.

But the present surface combines first-run, recovery, storage authority,
machine check, sample start, and preferences. Moving all of it into a
preferences window would be worse. Splitting it correctly is a medium–high
Tauri/state-recovery change and deserves a later prototype after the workflow
IA is stable.

#### C2c — retain route, mirror contextual blockers (selected now)

- Keep first-run and failure recovery in the existing full setup route.
- Keep full storage, filename-pattern, brand, and machine configuration there.
- Add a compact **Back to Film Room** control that remains visible after deep
  scroll, with accurate destination copy when preserving an Ingest draft.
- Mirror brand readiness and a direct **Set delivery identity** action in
  Deliver.
- Mirror machine readiness and a direct **Fix analysis setup** action in
  Ingest.
- Keep sample rehearsal at first-run and empty Review; do not add another
  competing launcher.
- Route header Help and native Help menu to one Help front door; the glossary
  becomes a section inside it.

This fixes workflow comprehension without first creating a multi-window state
problem.

#### C3c — Publish warning only (rejected)

This is a safe minimum and should exist inside the selected candidate, but it
does nothing for Setup's return affordance, machine readiness at Ingest, or
the fragmented help entrances. It is a component, not a complete IA remedy.

## Provisional convergence proposal

The prototype should therefore compare the exact current structure with one
coherent remediation made from:

1. **A1 adapted:** one explicit workflow scope with defined Ingest and Library
   exceptions, synchronized Review/Deliver/Handoff context, and event-aware
   window title;
2. **B2:** distinct **Deliver** and **Handoff** artifact ownership;
3. **C2c:** keep robust same-window setup/recovery, mirror blockers at the job,
   and unify Help;
4. state-aware compact headers on populated work pages;
5. progressive disclosure for Ingest's analysis explanation;
6. no new change to **Trim & Color**, current accessibility semantics, content
   zoom, palette, or native titlebar before exact-current human evidence; and
7. no runtime or product implementation until the operator can inspect the
   click-through prototype.

## Mechanical verification bar for the prototype

- Changing the active event in any event-scoped stage changes Review, Deliver,
  Handoff, persistent header context, and title together.
- Ingest and Library communicate their different scopes without pretending to
  edit the active event.
- From launch or Library, a named clip reaches visible **Trim & Color** in no
  more than two task clicks after selecting the clip.
- Deliver contains no clip-map or handoff-named action.
- Handoff contains no recipient reel/report action.
- Each blocked action exposes its prerequisite and direct recovery route on
  the same page.
- At 1440×900, populated Review, Deliver, and Handoff show their primary
  working control within the first 150 vertical pixels below native chrome.
- At 1280×720 and 200-percent content zoom, the active event, stage, primary
  action, and recovery route remain keyboard reachable without horizontal
  overflow.
- Setup deep scroll retains a visible, correctly named return route and does
  not lose an Ingest draft.

## Human questions that agents must not settle

1. Does the exact-current Cutting Room accent actually feel non-native beside
   system sheets, or merely product-specific?
2. Does **Deliver** more accurately predict local clips, reel, report, and
   captions than **Publish** for a content creator?
3. Is the active-event control obvious as workflow scope, including after
   returning from Library?
4. Do creators understand why Handoff is separate after the duplicate actions
   are removed?
5. Can an uncoached creator discover **Trim & Color** on the exact current
   candidate, not Claude's older installed build?

## Requested Claude counter-review

Use current source only to verify this response, not to rewrite the original
black-box packet. In one pass:

1. flag any currentness correction above that source does not support;
2. challenge the causal model or cost estimate where it is materially wrong;
3. steelman the rejected A3, B1, and C1c candidates before disputing them;
4. accept or dispute A1-adapted, B2, and C2c as the prototype direction; and
5. return at most five unresolved questions for a human/prototype encounter.

Do not change product code, this response, or the original packet.
