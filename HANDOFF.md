# Handoff — Cutting Board, 2026-08-11

Trigger: **session restart**. Written from `/Users/operator/Workspace/dev/wip/cutting-board`
at `07aede6`; amended repeatedly on branch `fix-suite-drift`, which carries 11
commits not yet on `main` (PR #21).

Read this first, then [Decision 0067](decisions/0067-adopt-cutting-board.md) for the
rename's sweep order and [Decision 0069](decisions/0069-retire-the-hash-bound-visual-evidence-bundle.md)
for why the visual gate no longer exists.

## The one thing that is not written down anywhere else

**Project memory moved with the rename.** `~/.claude/projects/` keys off the
directory path, so the 2026-08-11 rename to `cutting-board` would have orphaned
every memory. They were copied to
`-Users-operator-Workspace-dev-wip-cutting-board` and the old key was left in place.
If a session opens here with no project memory, that is where it went.

**The transitional `film-room -> cutting-board` symlink is gone**, removed
2026-08-12 after confirming nothing resolved through it — zero worktree
registrations referenced the old path. A stale absolute path under the old name
now fails loudly instead of being silently masked, which is the point.

## What's done

Decision 0067 phase 6 is complete and published. Phases 1–4 landed earlier in the
day across PRs #11–#16; the list below is the release arc.

- [x] rename: derive the release tooling's product name instead of typing it (`4beaf97`)
- [x] release: record the first signed, notarized artifact named Cutting Board (`cfcbd93`)
- [x] rename: recapture fifteen baselines against the Cutting Board build (`ba2b7b1`)
- [x] release: publish the Cutting Board DMG and point the download page at it (`930d8a6`)
- [x] release: record the Cutting Board deploy, and the branch trap it exposed (`b8fc360`)
- [x] fix: pin the portal deploy to the branch the public router actually proxies (`02c7cd3`)
- [x] release: verify the pinned deploy branch against the live surface (`a2b85d7`)
- [x] fix: restore the missing-asset placeholder on Handoff and Deliver tiles (`a2139f7`)
- [x] fix: correct the in-bundle legal notices the phase 6 rename invalidated (`e5172dd`)
- [x] refactor: retire the hash-bound visual evidence bundle (`5b840b2`)
- [x] docs: correct the markdown that Decision 0069 made false (`8a96bef`)

## What's live

| Surface | State |
|---|---|
| `https://apps.ninochavez.co/cutting-board/` | canonical; serves `585bcfd8` |
| macOS DMG | `Cutting-Board-0.1.0-arm64-signed-notarized.dmg`, 568,348,301 bytes, signed + notarized + stapled |
| Windows EXE | **unchanged** — `Film-Room-0.1.0-x64-setup.exe`, unsigned, old name, labelled unsigned on the page |
| Public source mirror | `github.com/nino-chavez/film-room-oss`, synced through PR #28 (one squashed commit, 2026-12-08). Sync with `scripts/oss-sync.sh export <mirror-checkout>`; it never pushes. |

**The public page is not served by the Pages project's production environment.**
`apps.ninochavez.co/*` runs through a Worker, `apps-ninochavez-router`, which
proxies `/cutting-board` to `private-beta-kit.film-room-portal.pages.dev` — a
*preview* branch alias. `deploy:portal` now pins `--branch private-beta-kit`, so
this is handled; do not "fix" it by deploying from `main`.

## Local refs

- R2 credentials: a 1Password item in the operator's
  vault. The S3 secret is the **SHA-256 of the token value** — capture
  the token into a variable first (`$( )` strips the trailing newline). Piping `op`
  straight into `shasum` hashes the newline too and produces `SignatureDoesNotMatch`,
  which first presents as a misleading `HeadObject 403 Forbidden`.
- Notarization: keychain profile `filmroom-notary` (not `notarytool`).
- Campaign assets and publish queue live in `~/Workspace/dev/apps/letspepper` — see
  the cross-repo note below.

## What's pending

In dependency order. Item 1 unlocks 2 and 3.

1. **Operator visual verdict.** 18 captures are staged at
   `~/Desktop/cutting-board-baselines-for-verdict` with a READ-ME. Decision 0069
   retired the mechanical gate, so this is now a human review with no gate behind
   it — the captures are regenerable via `tests/run_*_visual.py` and are no longer
   committed. Two of the 18 are the adversarial stress fixture and are *supposed*
   to look broken.
2. **Rebuild and republish the DMG.** **DONE 2026-08-12.** `0a98722c` is live at
   `apps.ninochavez.co/cutting-board`, 559,209,668 bytes, signed + notarized +
   stapled. It repaired two defects, not one: the notice path, and the
   missing-asset placeholder from `a2139f7` that the published build never
   carried. Receipts under `docs/provenance/receipts/*notice-repair*` and
   `docs/launch/receipts/distribution/2026-08-12-notice-repair-deploy.md`.
   `585bcfd8` is superseded on the page and left in place at its own key.

   Two things it left behind. **No release gate covers in-bundle notice content** —
   `spctl`, `stapler validate`, and `verify-dmg-layout.sh` would each have passed
   the original defect; a property check belongs in `verify-bundle.py`. And
   `legal/dist/*/SOURCE-README.md` still name the old product, deliberately: they
   are hash-bound to a build that happened under that name and they name no path.

3. **Infrastructure rename (0067 phase 7).** GitHub `film-room` + `film-room-oss`,
   R2 bucket `film-room-beta-kit`, Pages project `film-room-portal`, and the
   `private-beta-kit.film-room-portal.pages.dev` alias. **Renaming the Pages project
   or that alias without updating `apps-ninochavez-router` in the same change takes
   the public download page down.**
4. **Windows installer.** **Deferred by operator direction, 2026-08-11.** Still
   unsigned and still named for the old product; requires a Windows machine. The
   `the-ask` caption already says so in plain words — "there's a Windows installer
   too, but it's unsigned and it has never been run on Windows" — so deferring it
   costs the campaign nothing.
5. **Social campaign** — **DONE. Both posts are live.**

   | Post | Posted | Media |
   |---|---|---|
   | `announce` | `2026-08-12T01:01:05Z` | `18100101745976323` |
   | `the-ask-carousel` | `2026-08-12T04:52:39Z` | `18073588403390681` |

   The twelve-day drip was collapsed to two posts. It had copied
   `poblano-2026-finale`'s five-anchor shape but stretched it from five days to
   twelve and dropped the dated event a countdown exists for, which left the three
   questions the campaign exists to collect sitting eleven days after anyone would
   have downloaded. letspepper PR #45.

   Every remaining queue item is `draft` and superseded. Nothing further is
   scheduled. `TRIGGER_KEY` on the Worker was rotated to publish the carousel
   early via `/run`; the value is not recorded anywhere, so rotate it again with
   `wrangler secret put` when `/run` is next needed.

   What comes next is not another post — it is whatever feedback arrives. Route it
   per the campaign doc: a dated entry under `feedback/` with its evidence class
   named, and a row in `feedback/TRIAGE.md`.

**Sequencing note.** The campaign no longer gates item 2, and item 2 no longer
gates the campaign. `free-and-open` — the post that made the licence claim and
sent people to read the source — was dropped rather than delayed, so the DMG
rebuild is now purely about repairing the artifact. Item 1, the visual verdict,
still gates it.

## Suite state

**71 of 71 pass.** Corrects an earlier draft of this file, which named one
failing test and called it pre-existing. There were three, and two were not
pre-existing. All are fixed on `fix-suite-drift`:

- `test_native_visual_prototype.py` — broken by PR #20 four commits earlier.
  Decision 0069 deleted `tests/visual/baselines/`, but four of those images were
  also the archived 0035 prototype's comparison-mode content, not only gate
  artifacts. They now live in the archive at `prototype/current-state/`.
- `test_audit_bundle_contract.py` — 0067 rename leftover. The build script was
  changed to derive the audit bundle name from `tauri.audit.conf.json`; the test
  still pinned the old literal. It now asserts the derivation and the property.
- `test_sample_contract.py` — two drifts, not the one the traceback reached.
  `package.json` moved when 01250e1 added a repo-wide `license` field, and is
  re-recorded with the reason written into `approval-candidate.yml`. The second
  is the real one: the 2026-08-10 identifier scrub (63c5126) overwrote the
  approved *handoff* proof frame with an unrelated 1304x1120 contact sheet while
  replacing two docs assets. The original 1920x1080 frame was restored from
  `63c5126~1` and hashes to the value the manifest already recorded. It is
  embedded in `docs/launch/receipts/sample/2026-07-22-pre-render-approval.md`,
  which had been showing the wrong picture since.

That scrub overwrote two files, not one. The second,
`feedback/archive/2026/07/22/g2-cold-walk/6-WARM-keys-panel-fixed-bottom-right.png`,
did carry what the scrub existed to remove — identifiable people at a real event,
sponsor tape, vehicles, the `jpo` identifier — so it was deleted rather than
restored, matching what its siblings 1 and 3 got. **That is why `g2-cold-walk/`
now runs 2, 4, 5 with 1, 3, and 6 missing.** The two dispositions are different on
purpose: the proof frame should never have been touched; this one should have been
deleted instead of overwritten.

The four images restored into `prototype/current-state/` were each opened and
checked before being tracked: synthetic events, placeholder thumbnails, no real
footage, no personal paths, no client identifiers. They were already published in
the `film-room-oss` mirror through PR #16 under `tests/visual/baselines/`, so the
move does not cross the publication boundary.

## Cross-repo: letspepper

The social campaign lives in `~/Workspace/dev/apps/letspepper`, and it is split:

- Campaign doc, render-kit templates, and 8 exported assets are committed on branch
  **`cutting-board-campaign`** (worktree at `.worktrees/cutting-board-campaign`),
  **unmerged**.
- The publish queue `scripts/social-publish/queue/cutting-board-announce.json` is
  **untracked in main's working tree**, because `queue/` is gitignored by design —
  the authoritative queue lives in Cloudflare KV and local files are regenerable.

Do not "clean up" by moving Cutting Board out of letspepper. That repo is the
multi-brand social hub: `accounts.json` registers `letspepper`, `flickday`, and
`ninophoto`, and the queue directory already carries several brands. Cutting Board
posts to `ninophoto`. Moving the queue out breaks the publisher, whose builders
hardcode `join(HERE, 'queue', ...)`.

## Out of scope for this document

This is a momentary handoff, not a status artifact. It does not replace
`decisions/` (the durable record), the receipts under `docs/launch/receipts/` and
`docs/provenance/`, or `METHODOLOGY-AMENDMENTS.md`. Where this file and a decision
disagree, the decision wins.

<!-- Convention: $BLUEPRINT_HOME/template/methodology/handoff/handoff-template.md
     Pattern: $BLUEPRINT_HOME/docs/patterns/operator-handoff-pattern.md -->
