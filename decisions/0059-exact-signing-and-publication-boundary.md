# Decision 0059 — authorize exact macOS signing while withholding replacement publication

Date: 2026-08-02
Status: accepted by explicit operator direction to proceed with macOS
signing/notarization and the Windows continuation. Public replacement of the
current beta downloads remains withheld by the license boundary below.
Product source revision: `5b197678acc779110f1a5f34c117384269f93447`

## Context

Decision 0055 authorized two older, exact unsigned artifacts for
public-with-link beta testing. It explicitly withheld every signing workflow.
The operator has since directed Film Room to proceed with macOS signing and
notarization and with the Windows path. That direction supplies the missing
process authority; it does not change what the resulting evidence can prove.

The current source passed the generated-only Vision suite, repository
contracts, package lifecycle, type, copy, launch, portal-build, and Windows
structural gates. A same-source unsigned Windows W2 candidate now exists. W2
means the installer was cross-built on macOS and structurally verified; no
Windows code ran:

- file `Film Room_0.1.0_x64-setup.exe`;
- 243,158,451 bytes;
- SHA-256
  `7839f4baf219d5f91278e4d63091fd4fba6e433bc98dba15032116173e5ab19d`;
  and
- canonical receipt
  `docs/provenance/receipts/windows-unsigned-w2-2026-08-02.json`.

The production package still contains Ultralytics 8.4.102 and the bundled
`yolo11n.pt` and `yolo11n-pose.pt` weights. The installed package metadata
identifies Ultralytics as AGPL-3.0. Current Decision 0050 preserves the clean
replacement boundary, and the retained accepted Vision decision chose a
Film Room-owned engine rather than an Enterprise agreement or whole-product
AGPL distribution. No current repository receipt records a different license
disposition.

Apple signing and notarization can establish artifact identity, notarization
status, stapling, and Gatekeeper behavior. They do not resolve the separate
license and public-distribution boundary.

## Decision

1. Use only the clean macOS application built from product source
   `5b197678acc779110f1a5f34c117384269f93447` after the required package gates
   passed.
2. Authorize Developer ID signing of the nested Mach-O files and outer app,
   Apple submission of the app and DMG for notarization, stapling of both, and
   local Gatekeeper assessment.
3. Keep the signed output local until an exact candidate receipt records the
   source revision, app and DMG identities, Developer ID team, Apple request
   identifiers and accepted statuses, staple validation, Gatekeeper results,
   and post-sign package behavior.
4. Preserve the new Windows W2 candidate and its atomic no-overwrite receipt as
   structural evidence only. It remains unsigned and has not run on Windows.
5. Do not transfer the new macOS or Windows candidate to R2, Cloudflare Pages,
   a hosted Windows runner, or another third party under this decision.
6. Before replacing either public beta download, record one reviewed license
   disposition that actually covers the shipped code and model weights:
   verified Enterprise authority, an intentional AGPL compliance decision, or
   removal of the incumbent through the approved Film Room-owned engine
   cutover. The current product direction remains the owned-engine cutover.
7. Preserve the existing public objects and live beta page. A later replacement
   must use a new hash-bound key, prove absence before upload, refuse overwrite,
   perform authenticated and public full-byte readback, bind the exact site
   revision, and add new append-only receipts.
8. Do not access or mutate private footage, `data/vision-*`, human annotations,
   locked-test data, authorization scopes, trained artifacts, or existing
   production analysis while carrying out this decision.
9. Do not turn signing, notarization, a W2 build, or hosted mechanical execution
   into a human install, support, compatibility, beta-readiness, model-quality,
   or release-readiness claim.

## Relationship to earlier authority

This decision supersedes Decision 0055 only where that decision withheld
Developer ID signing, Apple notarization, and stapling. Decision 0055 remains
the exact authority for the older public unsigned artifacts already on the
beta site. Decision 0050 continues to govern the owned-engine, private-data,
Windows-native, and release boundaries.

## Meaning of completion

Completion under this decision may prove that:

- one exact current-source macOS app and DMG are Developer ID signed;
- Apple accepted both notarization submissions;
- both artifacts carry valid staples and pass the recorded local trust checks;
- the same source produced a structurally verified unsigned Windows installer;
  and
- none of the new bytes was published or transferred beyond the authorized
  Apple notarization submissions.

It does not prove that the packaged dependency license boundary is resolved,
that either artifact installs for a tester, that Windows executes, that a
support commitment exists, or that Film Room is beta-ready or release-ready.

## Recovery

If signing or notarization fails, discard the partially signed local app and
DMG, rebuild from the exact clean product source, and restart the two-submission
flow. Never resume from partially signed bytes or overwrite a prior candidate
or receipt. If the license boundary remains unresolved, retain the local
evidence and leave the existing public beta downloads unchanged.
