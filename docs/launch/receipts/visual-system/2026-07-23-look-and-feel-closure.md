# Look-and-feel closure receipt

Date: 2026-07-23
Result: PASS for source closure, current staged renders, unsigned package,
isolated native first run, constrained native layout, and clean shutdown
Base: `cafdad586d4b252b08492b27c672750c9a4047a8`
Branch: `codex/film-room-look-feel-closure`

## What this closes

- One generated palette now owns every production color role, including media,
  code, on-color foregrounds, and grade tints.
- Native system UI and mono font stacks, the operational type scale, the
  long-form reading scale, layout widths, and the control floor are generated
  tokens.
- Production App, Setup, Help, Release Information, and shared UI CSS contain
  no raw color literals or numeric `font-size` declarations.
- Help and Release Information share one `.doc-page` layout and 780px reading
  width.
- The closure matrix accounts for color, typography, spacing, layout, density,
  surfaces, components, navigation, motion, iconography, native chrome,
  accessibility appearance, responsiveness, brand, all UX findings, and every
  approved comparable.

## Rendered and mechanical evidence

Thirteen current-candidate captures cover first run, Ingest, Settings recovery,
sample Review, adversarial Library, Help, and Release Information at the
audited desktop and constrained sizes. The staged visual runner reports zero
document-level horizontal overflow, 140 named and zero unnamed accessibility
controls, and zero overflow in the effective-zoom proxy. The source contract,
first-run, operator-config, rendered-data/CSP, release-profile, window, launch
information, lifecycle, startup, sample, runtime-path, audit-bundle,
upgrade/rollback, FFmpeg-source, and vendor-runtime checks pass. The portal
typecheck, build, copy, and launch-contract checks pass. The Playwright product
smoke suite passes 14/14 against a disposable database.

## Exact unsigned package

Artifact:
`apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

- Executable SHA-256:
  `4bab8a59becdaab7af42dd026da4c9283370ab7f2fe843a6267414389e3090dd`
- Deterministic sorted file-set content hash:
  `fd51f38a7abbea6f34e7e0456965295ea5936d2912dd7619895b05e82437320e`
- Bundle verification: PASS — 34 pipeline files.
- FFmpeg corresponding-source verification: PASS — four pinned macOS arm64
  inputs.
- Signature: ad hoc/linker-signed, with no Team Identifier. This is not a
  Developer ID, notarization, DMG, stapling, or Gatekeeper receipt.

## Isolated native observation

The exact bundle launched with a fresh scoped directory beneath the macOS
temporary directory. The first-run setup page rendered with the generated
palette, system typography, visible two-way starting choice, machine-check
hierarchy, and no clipped primary action at the initial and constrained window
sizes. The local health endpoint returned `first_run: true`,
`operator_ready: false`, an empty configuration, working FFmpeg/ffprobe, and an
empty library. No folder was selected and no real footage, operator path, or
Application Support state was mutated. Quitting removed the dynamic loopback
listener on port 61205 and its packaged child process.

## Evidence boundary

This receipt closes the exact unsigned-package requirement in VS-035. It does
not close numeric native-minimum instrumentation, actual 200 percent Tauri zoom,
VoiceOver, the real dynamic Ingest/Publish/Handoff matrix, signed cold install,
founder real-event completion, cold second-operator comprehension, support
ownership, or public launch identity. Those gates remain explicit in
`docs/design-system/look-and-feel-closure.md` and
`tests/visual/manifest.yml`.
