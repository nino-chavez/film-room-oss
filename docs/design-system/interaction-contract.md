# Film Room interaction contract

Status: v0.2. This contract is release-normative. Desktop Review's exact
composition is approved by Decision 0043; implementation and release evidence
remain separate.

## Navigation and focus

- Tab order follows visible reading order. Hidden and unavailable regions are not
  focusable.
- Every primary shell and setup surface begins with a keyboard-visible skip link
  to the current job or setup choices. The target accepts programmatic focus
  without entering normal tab order.
- In-app destinations use buttons; documents, downloads, and external targets use
  links. The active destination is visually and programmatically distinct.
  Workflow buttons retain concise accessible names even when visible step
  numbers are rendered beside them, and each names the region it controls.
- Changing a view puts the new job heading/primary region in context without
  discarding operator input. Focus restoration behavior must be captured before
  the gate closes.
- Leaving Ingest for required Settings preserves the event draft. Settings keeps
  a visible return in its header and, after a successful save, places focus on
  an adjacent **Return to event** action. Browser history may also work but is
  never the only rendered route.
- Every keyboard-reachable control has a visible accent focus ring.
- Escape closes Activity and non-destructive disclosures. A future modal must
  trap focus while open and restore it to its invoker on close.

## Primary review model

- Desktop Review is governed by Decision
  [0043](../../decisions/0043-desktop-review-direct-board-implementation.md),
  the [product baseline](../product-baseline.md), and the exact
  [implementation contract](../content/desktop-review-implementation-contract.md).
  Review is the primary, aspect-aware workspace; Inspect is an optional
  precision workspace over the same current event, ordering, selection,
  decisions, rationale, and nondestructive clip adjustments.
- Review must support direct playback and decisions at a size suitable for
  human judgment. It must not collapse into a contact sheet used only to find a
  clip.
- Inspect keeps the selected clip visually primary. Nearby context and controls
  stay bounded by their current utility and do not expand merely because the
  window is wide.
- Trim boundaries and the delivery span live in the playback timeline. They
  never mask, dim, or crop the footage.
- Desktop Review advertises `p` Keep, `h` Highlight, `x` Reject, `u` return to
  Undecided, `n` next undecided, and standard `Command-Z` / `Control-Z` undo.
  Bare `z` is inert. `r` may remain only as an unadvertised Reject migration
  alias.
- Playback uses `Space`, `J/K/L`, `I/O`, and `M` under Decision
  [0038](../../decisions/0038-editor-playback-keyboard-contract.md). Frame-step
  and trim remain available where frame-accurate media is mounted. The full,
  exact map for the approved composition must be available with `?`.
- A decision is persisted before progress changes or selection advances. A
  failure stays on the current clip and explains the preserved choice and
  retry. Queue ordering remains advice, never an automatic editorial decision.
- Operator rationale is optional and editable. Analysis explanation is
  read-only, identifies itself as attention guidance, and never substitutes
  for the operator's words.
- Shortcuts do not fire while the operator is typing in a text field or using a
  native text control. Standard modified system shortcuts are not intercepted.
- Review arrows move spatially. `Enter` opens Inspect. In Inspect, `Up` /
  `Down` move between clips, `Left` / `Right` frame-step, and `Escape` returns
  to the same Review card and scroll position.
- The older Triage/Curate and peer Grid/Detail key maps are historical
  implementation behavior only. They must not be merged into the next Desktop
  Review or shown in its key reference unless the approved prototype
  explicitly restores a command.
- `G` / `D` peer-view commands and `Clip` / `Nearby` / `Adjust` focus presets
  are not part of the approved map.

## Validation and asynchronous work

- Validate required local input before starting a request. Focus the first invalid
  field and describe the correction; never silently substitute app-data or a
  founder default.
- On activation, give immediate local feedback: disabled/loading control plus a
  nearby status message. Prevent duplicate launches.
- `queued` and `running` are both active states. Either one disables the same
  initiating action and keeps live polling; button focus must not freeze the
  originating surface. Redraw suppression is reserved for editable values.
- Long-running operations have a durable Activity record with queued, running,
  partial, failed, orphaned, cancelled, or done text. The originating surface
  mirrors the relevant progress but is not the sole record.
- Queued work is active, not idle. When no work is active, the most recent failed,
  partial, or orphaned job changes the strip to a textual “attention” state; color
  only reinforces that word.
- Failure messages include cause when known, preserved work, the operator-owned
  fix, and retry/resume. Recoverable failures do not use native alerts.
- Cancel and rerun are available only in valid job states and retain enough
  context to explain what will happen.
- Cancelling queued work records that no child process began. Cancelling running
  work terminates the supervised process. A retry creates a new job row and
  never rewrites the failed, partial, cancelled, or orphaned history.
- Handoff's clip-map CSV is derived from current saved decisions and can be
  current while the editor folder tree is stale or rebuilding. The UI states
  that distinction and acknowledges a requested download without claiming that
  the browser saved it.

## Empty, loading, and recovery states

- Empty content, filtered no-results, loading, failure, and success are separate
  states with separate copy and controls.
- A prerequisite-empty screen hides downstream selectors and actions that cannot
  work. It explains what creates the content and offers one next action.
- A retry reuses safe inputs and never erases decisions or source references.
- Referenced local media can disappear independently of the database. Review,
  Library, and Handoff retain clip identity and editorial state, replace broken
  browser media with a named placeholder, and do not imply that the decision was
  deleted.

## Consequences and trust

- Labels distinguish local generation, file copying, upload, publishing, reveal,
  export, and deletion. “Publish” as a destination does not imply automatic post.
- Destructive or public/external actions name the exact target and require an
  explicit confirmation proportional to reversibility.
- Review decisions do not delete source footage. Source removal requires a
  separate verified workflow and export/backup evidence.
- Restore and local-data exit are typed-phrase confirmations. Restore validates
  the whole backup before replacement and keeps a pre-restore rollback. Exit
  writes and verifies a restorable package outside app data before deleting only
  known Film Room-owned state; source and finished-work folders are never targets.

## Window and accessibility contract

- Packaged shell starts at 1440×900 and cannot shrink below 800×600.
- Exact-package dimension evidence may be written only beneath an accepted
  `FILMROOM_NATIVE_TEST_ROOT`. It records declared logical minimum, observed
  physical/logical dimensions, and scale factor; ordinary profiles emit none.
- View provides native Zoom In, Zoom Out, and Actual Size commands with standard
  shortcuts. Content zoom is bounded from 50 to 300 percent and includes exact
  100 and 200 percent states.
- In the effective compact layout, Review keeps its complete key reference on
  demand and collapses secondary disclosures before they obscure editorial
  work. A visible **? keys** control remains keyboard operable.
- Both sizes preserve the primary action, visible focus, and a usable scroll path
  without unintended horizontal overflow.
- Status never relies on color alone. Controls use native semantics where
  possible, and state relationships use `aria-controls`, `aria-expanded`, live
  regions, labels, and roles only when native HTML is insufficient.
- Native file-picker buttons name both the action and the specific source or
  destination they choose; they never inherit only the surrounding field label.
- Visible context pills state local/reference/operator/output ownership in text.
  Color and position may reinforce that language but never replace it.
- Media alternatives, screen-reader output, contrast, and reduced-motion
  behavior remain mandatory audit rows before external beta. Actual packaged
  200 percent zoom is covered by Decision 0020; new fixed overlays must repeat
  that encounter.

## Startup failure contract

- Resource lookup, server launch, and local-service timeout are recoverable shell
  outcomes, not permission to exit before any window appears.
- A startup fault stops any child process that was created, preserves footage,
  settings, and decisions, writes a diagnostic inside app data, and opens a local
  fallback window.
- Recovery is ordered: reopen once, reinstall the same trusted disk image, then
  include the named diagnostic in a support request. The fallback must never ask
  the operator to use Terminal as the primary recovery path.
