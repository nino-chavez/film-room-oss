# Exact signed and notarized assisted-beta candidate — 2026-07-23

Result: **PASS for signed distribution candidate; cold install remains open**

## Candidate boundary

- Product and packaging-tooling revision:
  `7cfcd7b47f18e15f20d167b647520df507303c1d`
- Pre-sign package-evidence revision:
  `557b4f243bf92904e9680485ccd414a735d24d56`
- Signing identity:
  `Developer ID Application: Abelino Chavez (34VZ63G58M)`
- Team ID: `34VZ63G58M`
- App:
  `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`
- DMG:
  `apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg`
- Package date: 2026-07-23

The product files inside this app come from exact product revision `7cfcd7b`.
The later evidence commits add tests, release tools, decisions, and receipts;
they do not relabel or rebuild the notarized product.

## Final stapled artifact identity

- Final signed and stapled DMG bytes: `545658895`
- Final signed and stapled DMG SHA-256:
  `85324d4edd4fd1f2e170019b42b02d5bac6cc4012c98613f35fe4d3e3228ed6d`
- Final signed app relative file-set SHA-256:
  `0ee1780635a92de29fd0689477492d8f281a34be30ac481fd4429fa4b8323e98`
- Signed app executable SHA-256:
  `c46014e99323ad1b57888c26a217a3c992decef347602496501dd34b8bb54cfb`
- Signed bundled FFmpeg SHA-256:
  `cafb3df5764706a2e109f555771e74c467330c794ced8945167c951ea0a61e2a`
- Signed bundled FFprobe SHA-256:
  `2c8a26b4e5bdd7170ba81814e5fff0187c882d70eb14397ce76fc3b06131b9a3`
- Release build-manifest SHA-256:
  `2b8ec6c866ed65259d1638292d9460b1d04fee251204cca9b7694c0a0db194db`
- App CDHash: `2f55351df9cb060f7d91d46348ffb013334a69c6`
- DMG CDHash: `c4c13850cdbdcff87575aea1c0da4436ed3a7d2a`

Stapling changes the local artifact after Apple accepts the upload. The final
stapled DMG hash above is therefore intentionally different from the pre-staple
DMG upload hash below.

## Apple notarization receipts

### App submission

- Request ID: `dafed68e-04c8-4d83-a36e-4637f441c00c`
- Upload date: `2026-07-23T22:10:01.780Z`
- Submitted app ZIP SHA-256:
  `de450b47c25432b4b58ad3a4698cade20fce511e8562ad978383d91ebb1bffad`
- Apple status: `Accepted`
- Apple status summary: `Ready for distribution`
- Apple status code: `0`
- Issues: none

### DMG submission

- Request ID: `dd40e5d1-d27a-4413-ad71-a7385931cd00`
- Upload date: `2026-07-23T22:17:23.630Z`
- Submitted pre-staple DMG SHA-256:
  `fd38eb2c045f4f2277e638cc15a4b117f6fd9365c2ea422b366c0a9bfd3f1f94`
- Apple status: `Accepted`
- Apple status summary: `Ready for distribution`
- Apple status code: `0`
- Issues: none

No App Store Connect key, issuer, private key, keychain password, or other
credential is stored in this receipt.

## Verification

The declared release path:

1. verified exact unsigned corresponding-source evidence;
2. slimmed the bundle before signing;
3. signed 202 nested Mach-O files plus the outer app with hardened runtime and
   timestamp;
4. passed strict deep code-signature verification;
5. notarized and stapled the app;
6. passed Gatekeeper assessment for the app as `Notarized Developer ID`;
7. built and mounted the drag-to-Applications DMG;
8. signed, notarized, and stapled the DMG; and
9. passed Gatekeeper assessment for the DMG as `Notarized Developer ID`.

After stapling, the frozen app and DMG again passed:

- strict app and DMG signature verification;
- app and DMG staple validation;
- app and DMG Gatekeeper assessment;
- mounted layout verification with `Film Room.app` and the `/Applications`
  symlink and no unexpected payload;
- the production 34-file bundle manifest and self-contained Python runtime;
- FFmpeg/FFprobe architecture, linkage, filters, x264 encoder, pinned-source
  archives, recipe, hashes, and license evidence;
- exact Developer ID authority, Team ID, and hardened-runtime consistency across
  both signed sidecars and the outer app; and
- disposable packaged-child `/api/doctor`, empty-job state, termination, and
  loopback-listener teardown.

The explicit post-sign command is:

```sh
scripts/release-check.sh signed-artifact
```

## Evidence boundary

This receipt closes the machine-verifiable Developer ID signing, notarization,
stapling, Gatekeeper, installer-layout, corresponding-source, and packaged-start
gates for the exact artifact above. It does not prove:

- installation and first launch from the DMG in a clean macOS account;
- VoiceOver or high-contrast perception;
- uninterrupted founder completion of a representative real event;
- cold second-operator comprehension or completion;
- representative-event performance and storage numbers; or
- a monitored support contact and response schedule.

The DMG remains a controlled assisted-beta candidate, not a public release,
until the applicable human gates are recorded.
