# Decision 0064 — publish the current internal alpha

Date: 2026-08-10
Status: accepted by explicit operator direction.

## Context

The operator asked for the latest macOS DMG and Windows EXE to be signed where
possible, made available through the site, and shared with the internal people
he chooses. He clarified that the earlier release notes were his own gates, not
an independent veto on this small, unlisted alpha.

In this decision, “public” means public-with-link transport: a person who gets
the link can download it. It does not turn Film Room into a general public
launch, an authentication system, or a support promise.

## Decision

1. Publish the exact current artifacts through the existing unlisted
   `private-beta-kit` Pages route and hash-bound `film-room-beta-kit` R2 keys.
2. Publish the current Apple-silicon macOS DMG after Developer ID signing,
   Apple notarization, stapling, and local Gatekeeper verification.
3. Publish the current Windows x64 installer as unsigned. No Authenticode
   identity was configured for this build, so the page must say that plainly.
4. Keep the page `noindex`/`nofollow` and describe the channel as an internal
   alpha for people the operator invites.
5. Record the exact source revision, filenames, byte counts, SHA-256 values,
   signatures where present, and authenticated plus public byte readback.
6. Preserve every older immutable object and historical decision. This decision
   changes the current alpha distribution scope; it does not rewrite history or
   make claims about support, compatibility, or a broader launch.

## Meaning

The operator can share two direct links from the unlisted page:

- a signed, notarized macOS DMG for Apple silicon on macOS 12 or later; and
- an unsigned Windows x64 EXE with structural-build evidence only.

The person receiving the link remains responsible for deciding whether to run
an alpha build on their machine. Film Room remains a review-and-organization
layer; the human editor still makes the creative decisions.
