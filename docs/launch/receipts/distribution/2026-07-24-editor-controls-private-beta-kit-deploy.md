# Editor-controls private-beta kit deployment — 2026-07-24

Result: **PASS for the unlisted share kit and exact download binding; recipient
installation remains open**

## Deployment

- Cloudflare Pages project: `film-room-portal`
- Environment: preview
- Branch alias: `private-beta-kit`
- Stable unlisted URL:
  `https://private-beta-kit.film-room-portal.pages.dev`
- Exact deployment:
  `https://1589be2c.film-room-portal.pages.dev`
- Product reference shown on the page: `7948f9e`
- macOS download SHA-256 shown on the page:
  `d180f1dec4071b92ab8d26c3ca09d5465575e53a68498443823f12d67b42e4b4`
- macOS artifact bytes shown on the page: `542951511`
- macOS download:
  `https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/d180f1de/Film-Room-0.1.0-arm64.dmg`

The existing Windows beta URL, checksum, unsigned-beta warning, and
verification instructions remain unchanged.

## Build and content verification

Before deployment:

- `astro check` reported 0 errors, warnings, or hints;
- the static Astro build completed;
- the strict encounter copy audit reported 0 findings;
- the recipient-safety scan reported clean;
- the portal walk reported five populated views and no dead end; and
- the built page contained the exact new macOS URL, checksum, size, date, and
  product reference.

The page terminology now matches the shipped application stages:
`Ingest → Review → Deliver → Handoff`. The stable alias and exact deployment
both returned `200 OK`. Live readback proved the new download binding and the
`X-Robots-Tag: noindex, nofollow` header. The document itself also carries
`noindex`, `nofollow`, `noarchive`, and `nosnippet`.

## Evidence boundary

The beta kit explains Film Room's functional intent, the analysis-versus-human
decision boundary, install steps, checksum verification, local-data behavior,
known beta limits, and evidence-preserving feedback instructions. It is
public-with-link and deliberately unlisted; this is discovery friction, not
authentication.

This receipt proves that the share kit and download are reachable and bound to
the exact artifact. It does not prove that a recipient installed, understood,
or completed Film Room successfully.
