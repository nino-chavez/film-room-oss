# Film Room — IA exchange convergence

Status: one mechanical Claude ↔ Codex round complete; ready for inspectable
prototype, not production implementation

Date: 2026-07-24

Exact review boundary:
`3e5d3a411767639355cccc00c95316783fbc15e2`

Latest product commit in that boundary:
`0e1fa0a317c0cb2489e35fd36471948757697644`

## Mechanical exchange record

The exchange is append-only and source-asymmetric:

1. Claude's original black-box packet was copied byte-for-byte from its
   synthetic installed-app review into
   `claude-black-box-exchange-2026-07-24.md`.
2. Codex wrote `codex-inside-out-response-2026-07-24.md` after inspecting the
   exact current branch, source, decisions, and receipts. It did not rewrite
   Claude's packet.
3. Claude Code CLI 2.0.76 was invoked once with model alias `opus`, Plan
   permission mode, and only `Read`, `Grep`, and `Glob`. It could not edit the
   repository. The review body it returned was preserved in
   `claude-counter-review-2026-07-24.md`; the CLI's non-artifact framing
   sentence was excluded and Markdown hard-break whitespace was normalized.
4. No third model round is authorized. Remaining disagreement becomes a
   prototype or human test.

The operator later transmitted a separate Claude reconciliation against the
older `acbc2d0`/`d6fe40f` launch boundary. It is preserved unchanged in
`claude-reconciliation-addendum-2026-07-24.md`. It independently converges on
event-context fragmentation, Publish/Handoff blur, and state-dependent chrome.
Its statement that native menu cleanup remained untouched is historical rather
than current: Decisions 0029 and 0030, and their later exact product commits,
added Settings Command-comma, moved/renamed reload recovery, moved Close,
added Command-O, and suppressed the browser context menu on non-editable
surfaces. Its inability to pin the installed build reinforces this record's
decision to keep those observations historical rather than relabel them as
exact-current evidence.

Artifact hashes:

| Artifact | SHA-256 |
|---|---|
| `claude-black-box-exchange-2026-07-24.md` | `04fbfdb6c00c6db706ca65a6528808fd0813d017f6c226410c26db911d6aef37` |
| `codex-inside-out-response-2026-07-24.md` | `f8096ef40619f589282ffcaeebee48eab2eba5b50d705497425724585e64e24f` |
| `claude-counter-review-2026-07-24.md` | `ae8d6efcad06c0f88b2aafbd2d3262aac8e61d9e40dc8c04a4b8722895819797` |

## Currentness disposition

The original installed build remains the honest provenance for Claude's
black-box observations. Current source shows that these findings were already
repaired after that build:

- native **Settings…** with Command-comma;
- browser context-menu leakage on non-editable surfaces;
- **Reload** and Command-R in View;
- generic **Adjust** rather than **Trim & Color**;
- the old **Prepare footage for review** Ingest title;
- the claim that practice entry exists only in Settings; and
- the claim that the exact current native candidate exposes an empty
  accessibility tree.

These historical findings stay preserved, but they do not re-enter the backlog
as current defects.

The source-corroborated current IA problems are:

- event identity is fragmented across static window title, Review scope, and
  independent Publish/Handoff selectors;
- Publish contains a handoff-named card and duplicate clip-map export;
- Settings contains contextual readiness facts that are not mirrored at the
  job they block;
- populated Publish/Handoff retain more orientation chrome than necessary;
- Ingest's analysis explanation does not progressively collapse for a repeat
  operator; and
- decorative numbering competes with the global workflow sequence.

## Converged prototype direction

### 1. One explicit workflow scope

Create one persistent scope position:

- **Review**, **Deliver**, and **Handoff** share one active event.
- **Ingest** uses the position for a new/restored draft.
- **Library** explicitly uses cross-event **All events** scope.
- Opening from Library sets the active event.
- The window title mirrors event, new-event, or Library identity.
- Review no longer treats **all events** as an ordinary decision queue.

This is A1-adapted. A2 leaves fragmentation visible. A3 is a credible future
native architecture but would require multi-window/process/job/recovery work
that the beta has not justified.

### 2. Strict Deliver / Handoff ownership

Retain two stages:

- **03 Deliver** owns recipient-ready rendered clips, highlight reel, private
  event report, and recipient caption drafts.
- **04 Handoff** owns clip-map CSV, source references, and editor folder
  package.
- Remove clip-map and handoff wording from Deliver.
- Remove recipient deliverables from Handoff.
- Keep File → Export Clip Map as a conventional alternate route into Handoff.
- Remove decorative inner numbering.

This is B2. B1 is simpler at the top level but obscures two recipients and
trust models. B3 leaves duplicate ownership intact.

### 3. Contextual readiness with robust recovery

Keep first-run, storage authority, machine diagnostics, and recovery in the
current full Setup route for now. Add:

- a persistent, destination-aware **Back to Film Room** action after deep
  scroll;
- brand readiness and **Set delivery identity** in Deliver;
- machine readiness and **Fix analysis setup** in Ingest;
- one Help front door, with glossary as a section; and
- no additional sample launcher beyond first-run and empty Review.

This is C2c. A later native secondary Settings window remains plausible after
first-run/recovery is cleanly separated from preferences.

### 4. State-aware information density

- Preserve orientation on empty/first-use states.
- Use Review's existing populated-state compaction pattern for populated
  Deliver/Handoff.
- Collapse Ingest's six-stage explanation after first success, while
  re-expanding it for active, interrupted, failed, or explicitly requested
  detail.
- Give every completed run a visible **Open Review** action.

### 5. Protected current decisions

The prototype must not silently reopen already-remediated or evidence-backed
decisions:

- retain **Trim & Color** and its selected-clip summary;
- retain native content zoom;
- retain current named accessibility semantics;
- retain the operator-selected Cutting Room palette for the primary
  comparison;
- retain native panels, menus, titlebar, and keyboard routes; and
- keep Blueprint semantics and receipt history frozen.

## Prototype success checks

1. Event changes cannot leave Review, Deliver, Handoff, header, or window title
   on different events.
2. Library and Ingest make their exceptional scopes explicit.
3. Deliver contains no handoff artifact; Handoff contains no recipient
   deliverable.
4. A contextual blocker explains both the problem and its direct recovery
   action before a failed job.
5. At 1440×900, the first working control on a populated stage appears within
   150 pixels below native chrome.
6. At 1280×720 and 200-percent content zoom, event, stage, primary action, and
   recovery remain keyboard reachable without horizontal overflow.
7. Deep-scrolled Setup retains a visible return route and preserves an Ingest
   draft.

## Human decisions still open

Exactly five questions remain outside agent authority:

1. Does a creator understand that a Library selection sets the active event?
2. After duplicate actions are removed, do they understand why Handoff is
   separate from Deliver?
3. Can an uncoached creator discover **Trim & Color** on the exact current
   product?
4. Does the current accent feel non-native beside system sheets or simply
   product-specific?
5. Is the exact package usable with VoiceOver?

The first four can begin with the click-through prototype, though 3 and 4 must
ultimately be repeated in the exact package. VoiceOver requires an exact
packaged human encounter.

## Implementation boundary

This convergence record authorizes an inspectable, non-production prototype.
It does not authorize changing product runtime, package behavior, current
visual baselines, launch claims, or Blueprint evidence before the operator has
inspected the candidate IA.
