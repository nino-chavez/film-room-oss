# Analysis-guidance assisted-beta candidate — 2026-07-23

Result: **PASS for exact signed distribution and immutable transport; cold
operator completion remains open**

## Candidate boundary

- Exact product revision inside the package:
  `311b8f0b60d207b422aeb46ad858932fd7dea7aa`
- Visual and package-evidence parent:
  `57c3c98d217deb58739c057d89be4d07acc7742b`
- Signing identity:
  `Developer ID Application: Abelino Chavez (34VZ63G58M)`
- Team ID: `34VZ63G58M`
- App:
  `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`
- DMG:
  `apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg`
- Package date: 2026-07-23

The product, launch, and in-app guidance bytes were built from detached exact
revision `311b8f0`. The later evidence parent changes only visual tests,
baselines, their manifest, and generated receipts; it does not relabel or
rebuild the signed product.

## Final stapled artifact identity

- Final signed and stapled DMG bytes: `537093392`
- Final signed and stapled DMG SHA-256:
  `456e5efe864fcb57db1c9a9c10b30e50ee3a16d9c895269a6386e0f25a8a0389`
- Final signed app relative file-set SHA-256:
  `8514b2a9b380608e0ed86233b0ab5a9f48aeedb8fc82bfc91eeb1b7ece63a17c`
- Signed app executable SHA-256:
  `a4e72896a1bb44a9f45b5f6259a8c92db9d0e1fdf89a51febe4d1aa567e729d0`
- Signed bundled FFmpeg SHA-256:
  `044f3cddec9fb766ad18e67ea2e47adc96c0bbf7fd60a0f4d943126efb7d432d`
- Signed bundled FFprobe SHA-256:
  `f0598126725e7411f3c9807704963009646ea8ff8f1db18c3666393841983463`
- Bundled operator UI SHA-256:
  `7b8c969b81a00955ea63cec9108c8f44b865b19715058480fd71735d0366da85`
- Release build-manifest SHA-256:
  `2b8ec6c866ed65259d1638292d9460b1d04fee251204cca9b7694c0a0db194db`
- App CDHash: `9f539f9de57b51a02baf17559c314eb5e6eb5837`
- DMG CDHash: `348f4f071544ed6873d135a885a4e851df3665f7`

Stapling changes the local artifact after Apple accepts the upload. The final
stapled DMG hash above therefore intentionally differs from the pre-staple DMG
submission hash below.

## Apple notarization receipts

### App submission

- Request ID: `d8959296-dfca-4856-9f35-1cedd2414712`
- Upload date: `2026-07-24T01:03:52.916Z`
- Submitted app ZIP SHA-256:
  `7fad06283c79fe142c4fc2eb9cd739c9531a358c808bd523743c9e52b4bbacb8`
- Apple status: `Accepted`
- Apple status summary: `Ready for distribution`
- Apple status code: `0`
- Issues: none

### DMG submission

- Request ID: `283bb915-1ae4-49f8-ac60-eb14e539b1a4`
- Upload date: `2026-07-24T01:11:20.392Z`
- Submitted pre-staple DMG SHA-256:
  `b4dd7f25c99003a2b1392838d10d3058422195d3cbbc38d7036c263a13bb8dff`
- Apple status: `Accepted`
- Apple status summary: `Ready for distribution`
- Apple status code: `0`
- Issues: none

No App Store Connect key, issuer, private key, keychain password, Cloudflare
credential, or other secret is stored in this receipt.

## Verification

The exact release path:

1. verified the 34-file release profile and corresponding-source evidence;
2. built the unsigned app from detached exact product revision `311b8f0`;
3. passed the packaged dynamic Ingest state matrix and packaged-child
   `/api/doctor`, empty-job, termination, and loopback-listener teardown checks;
4. slimmed the bundle before signing;
5. signed 202 nested Mach-O files plus the outer app with hardened runtime and
   a secure timestamp;
6. passed strict deep code-signature verification;
7. notarized and stapled the app;
8. passed Gatekeeper assessment for the app as `Notarized Developer ID`;
9. built and verified the drag-to-Applications DMG;
10. signed, notarized, and stapled the DMG;
11. passed Gatekeeper assessment for the DMG as `Notarized Developer ID`; and
12. re-ran signed bundle, corresponding-source, installer-layout, and
    packaged-process verification against the frozen artifact.

## Immutable distribution object

- Bucket: `film-room-beta-kit`
- Object key:
  `releases/0.1.0/456e5efe/Film-Room-0.1.0-arm64.dmg`
- Public-with-link URL:
  `https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/456e5efe/Film-Room-0.1.0-arm64.dmg`
- MIME type: `application/x-apple-diskimage`
- Public response: `200 OK`
- Public `Content-Length`: `537093392`
- Public range support: `Accept-Ranges: bytes`
- Multipart ETag: `c30380f16bd00214c5ef023429725583-9`

The R2 destination was proved unused before upload. Authenticated full-object
readback and public full-object download both recomputed SHA-256
`456e5efe864fcb57db1c9a9c10b30e50ee3a16d9c895269a6386e0f25a8a0389`,
byte-identical to the local stapled DMG. The prior `85324d4e` object remains
unchanged as an explicit rollback boundary.

## Open human gates

This receipt does not prove:

- installation and first launch from the DMG in a clean macOS account;
- cold-operator comprehension of the revised analysis guidance;
- VoiceOver or high-contrast perception;
- uninterrupted completion of a representative real event;
- representative-event performance and storage numbers; or
- a monitored support contact and response schedule.

The artifact is a controlled assisted-beta candidate, not a self-service public
release. Feedback must identify this exact product revision or checksum so
observations cannot be mixed with the earlier beta artifact.
