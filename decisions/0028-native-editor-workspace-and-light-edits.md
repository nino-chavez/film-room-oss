# Decision 0028 — make Review a desktop editing workspace

Status: accepted for the isolated native-editor candidate based on exact
product revision `311b8f0b60d207b422aeb46ad858932fd7dea7aa`.

## Context

Film Room's visual tokens, component states, macOS titlebar, menus, folder
panel, focus treatment, and minimum-window behavior were audited and
implemented. The resulting product still composed those parts as a responsive
web document: a sticky page header, explanatory bands, a flowing card grid,
and large unused canvas around one clip. It did not provide the stable spatial
memory of the desktop media tools used as comparables.

The missing editing affordance was also substantive, not cosmetic:

- the planned owned transport and J/K/L plus I/O grammar in D4 never landed;
- trim existed only in the separate segmentation-QA queue;
- exposure, temperature, saturation, and contrast existed only inside the
  Publish render card as one event-wide look; and
- the album renderer selected reviewed clips but did not resolve the saved
  reel trim before encoding them.

An operator could therefore understand Review decisions without seeing where
to make the bounded light edits the product intends to own.

## Decision

1. A non-empty Review becomes a stable three-region desktop workspace:
   event/clip browser, selected source monitor, and selected-clip inspector.
   The global Ingest → Review → Publish → Handoff map remains visible.
2. The source monitor owns playback chrome. Space toggles play, J/K/L provide
   reverse/pause/forward shuttle, arrows step frames, and I/O set the selected
   clip's delivery in/out points. All operations have visible button
   equivalents, time readouts, focus states, and status announcements.
3. The inspector has explicit **Decision** and **Adjust** jobs. Decision keeps
   the existing Keep, Highlight, Reject, rationale, role, rights, and analysis
   facts. Adjust exposes:
   - nondestructive clip in/out;
   - per-clip exposure, temperature, saturation, and contrast;
   - neutral reset and before/after preview; and
   - a rendered truth-frame action through the same local ffmpeg semantics used
     by output.
4. Clip corrections are local, reversible substrate state. They do not rewrite
   source footage. Publish's existing grade is renamed and retained as an
   optional **event look** applied after clip correction to every delivery
   member.
5. The latest saved selected-clip trim governs album delivery, highlight
   rendering, and interchange. Existing reel-review trims remain a
   backward-compatible fallback. Album rendering must seek and bound the source before
   stabilization, grading, fades, and output QA.
6. The 25-column editing-desk CSV remains byte-compatible. Film Room's
   machine-readable edit plan may add clip-correction facts under its own
   versioned shape; a consumer that ignores them still receives exact trim
   bounds.
7. This is not a timeline editor. Film Room does not add tracks, transitions,
   titles, keyframes, multicam, compositing, or effect libraries. It owns only
   the fast preparation edits required before local delivery or handoff.
8. The active assisted-beta DMG and site remain frozen. This work happens on a
   separate branch and becomes a new observation candidate only after output,
   package, and native-window verification.

## Evidence boundary

Automated evidence must cover schema migration, adjustment validation and
reset, latest-trim persistence, browser pointer and keyboard interactions,
transport time bounds, before/after state, exact truth-frame failure behavior,
album ffmpeg seek/duration arguments, render metadata, unchanged CSV contract,
edit-plan correction facts, minimum-window layout, semantic names, CSP,
formatting, and packaged start/stop.

Rendered screenshots can establish composition and reachability. Only a fresh
native encounter can establish whether the workspace feels materially more
like a desktop media tool and whether an operator discovers trim and color
correction without coaching.

## Rollback

Revert this decision and its product/test/evidence commit. Existing source
footage and review rows remain intact. A database recovery copy is required for
mechanical rollback across the schema-version boundary; clip adjustments are
the only new state that an older product would not understand.
