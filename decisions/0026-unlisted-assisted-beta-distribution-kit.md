# Decision 0026 — Unlisted assisted-beta distribution kit

Status: accepted for the controlled cold-install candidate

## Context

Film Room has an exact signed, notarized, stapled, and Gatekeeper-assessed DMG,
but a second operator cannot install it from repository receipts or a local
filesystem path. A public growth site would imply self-service compatibility,
support, and lifecycle maturity that the current human evidence does not prove.

The maintainer already uses Cloudflare Pages for share surfaces and Cloudflare
R2 for large media and album downloads. The 520 MiB DMG exceeds Wrangler's
single-object upload limit, while the established Cloudflare account-ops
credential can authenticate an S3-compatible multipart client.

## Decision

1. Publish a standalone Film Room assisted-beta kit as an unlisted Cloudflare
   Pages branch deployment. The page carries `noindex`, `nofollow`,
   `noarchive`, and a disallow-all `robots.txt`.
2. Store the exact DMG in a dedicated `film-room-beta-kit` R2 bucket rather
   than mixing application binaries with photography or LetsPepper media.
3. Upload the binary through R2's S3-compatible multipart path using the
   existing Cloudflare account-ops credential from 1Password. The credential is
   read into a process environment, never printed, written to disk, or committed.
4. Bind every download to a new immutable version/hash path. The current
   analysis-guidance candidate is
   `releases/0.1.0/456e5efe/Film-Room-0.1.0-arm64.dmg`; the prior `85324d4e`
   object remains unchanged for provenance and rollback.
5. Publish the exact file size, SHA-256, Apple-silicon/macOS boundary, install
   steps, local-data behavior, known beta limits, and remaining human gates on
   the same page as the download.
6. Treat “unlisted” as discovery friction, not authentication. This is
   public-with-link: anyone with the URL can reach the Pages deployment and R2
   object. The page states that
   boundary and asks recipients not to forward the link.
7. Keep this a controlled assisted-beta distribution surface. It does not
   claim public release, self-service support, broad codec compatibility,
   universal performance, or completion of the clean-account, VoiceOver,
   founder-event, or second-operator receipts.
8. Until a monitored support address and schedule are designated, the first run
   is coordinated directly with the maintainer who sent the link. The page does
   not fabricate a support mailbox or SLA.

## Visual and content contract

The kit uses Film Room's audited cutting-room palette, spacing rhythm, compact
status language, visible focus states, and operator-first job framing. It uses
only synthetic visual evidence. The Open Graph artwork is a share asset, not a
product screenshot or outcome claim.

The page must explain the product before asking for an install: the input,
review-media preparation, measured visual/action signals, within-event ordering,
operator decision, and resulting local outputs. That explanation must make the
human-authority boundary as visible as the value proposition and must not imply
athlete identity, play-outcome knowledge, or an autonomous editorial verdict.

## 2026-07-24 application

The same immutable-path rule now binds the approved editor-controls candidate
to
`releases/0.1.0/d180f1de/Film-Room-0.1.0-arm64.dmg`. The beta-kit alias points
to that checksum and exact product reference `7948f9e`. The prior `456e5efe`
and `85324d4e` objects remain untouched for provenance and rollback.

## Evidence boundary

An exact public object and a deployed Pages build prove transport and access,
not a successful cold install. Only the recipient's observed install and
first-run receipt can close that gate.

## Rollback

The Git rollback is this branch's distribution-kit delta. The external rollback
is to remove the Pages preview deployment and disable or remove public access to
the dedicated R2 bucket/object. Removing a page does not revoke an already
downloaded DMG, so any superseding candidate must use a new immutable path and
checksum.
