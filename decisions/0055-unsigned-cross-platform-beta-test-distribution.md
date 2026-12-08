# Decision 0055 — distribute exact unsigned cross-platform beta-test candidates

Date: 2026-07-29
Status: accepted by explicit operator direction for bounded, public-with-link
test distribution. Native Windows execution, platform support, compatibility,
signing, clean-install acceptance, and release readiness remain separate gates.
Repository base: `310b7be6650e4eb6bc402cf11a2e03ce0b438a5c`

## Context

Decision 0050 required a current Windows rebuild, native W3 execution, and
compatibility-copy reconciliation before ordinary beta redistribution. The
current branch has now produced a clean-source, structurally verified unsigned
Windows W2 candidate, but no Windows code has run. It has also produced a
separate clean-source unsigned macOS candidate whose application is only
ad-hoc linker-signed and is not notarized, stapled, or accepted by Gatekeeper.

On 2026-07-29 the operator explicitly directed Film Room to ship both exact
artifacts to the live beta site so beta testers can test the DMG and EXE. That
direction supplies the previously open distribution authority for these exact
test candidates. It does not supply the native observations those testers have
not yet made.

## Exact candidates

The authorized macOS test candidate is:

- source revision
  `310b7be6650e4eb6bc402cf11a2e03ce0b438a5c`;
- file `Film-Room-0.1.0-arm64-unsigned.dmg`;
- 576,186,680 bytes; and
- SHA-256
  `be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e`.

The authorized Windows W3-validation candidate is:

- source revision
  `ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca`;
- file `Film-Room-0.1.0-x64-unsigned-setup.exe`;
- 243,150,747 bytes; and
- SHA-256
  `82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280`.

The two candidates are not built from the same revision. Their separate source
identities must remain visible; distribution does not close the same-revision
cross-platform gate.

## Decision

1. Publish only the two exact candidates above to the existing
   `film-room-beta-kit` R2 bucket under new version-and-hash-bound keys using
   client-enforced immutable/no-overwrite mode. Preserve every older object; do
   not overwrite or relabel it.
2. Require authenticated object metadata and full-byte SHA-256 readback, then a
   separate full public download and SHA-256 readback, before the beta site may
   call either artifact available. Preflight absence plus immutable-client
   behavior is the no-clobber discipline; it is not represented as a
   server-atomic conditional-create guarantee.
3. Publish the download surface through the existing unlisted
   `private-beta-kit` Cloudflare Pages branch alias. “Unlisted” remains
   public-with-link discovery friction, not authentication or confidentiality.
4. Present both artifacts as **available for coordinated testing**, never as
   signed, supported, compatible, ready for self-service, or release-ready.
   Publish their exact filename, byte count, SHA-256, source revision,
   provenance receipt, and platform-specific trust boundary.
5. State that the macOS application is ad-hoc/unsigned, unnotarized,
   unstapled, and not Gatekeeper-accepted. A manual-open or security warning is
   expected and is test evidence, not a failure the site may conceal.
6. State that the Windows artifact passed W2 structural verification only. It
   is unsigned, has never run on Windows, and has no verified SmartScreen,
   install, launch, folder-picker, analysis, workflow, recovery, uninstall,
   performance, accessibility, or native-feel behavior.
7. Treat Windows recipients as participants in the native W3 validation
   checklist. Their observations may become evidence only when bound to the
   exact installer hash and recorded without converting tester feedback into
   an automatic support or compatibility claim.
8. Keep the existing representative-event assisted-beta guidance scoped to
   the macOS product boundary. This decision does not grant access to Film
   Room private footage, `data/vision-*`, human annotations, locked-test data,
   authorization records, trained artifacts, or existing production analysis.
   Testers may use only media they are separately authorized to use.
9. Do not invoke Developer ID, Apple notarization, stapling, Authenticode, or
   any other signing workflow under this decision. Signing authority remains
   open.
10. Record a hash-bound artifact-publication receipt and an exact Pages
    deployment/readback receipt. Public transport availability proves only
    that the named bytes can be downloaded.

## Relationship to earlier authority

This decision narrowly supersedes Decision 0050's ordering restriction that
placed beta-site compatibility/download copy after native Windows W3 for these
two exact candidates. It does not supersede Decision 0050's Windows gate,
product boundary, private-data constraints, or signing and release limits.
Decision 0026 continues to govern the unlisted Cloudflare/R2 distribution
architecture and public-with-link boundary.

## Meaning of completion

A completed deployment proves:

- both exact files are present at new immutable hash-bound public URLs;
- authenticated and public full-byte readbacks match the published hashes;
- the live unlisted page exposes the same exact identities and warnings; and
- beta testers can begin the macOS install encounter and Windows W3 encounter.

It does not prove that either install succeeds, that Windows is compatible,
that macOS Gatekeeper accepts the app, that a support commitment exists, or
that Film Room is beta-ready or release-ready.

## Rollback

Rollback may remove or supersede the Pages deployment and may disable public
access to the new objects. It must not overwrite older objects, rewrite the
publication receipts, or imply that already downloaded copies were revoked.
A replacement candidate requires a new source identity, hash-bound key, full
readback, page binding, and receipt.
