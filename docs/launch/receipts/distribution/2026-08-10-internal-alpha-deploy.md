# Internal-alpha download page deploy — 2026-08-10

Result: the current macOS DMG and Windows EXE are live on the unlisted Film
Room page.

## Exact deployment

- Authority: [`decisions/0064-internal-alpha-distribution.md`](../../../../decisions/0064-internal-alpha-distribution.md)
- Source commit: `6c339659c09f4eec5d1a5f6f859a002f3a17b471`
- Pages project and branch: `film-room-portal` / `private-beta-kit`
- Deployment: `485aedba-9b60-4d96-bdc6-30fe7b60ee15`
- Stable page: <https://private-beta-kit.film-room-portal.pages.dev>
- Exact page: <https://485aedba.film-room-portal.pages.dev>

## What is live

- [macOS DMG](https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/8468210c/Film-Room-0.1.0-arm64-signed-notarized.dmg)
  — 559,705,065 bytes; SHA-256
  `8468210c8a525543b04324bd7108bbe1463666814cefa31cfdb1a703a8a3e012`.
  It is Developer ID signed, Apple-notarized, and stapled.
- [Windows x64 EXE](https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/73ebb4f0/Film-Room-0.1.0-x64-setup.exe)
  — 243,113,645 bytes; SHA-256
  `73ebb4f0189775495cf3c0a3a1b44200d9854d6c0888a671fa90c393efb59876`.
  It is unsigned and is labeled that way on the page.

## Readback

The stable alias and exact deployment URL both returned `200`, contained both
new hash-bound download links, omitted the retired unsigned macOS link and
held-candidate language, and returned `X-Robots-Tag: noindex, nofollow`.
The complete authenticated and public byte readback for both downloads is in
[`internal-alpha-artifact-publication-2026-08-10.json`](../../../provenance/receipts/internal-alpha-artifact-publication-2026-08-10.json).

This is public-with-link internal-alpha distribution for people the operator
invites. It is not a general public launch or a support promise.

## Superseded by the 2026-08-11 redeploy

The macOS artifact above was replaced by the AGPL-correct build at
`188b017` — the first whose bundle carries `LICENSE`, `NOTICE.md`, and an
in-app notice naming Ultralytics. Both readbacks were re-run against the new
object, authenticated and public, and both returned
`8468210c8a525543b04324bd7108bbe1463666814cefa31cfdb1a703a8a3e012`.

The page was redeployed twice on 2026-08-11: once for the Cutting Board rename
and once to correct the `FR` monogram and the social card.

**The published set is mixed.** Windows remains the pre-licence build at
`ee46629` and does not carry the licence material. Rebuilding it is outstanding.

Bound digest: `ad638cb60c33d786bcaed45c51072e22ccb0bb2a2d85a6619e3052f3bb876aea`

Bound digest: `1274e1595f151bdec6b57a416db2028939a6e41c33156854f1298bd693f7f880`
