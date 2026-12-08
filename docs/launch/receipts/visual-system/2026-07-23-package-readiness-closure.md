# Exact unsigned-package readiness closure receipt

Date: 2026-07-23
Result: PASS for bundled dynamic-state timing, backup/restore rollback, and
component-specific startup diagnostics
Product revision: `4a59e27cfa2468a718c8e593e3ee15474b8576b2`
Branch: `codex/film-room-package-readiness-closure`

## Exact artifact

- App:
  `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`
- Native executable SHA-256:
  `685f83728fda138f092999a1885a4517a5ff842b64ac736f3ffd38e637123b1b`
- Relative file-set SHA-256:
  `4c6a14429c336e84bff6e4cac992fe8b47d4e515302539a0ce81257c7b4cbb9a`
- Release build manifest SHA-256:
  `2b8ec6c866ed65259d1638292d9460b1d04fee251204cca9b7694c0a0db194db`
- Bundle size: 1.2 GB
- Signature state: ad hoc/linker-signed. Strict deep verification fails because
  no Developer ID signature seals resources. This is expected and remains a
  distribution blocker, not a package-readiness pass.

## Package dynamic-state matrix

`tests/visual/receipts/package-dynamic-work-state-matrix.json` has SHA-256
`a2cd092acf373c1eb4badf64ce53d9c0134ad4413858f51399f4abaa7deb32d0`.
The exact bundle's Python runtime, release pipeline, schema, and FFmpeg path
served disposable synthetic data and supervised workers. The twelve captures
prove:

- queued cancellation before process start;
- Ingest running, done, interrupted, and resumed behavior;
- Publish ready, running, and done behavior;
- Handoff failure recovery, stale state, rebuilding, and export-started
  acknowledgement; and
- zero document-level horizontal overflow at 1440×900 and 800×600.

## Package lifecycle repeat

`tests/visual/receipts/package-lifecycle-restore.json` has SHA-256
`00ed0f1ce0e02e562e167492aabdfd13a976c77364520921d40e84e0c8827a4d`.
Through the exact bundled runtime and lifecycle code:

- a checksummed backup preserved the database, operator configuration, and
  readable export while excluding source footage;
- an invalid archive returned 400 and left the database byte-identical;
- Keep was deliberately changed to Reject;
- restore created a rollback whose latest decision remained Reject, then
  restored Keep;
- the external source sentinel and pre-existing finished-work sentinel survived;
  and
- child termination removed the loopback listener.

## Startup diagnostic fault matrix

`tests/visual/receipts/package-startup-resource-diagnostics.json` has SHA-256
`11b6b24f738beab6aca43ed6922315cc8290abe07578966118f94f0926e64a1e`.
A copy-on-write audit copy independently disabled:

- `vendor/python-runtime/bin/python3`;
- `pipeline`;
- `vendor/ffmpeg-bin/ffmpeg`; and
- `vendor/ffmpeg-bin/ffprobe`.

Every launch kept the recovery process alive, wrote `startup-error.txt`, named
the missing component and expected package path, omitted `unknown path`, and
started no child service. The audit copies and disposable profiles were removed
after each case. No installed app, real operator profile, or footage was used.

## Evidence boundary

This closes the machine-verifiable exact-package repetition and VS-028. It does
not prove a native-window rendering of every dynamic state, VoiceOver output,
real analysis throughput, founder completion, cold-operator comprehension,
Developer ID signing, notarization, DMG installation, Gatekeeper acceptance,
performance/storage limits, or support availability.

## New blocking observation

Rendered review of the exact-package images found VS-040. The capture harness
intentionally moved through a deep 800×600 Ingest state before entering Publish
and Handoff. Film Room changed the active destination but retained the document
offset: Publish entered below its task heading, and Handoff's heading was clipped
behind the sticky shell. The dynamic assertions still passed because they
checked state, action availability, and horizontal overflow—not destination
entry position. This P1 remains open on `4a59e27`; the receipt preserves the
failed encounter rather than relabeling it as a complete visual pass.
