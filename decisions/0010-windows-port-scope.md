# ADR-0010 — Windows port scoped: the second design partner runs Windows

**Status:** proposed · 2026-07-24 · trigger: first confirmed Windows design partner (IG DM, this date); drafted from the in-session port inventory — ratifies on operator commit

## In plain words

**A real person wants to test the app, and his laptop runs Windows.**
Until now we only promised the app works on Apple laptops, on purpose. A
volleyball media peer volunteered to beta test the moment a Windows version
exists, so this note scopes that work. The inventory says the app's own code
needs only five small fixes — the real work is building Windows versions of
the three things we bundle (the video engine, the Python runtime, the
installer) and then proving the whole thing on his laptop. We prove it on his
machine with an unsigned build **before** paying for a Windows signing
certificate, the same way we proved the Mac version on a second laptop before
notarizing.

The Windows version does not have to match the Mac version feature for
feature. We would rather ship fewer things that work well than everything
working poorly. The Mac stays the best way to run the app — the public line
is "works best on Apple silicon" — and the Windows build is a curated subset
chosen to keep the experience high, starting with the core loop: bring
footage in, review clips, put finished work out.

## Context

- 0.1 is macOS-arm64-only **by decision**, not accident: `docs/launch/beta-compatibility.md:21` ("Deliberately unsupported in 0.1"), `launch-contract.yml:26` (`platform: macos-arm64`), portability-audit map ("Mac-only v1 defensible — Wideframe precedent"). This ADR is new scope, not a reopening.
- **Trigger (2026-07-24):** Matt R. (`mattredmond.vb`, volleyball media peer) responded to the beta offer: on a Dell XPS, "if y'all ever beta test on Windows, let me know and I can give it a try." First concrete instance of ADR-0007's second-operator arc landing on a non-macOS machine.
- **Operator direction (same session):** feature parity with macOS is not required. A Windows subset is preferred when it keeps CX higher; the app markets as **"works best on Apple silicon."** This converts the CPU-analyze risk from a port blocker into a curation decision.
- **Inventory (2026-07-24 session, citations verified against working tree):** the shipped Windows-breaking surface is small because `stage-release.py` already strips the macOS-coupled pilot code (Drive mount, launchd, `open -a` Premiere). What remains:
  - `pipeline/jobs.py:363,406,415` — POSIX-only job control (`start_new_session`, `os.killpg`, `SIGTERM`/`SIGKILL`). The one shipped path that hard-breaks. Audit item 18 (filed with this ADR).
  - `pipeline/analyze.sh` + `pipeline/extract/proxies.sh` — spawned as `bash` at runtime (`jobs.py:108`). Port to Python; removes the only runtime bash dependency on every platform.
  - `serve.py:816`, `report.py:283` — Finder reveal (`open -R`) → `explorer /select,` branch.
  - `workbench.py:111` — symlink handoff → junction or copy (Windows symlinks need Developer Mode).
  - `main.rs:125,155` — `bin/python3` path and `:` PATH separator (`main.rs:7` already sets `windows_subsystem`).
- **Toolchain findings that lower cost:** videotoolbox is compiled into the pinned ffmpeg but never used — the render chain is software `libx264 + vidstab + colortemperature`, all portable, so the Windows ffmpeg build needs no Apple-substitute. Extract stack is plain torch with `pick_device()` mps→cpu fallback (`pipeline/extract/device.py`) — no CoreML, no MLX; Windows is a wheel swap. Vendored runtime is python-build-standalone, which publishes `x86_64-pc-windows-msvc`.
- ffmpeg licensing stance (ADR-0007: GPL build, arms-length exec'd sidecar, source offer) carries to Windows unchanged — NSIS direct download has no store gate, so no new licensing wall.

## Decision

1. **Windows (x64) enters scope as the next distributable arc.** Fresh-install only. The 0.1 contract is untouched: `launch-contract.yml` stays `macos-arm64`; launch docs gain Windows rows only when an installable exists.
2. **Subset principle — macOS is the flagship; Windows is curated, not cloned.** The core loop (ingest → review → grade → publish local output) ships full-quality on Windows: it is the first-value path (`install-sample-review-one-clip-generate-local-output`) and none of it needs Apple hardware. ML detection hints are best-effort: their Windows disposition — on, off by default, or absent from 0.x — is decided by the W3 benchmark, not assumed. Positioning is honest, not apologetic: "works best on Apple silicon." A cut feature is stated in the Windows compatibility doc, never silently degraded.
3. **Sequencing — proof before cert spend:**
   - **W1 — app code.** The five fixes above, as guarded platform branches; the golden check pins macOS behavior unchanged. The analyze.sh/proxies.sh → Python port lands first (benefits macOS too).
   - **W2 — toolchain.** Windows ffmpeg build of the pinned source (`libx264 + vidstab + colortemperature` only) with the same license-evidence gate; vendored CPython swap to `x86_64-pc-windows-msvc` + Windows CPU torch wheel; Tauri `nsis` target (WebView2); release gates get non-bash equivalents or run on CI.
   - **W3 — partner walk.** Unsigned NSIS build on the partner's XPS = Windows cold walk #1: golden-check structural parity on the core loop + analyze-time benchmark vs the M-series baseline. The benchmark's job is clause 2's disposition call on detection hints, not port pass/fail — the core loop is the pass/fail. SmartScreen friction on the unsigned build is documented as a walk step, not hidden.
   - **W4 — signing.** Authenticode cert decision only after W3 passes. Cert procurement lead time and SmartScreen reputation ramp are accepted beta costs, mirrored on the notarization precedent.
4. **Confirm early, before W2:** exact XPS model/GPU (decides whether a CUDA wheel option is worth carrying) and an acceptable analyze-time budget on CPU — performance claims stay M-series claims until this benchmark exists (audit item 13 residue).
5. **Explicitly out of scope:** Mac→Windows database migration (the `sources.path` rebase pass stays parked with audit item 5); CUDA unless partner hardware has NVIDIA *and* CPU analyze fails the budget; any store distribution.

## Consequences

- `prescription.yml` gains PLATFORM-class items for W1–W4 when implementation starts; the midstream reviewer gates (evidence, JTBD traceability) apply to them as usual.
- The support model (`scheduled-assisted-beta-with-visible-human-contact`) extends to one Windows partner; his walk is the Windows counterpart of cold walk #1 and gets the same receipt treatment under `docs/launch/receipts/`.
- Portability-audit corrections filed with this ADR: item 13 device pin marked resolved (`pick_device()` shipped), item 18 added (POSIX job control — the sweep's one miss).
- The 1440x900 `experience_profile` primary window needs a sanity pass on 16:9 laptop displays during W3 — recorded here so it lands in the walk script, not as a surprise.
