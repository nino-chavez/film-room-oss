# Decision 0072 — pin Rust 1.98.1 so macOS 27 builds produce apps that load

Date: 2026-09-25
Status: accepted by explicit operator direction, 2026-09-25. Nothing was signed,
notarized, or published under it.
Base source revision: `6c3c4a370da8130bf682da3ac0b64822439a510b`

## Decision

Build every Rust artifact in this repository with Rust 1.98.1, pinned in
`rust-toolchain.toml` at the repository root. Do not adopt
`-C link-arg=-Wl,-no_fixup_chains`. Do not build with an explicit
`--target aarch64-apple-darwin` to steer flags away from proc macros.

Add one gate. `verify-bundle.py` and `verify-audit-bundle.py` now ask the host's
dyld validator about every Mach-O file in the app, and fail on any rejection.
Both build manifests hash the pin.

## The build failed because dyld refused a file rustc had stripped

The first diagnosis said rustc cannot load proc-macro dylibs that carry chained
fixups. That was close, and wrong in the part that decides the fix.

- **dyld refuses the dylib.** Loading the failing proc macro directly fails with
  `mis-aligned LINKEDIT string pool, fileOffset=0x00061724`. In every variant
  tested, the builds whose proc macros dyld rejected failed with `E0463 can't
  find crate`, and the builds whose proc macros it accepted succeeded.
- **rustc's own strip step misaligns the file, not Apple's linker.** Cargo's
  release profile passes `-C strip=debuginfo` to proc macros and to the app,
  and rustc strips by rewriting each output with `rust-objcopy`, LLVM's objcopy.
  Before LLVM's fix, it placed the symbol string pool directly after the
  indirect-symbol table, whose entries are 4 bytes. An odd entry count leaves
  the pool on a 4-byte boundary. Measured on one unstripped dylib with 113
  entries: `rust-objcopy` from 1.94.0 writes a misaligned pool, and dyld rejects
  it. `rust-objcopy` from 1.98.1 and Apple's `strip -S` both write an aligned
  pool that loads. The linker's own output, unstripped, is aligned.
- **macOS 27 made it fatal.** Its dyld requires 8-byte alignment in images
  built against SDK 27 or later. It does not apply the rule to older images.
- **Chained fixups only flip the count.** For `ctor-proc-macro`, chained
  fixups give 115 entries (odd, rejected) and legacy fixups give 116 (even,
  loads). That is why unsetting `MACOSX_DEPLOYMENT_TARGET` or adding
  `-no_fixup_chains` appeared to work.

Upstream tracked this as
[rust-lang/rust#157750](https://github.com/rust-lang/rust/issues/157750). It
was fixed by [rust-lang/rust#158410](https://github.com/rust-lang/rust/pull/158410),
milestone 1.98.0, which pulls in
[llvm/llvm-project#203680](https://github.com/llvm/llvm-project/pull/203680):
"Align Mach-O __LINKEDIT entries to the target pointer size … This matches the
behavior of ld64 and lld-macho." Rust 1.94.0 and 1.96.1, the two toolchains
this Mac had, both predate it.

What it means: the fix belongs in the compiler version, not in linker flags.

## The linker flag moves the failure instead of removing it

`-no_fixup_chains` adds one indirect-symbol entry: measured with the same
compiler on `ctor-proc-macro`, `dtor-proc-macro`, and the upstream reproduction.
That flips parity. It rescues the images chained fixups break and breaks the
images they leave alone.

- On this repository's current tree it rescues everything. Under chained fixups
  all 19 proc macros and the app executable have odd counts (115, 117, 213;
  459). The `candidate-0070` audit build used the flag; all of its images came
  out even (116, 118, 214; 460) and load.
- On rustc's own minimal reproduction it does the reverse. Without the flag the
  stripped dylib has 112 entries and loads. With it, 113 entries, and dyld
  rejects it.

What it means: the flag would work today and could break on any dependency
bump. When the broken image is the app executable, nothing in the build says so.
The app fails only when someone opens it on macOS 27.

## An explicit `--target` leaves the proc macros broken

Cargo's documentation says that with `--target`, "things being built for the
host, such as build scripts or proc macros, will not receive the args"
([`build.rustflags`](https://doc.rust-lang.org/cargo/reference/config.html#buildrustflags)).
The flag then reaches only the images that did not need it. Measured: the proc
macros came out byte-identical to the failing build, with the same file hashes,
and dyld rejected both.

What it means: option (b) cannot fix this on stable Rust.

## Rust 1.98.1 aligns the pool whatever the count

With 1.98.1 the same images keep their odd counts and chained fixups, and every
string pool is 8-byte aligned. All 19 proc macros, the app executable (459
entries, `minos 12.0`, `sdk 27.0`), and the upstream reproduction load.

What it means: the pin removes the cause. Chained fixups stay on, which is the
linker's default for a macOS 12 minimum.

## What changes

- `rust-toolchain.toml` pins channel `1.98.1`, with targets
  `aarch64-apple-darwin` and `x86_64-pc-windows-msvc`, profile `minimal`.
  rustup applies it anywhere under the repository root. This Mac's default
  toolchain is untouched and still reports 1.94.0 outside the repository.
- `build-release.sh` and `build-audit-app.sh` hash `rust-toolchain.toml` into
  their build manifests.
- `apps/shell/scripts/macho_loader_check.py` runs `dyld_info` on every Mach-O
  file in the app; `dyld_info` exits non-zero when dyld would refuse the file.
  Both bundle verifiers call it. `verify-signed-release.sh` already runs
  `verify-bundle.py`, so the signed app gets the same check.
- `tests/test_distribution_tooling.py` requires an exact pin at 1.98.0 or later
  with both targets, the manifest entry, and the loader check.
  `tests/test_audit_bundle_contract.py` requires the same for the audit path.
- `f8ac4f86` is cherry-picked from `candidate-0070`. The audit verifier compared
  `CFBundleName` with the pre-rename literal "Film Room Audit", so every audit
  bundle failed verification on `main`, with any toolchain.

## Consequences

- **The Windows build moves to 1.98.1 too.** The pin covers the whole
  repository. The next Windows W2 receipt runs on the new compiler. The W2
  toolchain record captures `rustc --version` and `rustup show
  active-toolchain` from the repository root, so it will show that. With the
  pin, that second command prints the toolchain file's absolute path, which
  includes the home directory: `(overridden by '/Users/…/rust-toolchain.toml')`.
  The 2026-08-10 receipt recorded `stable-aarch64-apple-darwin (default)`, and
  no test checks the field. Strip the path before the next W2 receipt is
  committed, because receipts reach the public mirror. The Windows release
  manifest does not hash `rust-toolchain.toml`; this decision leaves that
  contract as it is. Windows was not rebuilt.
- **The published app falls outside the rule.** It was built against an older
  SDK, and macOS 27's dyld does not apply the alignment rule to such images.
  Measured on the superseded `585bcfd8` DMG, the one still on this Mac: its
  executable was built against SDK 26.5 and has the same misalignment (459
  entries), and `dyld_info` on macOS 27 accepts it. The live `0a98722c` DMG was
  built on the same host OS (26.5.2) with the same toolchain (1.94.0), per its
  receipt. It was not opened.
- **The next signed receipt records the SDK and linker.** The SDK version now
  decides whether dyld enforces this rule. Next to `toolchain.rustc`, record
  `host.sdk_version` (`xcrun --show-sdk-version`), `toolchain.ld` (`ld -v`), and
  the loader-check count.
- **The loader check sees only what the host enforces.** On a host older than
  macOS 27, `dyld_info` does not apply the alignment rule, so a pass there
  proves nothing about it.

## Verification

Host: macOS 27.0 (26A428), Xcode SDK 27.0, `ld-27037.1`. All builds unsigned.

| Check | Result |
|---|---|
| Unmodified `build-audit-app.sh`, Rust 1.94.0 | fails: `E0463 can't find crate for ctor_proc_macro` |
| `build-audit-app.sh` with the pin, cold target | PASS in 5 min 18 s: 45 staged pipeline files, 202 Mach-O files accepted by dyld |
| `build-release.sh` with the pin | PASS in 4 min 17 s: 45 pipeline files, 204 Mach-O files accepted by dyld; the app carries only the linker's ad hoc signature |
| Proc macros built by 1.98.1 | 19 of 19 odd counts, 0 misaligned, 0 rejected |
| One unstripped dylib (113 entries) through each strip tool | 1.94.0 `rust-objcopy`: rejected. 1.98.1 `rust-objcopy`: loads. Apple `strip -S`: loads |
| 1.98.1 still strips | the upstream reproduction drops from 2,713 symbols to 782, aligned |
| Isolated launch of a copy of the audit app | window opened after its local service answered; alive 10 s later; no startup diagnostic. First run of a fresh copy: 6.6 to 12.0 s. The same copy relaunched: 0.8 to 1.0 s |
| Loader check on known-bad and known-good dylibs | rejects both 1.94.0 proc macros, accepts the 1.98.1 ones |
| Toolchain contract with a bad pin | fails on `1.94.0` and on `stable`; passes on `1.98.1` |
| `scripts/release-check.sh contracts` | PASS: 121 pytest tests, every script contract, gate coverage |
| `Cargo.lock` after the builds | unchanged |
| Release executable against the published one | same load-command types, same linked libraries, same 297 imported symbols, `minos 12.0` in both. Only the SDK stamp moves, from 26.5 to 27.0 |

The launch ran with `FILMROOM_NATIVE_TEST_ROOT`, the shell's own test hook, so
all app data went to a temporary directory. The audit identity's data folder is
currently a link to the operator's kept Club One encounter copy. That copy's database
hash and modification time were the same before and after. Two things the
launch showed also appear, identically, in a copy of the 1.94.0 flag-built
`candidate-0070` audit app, so neither comes from this change: a WebKit
`sandbox_extension_issue_file_to_process … Operation not permitted` line on
stderr, and `serve.py` outliving a parent stopped with SIGTERM. The slow first
run is spent before the shell starts its service. It happens on the first run of
each newly written copy, so it is not the binary's own startup.

## Not verified

- **macOS 12, the oldest supported release.** No macOS 12 machine or VM was
  available. What stands in for it: the executable still declares `minos 12.0`;
  Rust documents macOS 11.0 as the minimum for `aarch64-apple-darwin`; and the
  import and load-command comparison above.
- **Developer ID signing, notarization, stapling, and Gatekeeper.** Not run, by
  instruction. `sign-notarize.sh` and `verify-signed-release.sh` check these at
  the next release, and the signed-release check now includes the loader check.
  Until that release passes them, whether Apple accepts a 1.98.1 build is
  unverified.
- **A Windows build on 1.98.1.**
- **How the app looks when built against SDK 27.** Any build on this Mac links
  against SDK 27.0, whatever the Rust version. Apple frameworks can change
  behavior for apps linked against a newer SDK. The launch test proves the
  window opens; it does not judge what a person sees. Decision 0069's rule, that
  a person looks at captures before a release, still applies.

## What would change this decision

- A 1.98.x release that fails a release gate: move to a later release, never
  below 1.98.0 on a macOS 27 SDK host.
- A regression in a later LLVM that misaligns `__LINKEDIT` again: the loader
  check fails closed, and the pin stays on the last release that passes.
- Building releases on macOS 26 or earlier again does not change it. The pin is
  correct there too.
