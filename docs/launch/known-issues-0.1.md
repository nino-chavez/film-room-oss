# Film Room 0.1 assisted-beta known issues

Status: unsigned cross-platform test-distribution blockers and beta limits as
of 2026-07-29

## Current unsigned test artifacts

Decision
[0055](../../decisions/0055-unsigned-cross-platform-beta-test-distribution.md)
authorizes public-with-link transport of two exact test artifacts. It does not
approve support, compatibility, beta readiness, or release readiness.

- macOS: source `310b7be6650e4eb6bc402cf11a2e03ce0b438a5c`,
  file `Film-Room-0.1.0-arm64-unsigned.dmg`, 576,186,680 bytes,
  SHA-256
  `be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e`.
  The DMG is unsigned except for the linker-generated ad-hoc signature,
  unnotarized, unstapled, not accepted by Gatekeeper, and has no clean-install
  receipt. A manual-open or security warning is expected and remains evidence.
- Windows: source `ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca`,
  file `Film-Room-0.1.0-x64-unsigned-setup.exe`, 243,150,747 bytes,
  SHA-256
  `82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280`.
  The installer is unsigned, has only W2 structural evidence—its package
  structure was checked without executing Windows code—and has never run on
  Windows. SmartScreen, native behavior, compatibility, and support remain open.

The objects are public-with-link rather than confidential. An exact download
and matching checksum prove transport and identity only. The candidates come
from different source revisions; the same-revision cross-platform gate remains
open.

## Historical previous-DMG field blocker

- A design-partner friend's non-Sony MP4 names were proxied but then ignored by
  hard-coded `C*` filters. Scoring crashed on the resulting empty corpus. The
  source footage was preserved; the run did not produce a usable Review queue.
- Decision 0031 repaired the cross-stage pattern contract and the empty-score
  result. Historical unsigned product `0e1fa0a` passed its recorded mechanical
  checks. That artifact is not the current macOS or Windows test download and
  supplies no current compatibility evidence.
- Do not distribute the earlier signed/notarized `7cfcd7b` DMG or another
  previous DMG as supporting Pixel, numeric, attachment-export, or arbitrary
  MP4 filenames.

## Historical 2026-07-23 signed-candidate facts

- The following facts apply only to the retired exact product `7cfcd7b`, not to
  either current test artifact.
- That historical product was signed by Developer ID Team `34VZ63G58M`.
  Apple accepted and Film Room stapled both the app and DMG; both pass
  Gatekeeper as `Notarized Developer ID`. The final DMG SHA-256 was
  `85324d4edd4fd1f2e170019b42b02d5bac6cc4012c98613f35fe4d3e3228ed6d`.
- Its clean-account install receipt remained open.
- Its corresponding-source, onboarding, bundle, and packaged-child findings
  remain historical evidence only. They do not make the current unsigned
  packages signed, notarized, compatible, or ready.

## Blocks the assisted design-partner invitation

- The current macOS DMG has not been Developer-ID signed, notarized, stapled,
  accepted by Gatekeeper, installed from a clean macOS account, or completed by
  an uncoached second operator.
- The Windows installer has not completed the native
  [W3 checklist](windows-build.md#on-windows-verification-w3-walk-prerequisite).
  It has no native install, launch, workflow, recovery, uninstall, performance,
  SmartScreen, accessibility, support, or compatibility evidence.
- VoiceOver, high-contrast, keyboard-only, supported-window, long-session, and
  human native-feel receipts remain open for the current candidate.
- The founder has not completed one uninterrupted real event through Review and
  local Deliver/Handoff outputs on the current candidate.
- The friend who exposed the filename failure has not rerun the same event on
  the repaired candidate through Review and output.
- The human support address and response expectations have not been designated.
- Compatibility performance/storage numbers have not been measured on the exact
  package and design partner event.
- Public-with-link availability must not be represented as invitation,
  compatibility, support, beta, or release approval.

## Accepted 0.1 beta limits

- General representative-event instructions remain Apple-silicon macOS 12+
  only; MP4 is the first intended container. Other codecs/containers and Intel
  Macs are unproven.
- Windows participation is limited to the exact W3 validation artifact and
  checklist. It is not general beta support.
- One local operator and one analysis job at a time. No shared library, hosted
  substrate, automatic update, or multi-user collaboration.
- No automatic upload, gallery publishing, or social posting in the release
  profile. Deliver creates local files.
- Backup is intentionally state-focused; source footage, brand PNGs, rebuildable
  proxies, thumbnails, renders, and logs are not inside the restorable ZIP.
- A manual reinstall is the 0.1 recovery for a broken application bundle. App
  data remains outside the application bundle and should survive reinstall.

Every design partner receives this list with the build. New issues go here before
the next operator session; do not turn verbal warnings into undocumented support.
