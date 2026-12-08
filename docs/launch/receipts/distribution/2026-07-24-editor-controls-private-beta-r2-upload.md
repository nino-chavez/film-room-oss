# Editor-controls private-beta R2 upload — 2026-07-24

Result: **PASS for exact immutable object transport; cold install remains
open**

## Source artifact

- Product revision inside the package:
  `7948f9ec19a7c4497b98d80daf66eb46659fc544`
- Local artifact:
  `apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg`
- Bytes: `542951511`
- SHA-256:
  `d180f1dec4071b92ab8d26c3ca09d5465575e53a68498443823f12d67b42e4b4`
- Signing and notarization receipt:
  `2026-07-24-editor-controls-signed-notarized-dmg.md`

The artifact was signed by Developer ID Team `34VZ63G58M`, accepted and
stapled by Apple for both the app and DMG, and independently verified through
Gatekeeper before upload.

## R2 destination

- Bucket: `film-room-beta-kit`
- Object key:
  `releases/0.1.0/d180f1de/Film-Room-0.1.0-arm64.dmg`
- Public-with-link object:
  `https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/d180f1de/Film-Room-0.1.0-arm64.dmg`
- MIME type: `application/x-apple-diskimage`
- Public response: `200 OK`
- Public `Content-Length`: `542951511`
- Public range support: `Accept-Ranges: bytes`
- Multipart ETag: `8382cf583c18c8ca420d87665c97a661-9`

## Upload and verification

Authenticated R2 lookup and the public URL both returned not-found before
upload. Wrangler's object command correctly refused the 518 MiB file because
that command supports at most 300 MiB. The established
`Cloudflare account-ops claude-code` token was therefore read from the
`Developer Secrets` 1Password vault and derived in-process for Cloudflare's
S3-compatible API according to the R2 token contract. No credential value was
printed, persisted in an rclone configuration, or committed.

`rclone copyto` uploaded the object with a 64 MiB multipart cutoff and chunk
size plus immutable-key protection. Verification then:

1. authenticated metadata reported the exact byte count and disk-image MIME
   type;
2. authenticated full-object readback recomputed SHA-256
   `d180f1dec4071b92ab8d26c3ca09d5465575e53a68498443823f12d67b42e4b4`;
3. the public URL returned `200 OK`, the exact size, range support, MIME type,
   and multipart ETag; and
4. a public full-object download recomputed the same SHA-256.

The local, authenticated remote, and public download bytes are identical. The
prior `456e5efe` and `85324d4e` objects were not overwritten or removed and
remain rollback and provenance boundaries.

## Access and evidence boundary

The bucket's `r2.dev` URL is public-with-link, not authenticated. The hash path
prevents accidental candidate mixing but does not make the object confidential.
The associated Pages kit remains `noindex`/`nofollow` and asks recipients not
to forward it.

This receipt proves transport and exact artifact identity. It does not prove a
clean-account install, cold-operator comprehension, VoiceOver use,
representative-event performance, uninterrupted real-event completion, or
second-operator completion.
