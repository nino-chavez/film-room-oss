# Desktop Activity prototype evidence

Status: mechanically verified working design candidate, 2026-07-27. Operator
review is intentionally deferred. This record is not a design approval,
production implementation authorization, supervised-worker result,
human-comprehension receipt, native Tauri result, accessibility result, or
release-readiness claim.

## Authority and scope

The candidate tests the next bounded global utility after Desktop Library
under:

- the current [product baseline](../product-baseline.md);
- Decision
  [0019](../../decisions/0019-dynamic-work-state-closure.md), which establishes
  queued/running parity, real queued cancellation, preserved work, and retry as
  a new record;
- the [interaction contract](../design-system/interaction-contract.md);
- the [component state catalog](../design-system/component-state-catalog.md);
  and
- the current jobs API, Activity rail, terminal-state fixtures, and supervised
  job tests as capability evidence rather than composition authority.

The operator asked to continue through the next screens and return to review at
the end. Production Activity, the jobs API, and the runner were therefore not
changed.

## Current production findings

Read-only repository and visual-evidence inspection found:

- Activity is already outside the primary pipeline and begins as a persistent
  disclosure strip;
- queued and running are both active in the current state model;
- the strip names the first active record or a textual attention/idle state;
- the drawer exposes per-record Cancel, Rerun, and Log actions;
- queued cancellation records cancellation before process start, while running
  cancellation terminates the supervised process;
- retry inserts another jobs-table row and retains terminal history;
- failed, partial, cancelled, orphaned, and done fixtures exist;
- the full legacy Jobs route mixes durable job rows with inferred Library and
  retired segmentation-QA material, so it cannot be the revised foundation;
- current immediate Cancel has no consequence confirmation;
- current rows compress operation, detail, state, and actions into one dense
  rail row; and
- `list_jobs` returns a newest-first maximum of 30 records, so the existing
  surface cannot truthfully claim complete global history.

These findings preserve durable capability and semantic constraints. They do
not approve the current composition.

## Candidate direction

Activity has two levels:

1. The **ambient strip** remains the everyday surface. It states active work
   first, otherwise a textual needs-attention or idle state, and opens the same
   durable record.
2. **Expanded Activity** is a bounded recent-work ledger for progress,
   recovery, history, and local logs.

The expanded workspace uses three priority groups:

1. **Needs attention** — failed, partial, and interrupted records;
2. **Active** — queued and running records; and
3. **Recent history** — done and cancelled records.

The selected detail is intentionally bounded. It exposes the operation, event,
record ID, state, current stage or file, progress when recorded, consequence,
and route to the originating surface. Attention states separately name cause,
preserved work, and the operator-owned fix.

Cancelling queued work confirms that no child process began. Stopping running
work confirms supervised-process termination and preserved recorded work.
Cancellation keeps the record in recent history. Retry creates a new queued
record linked to the earlier attempt; the earlier status, detail, log, and
timestamps remain unchanged.

Logs disclose below the readable state rather than replacing it. State, event,
and text filters narrow recent records without changing the durable ledger.
Activity has no analysis launcher, output controls, segmentation QA, or
editorial decisions.

The candidate deliberately says **Recent activity**. Complete global history
requires pagination or another explicit older-history route before production
may make that claim.

## Exact candidate

The checkout was dirty before this work, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the mechanically inspected
prototype:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-activity/index.html` | `f25eaacca5501319750c640bca0eabd57ba1ed0c4f1e667551a7a1b70368d478` |
| `prototype/desktop-activity/styles.css` | `f6fd324a0b445fc6cc95adf36513cb68f8b4dd9a182618928f82f57f6454e103` |
| `prototype/desktop-activity/app.js` | `cad4bf72dc50c86298d46af035ca3772af7c02b93be3ce68086fdb92377a8c7a` |
| `prototype/desktop-activity/BRIEF.md` | `b0c0a4b29143da4397049a0507211418881aaf96578094f757e8052ab84f2664` |
| `prototype/desktop-activity/README.md` | `0c0fb3f4696244553f6b105019220fb58f767eb186b267a19916cb94e22d03c4` |
| `prototype/desktop-activity/playwright.config.mjs` | `10a7a1de85ca985bcd7471851e6474095a665114cd43f4c5d61208f8e0cfdb8d` |
| `prototype/desktop-activity/prototype.spec.mjs` | `a081241dc32aa02be239ea30b40ce0c652c711ce6098f4d824da972ccb846f40` |

## Mechanical and visual evidence

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check prototype/desktop-activity/app.js` | passed | JavaScript parse integrity |
| `npx playwright test --config prototype/desktop-activity/playwright.config.mjs` | 14 passed | Orientation, state priority, different cancel consequences, cancellation history, retry-as-new-record, recovery copy, logs, filtering, no-match recovery, keyboard behavior, strip disclosure, empty/idle/attention states, and responsive containment |
| `git diff --check -- prototype/desktop-activity prototype/DESIGN.md docs/product-baseline.md docs/provenance` | passed | Patch whitespace integrity |

The responsive checks cover 1440×900, 800×600, and a 720×450 effective
viewport for 200 percent zoom. Each reports no page-level horizontal overflow
and keeps the Activity strip, an attention record, recovery detail, and Retry
reachable.

Agent visual inspection found a calm three-region wide composition: scope is
bounded, the record ledger receives flexible width, and selected detail does
not stretch to fill the window. At 800×600, state scope becomes horizontal and
the ledger remains beside bounded detail. At 720×450, selected detail precedes
the record list in one scroll path while the strip stays available.

Independent agent challenge review reinforced the recent-history label, the
distinction between queued cancellation and running termination, retry as a new
record, attention copy that is not color-only, and stacked small-view behavior.
This is synthetic and agent-observed evidence. It does not establish that an
operator understands, trusts, or prefers the composition.

## Required decisions before implementation

Operator review must decide:

1. whether the ambient-strip/expanded-ledger split matches how often Activity
   should interrupt the primary workflow;
2. whether Needs attention should precede Active work in the expanded ledger
   while the compact strip continues to lead with active work;
3. whether the record list and bounded detail allocate width correctly at wide
   and compact sizes;
4. whether selecting one record is preferable to expanding actions in every
   row;
5. whether queued cancellation and running termination need the confirmation
   depth shown;
6. whether retry belongs in Activity as well as at the originating screen;
7. whether completed records need a lower-priority **Run again** action or
   should return to the originating screen;
8. how much older history is required beyond the current 30-record API window;
9. whether local logs should remain inline or open in a separate native log
   viewer; and
10. how Activity should deep-link to a particular originating output or
    package rather than only its owning screen.

No production Activity implementation should start until the exact candidate
receives an explicit operator disposition and a bounded implementation
contract.
