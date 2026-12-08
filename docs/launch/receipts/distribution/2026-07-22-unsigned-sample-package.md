# Exact sample-inclusive unsigned app receipt

Date: 2026-07-22
Result: PASS for the exact unsigned `.app`; signing, notarization, DMG, and cold
installation remain open
Target: Apple-silicon macOS 12+
Artifact: `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

## What this proves

`bash apps/shell/scripts/build-release.sh` completed the production release
transformation, verified the pinned self-contained runtime, built the native
shell, copied the complete release resources, and ran the bundle verifier.

Observed results:

```text
release profile: PASS — 27 files, 5 core jobs
ffmpeg corresponding-source evidence: PASS — 4 pinned inputs, macOS arm64
vendor verify: PASS
bundle verify: PASS — 27 pipeline files
```

The bundle verifier proved byte-for-byte agreement with the exact staged
pipeline, absence of forbidden founder paths/text/jobs, successful imports from
the bundled Python runtime, required FFmpeg capabilities, and presence of the
release manifest plus corresponding-source evidence.

The package was rebuilt after the exact staged first-run encounter exposed and
repaired two activation defects: the returned sample tour was not honored at
boot, and the landscape teaching clip was being rendered in a portrait card.
It was rebuilt again after the first native audit exposed a P0 startup-isolation
defect: a fixed port allowed a new shell to mistake a stale Film Room service
for the child it had just spawned. Each launch now uses a dynamic loopback port
and requires a unique readiness token written only after its own child binds.
The occupied-port executable contract passes, and startup diagnostics honor the
same scoped disposable-test root.
The second native pass also showed that internal Help links requested a new tab
the packaged WebView did not create. They now navigate within the app so the
operator guide, lifecycle controls, and release information are reachable.
Restore/reopen then exposed hidden Handoff preparation launching a job without
operator intent. Boot preparation is now side-effect free; the staged encounter
reloads after Keep and proves the job ledger remains empty until Handoff is
actually opened.
The rebuilt package contains the corrected release-transformed `app.html` and
`serve.py` byte-for-byte:

- Staged/packaged `app.html` SHA-256:
  `d49d120b75cc835bbfb1344b75d9f77e1ce5054222e1d17f0f8d88f95fb079ac`
- Staged/packaged `setup.html` SHA-256:
  `6258b7ddded159e18dda00b143a9184c6ddb4d04ba09d6115ae6b4fb407455a2`
- Staged/packaged `serve.py` SHA-256:
  `6d5cb1266650bf82c18a4ab466fa75045be524c5a4d00ee05585816556b0fe11`

The native shell also now accepts a deliberately narrow test-only data-root
override so package inspection cannot touch an existing operator profile. It
accepts only an absolute `film-room-native-test-*` directory beneath macOS's
resolved temporary directory; normal Finder launch continues to use the standard
per-user application-data location.

`python3 tests/test_first_run.py` also passed against that exact staged tree. A
disposable clean profile opened Setup, installed the sample twice idempotently,
served ranged media and its thumbnail, saved one intentional decision, exported
readable data, downloaded a valid backup, and left signed resources unchanged.

`python3 tests/run_first_run_visual.py` separately passed against the same exact
stage in Chromium: the visible control entered an Installing/disabled state,
opened Review directly, kept the six-second 16:9 practice clip and instructions
visible, accepted `p` for Keep, and displayed persisted decision feedback. That
is exact-stage browser evidence, not a claim that the native package was opened.

## Artifact identity

- Bundle size: 1.2 GB
- Native arm64 executable SHA-256:
  `e85bf3016ccfdc9800d41c844770d530ac456d02c404e52f85bd0fcf0d4e783a`
- Release build manifest SHA-256:
  `faa1e8fae5811a77903e6a28295ea18e412e76ff3ff828a0fe70a1a5cfa4a13f`
- Approved sample SHA-256 inside the app:
  `c0022c6c059643f9982c22f8ee5067b3f302edf6881546fb4ae43e02eda124f2`
- The installed sample hash equals the approved source artifact hash.

## Trust boundary

This build has only the Rust linker's ad hoc signature:

```text
Format=app bundle with Mach-O thin (arm64)
Signature=adhoc
TeamIdentifier=not set
Sealed Resources=none
```

It is not a distributable beta. `spctl` does not accept it, no Developer ID
identity signed it, no notarization ticket exists, no DMG was created, and no
Gatekeeper cold-install claim is made. Those remain separate release gates.
