# Deploy receipt — notice-repair republication, 2026-08-12

Authority: [Decision 0067](../../../../decisions/0067-adopt-cutting-board.md), rebuild
to repair the in-bundle legal notices the phase 6 rename invalidated. Operator
approved the outstanding visual verdict, which was the only gate.

## What is now live

| Surface | State |
|---|---|
| `https://apps.ninochavez.co/cutting-board/` | serves `0a98722c`, 559,209,668 bytes |
| Pages deployment | `aafda8e5.film-room-portal.pages.dev` |
| Branch alias the router proxies | `private-beta-kit.film-room-portal.pages.dev` |
| Windows EXE | unchanged — `Film-Room-0.1.0-x64-setup.exe`, unsigned, old name |

Deployed with `npm run deploy:portal`, which pins `--branch private-beta-kit`.
The pin is load-bearing: `apps.ninochavez.co/*` runs through the
`apps-ninochavez-router` Worker, which proxies `/cutting-board` to that
*preview* alias rather than to the Pages production environment.

## Verification, in the order it was run

1. Build output contains `0a98722c` — `apps/portal/dist/index.html`.
2. The new deployment serves it — `aafda8e5.film-room-portal.pages.dev`.
3. The branch alias serves it — `private-beta-kit.film-room-portal.pages.dev`.
4. The public host serves it — `apps.ninochavez.co/cutting-board/`, three
   consecutive fetches, `559,209,668` bytes advertised.
5. The link the page actually offers resolves — range request returns `206`.

**Step 4 initially read stale.** The first fetch of the public host still
advertised `585bcfd8` while the alias and the deployment already carried
`0a98722c`. A cache-busted query string returned the new hash immediately, which
located the staleness at the edge rather than in the deploy. It cleared on its
own within a minute and three consecutive plain fetches then agreed. No purge was
issued.

That ordering is the point: checking the deploy command's own success output
would have reported a clean deploy and said nothing about what a visitor sees.
Phase 6 learned the same lesson the hard way when a deploy landed on a branch the
router does not proxy.

## Superseded, not deleted

`585bcfd8` was verified still `200` immediately before the new upload and is left
in place at its own hash-bound key. Keys are hash-bound, so the new upload could
not overwrite it.

## Related receipts

- Signing and notarization: [`macos-signed-notarized-cutting-board-notice-repair-2026-08-12.json`](../../../provenance/receipts/macos-signed-notarized-cutting-board-notice-repair-2026-08-12.json)
- Artifact publication and transport: [`cutting-board-notice-repair-publication-2026-08-12.json`](../../../provenance/receipts/cutting-board-notice-repair-publication-2026-08-12.json)
