# Handoff — rebuild and republish the macOS DMG

> **DISCHARGED 2026-08-12.** `0a98722c` is live. This file is kept as the record
> of what the task was and how it was verified; the outcome and its corrections
> are in the receipts. Two things it got wrong are marked inline below.

Trigger: **cross-session dispatch**, topic-scoped. Written from
`/Users/operator/Workspace/dev/wip/cutting-board` on 2026-08-12 at `d70fd35`
(branch `fix-suite-drift`, PR #21 open).

This is not the session handoff. [`HANDOFF.md`](../HANDOFF.md) at the repo root is
that, and it stays authoritative for everything else. This file covers one task:
re-running the Decision 0067 phase 6 release sequence to repair a defect in the
published artifact.

## Why this exists

**The DMG people are downloading right now tells them the wrong place to find the
FFmpeg source.**

`Cutting-Board-0.1.0-arm64-signed-notarized.dmg` embeds a `NOTICE.md` that says
the corresponding source ships at
`Film Room.app/Contents/Resources/legal/dist/ffmpeg-source`. The bundle they
install is `Cutting Board.app`, so that path does not exist. The source *is* in
the bundle — only the pointer names the wrong app.

GPL and AGPL both turn on a recipient being able to find corresponding source. A
notice naming a path that isn't there fails at exactly that, which is why this is
worth a rebuild rather than a footnote.

**Confirmed by opening the shipped artifact, not by reading the commit that
fixed it.** The published DMG is still on disk at
`apps/shell/src-tauri/target/release/bundle/macos/Cutting-Board.dmg` and hashes to
`585bcfd8…`, the published value. Mounted read-only on 2026-08-12:

- `NOTICE.md` line 31 names `Film Room.app/Contents/Resources/legal/dist/ffmpeg-source`
- the source is really at `Cutting Board.app/Contents/Resources/legal/dist/ffmpeg-source`

So the corresponding source ships and is complete. Only the pointer is wrong,
which is the difference between a compliance defect and a compliance failure —
worth stating plainly if anyone asks.

**It is not one line, and not one file.** Grepping the whole shipped compliance
set found twelve stale occurrences across four files:

| Shipped file | Stale `Film Room` lines |
|---|---|
| `NOTICE.md` | 3, 8, 28, **31**, 52 |
| `FFMPEG-NOTICE.md` | 3, 4 |
| `FFMPEG-NOTICE-WINDOWS.md` | 3, 5, 7 |
| `SOURCE-STATUS.yml` | 8, 53 |

Line 31 is the only one that misdirects a recipient; the rest are the product
naming itself, stale but harmless. `e5172dd` corrected all four files in the
repo, because they are read as one set. `git merge-base --is-ancestor 930d8a6
e5172dd` confirms that fix landed after this artifact was built.

## Before you start

**Decision 0069 requires a person to look at captures before a release.** It
retired the mechanical visual gate and put nothing in its place, deliberately, and
says so: "the absence of a gate should be read as an absence, not as a
lighter-weight gate." Eighteen captures are staged at
`~/Desktop/cutting-board-baselines-for-verdict` with a READ-ME. Two of them are
the adversarial stress fixture and are *supposed* to look broken.

That verdict is the operator's and it is the only precondition. It was still
outstanding when this was written — check with them before building.

The social campaign no longer waits on this. `free-and-open`, the post that made
the licence claim, was dropped rather than delayed, so nothing external has a
deadline attached to this rebuild.

## The sequence

Derived from the phase 6 receipts, not invented. Read
`docs/provenance/receipts/macos-signed-notarized-cutting-board-2026-08-11.json`
and `docs/provenance/receipts/cutting-board-artifact-publication-2026-08-11.json`
first — they are the shape of what you are about to produce again.

0. **A build of the current artifact is already on disk** at
   `apps/shell/src-tauri/target/release/bundle/macos/Cutting-Board.dmg`
   (`585bcfd8…`, 568,348,301 bytes). It is the published one. Do not overwrite it
   until you have the replacement verified — it is the only local copy of what
   recipients currently have, and it is what makes the "before" side of the
   verification below reproducible.
1. **Build** on a clean `main` that contains `e5172dd`.
2. **Sign** with `Developer ID Application: Abelino Chavez (34VZ63G58M)`.
3. **Notarize** the app and the DMG. Keychain profile is **`filmroom-notary`**,
   not `notarytool` — the obvious guess is wrong.
4. **Staple** both.
5. **Verify the fix is actually in the bundle** — see below. Do this before
   uploading, not after.
6. **Upload** to R2 under a new hash-bound key. The new build has a new sha256,
   so the key changes: `releases/0.1.0/<first8>/Cutting-Board-0.1.0-arm64-signed-notarized.dmg`.
7. **Read back** from both the authenticated and the public URL, and hash both.
   The phase 6 receipt did full readbacks rather than trusting the upload; match
   that.
8. **Update** `apps/portal/src/lib/beta-release.ts` — `filename`, `bytes`,
   `sha256`, and the URL, currently lines 55–59.
9. **Deploy** with `npm run deploy:portal`.
10. **Write the receipts.** Two: a signing/notarization candidate receipt and an
    artifact-publication receipt, both following the schemas the 2026-08-11 pair
    use.

## The verification that matters

Everything else in this task is a re-run. This step is the reason for it, and it
is the one the previous release had no way to catch:

This exact sequence was run against the current artifact, where it reproduces the
defect. Run it against the new one, where it must come back clean:

```bash
hdiutil attach -readonly -nobrowse apps/shell/src-tauri/target/release/bundle/macos/Cutting-Board.dmg
```

```bash
L="/Volumes/Cutting Board/Cutting Board.app/Contents/Resources/legal"; grep -rn "Film Room" "$L" --include="*.md" --include="*.yml"; ls -d "$L/dist/ffmpeg-source"
```

```bash
hdiutil detach "/Volumes/Cutting Board"
```

Expected on the repaired build: **no output from the grep**, and the
`ffmpeg-source` directory listing succeeding. Against the current artifact the
grep returns the twelve lines tabled above, so a clean result is a real signal
rather than a passing no-op.

If any `Film Room` line survives, the build did not pick up `e5172dd`, and
everything after this point would republish the same defect under a new hash.
Stop there.

The `ls` is not redundant with the grep. A notice naming the right path and a
directory that isn't there is a second failure mode, and the grep cannot see it.

## Traps that have already cost time

- **`wrangler r2 object put` cannot do this upload.** It refuses at 533 MiB. The
  S3 path below is required, not merely the historical one — `rclone` worked. The
  access key id is the *token id*, which `/user/tokens/verify` returns, so no
  second 1Password lookup is needed.
- **The R2 S3 secret is the SHA-256 of the token value, not the token.** Capture
  the token into a variable first — `$( )` strips the trailing newline. Piping
  `op` straight into `shasum` hashes the newline as well and produces
  `SignatureDoesNotMatch`, which surfaces first as a misleading
  `HeadObject 403 Forbidden`. Credentials: a 1Password item
  in the operator's vault.
- **`deploy:portal` must stay pinned to `--branch private-beta-kit`.** The public
  page is not served by the Pages project's production environment.
  `apps.ninochavez.co/*` runs through a Worker, `apps-ninochavez-router`, which
  proxies `/cutting-board` to `private-beta-kit.film-room-portal.pages.dev` — a
  *preview* alias. The pin is already in `package.json`. Do not "fix" it by
  deploying from `main`; that was already diagnosed once (`02c7cd3`).
- **Do not delete the superseded R2 object.** Phase 6 left the prior artifact in
  place at its own key and recorded that it did. Keys are hash-bound, so a new
  upload never overwrites an old one.
- **`op` can hang** for minutes on this machine waiting on a desktop
  authorization prompt. Background it rather than blocking a foreground command.

## What does not change

- **Bundle identifier `com.filmroom.shell`** and executable `film-room-shell`.
  Decision 0067 holds the identifier as persisted identity — changing it orphans
  every installed library, including the imported `Club One` event.
- **The Windows installer.** Still `Film-Room-0.1.0-x64-setup.exe`, unsigned,
  named for the old product. Deferred by operator direction 2026-08-11; needs a
  Windows machine. Leave its entry in `beta-release.ts` alone.
- **The version number.** This is 0.1.0 rebuilt, not 0.1.1.

## Known-pre-existing, not caused by you

`tests/capture_look_feel_documents.cjs` fails on `pipeline/help.html` —
`.doc-page` contains no `h1`, so the title computes at 15px against an expected
30px. Recorded in the phase 6 signing receipt as a capture blocker. The rename
touched neither the heading nor the font-size tokens.

The Python suite is 71/71 as of `d70fd35`; if something there fails, it is new.

## Out of scope for this document

The durable record is `decisions/`, the receipts under `docs/launch/receipts/`
and `docs/provenance/`, and `METHODOLOGY-AMENDMENTS.md`. This file is momentary.
Where it and a decision disagree, the decision wins.

<!-- Convention: $BLUEPRINT_HOME/template/methodology/handoff/handoff-template.md
     Pattern: $BLUEPRINT_HOME/docs/patterns/operator-handoff-pattern.md -->
