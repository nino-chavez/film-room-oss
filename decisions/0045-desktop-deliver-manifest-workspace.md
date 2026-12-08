# Decision 0045 — approve manifest-first Desktop Deliver for implementation

Status: accepted by the operator on 2026-07-27. This closes the Desktop Deliver
prototype design gate for the exact candidate fingerprinted below and
authorizes bounded production implementation. It does not approve the
production encounter, native feel, accessibility, distribution, recipient
delivery, or release readiness.

## Context

Production Deliver had accumulated individually valid capabilities into one
long page: local renders, archive transfer, gallery publication, workbench
construction, disk release, a highlight reel, an event report, policy
maintenance, artifact history, and a full editor for every caption draft.
Their equal visual weight obscured the operator's current job and blurred
recipient outputs with source handling, editor handoff, publication, storage
lifecycle, and global work history.

The revised prototype treated Deliver as one bounded output-preparation task:

```text
Choose output → inspect exact manifest → adjust by exception
→ generate locally → recover if needed → reveal files
```

The prototype retained the manifest-before-generation and local-first
requirements while reorganizing the surface around one selected recipient
output. After inspecting that exact candidate in the live browser, the
operator stated: “approved”.

## Exact approved prototype

Approval applies to the prototype served at:

```text
/prototype/desktop-deliver/
```

The checkout was intentionally dirty, so these SHA-256 fingerprints identify
the approved candidate:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-deliver/index.html` | `52a6c1cefad1d593c8a8613f7021188e943209470200b92cd3cc86b997430095` |
| `prototype/desktop-deliver/styles.css` | `b26db716c020f97985fdc9888a54dda2efbdf82cc29717b4dc789a793b01ad07` |
| `prototype/desktop-deliver/app.js` | `fcca7bfb340b57350fb84bbe03b519df833c159b5c4f65f179e0b5dcbb2e94d1` |
| `prototype/desktop-deliver/BRIEF.md` | `2a09e3407a8c0ce569ee991db78ed5db7df7d2a262ef05ceb61dc470f5088f51` |
| `prototype/desktop-deliver/README.md` | `b6979d55d351b426bdcfb2f7e6337840b3852fea748abeab7f6d44e20e8b41a2` |
| `prototype/desktop-deliver/playwright.config.mjs` | `69b301dfc70773b8b9a1c4bea0c366dd8799833bef0b27c977bb9f85927bf39e` |
| `prototype/desktop-deliver/prototype.spec.mjs` | `a326a017f83b67359093158fff1ada7fe2b456b44668f1617e48edf6e15ef22a` |

Fourteen synthetic prototype checks passed. They covered initial orientation,
all five outputs, output and manifest keyboard navigation, playback,
per-output exclusion, incomplete Review, running, failed and complete jobs,
private-report truth, bounded caption editing, recorded artifacts, removal of
the old control-room peers, the primary keyboard action, 1440×900, 800×600,
and a 720×450 effective viewport for 200 percent zoom. Those checks challenge
the candidate; the operator statement above is the approval receipt.

## Decision

1. Desktop Deliver is an **output-preparation workspace**, not a pipeline
   dashboard or a second Review pass.
2. The current event, Review progress, selected output, exact membership,
   destination, consequence, and next action remain legible.
3. The output rail contains:
   - **Reviewed clips**;
   - **Highlight reel**;
   - **Event report**;
   - **Caption drafts**; and
   - **Generated files**.
4. Choosing an output changes one central manifest and one bounded
   output-specific utility region. It does not reveal a longer page of peer
   controls.
5. Saved operator decisions, trims, corrections, confirmed tags, and event
   facts derive membership and output treatment:
   - Reviewed clips include Keep and Highlight;
   - Highlight reel includes clips the operator marked Highlight;
   - Reject and Undecided are excluded from recipient media outputs;
   - private reports use recorded event facts and artifacts; and
   - caption drafts use confirmed facts and operator rationale, never
     unconfirmed detector hints as asserted copy.
6. Deliver does not ask the operator to re-decide the corpus. The operator may
   exclude a clip from the selected output without changing its Review
   decision. One clip may belong to more than one output.
7. Reviewed clips and Highlight reel expose playable, keyboard-navigable,
   uncropped portrait manifests. Highlight order is explicit and
   operator-adjustable.
8. Output settings remain bounded to the current output:
   - Reviewed clips: delivery name, destination, format, and event look;
   - Highlight reel: reel name, aspect, order, and window treatment;
   - Event report: recipient title, included facts, and private-frame warning;
   - Caption drafts: one selected editable draft, local approval, and copy; and
   - Generated files: recorded local artifacts, sidecars, and Open or Reveal
     actions.
9. Manifest precedes generation. The primary action names the exact count and
   local consequence. Source files remain unchanged and nothing uploads,
   publishes, sends, or posts automatically.
10. An incomplete Review explicitly excludes Undecided clips. The operator may
    generate the currently reviewed manifest intentionally or return to
    Review.
11. Queued, running, interrupted, failed, and completed work stays at the point
    of action. Progress names the current file; completed work remains usable;
    retry creates new recorded work without erasing history; and completion
    promotes the local artifact action.
12. Deliver retains standard Tab, Shift-Tab, Enter, Escape, copy, paste, and
    undo behavior. Up and Down move through the focused output rail; arrows
    move spatially through media manifests; Space plays or pauses the selected
    manifest clip; Command-Return or Control-Return activates the current
    primary action outside editable controls; and `?` opens the complete
    Deliver keyboard reference.
13. Source preparation remains in Ingest. Clip maps, source references, and
    editor packages remain in Handoff. Global job history remains in Activity.
14. Drive synchronization, gallery publication, editor-workbench construction,
    disk release, platform-policy maintenance, and global Activity history are
    not peer controls in this Deliver composition. This decision does not
    delete their substrate or independently authorize their relocation,
    publication, or storage-lifecycle behavior.

## Implementation boundary

The normative handoff is
[`docs/content/desktop-deliver-implementation-contract.md`](../docs/content/desktop-deliver-implementation-contract.md).

Production implementation is authorized only for Desktop Deliver and the
minimum manifest, job, artifact, caption, report, and event-scope behavior it
requires. Desktop Ingest, Review, Hosted Review, Public Entry, Library,
Handoff, analysis methodology, packaging, distribution, publishing, and
storage lifecycle are not redesigned by this decision.

The approved prototype is the composition authority. Older output-layer
requirements remain useful where they do not conflict with this decision, but
the prior monolithic Deliver page is evidence of capabilities rather than the
implementation foundation.

## Implementation status

A fingerprinted, mechanically verified production candidate is recorded in
[`docs/provenance/desktop-deliver-implementation-2026-07-27.md`](../docs/provenance/desktop-deliver-implementation-2026-07-27.md).
That record covers source, the exact Tauri release stage, output-integrity
contracts, responsive browser evidence, and corrected implementation findings.

Production approval is not claimed by this decision or the mechanical
evidence. Operator inspection and disposition of that exact production
encounter remain open.

## Rollback

Before production adoption, remove the new Desktop Deliver implementation
authorization and contract while leaving the approved prototype as design
provenance.

After production adoption, restore the prior Deliver renderer without deleting
saved Review decisions, output exceptions, job history, completed artifacts,
sidecars, caption drafts, reports, sources, adjustments, or editor handoff
files. A rollback must not represent an existing artifact as uploaded,
published, sent, or received.
