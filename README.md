<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="Cutting Board moves locally owned media through ingest, review, inspection, and delivery while keeping every editorial decision with the operator.">
</p>

# Cutting Board

Cutting Board is the prep station between the camera and the editor, for a solo
sports or event media operator. It orders attention across owned footage,
supports fast human review, and carries the operator's decisions into organized
local outputs.

It is not an automatic editor, athlete-identification system, coaching tool,
or publisher. Cutting Board is developed in a private repository, and the source
corresponding to each shipped build is published under AGPL-3.0
(see [Access](#access)).

## Product loop

| Stage | Operator job | Product responsibility |
| --- | --- | --- |
| Ingest | Choose the event and owned source media | Preserve scope, source identity, and provenance |
| Review | Mark Keep, Highlight, Reject, or Undecided | Order attention without deciding what is good |
| Inspect | Play, shuttle, trim, correct, and explain | Keep frame-accurate work stable and nondestructive |
| Deliver | Choose the useful output | Organize local media, reports, reels, and editor handoff |

The operator remains the authority at every stage. Review opens in capture
order; nothing scores, ranks, tags, or orders clips for attention.

## Current state

`main` contains the consolidated private beta candidate. Mechanical checks
cover the desktop shell, portal, media pipeline, packaging, and release
contracts. They do not replace native-device, compatibility, accessibility,
operator-encounter, signing, or release approval.

Start with:

1. [Solo-first, local-first](decisions/0001-solo-first-local-first.md) for the product boundary.
2. [Core main consolidation](decisions/0034-core-main-consolidation.md) for the current baseline and its open gates.
3. [Terminology](docs/terminology.md) for the user-facing vocabulary.
4. [Decisions](decisions/) for the accepted and superseded product and technical choices.

## Repository map

| Path | Purpose |
| --- | --- |
| `apps/shell/` | Native desktop shell and release tooling |
| `apps/portal/` | Evidence and decision portal |
| `pipeline/` | Local media preparation, review support, reporting, and rendering; `pipeline/vision/` and `pipeline/extract/` are retired research code kept as provenance |
| `docs/` | Product guidance, terminology, and operating runbooks |
| `decisions/` | Decision records and amendments |
| `tests/` | Contract, recovery, and bounded mechanism checks |

## Common checks

```sh
npm install
npm run typecheck
npm run copy:check
npm run manifest:gate
npm run release:check
```

Passing a mechanical check does not close an operator-review or release gate.

## Access

Development happens in a private repository. The source corresponding to each
shipped build is published under AGPL-3.0 at
[github.com/nino-chavez/film-room-oss](https://github.com/nino-chavez/film-room-oss).
Earlier builds bundled Ultralytics and YOLO weights, which led to AGPL-3.0.
Builds after [Decision 0070](decisions/0070-retire-local-vision-analysis.md)
do not include them; the licence is unchanged, and keeping AGPL-3.0 for new
builds is the operator's decision ([Decision 0065](decisions/0065-no-buyer-posture-and-agpl-publication-path.md)).

Downloads are public at
[apps.ninochavez.co/cutting-board](https://apps.ninochavez.co/cutting-board)
([Decision 0068](decisions/0068-public-alpha-distribution.md)). It is still an
alpha. Expect rough edges, there is no support channel and no response schedule,
and the Windows installer is unsigned and has never been run on Windows.

The public record explains the product boundary and provides a contact route for
a walkthrough:
[ninochavez.co/work/film-room](https://ninochavez.co/work/film-room).

## On the two names

`Film Room` was the name through 2026-08-11, when
[Decision 0067](decisions/0067-adopt-cutting-board.md) adopted **Cutting Board**.
Both names appear in this repository on purpose:

- **Cutting Board** — the product, everywhere a user can read it.
- **Film Room** — the historical record. `decisions/` and `docs/provenance/`
  say it because that is what the product was called when they were written, and
  rewriting history to match a new name is the same error as recomputing a hash
  to fit a rename.
- **`film-room`** — the internal slug: this repository, the package, the portal
  project, the env-var prefix, and the `com.filmroom.shell` bundle identifier.
  The identifier is persisted identity; changing it orphans every installed
  library. It stays until a migration plan exists.

The distributed build still installs as `Film Room`. It is signed, notarized,
and hash-bound, so the name moves on the next release rather than retroactively.
Renaming the published repository and rebuilding the distributed artifact are
the last two steps of that decision's sweep and have not happened yet.
