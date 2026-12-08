# Decision 0048 — authorize bounded Desktop Handoff production implementation

Status: accepted by the operator on 2026-07-28 after the normative Desktop
Handoff implementation contract was prepared. The operator's direction to
“proceed” and “go” authorizes bounded implementation of Decision 0046 under
that contract. It does not approve the resulting production encounter, native
feel, accessibility, real-event package, receiving-editor utility, second-Mac
CapCut import, distribution, or release readiness.

## Context

Decision 0046 approved the target-aware Handoff design but intentionally
withheld production authorization until source selection, package identity,
organization, versioning, durable work, recovery, and real-editor validation
were specified.

The normative
[Desktop Handoff implementation contract](../docs/content/desktop-handoff-implementation-contract.md)
now resolves that boundary. The operator then directed the product session to
proceed through the remaining plan without stopping for another design
checkpoint.

## Decision

1. Implement the exact Decision 0046 target-first Handoff composition inside
   the shared desktop shell.
2. **Continue on this Mac** may create only symbolic references to the recorded
   original sources. It must not silently copy or hardlink media.
3. **Another editor** copies each unique recorded original once, verifies it
   with SHA-256, and keeps the result local until the operator moves or shares
   it.
4. Bind each supervised package job to an immutable manifest prepared before
   the job row. The worker may consume that bound snapshot but must not derive
   its package from later live Review state.
5. Allocate a collision-free package ID and versioned final path. Build in a
   same-filesystem hidden staging directory, preserve prior complete packages,
   and promote only a fully validated package atomically.
6. Package organization uses relative `members.csv` references into one
   central `Media/` directory. It may include Highlights, authoritative saved
   match groups, and operator-confirmed tags without duplicating media or
   changing Review decisions.
7. Reject and Undecided remain outside media. Reject stays in the decision
   maps; Undecided stays outside both media and maps.
8. The production UI must preserve the approved no-work-on-entry boundary,
   target-specific consequences, keyboard operation, responsive containment,
   durable status, safe Reveal, and honest editor-interchange claims.

## Implementation boundary

Authorization is limited to Desktop Handoff and the minimum package-builder,
job-manifest, destination-safety, copy-verification, organization, state, and
Reveal substrate required by the normative contract.

This decision does not redesign Ingest, Review, Deliver, Library, Activity,
Settings, Help, Hosted Review, Public Entry, analysis methodology,
publication, distribution, or storage lifecycle. It does not authorize an
assembled timeline or editor-specific project format and does not claim that
another editor received, opened, or found the package useful.

## Evidence and adoption boundary

Mechanical checks may establish conformance of source membership, versioned
maps, reference and copy behavior, immutable job inputs, recovery state,
keyboard interaction, responsive layout, release staging, and the packaged
Tauri encounter.

Production adoption remains open until the operator inspects the exact
candidate. Real-editor utility remains separately open until the bounded
second-Mac CapCut encounter in the implementation contract is performed and
recorded against an exact package ID and app revision.

## Rollback

Before production adoption, remove the new Handoff renderer and job type while
preserving Decision 0046 as the approved design record.

After any package job has run, rollback must not delete or rewrite recorded
sources, Review decisions, rationale, trims, corrections, confirmed facts,
job history, completed versioned packages, verified copied media, maps, or
recovery staging. A rollback must never present a same-Mac reference package
as portable or claim an editor, recipient, upload, or send succeeded without
separate evidence.
