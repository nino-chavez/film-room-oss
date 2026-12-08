# Current beta-surface deployment — 2026-08-10

Result: **PASS for the current unlisted product explanation and exact live-page
binding. The August 10 signed DMG remains unpublished.**

Authority:
[Decision 0063](../../../../decisions/0063-current-beta-surface-and-signed-candidate-hold.md)

## Cloudflare Pages deployment

- Project: `film-room-portal`
- Environment: `Preview`
- Branch: `private-beta-kit`
- Stable unlisted URL:
  `https://private-beta-kit.film-room-portal.pages.dev`
- Exact deployment URL:
  `https://e7bd4714.film-room-portal.pages.dev`
- Deployment ID:
  `e7bd4714-1391-49e5-ba3d-599779275a29`
- Source commit:
  `56652eaf9420d1098d837f8d29e1c1d4053931aa`
- Source tree:
  `8395f7d27c35593f118c0c5031653676a6f691d2`
- Source dirty: `false`
- Commit message:
  `release: refresh current Film Room beta surface`
- Wrangler: `4.120.0`
- Live readback began: `2026-08-10T15:43:13Z`

The site was built from the clean source commit and deployed with the explicit
preview branch. The broad `deploy:portal` command was not used, so the
deployment did not target the Pages production branch or run the unrelated
report-copy step. No DMG or Windows installer was uploaded during this
deployment.

## Commit-bound verification

The deployed source passed:

- `python3 tests/test_private_beta_distribution_kit.py`;
- portal typecheck with 0 errors, 0 warnings, and 0 hints;
- portal static build with 5 pages;
- strict copy audit over 7 rendered files with 0 findings;
- focused pytest over the beta-distribution and visual-system suites: 12
  passed;
- recipient-safety portal lint over 23 files;
- portal walk over 5 populated views with no dead end; and
- `git diff --check`.

The current Review image is a 1440 by 900 capture made from 99 disposable
synthetic portrait clips. Its SHA-256 is
`3eed9121cf228afb69011e8e97134cce09de90dbe6a780fbdb915254702f89d0`.
No imported `Club One` footage, path, frame, or thumbnail appears in it.

## Live readback

The stable alias and exact deployment returned `200 OK`, `text/html`, and
`X-Robots-Tag: noindex, nofollow`. The rendered page retained the
`noindex, nofollow, noarchive, nosnippet` meta instruction. `robots.txt`
returned exactly:

```text
User-agent: *
Disallow: /
```

The live page rendered:

- `Product preview updated August 10. Published downloads are unchanged.`;
- the current signed candidate filename
  `Film-Room-0.1.0-arm64-signed-notarized.dmg`;
- the candidate DMG SHA-256
  `9151bef713d44a171bcfe93fbb80b785fd4f65be8640d2bed8523c8dbf438785`;
- the explicit status `Not downloadable yet`; and
- exactly two R2 download links, both belonging to the July 29 unsigned test
  artifacts.

The rendered HTML contained no link whose target names the signed-notarized
candidate. HEAD readback kept the published macOS artifact at `200 OK`,
576,186,680 bytes, and `application/x-apple-diskimage`; it kept the published
Windows artifact at `200 OK`, 243,150,747 bytes, and
`application/vnd.microsoft.portable-executable`.

An immediate stable-alias image read briefly returned the prior 659,215-byte
image with SHA-256
`2e2b843a5b2b618d519b0a68fc5aa5d30455353f3a99c7b6e35a09f50ea84e43`
while the alias propagated. The exact deployment and a repeated stable-alias
read then both returned the current 125,383-byte image with SHA-256
`3eed9121cf228afb69011e8e97134cce09de90dbe6a780fbdb915254702f89d0`.

## Evidence boundary

This receipt proves the current page bytes, synthetic image, no-index controls,
and exact published-download links. It does not prove a clean-account install,
support, compatibility, model quality, beta readiness, release readiness, or a
license disposition.

The August 10 macOS candidate is Developer ID signed, Apple-notarized,
stapled, and mechanically verified on the build Mac. Those facts are recorded
separately in
`docs/provenance/receipts/macos-signed-notarized-2026-08-10.json`. Decision
0063 keeps its publication withheld until Film Room has verified Enterprise
authority, an explicit whole-project AGPL publication decision and compliance
plan, or the approved Film Room-owned engine cutover.
