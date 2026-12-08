# Film Room 0.1.0 beta — controlled-candidate notes

Status: exact unsigned macOS and Windows test downloads available; not publicly
released, supported, compatibility-approved, beta-ready, or release-ready

Film Room 0.1 is an assisted design-partner beta for a solo sports-media operator
on an Apple-silicon Mac. It turns a folder of event MP4s into a local review queue,
records human editorial decisions, and generates local delivery/editor-handoff
artifacts. Nothing uploads or posts automatically. These general
representative-event instructions remain Mac-only. The current Windows
installer is a separate W3 native-validation input, not a general beta.

## Included

- First-run Setup with storage, filename-pattern, optional brand, and machine
  capability checks.
- Configured Sony, Pixel, and attachment-export MP4 filename patterns now
  continue through proxy creation, analysis, Review ingest, thumbnails,
  detector tags, and archive rather than reverting to a `C*` prefix after
  preflight. An all-unscoreable batch remains available for human Review
  without a fabricated rank.
- Approved synthetic practice path with a silent six-second clip that teaches
  Review → Pause → Decide → Handoff without real athletes or third-party media.
- Ingest stages with durable Activity records and safe rerun behavior.
- Direct Review with Keep, Highlight, Reject, and Undecided decisions, optional
  media-first Inspect, rationale separated from analysis guidance, missing-media
  state, and keyboard controls.
- Library filters/search and explicit empty/no-results recovery.
- Local Deliver render, highlight reel, event report, clip-map export, grade
  controls, and explicit partial/failure state.
- Handoff groups, source references, caption drafts, and missing-source recovery.
- Readable JSON export, checksummed state backup, validated restore with rollback,
  and exit-package-first local-data deletion.
- A local startup-failure window and diagnostic if the bundled service cannot run.
- Owned FFmpeg 8.0.1 sidecars built from pinned FFmpeg, x264, and vid.stab
  sources, with the exact source inputs, license texts, build recipe, manifest,
  and unsigned-binary receipt included in the installed application.

## Trust and scope

The release profile excludes founder paths, brands, gallery/photo integrations,
Drive automation, automatic publishing, disk-release pilot jobs, launchd, and the
browser-wrapper pilot. Mutable data lives in per-user app data or operator-selected
folders; bundled application resources remain read-only.

## Current unsigned test distribution

Decision
[0055](../../decisions/0055-unsigned-cross-platform-beta-test-distribution.md)
authorizes public-with-link test downloads at new hash-bound keys using
client-enforced no-overwrite publication for the following exact artifacts:

- macOS test DMG:
  - source `310b7be6650e4eb6bc402cf11a2e03ce0b438a5c`;
  - file `Film-Room-0.1.0-arm64-unsigned.dmg`, 576,186,680 bytes;
  - SHA-256
    `be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e`;
  - unsigned except for the linker-generated ad-hoc signature;
  - unnotarized, unstapled, not accepted by Gatekeeper; and
  - no clean-install receipt; a manual-open or security warning is expected
    and remains test evidence.
- Windows W3 validation installer:
  - source `ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca`;
  - file `Film-Room-0.1.0-x64-unsigned-setup.exe`, 243,150,747 bytes;
  - SHA-256
    `82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280`;
  - unsigned and W2 structurally verified only, meaning its package structure
    was checked without executing Windows code;
  - never run on Windows; and
  - SmartScreen, native behavior, compatibility, support, and all other W3
    findings open.

The artifacts have separate source revisions. Test transport does not close the
same-revision cross-platform gate.

The Windows tester must follow
[the native W3 checklist](windows-build.md#on-windows-verification-w3-walk-prerequisite).
Public-with-link availability proves transport and artifact identity only. It
does not establish support, compatibility, beta readiness, release readiness,
or permission to redistribute.

## Historical signed candidate

The following record is retained only as historical evidence for exact product
`7cfcd7b47f18e15f20d167b647520df507303c1d`:

- package date: 2026-07-23;
- Developer ID Team: `34VZ63G58M`;
- final signed/stapled DMG SHA-256:
  `85324d4edd4fd1f2e170019b42b02d5bac6cc4012c98613f35fe4d3e3228ed6d`;
- app notarization request `dafed68e-04c8-4d83-a36e-4637f441c00c`,
  accepted with no issues;
- DMG notarization request `dd40e5d1-d27a-4413-ad71-a7385931cd00`,
  accepted with no issues; and
- historical staple validation and Gatekeeper assessment:
  `Notarized Developer ID`.

That retired artifact predates the current Desktop application and does not
make either current test artifact signed or ready. Before any general assisted
design-partner invitation, designate the monitored support contact/schedule and
complete the current clean-account, VoiceOver, representative-event, and
second-operator receipts in `known-issues-0.1.md`.
