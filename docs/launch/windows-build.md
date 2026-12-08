# Windows build — runtime, sidecars, verification (ADR-0010 W2)

Status: current Windows companion and historical build procedure, updated
2026-09-25. The current unsigned Windows x64 companion is bound to source
`ee46629838cef3a019cc90413b34bfbc98e64708`; its structural-build evidence is
the [2026-08-10 Windows receipt](../provenance/receipts/windows-unsigned-w2-2026-08-10.json).
It has not run on Windows. No Windows build of the Decision 0070 candidate
exists. The July 29 installer and its receipt remain historical evidence below.
Support, compatibility, signing, distribution, beta, and release remain
separate later gates.

## What exists

| Artifact | Produced by | Verification level |
|---|---|---|
| `apps/shell/vendor-windows/python-runtime/` — CPython 3.12.13 (python-build-standalone 20260718, `x86_64-pc-windows-msvc`) + Pillow 12.3.0 and PyYAML 6.0.3 | `apps/shell/scripts/fetch-vendor-windows.sh` | structural: layout, dist-info pins, win_amd64 wheel tags, no Mach-O/ELF leakage, no retired vision packages or YOLO weights, plus a full-inventory byte manifest. Import check pending Windows |
| `apps/shell/vendor-windows/ffmpeg-bin/ffmpeg.exe`, `ffprobe.exe` — FFmpeg 8.0.1 + x264 + vid.stab + zlib, static, GPL, no capture devices | `apps/shell/scripts/build-ffmpeg-windows.sh` | structural: PE32+ x86-64, system-DLL imports only. Filter/capability probes + smoke render pending Windows (wine absent on the build Mac). Hashes in `ffmpeg-bin/BUILD-RECEIPT.json` |
| `apps/shell/legal/dist/ffmpeg-source-windows/` — corresponding source: five pinned archives, licenses, recipe, manifest | `build-ffmpeg-windows.sh` | same arms-length GPL stance as macOS (ADR-0007), NSIS direct download has no store gate |
| `apps/shell/legal/FFMPEG-NOTICE-WINDOWS.md` | tracked source, installed as `legal/FFMPEG-NOTICE.md` | names the Windows source bundle and the separate `vendor/ffmpeg-bin/BUILD-RECEIPT.json`; the macOS-only `SOURCE-STATUS.yml` is deliberately excluded |
| `apps/shell/src-tauri/tauri.windows.conf.json` — nsis target, `vendor-windows/` resources (macOS vendor keys nulled: platform configs merge as JSON merge-patch) | hand-authored | JSON-valid; exercised by the historical July W2 bundle build |
| `Film Room_0.1.0_x64-setup.exe` and `docs/provenance/receipts/windows-unsigned-w2-2026-07-29.json` | `build-release-windows.sh`, then `print_windows_w2_receipt.py` | Historical July 29 W2 structural evidence only; the current companion is recorded by the [2026-08-10 Windows receipt](../provenance/receipts/windows-unsigned-w2-2026-08-10.json). No native Windows behavior is claimed. |

## Producing the artifacts (on the macOS build machine)

```bash
brew install mingw-w64 nasm nsis p7zip
# p7zip supplies 7zz; nasm is required for x264 x86 assembly
bash apps/shell/scripts/fetch-vendor-windows.sh
bash apps/shell/scripts/build-ffmpeg-windows.sh
```

Both scripts are fail-closed: pinned URLs + SHA-256, structural verification,
and full-inventory manifests. One Python build and one FFmpeg build may run in
parallel; kernel-backed per-artifact locks reject duplicate writers. A release
build or receipt takes the exclusive global lock, so both sidecar builders must
finish before packaging begins. The kernel releases ownership on normal exit,
signals, or process death; persistent lock files are inert and do not require
stale-lock cleanup. Re-runs are cheap for the vendor script (cached downloads)
and a full rebuild for FFmpeg (~15 min).

## The NSIS bundle (path decided 2026-07-24: cross from macOS works)

```bash
bash apps/shell/scripts/build-release-windows.sh
# -> apps/shell/src-tauri/target/x86_64-pc-windows-msvc/release/bundle/nsis/Film Room_0.1.0_x64-setup.exe
```

`build-release-windows.sh` is intentionally not a bootstrap command. Run the
two sidecar commands first when their ignored generated trees are absent. The
release build refuses a dirty tracked/untracked source tree, re-verifies the
full Python inventory and FFmpeg/source receipts, and binds the clean Git
revision and declared repository/generated build inputs in
`apps/shell/build/RELEASE-BUILD-MANIFEST.sha256`.

Toolchain beyond the sidecar scripts: `rustup target add
x86_64-pc-windows-msvc`, cargo-xwin 0.23.0, and `brew install llvm lld nsis
p7zip` (clang-cl + llvm-lib are keg-only in llvm; lld-link is the separate lld
formula; the script surfaces the keg on PATH and fails closed on all three).
The release command explicitly pre-caches and then verifies xwin major 17,
Windows SDK 10.0.26100, MSVC CRT 14.44.17.14, and the clang-cl backend in the
default macOS cache. It rejects a custom cache and clears ATL/debug/variant
overrides. If an older complete cache conflicts, refresh it only while no
Windows builders are active:

```bash
cargo-xwin cache xwin --cross-compiler clang-cl \
  --xwin-version 17 --xwin-sdk-version 10.0.26100 \
  --xwin-crt-version 14.44.17.14 --update
```

The build requires the committed Cargo lock without updating it and uses the
locally locked Tauri CLI 2.11.2. The script runs:
stage -> sidecar receipt verification -> atomic release-manifest publication
-> unsigned Tauri/cargo-xwin build -> extracted-payload verification ->
installer SHA-256. The canonically serialized `WINDOWS-TOOLCHAIN.json` record is
captured before compilation, packaged, and compared to the live SDK, CRT, and
host tools after compilation. Signing is explicitly disabled (W4 —
Authenticode only after the unsigned native walk passes).

A native Windows box is therefore only needed for EXECUTION-level
verification, not building — the build script ends with
`verify-installer-windows.py`, which extracts the NSIS payload with 7zz and
proves exact staged-pipeline bytes, the complete packaged Python-runtime
inventory, the FFmpeg binary/source receipt hashes, the clean-source build
manifest, the forbidden-path/text release gates, the unsigned x86-64 app and
NSIS uninstaller, the exact archive inventory, and required legal evidence
against the actual installer on macOS.
`scripts/release-check.sh` gains its Windows-gate section once the on-Windows
verification below has run at least once (the gate should assert observed
behavior, not hoped-for behavior).

The installer verifier is intentionally build-checkout-bound: it requires the
same clean Git revision, local generated manifests, staged pipeline, pinned
downloads, and live toolchain cache used by the build. It is not a portable
artifact-only verifier. The July 29 historical receipt was created after it passed by
running:

```bash
python3 apps/shell/scripts/print_windows_w2_receipt.py \
  "apps/shell/src-tauri/target/x86_64-pc-windows-msvc/release/bundle/nsis/Film Room_0.1.0_x64-setup.exe" \
  --receipt-output docs/provenance/receipts/windows-unsigned-w2-2026-07-29.json
```

Do not rerun that command with the same output path: refusal is the intended
no-overwrite behavior. A future candidate must use a new absent dated path.
The receipt command performs a final clean-source, toolchain, evidence, and
installer recheck before an atomic no-overwrite link creates the output.
Redirecting stdout directly into the repository is unsupported because the
shell creates a dirty file before the clean-source gate runs.

The generated vendor trees, release stage, source bundle, target tree, and
installer are ignored reproducible outputs. Their publication is not a
transactional rollback system: an interrupted rebuild may leave partial
generated state, and recovery is to rerun the pinned builders and verifier.
The release and toolchain manifests are atomically replaced; the final receipt
is atomically published without overwrite. The sidecar trees, source bundle,
target tree, and installer are not transactional. Do not call their recovery
atomic or no-overwrite publication.

## On-Windows verification (W3 walk prerequisite)

Run from the bundle's resource dir (or the vendor-windows tree directly):

```powershell
# 1. Runtime imports — retained packages load; retired vision modules do not.
vendor\python-runtime\python.exe -c "import PIL, yaml; print('imports OK')"
vendor\python-runtime\python.exe -c "import torch"
if ($LASTEXITCODE -eq 0) { throw "torch must not ship in the bundled runtime" }
if (Get-ChildItem -Recurse -Filter *.pt) { throw "YOLO weights must not ship" }

# 2. ffmpeg capability — the jobs.py _ffmpeg_has probe, by hand
vendor\ffmpeg-bin\ffmpeg.exe -hide_banner -filters | findstr /c:"vidstabdetect" /c:"vidstabtransform" /c:"colortemperature"
vendor\ffmpeg-bin\ffmpeg.exe -hide_banner -encoders | findstr libx264

# 3. Smoke render — the same chain build-ffmpeg.sh proves on macOS
vendor\ffmpeg-bin\ffmpeg.exe -hide_banner -loglevel error -f lavfi -i testsrc2=size=640x360:rate=30:duration=2 -c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p -an in.mp4
vendor\ffmpeg-bin\ffmpeg.exe -hide_banner -loglevel error -i in.mp4 -vf "vidstabdetect=result=t.trf" -f null -
vendor\ffmpeg-bin\ffmpeg.exe -hide_banner -loglevel error -i in.mp4 -vf "vidstabtransform=input=t.trf:smoothing=15,colortemperature=temperature=6500" -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -an out.mp4
vendor\ffmpeg-bin\ffprobe.exe -v error -select_streams v:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1 out.mp4
# expect: h264

# Decision 0070 removes the local analysis benchmark and detection hints.
```

Record results as a receipt under `docs/launch/receipts/` like every other
walk artifact.
