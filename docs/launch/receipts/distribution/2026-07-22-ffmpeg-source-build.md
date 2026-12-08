# FFmpeg owned-source build receipt

Date: 2026-07-22
Result: technical source/build evidence passes locally; signed-candidate observation pending
Target: macOS arm64
Scope: FFmpeg sidecars only, not the complete Film Room runtime or legal/patent clearance

## Build identity

- FFmpeg: 8.0.1
- x264: commit `b35605ace3ddf7c1a5d67a2eb553f034aef41d55`
- vid.stab: 1.1.1
- pkgconf build tool: 2.5.1
- Build host receipt: Apple clang 21.0.0, arm64, macOS 26.5.2
- Recipe SHA-256: `276b95f6c5949a0572a065a89a95539b9810e8815d34b84bc3cc48da3bf99f87`
- Source-manifest SHA-256: `bfc77b6e1d398494050034fa58b92727b6e7c911f80a68f6cf5c37c34672b494`
- Unsigned `ffmpeg` SHA-256: `90c54750cb6b3a61da9ce144c89815d572157f9fe269960cd7bb235d68b7613a`
- Unsigned `ffprobe` SHA-256: `aaad9099c2ed2ed87b1206a7d1810741c18aa71154114091c080ffd7a6a27e3a`

## Pinned source inputs

| Input | SHA-256 |
|---|---|
| `ffmpeg-8.0.1.tar.xz` | `05ee0b03119b45c0bdb4df654b96802e909e0a752f72e4fe3794f487229e5a41` |
| `x264-b35605ace3ddf7c1a5d67a2eb553f034aef41d55.tar.bz2` | `6eeb82934e69fd51e043bd8c5b0d152839638d1ce7aa4eea65a3fedcf83ff224` |
| `vid.stab-v1.1.1.tar.gz` | `9001b6df73933555e56deac19a0f225aae152abbc0e97dc70034814a1943f3d4` |
| `pkgconf-2.5.1.tar.xz` | `cd05c9589b9f86ecf044c10a2269822bc9eb001eced2582cfffd658b0a50c243` |

The build enabled GPL mode, libx264, libvidstab, zlib, VideoToolbox, and
AudioToolbox while disabling autodetection and shared libraries. The verifier
confirmed arm64 Mach-O sidecars, system-only dynamic links, the expected binary
hashes, and the `libx264`, `vidstabdetect`, `vidstabtransform`, and
`colortemperature` capabilities. The recipe also completed a real two-pass
stabilization/color-temperature/libx264 smoke transcode.

## Delivered evidence

`apps/shell/legal/dist/ffmpeg-source/` contains the exact compressed source
inputs, FFmpeg/x264/vid.stab license texts, executable build recipe, source
manifest, source README, and unsigned-binary receipt. Tauri maps the legal tree
into `Film Room.app/Contents/Resources/legal`, and the bundle verifier reruns the
technical evidence check against candidate resources.

Commands observed:

```text
bash apps/shell/scripts/build-ffmpeg.sh
python3 apps/shell/scripts/verify-ffmpeg-compliance.py
bash scripts/release-check.sh license
python3 tests/test_ffmpeg_source_contract.py
```

All passed. The remaining distribution receipt must inspect this directory in
the exact signed/notarized candidate and record that it remains readable. Codec
patent and territory-specific obligations are deliberately outside this
technical receipt.
