# ADR-0004 — The page bar IS the pipeline; jobs demote to an ambient rail

**Status:** accepted · 2026-07-20
**Context question (operator, verbatim):** "mock looks right. proceed with defaults on all five"

## In plain words

**The menu follows the work; background jobs sit in a side rail**

The menu follows the work, in order: Ingest, Review, Publish, Handoff. Library sits apart as a place to look things up. There is no Jobs page. Background jobs show up in a side rail (a strip that opens into a drawer), because nobody's goal is to "go to Jobs" — you just want to see job status in passing. We tested this with a view-only mock running on real data. It settled five open questions before any of them cost us build time. The old /classic view retires once we run one full event without needing it, not on a fixed date.

## Decision

The console's navigation is the pipeline in execution order — **Ingest → Review → Publish → Handoff** — with **Library set apart** (dashed, a lookup surface rather than a stage) and **no Jobs page in the nav**. Background work surfaces as an **activity rail** (strip → expandable drawer); the demoted Jobs page survives behind a drawer link as "history + QA."

Five defaults were adjudicated together against a read-only mock (`pipeline/mock.html`) rendered against live APIs:

1. **Page order** as above.
2. **Jobs demotes to the rail** — rail ships with the job system, page removal lands at consolidation.
3. **Segmentation QA stays a rail-drawer surface** until the job system matures, then revisits as a possible third Review mode.
4. **The grade module lives in the Publish render card**, not as its own destination.
5. **`/classic` retires only after one full event runs through the console with no fallback use** — not on a date.

## Why

- **The Resolve pattern fits the work.** The operator moves through stages in order per event; a nav that mirrors that order removes the translation step between "where am I in the process" and "where do I click."
- **Jobs is not a destination, it is a status.** Nobody's goal is "go to Jobs." Promoting it to the nav made ambient information compete with the four things the operator actually intends to do. U5 (no invisible work) is satisfied by making job state *ambient everywhere*, which the rail does better than a page.
- **The mock was the gate, and it earned its keep.** Skipping the operator pass on new grammar is the exact failure the methodology amendments file documents twice. The pass adjudicated five open questions in one sitting, before any of them cost implementation.
- **`/classic` retirement is trigger-based, not calendar-based**, because the only evidence that the new surface is sufficient is a real event completing on it without the operator reaching for the old one.

## Consequences

- Phases P1–P6 executed against this IA and shipped: job system with a `jobs` table as state of record, Publish as a supervised stage chain, an Ingest page that kills the last terminal step, a Handoff page, and consolidation.
- **`/classic` did NOT retire** at consolidation — the adjudicated trigger has not fired, because the last full event (jpo) ran pre-console. It retires after the next tournament clears.
- The CLI stages remain the substrate of truth; every page wires proven scripts to surfaces, so a real event never blocks on app work.
