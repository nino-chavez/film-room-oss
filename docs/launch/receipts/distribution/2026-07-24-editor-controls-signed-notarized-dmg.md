# Editor-controls assisted-beta candidate — 2026-07-24

Result: **PASS for exact signed and notarized macOS distribution; cold install
and second-operator completion remain open**

## Candidate boundary

- Exact product revision inside the package:
  `7948f9ec19a7c4497b98d80daf66eb46659fc544`
- Product branch:
  `codex/film-room-playback-keyboard-repair`
- Promoted remote `main`:
  `7948f9ec19a7c4497b98d80daf66eb46659fc544`
- Signing identity:
  `Developer ID Application: Abelino Chavez (34VZ63G58M)`
- Team ID: `34VZ63G58M`
- App:
  `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`
- DMG:
  `apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg`
- Local package date: 2026-07-24

The final product revision contains the approved Review Grid containment repair,
editor playback keyboard contract, and bounded clip-temperature preview. The
maintainer observed the exact rebuilt native candidate at 6200K, compared it to
the local ffmpeg truth-frame path, and explicitly authorized shipping. This is
a maintainer release authorization, not a cold second-operator receipt.

## Final stapled artifact identity

- Final signed and stapled DMG bytes: `542951511`
- Final signed and stapled DMG SHA-256:
  `d180f1dec4071b92ab8d26c3ca09d5465575e53a68498443823f12d67b42e4b4`
- Final signed app relative file-set SHA-256:
  `c0fa4f3df2834ff6ae4a172b5e51c7f857653e908ec6578d9c4e1c12705c3f93`
- Signed app executable SHA-256:
  `c264fe00ff254e2a7c0a528f83d6ff606104070eb22470d054a998e09e4c0b4e`
- Signed bundled FFmpeg SHA-256:
  `7884fd3b7c38306a06280707ace3cc529f82a6f9ec000dbdbc76fccccfcf085d`
- Signed bundled FFprobe SHA-256:
  `f8e062fe7979cf7796e4895ba5016886c02a51c2a912ef65a25277a8761a2327`
- Bundled operator UI SHA-256:
  `094f92827bb8306bf74cdd0a6cafb66f23335efcc53e7bb355cdc8e28f1decd7`
- Release build-manifest SHA-256:
  `854251f3d377dff822a6514f33c88714b25f79e4cf255459f44ec35e5120f631`
- App CDHash: `3a3673a1b0a60c209d344335ec32e6188a730184`
- DMG CDHash: `f71d1396cd4cc3d8fedf52b3cc90bccafc8ae955`

Stapling changes the artifact after Apple accepts its submitted bytes. The
final stapled DMG hash therefore intentionally differs from the pre-staple DMG
submission hash below.

## Apple notarization receipts

### App submission

- Request ID: `4ad91742-74ce-40a5-9a8f-3376ec654180`
- Upload date: `2026-07-25T02:05:38.784Z`
- Submitted app ZIP SHA-256:
  `c36a48829bf4d2f9349555d439828a0423a19ce2de09cd7217922ea678c5517a`
- Apple status: `Accepted`
- Apple status summary: `Ready for distribution`
- Apple status code: `0`
- Issues: none

### DMG submission

- Request ID: `53dbe0b2-1bfa-45a5-9782-cf8b43ec56f5`
- Upload date: `2026-07-25T02:12:55.554Z`
- Submitted pre-staple DMG SHA-256:
  `6f5315e71eeba3046e03b06d62e6dc017e61c5071e0a1d9f0d42e5a458011072`
- Apple status: `Accepted`
- Apple status summary: `Ready for distribution`
- Apple status code: `0`
- Issues: none

No App Store Connect key, issuer, private key, keychain password, Cloudflare
credential, or other secret is stored in this receipt.

## Verification

The exact release path:

1. rebuilt the unsigned app from exact revision `7948f9e`;
2. verified the 35-file release profile, vendored runtime, and corresponding
   FFmpeg source evidence;
3. passed the packaged child `/api/doctor`, analysis-stack import, empty-job,
   termination, and loopback-listener teardown checks;
4. passed exact-package backup and restore lifecycle verification;
5. passed isolated packaged startup resource diagnostics;
6. passed the exact unsigned package dynamic-state browser matrix;
7. slimmed the bundle before signing;
8. signed 202 nested Mach-O files plus the outer app with hardened runtime and
   a secure timestamp;
9. passed strict deep code-signature verification;
10. notarized and stapled the app;
11. passed Gatekeeper assessment for the app as `Notarized Developer ID`;
12. built and verified the drag-to-Applications DMG;
13. signed, notarized, and stapled the DMG;
14. passed Gatekeeper assessment for the DMG as `Notarized Developer ID`; and
15. independently re-ran signature, stapler, Gatekeeper, layout, bundle, and
    corresponding-source verification against the final artifacts.

## Open human gates

This receipt does not prove:

- installation and first launch from the DMG in a clean macOS account;
- cold-operator comprehension or VoiceOver use;
- uninterrupted completion of a representative real event;
- representative-event performance and storage numbers;
- a full second-operator workflow; or
- a monitored support contact and response schedule.

The artifact remains a controlled assisted-beta candidate, not a self-service
public release. Feedback must identify revision `7948f9e` or checksum
`d180f1de…e4b4` so observations cannot be mixed with earlier builds.
