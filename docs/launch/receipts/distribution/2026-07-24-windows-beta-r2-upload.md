# Windows-beta R2 upload — 2026-07-24

Result: **PASS for exact immutable object transport; all on-Windows checks remain open**

## Source artifact

- Product revision inside the package: `e62b0dd` (branch `film-room-w2-windows`;
  ADR-0010 W2)
- Local artifact:
  `apps/shell/src-tauri/target/x86_64-pc-windows-msvc/release/bundle/nsis/Film Room_0.1.0_x64-setup.exe`
  (cross-built from macOS via `apps/shell/scripts/build-release-windows.sh`)
- Bytes: `241563937`
- SHA-256:
  `7828bc50a8a02d8a3ecc78ec3a7f8fa4f1f8434f6a8b21378d11be00a6ef7395`

The artifact is **unsigned by design** (ADR-0010 W4: Authenticode only after
the unsigned partner walk passes). Verification to date is structural only —
PE32+ binaries, system-DLL-only imports, pinned-source sidecars, vendored
runtime dist-info pins (docs/launch/windows-build.md). SmartScreen will warn
on install; the published checksum is the trust mechanism, and the beta page
says so explicitly.

## R2 destination

- Bucket: `film-room-beta-kit`
- Object key: `releases/0.1.0/7828bc50/Film-Room-0.1.0-x64-setup.exe`
  (hyphenated public name; the local Tauri output name contains a space)
- Public object:
  `https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/7828bc50/Film-Room-0.1.0-x64-setup.exe`
- MIME type: `application/x-msdownload`
- Public response: `200 OK`
- Public `Content-Length`: `241563937`
- Public range support: `Accept-Ranges: bytes`

## Upload and verification

Uploaded via `wrangler r2 object put` under the operator's existing wrangler
OAuth session (no credential values printed, persisted, or committed). After
upload:

1. the public URL returned `200 OK` with the exact byte count, the
   `application/x-msdownload` MIME type, and range support; and
2. a full public download recomputed SHA-256
   `7828bc50a8a02d8a3ecc78ec3a7f8fa4f1f8434f6a8b21378d11be00a6ef7395`,
   identical to the local artifact.

The macOS `456e5efe` DMG object is untouched; the two platform artifacts share
the `releases/0.1.0/<sha8>/` convention.

## Access and evidence boundary

Same boundary as the DMG receipts: the `r2.dev` URL is public-with-link, not
authenticated; the hash path prevents candidate mixing, not disclosure. The
Pages kit stays `noindex`/`nofollow`.

This receipt proves transport and exact artifact identity. It does not prove
the installer runs, the runtime imports, ffmpeg capability, analyze
performance, or any other on-Windows behavior — those are the W3 walk items
(docs/launch/windows-build.md § On-Windows verification).
