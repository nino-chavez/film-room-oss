# Analysis-guidance private-beta R2 upload — 2026-07-23

Result: **PASS for exact immutable object transport; cold install remains open**

## Source artifact

- Product revision inside the package:
  `311b8f0b60d207b422aeb46ad858932fd7dea7aa`
- Signed-release evidence branch tip:
  `2fb1cf70171e19c429c4b113e30de329b1931131`
- Local artifact:
  `apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg`
- Bytes: `537093392`
- SHA-256:
  `456e5efe864fcb57db1c9a9c10b30e50ee3a16d9c895269a6386e0f25a8a0389`

The artifact was built from detached exact product revision `311b8f0`, signed by
Developer ID Team `34VZ63G58M`, accepted and stapled by Apple for both the app
and DMG, and independently verified through Gatekeeper before upload.

## R2 destination

- Bucket: `film-room-beta-kit`
- Object key:
  `releases/0.1.0/456e5efe/Film-Room-0.1.0-arm64.dmg`
- Public object:
  `https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/456e5efe/Film-Room-0.1.0-arm64.dmg`
- MIME type: `application/x-apple-diskimage`
- Public response: `200 OK`
- Public `Content-Length`: `537093392`
- Public range support: `Accept-Ranges: bytes`
- Multipart ETag: `c30380f16bd00214c5ef023429725583-9`

## Upload and verification

The destination was proved absent before upload. The existing Cloudflare
account-ops credential was read from 1Password into the upload process and
derived for R2's S3-compatible API without printing, persisting, or committing
any credential value.

After upload:

1. authenticated metadata reported the exact byte count and disk-image MIME
   type;
2. authenticated full-object readback recomputed SHA-256
   `456e5efe864fcb57db1c9a9c10b30e50ee3a16d9c895269a6386e0f25a8a0389`;
3. the public URL returned `200 OK`, the exact size, range support, and MIME
   type; and
4. a public full-object download recomputed the same SHA-256.

The local, authenticated remote, and public download bytes are identical. The
prior `85324d4e` object was not overwritten or removed and remains the explicit
rollback boundary.

## Access and evidence boundary

The bucket's `r2.dev` URL is public-with-link, not authenticated. The hash path
prevents accidental candidate mixing but does not make the object confidential.
The associated Pages kit remains `noindex`/`nofollow` and asks recipients not to
forward it.

This receipt proves transport and exact artifact identity. It does not prove a
clean-account install, cold-operator comprehension, VoiceOver use,
representative-event performance, or uninterrupted real-event completion.
