# Unsigned cross-platform beta-test deployment — 2026-07-29

Result: **PASS for exact public artifact transport and the live unlisted test
surface. Native installation, Windows execution, support, compatibility,
signing, beta readiness, and release readiness remain open.**

Authority:
[Decision 0055](../../../../decisions/0055-unsigned-cross-platform-beta-test-distribution.md)

## Artifact publication

The canonical artifact-publication receipt is
[`docs/provenance/receipts/beta-artifact-publication-2026-07-29.json`](../../../provenance/receipts/beta-artifact-publication-2026-07-29.json),
SHA-256
`72fac990d8dc0a22dc9c2385c2590c896926a43dc930b567e04945e998cbd46e`.

Both authenticated R2 reads and separate public full-byte downloads matched
the local artifact SHA-256 values. Public HEAD responses returned the exact
byte count, content type, and `Accept-Ranges: bytes`. Multipart ETags are
retained only as transport metadata, not treated as content hashes.

| Platform | Exact test artifact |
| --- | --- |
| macOS arm64 | Source `310b7be6650e4eb6bc402cf11a2e03ce0b438a5c`; `Film-Room-0.1.0-arm64-unsigned.dmg`; 576,186,680 bytes; SHA-256 `be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e`; candidate-receipt SHA-256 `a1ab10a88577ed0cffe2bf251efd0f1596cab7b9022e1e3ea77d3954abf41217`; [public download](https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/be4c58a8/Film-Room-0.1.0-arm64-unsigned.dmg) |
| Windows x64 | Source `ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca`; `Film-Room-0.1.0-x64-unsigned-setup.exe`; 243,150,747 bytes; SHA-256 `82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280`; candidate-receipt SHA-256 `69bd5ea2e864e64f71255c14cf05f8e7b8385a6fac8e1d2d1835f1d8eecdfe6a`; [public download](https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/82bf84f2/Film-Room-0.1.0-x64-unsigned-setup.exe) |

Authenticated listing and public `404` checks established that both exact keys
were absent before upload. Upload used client-enforced immutable/no-overwrite
mode. That is the recorded no-clobber discipline; no server-atomic
conditional-create guarantee is claimed. Older objects were not overwritten.

## Cloudflare Pages deployment

- Project: `film-room-portal`
- Environment: `preview`
- Branch: `private-beta-kit`
- Stable unlisted URL:
  `https://private-beta-kit.film-room-portal.pages.dev`
- Exact deployment URL:
  `https://e3037256.film-room-portal.pages.dev`
- Deployment ID:
  `e3037256-9ef4-4247-be1c-ac1b2328a600`
- Source commit:
  `a628ca0e92814da11c25cea3a415a355f9c02b38`
- Source dirty: `false`
- Commit message:
  `Publish exact unsigned macOS and Windows beta-test artifacts`
- Created:
  `2026-07-29T14:33:34.064496Z`
- Deploy stage:
  `success` at `2026-07-29T14:33:35.453684Z`
- Deploy client:
  Wrangler `4.50.0`

The site was built directly from the clean commit and deployed with an explicit
branch. The repository's broader `deploy:portal` command was not used, so this
deployment did not run its report-copy step and did not target the Pages
production branch.

## Commit-bound verification

The exact deployed source commit passed:

- `npm run vision:v2:check`;
- `bash scripts/release-check.sh contracts`: 102 pytest tests, every standalone
  contract, 65 test files accounted for, 0 orphaned, and all 18 gates
  dispatched;
- portal typecheck: 0 errors, 0 warnings, 0 hints;
- portal static build: 5 pages;
- strict copy audit: 0 findings;
- recipient-safety portal lint: clean;
- portal walk: 5 populated views and no dead end;
- launch contract: 10 lifecycle states owned and gated; and
- Windows structural contract: pass, with the native Windows encounter still
  open.

The local 1440-pixel and 390-pixel page renders showed both download cards
without horizontal overflow. The download surface retained the approved
desktop and beta-site product narrative and used synthetic screenshots only.

## Live readback

Both the stable alias and exact deployment:

- returned `200 OK` and `text/html`;
- returned `X-Robots-Tag: noindex, nofollow`;
- rendered `noindex, nofollow, noarchive, nosnippet`;
- served a `robots.txt` containing exactly `User-agent: *` and `Disallow: /`;
- rendered both exact artifact URLs, filenames, byte counts, SHA-256 values,
  source revisions, candidate-receipt hashes, and the shared publication
  receipt hash;
- omitted every audited retired macOS and Windows artifact identity;
- rendered two direct download controls and two independent checksum controls;
- copied the matching macOS and Windows SHA-256 values from those controls;
- produced no browser console errors; and
- had zero horizontal overflow at 1440 and 375 CSS pixels.

The Cloudflare deployment record independently reports environment `preview`,
branch `private-beta-kit`, source `a628ca0`, and clean source metadata.

## Evidence boundary

This receipt proves public transport and exact live-page binding only.

The macOS app has only a linker-generated ad-hoc signature. It is not Developer
ID signed, notarized, stapled, or accepted by Gatekeeper; a manual-open or
security warning is expected. No clean-account install is claimed.

The Windows installer is unsigned and has W2 structural evidence only. It has
never run on Windows. SmartScreen, installation, launch, bundled-runtime,
folder-picker, workflow, recovery, uninstall, performance, accessibility,
native-feel, compatibility, and support findings remain open for the W3
tester encounter.

The artifacts come from different source revisions. Availability does not
close the same-revision cross-platform gate, create a support commitment,
authorize signing, or establish beta or release readiness. The page is
public-with-link and unlisted; it is not authenticated or confidential.
