# Private assisted-beta kit R2 upload — 2026-07-23

Result: **PASS for exact object transport; cold install remains open**

## Source artifact

- Product revision inside the package:
  `7cfcd7b47f18e15f20d167b647520df507303c1d`
- Local artifact:
  `apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg`
- Bytes: `545658895`
- SHA-256:
  `85324d4edd4fd1f2e170019b42b02d5bac6cc4012c98613f35fe4d3e3228ed6d`
- Signing/notarization source receipt:
  `2026-07-23-signed-notarized-dmg.md`

The artifact came from the frozen assisted-beta launch-kit worktree. This
distribution branch did not rebuild, resign, restaple, or mutate it.

## R2 destination

- Account: existing maintainer Cloudflare account
- Bucket: `film-room-beta-kit`
- Object key:
  `releases/0.1.0/85324d4e/Film-Room-0.1.0-arm64.dmg`
- Public object:
  `https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/85324d4e/Film-Room-0.1.0-arm64.dmg`
- MIME type: `application/x-apple-diskimage`
- Public response: `200 OK`
- Public `Content-Length`: `545658895`
- Public range support: `Accept-Ranges: bytes`
- Multipart ETag: `a93b804e1273a37c6a0dde2f23d62cc9-9`

## Upload and verification

The established `Cloudflare account-ops claude-code` API credential was read
from the `Developer Secrets` 1Password vault. R2 S3 credentials were derived in
the upload process according to Cloudflare's R2 token contract. No credential
value was printed, persisted in an rclone configuration, or written into the
repository.

`rclone copyto` uploaded the object with a 64 MiB multipart cutoff and chunk
size. Verification then:

1. read remote object metadata through the S3-compatible API;
2. proved the remote size is exactly `545658895`;
3. streamed the complete remote object back through `rclone cat`;
4. recomputed SHA-256 as
   `85324d4edd4fd1f2e170019b42b02d5bac6cc4012c98613f35fe4d3e3228ed6d`;
5. requested the public URL and received the exact content type, length, range,
   ETag, and `200 OK` response above.

The local and remote SHA-256 values are byte-identical.

## Access boundary

The bucket's `r2.dev` URL is public-with-link, not authenticated. The immutable
hash path reduces accidental replacement but does not make the object secret.
The associated Pages kit carries `noindex`/`nofollow` and tells the intended
operator not to forward the link.

## Open human gates

This receipt does not prove installation or first launch on a clean macOS
account, VoiceOver comprehension, representative-event performance/storage,
uninterrupted founder completion, second-operator completion, or a monitored
support address and schedule.
