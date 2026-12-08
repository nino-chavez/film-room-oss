# Exact unsigned DMG layout — 2026-07-23

Result: **PASS for local installer layout; NOT DISTRIBUTABLE**

## Candidate

- Product/tooling revision:
  `7cfcd7b47f18e15f20d167b647520df507303c1d`
- App:
  `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`
- App executable SHA-256:
  `685f83728fda138f092999a1885a4517a5ff842b64ac736f3ffd38e637123b1b`
- Relative app file-set SHA-256:
  `438223c8b8863865c01166c17ddce10681de7a77b61132657b1ae93234fbce7a`
- Release build-manifest SHA-256:
  `2b8ec6c866ed65259d1638292d9460b1d04fee251204cca9b7694c0a0db194db`
- DMG:
  `apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg`
- DMG bytes: `561089440`
- DMG SHA-256:
  `7908640294ef2d261fda32aecd930e3d4504442f33b9fe867c54bc55400bb84c`

## Verification

The exact candidate was built through `apps/shell/scripts/build-release.sh`.
Its bundled runtime, corresponding-source evidence, and 34-file pipeline passed
the production bundle verifier. The exact app then passed:

- packaged child `/api/doctor`, empty-job, and listener-teardown checks;
- the twelve-state synthetic Ingest/Publish/Handoff matrix;
- checksummed backup, mutation, restore, rollback, and external-data
  preservation; and
- independent Python, pipeline, FFmpeg, and FFprobe startup-fault diagnostics.

`scripts/release-check.sh dmg-layout` built the image, mounted it read-only, and
proved its top level contains `Film Room.app` plus an `Applications` symlink
targeting `/Applications`, with no unexpected installer payload.

## Trust boundary

The app in this receipt remains ad hoc/linker-signed:

- `Signature=adhoc`
- `TeamIdentifier=not set`
- `Sealed Resources=none`

The DMG has not been Developer-ID signed, uploaded to Apple's notary service,
stapled, or Gatekeeper-assessed. The local DMG is a layout oracle only and must
not be shared. The signed path will slim and mutate the copied app before
signing, so its app and DMG hashes must be recorded as new artifacts rather than
reusing the values above.
