# Decision 0023 — Assisted-beta launch kit and installer boundary

Status: accepted for the isolated assisted-beta launch-kit branch

## Context

The exact unsigned package now passes the product, dynamic-state, lifecycle,
startup-recovery, and visual-system machine gates. Film Room is still not a
distributable beta until an exact candidate completes signing/notarization,
support ownership is designated, and a cold second operator completes the
release receipt.

Host-level preflight on 2026-07-23 found both Apple credential halves:
`Developer ID Application: Abelino Chavez (34VZ63G58M)` and a
`filmroom-notary` keychain profile accepted by Apple's service. An earlier
restricted-process identity query returned no identities; it is not the release
oracle and is not preserved as a blocker.

The assisted beta also needs a usable proof package, but it does not need a
public acquisition site, account system, payment flow, updater, or custom
installer wizard. Those would make promises the current launch level does not
support.

## Decision

1. The assisted-beta installer remains a direct drag-to-Applications DMG. The
   first-run Setup inside Film Room owns configuration and practice; a second
   installer wizard would duplicate product state.
2. DMG layout construction and read-only mounted-layout verification are
   credential-independent commands. The signing/notarization path reuses those
   commands, then signs, notarizes, staples, and Gatekeeper-assesses the same
   artifact.
3. Apple preflight reports tool availability, Developer ID identity, and the
   `filmroom-notary` profile independently before returning one fail-closed
   verdict. Neither credential half can mask the other.
4. The pre-invitation proof package is a private briefing artifact with
   one-sentence positioning, a 60–90 second walkthrough, exact compatibility and
   trust boundaries, current visual proof, and links to known issues/privacy.
   It uses **Request access**, never a public download promise.
5. A public marketing/download site remains deferred until two cold installs
   and one second-operator real event complete without engineer intervention.
6. No support address, schedule, performance number, signature, checksum,
   notarization result, or human outcome may be invented to make the packet look
   complete.

## Evidence boundary

An unsigned DMG layout receipt proves only that the frozen app can be packaged
with the expected app and `/Applications` link and mounted read-only. It is not a
Developer ID signature, notarization, staple, Gatekeeper, clean-install, support,
VoiceOver, founder, or second-operator receipt.

## Rollback

Revert this decision and the launch-kit tooling/docs commit. Film Room product
data and the exact unsigned product receipts are outside this branch delta.
