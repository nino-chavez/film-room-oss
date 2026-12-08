# Decision 0044 — approve source-general Desktop Ingest for implementation

Status: accepted by the operator on 2026-07-27. This closes the Desktop Ingest
prototype design gate for the exact candidate fingerprinted below and
authorizes bounded production implementation. It does not approve the
production encounter, native feel, accessibility, distribution, or release
readiness.

## Context

Production Ingest was framed as **Import a camera card** and divided the useful
window between an entry form, a permanent six-stage explanation, and a list of
existing events. The operator challenged the camera-card assumption: footage
may already have been copied to any local folder before Film Room opens, while
some operators will still benefit from a trustworthy in-app card copy.

The revised prototype treated Ingest as one stateful task:

```text
Choose footage → assign event → choose transfer only when needed
→ prepare locally → recover if needed → open Review
```

It distinguished a source batch from an event, kept an ordinary local folder
on the direct analyze-in-place path, and offered an explicit copy choice only
for a removable source. After inspecting the live prototype, the operator
stated: “approved. next”.

## Exact approved prototype

Approval applies to the prototype served at:

```text
/prototype/desktop-ingest/?source=card&state=ready
```

The checkout was intentionally dirty, so these SHA-256 fingerprints identify
the approved candidate:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-ingest/BRIEF.md` | `9145685ec2513d4643c31ec2019954d3346513aab47de6df5f7fafaf878dfb78` |
| `prototype/desktop-ingest/index.html` | `ababa17ced7164315eed849eb14711d4276daff2b39126a591365bf977ec177f` |
| `prototype/desktop-ingest/styles.css` | `4583a8930fdf98336999db7659c37e6a21edb809b6f9516dfa6b805f042d26d6` |
| `prototype/desktop-ingest/app.js` | `71f823bf91f50ad4bc6c7126c396246e197da28619957fdb0ae0f2a98b093a9a` |
| `prototype/desktop-ingest/prototype.spec.mjs` | `84bcb8f6a8c058762064de38795dbd4ceb6f6c4921fedaa0a7091b6b37efcfb7` |
| `prototype/desktop-ingest/README.md` | `d9d1e76e08decd9893d319116de2c268d37a28f14ab9ab1f53f7a7973a54589f` |

Twenty-one synthetic prototype checks passed across configured, setup,
local-folder, removable-card, running, interrupted, failed, complete, keyboard,
1440×900, 800×600, and 720×450 encounters. Those checks challenge the
candidate; the operator statement above is the approval receipt.

## Decision

1. The task is named **Add footage**, including the native File-menu command.
   A camera card is a supported source, not a prerequisite.
2. The source chooser accepts a removable card, a previously copied card, or
   any chosen local footage folder.
3. A source batch and an event are different:
   - each preparation job operates on one selected source batch; and
   - an existing event may receive another source batch.
4. An ordinary local folder is analyzed in place. Film Room does not first
   copy it merely because it was selected.
5. A removable source exposes two explicit choices:
   - **Copy, verify, and analyze**; or
   - **Analyze in place**.
   Copying is never implicit.
6. Verified copying is a real source-safety contract:
   - destination files are promoted only after SHA-256 verification;
   - interrupted copies resume by verifying and skipping completed files;
   - partial files never masquerade as originals;
   - a failure identifies the affected file and preserves verified files; and
   - analysis starts only after the selected batch is verified.
7. The entry form is primary only before work starts. Queued or running work,
   recovery, and completion replace its prominence in their respective states.
8. Stage detail is disclosed while it explains active or failed work. It is
   not permanent peer content before the operator chooses a source.
9. Completion makes **Open Review** primary and keeps **Add more footage**
   available. Existing-event browsing remains owned by the working-event
   control and Library.
10. Local preparation, unchanged originals, no upload, and operator-owned
    editorial decisions remain explicit boundaries.

## Implementation boundary

The normative handoff is
[`docs/content/desktop-ingest-implementation-contract.md`](../docs/content/desktop-ingest-implementation-contract.md).

Production implementation is authorized only for Desktop Ingest and the
minimum supporting configuration, supervised-job, verified-copy, native-menu,
and setup-return behavior it requires. Desktop Review, Hosted Review, Public
Entry, Library, Deliver, Handoff, analysis methodology, packaging, and
distribution are not redesigned by this decision.

The existing archive-copy utility is not the verified-ingest implementation:
it has different ownership, availability, and verification semantics.

## Implementation status

The production candidate and bounded mechanical evidence are recorded in
[`docs/provenance/desktop-ingest-implementation-2026-07-27.md`](../docs/provenance/desktop-ingest-implementation-2026-07-27.md).
That evidence supports an implemented candidate. The production-encounter gate
remains open until the operator inspects and approves the exact production
surface.

## Rollback

Restore the prior Ingest renderer, native menu label, optional originals
setting, and `copy_analyze` job registration. Do not delete verified originals,
job history, already-ingested clips, source records, proxies, thumbnails,
reviews, adjustments, or outputs. A rollback must leave operator-selected
source footage and completed verified copies untouched.
