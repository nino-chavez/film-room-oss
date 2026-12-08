# Desktop Activity redesign brief

Status: working brief for a bounded prototype. The operator asked to continue
through the screen sequence and defer review until the end. Production Activity
is unchanged, and no Desktop Activity composition is approved.

Authority:

- [`../../docs/product-baseline.md`](../../docs/product-baseline.md);
- Decision
  [`0019`](../../decisions/0019-dynamic-work-state-closure.md);
- [`../../docs/design-system/interaction-contract.md`](../../docs/design-system/interaction-contract.md);
- [`../../docs/design-system/component-state-catalog.md`](../../docs/design-system/component-state-catalog.md); and
- current Activity/job implementation and tests as capability evidence, not the
  design foundation.

## Job

Let an operator see what local background work is active, what needs attention,
what completed, and what remains preserved. Activity must expose valid cancel,
retry, source, and log actions without becoming a second place to start Ingest,
Deliver, or Handoff work.

Within five seconds, the operator should know:

1. whether anything is queued or running;
2. whether anything needs attention;
3. which event and operator task a record belongs to;
4. the current stage, item, and progress;
5. what remains preserved if work stops;
6. what the available action will do; and
7. where to return for the originating task.

## Surface model

Activity has two levels:

1. **Ambient strip** — always available outside the four-step event flow. It
   names the first active job, count of additional active jobs, or a textual
   attention/idle state.
2. **Expanded Activity** — opened only when the operator asks for progress,
   history, recovery, or logs.

Activity is not primary navigation, a pipeline step, a launch dashboard, a
control room, or a status-badge collection.

## Expanded encounter

```text
Open Activity → scan Active / Needs attention / Recent history
→ choose a record → inspect consequence → recover or return to source
```

The record list is primary. State and event filters narrow it. The selected
record provides bounded detail rather than expanding every row or stretching a
control panel across available width.

## State priority

1. **Needs attention** contains failed, partial, and orphaned records. Each must
   name the cause, preserved work, operator-owned fix, and retry route.
2. **Active** contains queued and running records. Both block duplicate work and
   remain polled.
3. **Recent history** contains done and cancelled records. History is retained
   rather than rewritten by later attempts.

If no active work exists, the ambient strip names the latest failed, partial,
or orphaned condition as **Needs attention**. Color only reinforces the words.

The current job API returns a bounded newest-first window. The prototype
therefore calls the ledger **Recent activity**. Production must add pagination
or another explicit older-history route before claiming complete history.

## Consequential actions

### Cancel queued work

- confirms that no child process has started;
- removes the request from the queue;
- retains a cancelled-before-start record; and
- does not imply any output or completed work was deleted.

### Stop running work

- confirms that the supervised process will terminate;
- states that completed recorded work remains;
- preserves source files and Review decisions; and
- keeps the stopped record in history.

### Retry

- creates a new queued Activity record;
- links the new attempt to the earlier record;
- never rewrites failed, partial, orphaned, or cancelled history; and
- preserves safe completed work for the originating job to reuse.

No cancel or retry action has a single-key shortcut.

## Logs and source routes

Readable state comes before raw log text. The local log is an on-request
disclosure for diagnosis; it never replaces the state consequence and recovery
copy. The primary route returns to the owning surface:

- preparation → Ingest;
- outputs and reports → Deliver; and
- editor packages → Handoff.

Activity does not perform segmentation QA or editorial decisions.

## Keyboard behavior

- Up and Down move through Activity records.
- Space shows or hides the selected local log.
- Return focuses the action for the originating screen; a second Return opens
  it.
- Command-F or Control-F focuses Activity search.
- Escape closes a confirmation, then a log, then Activity and restores focus
  to the ambient strip.
- `?` opens the complete Activity reference.
- Cancel and retry require normal focus and Return activation.

## Responsive constraints

- At 1440×900, state/event scope, the record list, and one bounded detail panel
  share the workspace. The record list receives the flexible width.
- At 800×600, state filters become a compact horizontal scope and the list
  remains beside bounded detail.
- At a 720×450 effective viewport for 200 percent zoom, selected detail precedes
  the scrollable record list; active state, recovery, actions, and the ambient
  strip remain reachable without page-level horizontal overflow.

## Prototype acceptance

The prototype must demonstrate:

1. ambient collapsed and expanded Activity;
2. active, needs-attention, and recent-history priority;
3. queued and running as active;
4. different queued-cancel and running-stop consequences;
5. cancellation that preserves the record;
6. retry as a new linked record while retaining the earlier attempt;
7. cause, preserved work, operator fix, and source route;
8. on-request local logs;
9. state, event, and text filtering;
10. idle, attention, no-match, and no-history states;
11. keyboard navigation without destructive shortcuts; and
12. 1440×900, 800×600, and 200 percent reflow.

Synthetic checks may challenge containment and state transitions. Operator
review is intentionally deferred and remains the only approval gate.
