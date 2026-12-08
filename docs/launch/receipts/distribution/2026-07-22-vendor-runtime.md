# Self-contained vendor runtime receipt

Date: 2026-07-22
Result: local vendor assembly and exact unsigned candidate-bundle observation pass
Target: macOS arm64
Scope: runtime inputs and exact unsigned app imports, not signing or cold installation

## Runtime identity

- CPython: 3.12.13+20260718 `install_only` aarch64 Apple Darwin build
- CPython archive SHA-256: `62aeee6161d57303a71a138b75fd5cc6fb8c89c4b1d9c7f0a052d89fa0b6652b`
- Exported hash-locked requirements SHA-256: `6eb1a1dee303ef760c6947cc3733b0914b6b4036c5920d8a1741502fe448998e`
- Vendored Python executable SHA-256: `14a89dcf7b45247a6effb38ef14815018e437936359ca3f5d697a25824f52e6c`
- Runtime size: 1.1 GB
- FFmpeg sidecar size: 44 MB

The requirements are derived from committed `uv.lock` with `uv export --locked
--no-dev --no-emit-project` and installed with pip `--require-hashes`. The gate
imports and verifies OpenCV 5.0.0, NumPy 2.5.1, Pillow 12.3.0, PyTorch 2.13.0,
torchvision 0.28.0, Ultralytics 8.4.102, and PyYAML 6.0.3. It also verifies the
owned FFmpeg sidecars, system-only dynamic links, source evidence, and the three
required video filters.

Command observed:

```text
bash apps/shell/scripts/fetch-vendor.sh build
```

Result:

```text
vendor verify: PASS
vendor ready: 1.1G python, 44M ffmpeg
```

`apps/shell/vendor/BUILD-MANIFEST.sha256` binds the current CPython archive,
requirements export, Python executable, and both FFmpeg sidecars. The exact
sample-inclusive unsigned `Film Room.app` now passes the same bundled
import/capability check after the final first-run navigation/layout repairs. See
`2026-07-22-unsigned-sample-package.md`. The signed-candidate and clean-install
observations remain open.
