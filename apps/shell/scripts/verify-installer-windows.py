#!/usr/bin/env python3
"""Verify a source-bound Windows NSIS payload from its macOS build checkout.

The verifier extracts with 7zz and closes the declared payload inventories,
hashes, generated receipts, PE metadata, import tables, clean source revision,
and recorded cross-toolchain state without executing Windows code. Python
imports, FFmpeg capabilities/rendering, installation, workflows, recovery, and
performance remain native-Windows gates in docs/launch/windows-build.md.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from windows_build_lock import LockError, acquire_or_reuse
from windows_w2_evidence import (
    EvidenceError,
    expected_release_input_paths,
    file_inventory,
    parse_release_manifest,
    pe_metadata,
    sha256_file,
    verify_entries,
    verify_ffmpeg_evidence,
    verify_python_runtime,
    verify_system_dll_imports,
    verify_windows_toolchain_manifest,
)


SHELL = Path(__file__).resolve().parent.parent
ROOT = SHELL.parent.parent
PROFILE = yaml.safe_load((SHELL / "release-profile.yml").read_text())
TEXT_SUFFIXES = {".py", ".sh", ".html", ".sql", ".json", ".yml", ".yaml", ".txt", ".md"}

SIDECARS = (
    "vendor/BUILD-MANIFEST.sha256",
    "vendor/python-runtime/python.exe",
    "vendor/ffmpeg-bin/ffmpeg.exe",
    "vendor/ffmpeg-bin/ffprobe.exe",
    "vendor/ffmpeg-bin/BUILD-RECEIPT.json",
)
EVIDENCE = (
    "RELEASE-BUILD-MANIFEST.sha256",
    "WINDOWS-TOOLCHAIN.json",
    "legal/FFMPEG-NOTICE.md",
    "legal/dist/ffmpeg-source-windows/SOURCE-MANIFEST.sha256",
    "legal/dist/ffmpeg-source-windows/SOURCE-README.md",
)
APP_BINARY = "film-room-shell.exe"
UNINSTALLER = "uninstall.exe"
NSIS_ARCHIVE_SUPPORT = (
    "$PLUGINSDIR/NSISdl.dll",
    "$PLUGINSDIR/StartMenu.dll",
    "$PLUGINSDIR/System.dll",
    "$PLUGINSDIR/modern-wizard.bmp",
    "$PLUGINSDIR/nsDialogs.dll",
    "$PLUGINSDIR/nsis_tauri_utils.dll",
)


def fail(message: str) -> None:
    raise SystemExit("installer verify: BLOCKED — " + message)


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: verify-installer-windows.py <installer.exe>")
    try:
        lock_descriptors = acquire_or_reuse("release")
    except LockError as error:
        fail(str(error))
    installer = Path(sys.argv[1]).resolve()
    if not installer.is_file():
        fail(f"missing installer {installer}")
    try:
        outer_pe = pe_metadata(installer)
    except EvidenceError as error:
        fail(str(error))
    if outer_pe["authenticode_present"]:
        fail("outer installer unexpectedly has an Authenticode certificate")
    classification = subprocess.run(
        ["file", "-b", str(installer)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not classification.startswith("PE32") or "Nullsoft" not in classification:
        fail(f"installer is not an NSIS PE executable: {classification}")

    with tempfile.TemporaryDirectory(prefix="filmroom-nsis-verify.") as tmp:
        extracted = Path(tmp)
        try:
            run = subprocess.run(
                ["7zz", "x", "-y", f"-o{extracted}", str(installer)],
                capture_output=True,
                text=True,
            )
        except FileNotFoundError:
            fail("7zz is missing")
        if run.returncode != 0:
            fail(f"7zz could not extract the installer: {run.stderr.strip()[:300]}")

        # Locate the payload root by its marker file; NSIS adds $PLUGINSDIR noise.
        markers = [p for p in extracted.rglob("RELEASE-BUILD-MANIFEST.sha256")]
        if len(markers) != 1:
            fail(f"expected exactly one payload manifest, found {len(markers)}")
        root = markers[0].parent
        pipeline = root / "pipeline"
        if not pipeline.is_dir():
            fail(f"payload has no pipeline/ beside the manifest ({root})")

        staged = SHELL / "build/pipeline-release"
        expected = file_inventory(staged)
        actual = file_inventory(pipeline)
        if actual != expected:
            fail(
                "pipeline manifest mismatch; "
                f"missing={sorted(expected - actual)[:10]}, "
                f"extra={sorted(actual - expected)[:10]}")
        mismatched = sorted(
            relative
            for relative in expected
            if sha256_file(staged / relative) != sha256_file(pipeline / relative)
        )
        if mismatched:
            fail(f"pipeline bytes differ: {mismatched[:10]}")

        payload_names = {p.name.casefold() for p in root.rglob("*")}
        forbidden = {n.casefold() for n in PROFILE["forbidden_paths"]}
        leaked = sorted(payload_names & forbidden)
        if leaked:
            fail("forbidden paths in payload: " + ", ".join(leaked))
        weights = sorted(
            path.relative_to(root).as_posix() for path in root.rglob("*.pt")
        )
        if weights:
            fail("YOLO weights ship in payload: " + ", ".join(weights[:10]))

        leaks: list[str] = []
        for path in pipeline.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            folded = path.read_text(errors="ignore").casefold()
            for token in PROFILE["forbidden_text"]:
                if token.casefold() in folded:
                    leaks.append(f"{path.relative_to(pipeline)}: {token}")
        if leaks:
            fail("forbidden text in payload: " + "; ".join(leaks[:10]))

        for rel in SIDECARS + EVIDENCE:
            if not (root / rel).is_file():
                fail(f"payload missing {rel}")
        if not list((root / "vendor/python-runtime").glob("python3*.dll")):
            fail("payload missing python3*.dll beside python.exe")

        try:
            if sha256_file(
                root / "RELEASE-BUILD-MANIFEST.sha256"
            ) != sha256_file(SHELL / "build/RELEASE-BUILD-MANIFEST.sha256"):
                fail("packaged release manifest bytes differ from build output")
            release_metadata, release_entries = parse_release_manifest(
                root / "RELEASE-BUILD-MANIFEST.sha256"
            )
            head = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            source_tree = subprocess.run(
                ["git", "rev-parse", "HEAD^{tree}"],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            dirty = subprocess.run(
                [
                    "git",
                    "status",
                    "--porcelain=v1",
                    "--untracked-files=normal",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            if dirty:
                fail("build checkout is dirty")
            if (
                release_metadata["source_revision"] != head
                or release_metadata["source_tree"] != source_tree
            ):
                fail("release manifest is not bound to current clean HEAD")
            expected_release = set(expected_release_input_paths(ROOT, staged))
            if set(release_entries) != expected_release:
                fail(
                    "release input inventory differs; "
                    f"missing={sorted(expected_release - set(release_entries))[:10]}, "
                    f"extra={sorted(set(release_entries) - expected_release)[:10]}"
                )
            verify_entries(
                release_entries, ROOT, label="release build input"
            )
            packaged_generated = {
                "apps/shell/build/WINDOWS-TOOLCHAIN.json": (
                    root / "WINDOWS-TOOLCHAIN.json"
                ),
                "apps/shell/vendor-windows/BUILD-MANIFEST.sha256": (
                    root / "vendor/BUILD-MANIFEST.sha256"
                ),
                "apps/shell/vendor-windows/ffmpeg-bin/BUILD-RECEIPT.json": (
                    root / "vendor/ffmpeg-bin/BUILD-RECEIPT.json"
                ),
                (
                    "apps/shell/legal/dist/ffmpeg-source-windows/"
                    "SOURCE-MANIFEST.sha256"
                ): (
                    root
                    / "legal/dist/ffmpeg-source-windows/SOURCE-MANIFEST.sha256"
                ),
            }
            for relative, packaged_path in packaged_generated.items():
                if sha256_file(packaged_path) != release_entries[relative]:
                    fail(
                        "packaged generated evidence differs from release "
                        f"manifest: {relative}"
                    )
            packaged_resources = {
                "apps/shell/legal/FFMPEG-NOTICE-WINDOWS.md": (
                    root / "legal/FFMPEG-NOTICE.md"
                ),
                "research/platform-publishing/policy-ledger.yml": (
                    root / "research/platform-publishing/policy-ledger.yml"
                ),
                "docs/terminology.md": root / "docs/terminology.md",
            }
            for relative in sorted(
                path
                for path in release_entries
                if path.startswith("packages/design-tokens/css/")
            ):
                packaged_resources[relative] = root / relative
            for relative, packaged_path in packaged_resources.items():
                if sha256_file(packaged_path) != release_entries[relative]:
                    fail(
                        "packaged resource differs from release manifest: "
                        f"{relative}"
                    )
            python_result = verify_python_runtime(
                root / "vendor/BUILD-MANIFEST.sha256",
                root / "vendor/python-runtime",
                downloads=SHELL / "vendor-windows/dl",
            )
            ffmpeg_result = verify_ffmpeg_evidence(
                root / "vendor/ffmpeg-bin/BUILD-RECEIPT.json",
                root / "vendor/ffmpeg-bin",
                root / "legal/dist/ffmpeg-source-windows",
                expected_recipe=SHELL / "scripts/build-ffmpeg-windows.sh",
            )
            verify_system_dll_imports(root / "vendor/ffmpeg-bin")
            verify_windows_toolchain_manifest(
                root / "WINDOWS-TOOLCHAIN.json",
                ROOT,
                SHELL,
                head,
                source_tree,
            )
            legal_source = root / "legal/dist/ffmpeg-source-windows"
            expected_legal = {
                "FFMPEG-NOTICE.md",
                *(
                    f"dist/ffmpeg-source-windows/{relative}"
                    for relative in file_inventory(legal_source)
                ),
            }
            actual_legal = file_inventory(root / "legal")
            if actual_legal != expected_legal:
                fail(
                    "legal payload inventory differs; "
                    f"missing={sorted(expected_legal - actual_legal)}, "
                    f"extra={sorted(actual_legal - expected_legal)}"
                )
            app = root / APP_BINARY
            if not app.is_file():
                fail(f"payload missing {APP_BINARY}")
            app_pe = pe_metadata(app)
            if app_pe["machine"] != 0x8664 or app_pe["optional_magic"] != 0x20B:
                fail(f"{APP_BINARY} is not PE32+ x86-64")
            if app_pe["authenticode_present"]:
                fail(
                    f"{APP_BINARY} unexpectedly has an Authenticode certificate"
                )
            uninstaller = root / UNINSTALLER
            if not uninstaller.is_file():
                fail(f"payload missing {UNINSTALLER}")
            uninstaller_pe = pe_metadata(uninstaller)
            if (
                uninstaller_pe["machine"] != 0x14C
                or uninstaller_pe["optional_magic"] != 0x10B
            ):
                fail(f"{UNINSTALLER} is not the expected PE32 i386 NSIS binary")
            if uninstaller_pe["authenticode_present"]:
                fail(
                    f"{UNINSTALLER} unexpectedly has an Authenticode certificate"
                )
            direct_resources = {
                "research/platform-publishing/policy-ledger.yml",
                "docs/terminology.md",
                *(
                    relative
                    for relative in release_entries
                    if relative.startswith("packages/design-tokens/css/")
                ),
            }
            expected_root = {
                APP_BINARY,
                UNINSTALLER,
                *NSIS_ARCHIVE_SUPPORT,
                "RELEASE-BUILD-MANIFEST.sha256",
                "WINDOWS-TOOLCHAIN.json",
                "vendor/BUILD-MANIFEST.sha256",
                *(f"pipeline/{relative}" for relative in expected),
                *(
                    f"vendor/python-runtime/{relative}"
                    for relative in file_inventory(
                        root / "vendor/python-runtime"
                    )
                ),
                *(
                    f"vendor/ffmpeg-bin/{relative}"
                    for relative in file_inventory(
                        root / "vendor/ffmpeg-bin"
                    )
                ),
                *(f"legal/{relative}" for relative in expected_legal),
                *direct_resources,
            }
            actual_root = file_inventory(root)
            if actual_root != expected_root:
                fail(
                    "complete payload inventory differs; "
                    f"missing={sorted(expected_root - actual_root)[:10]}, "
                    f"extra={sorted(actual_root - expected_root)[:10]}"
                )
        except (
            EvidenceError,
            LockError,
            OSError,
            subprocess.CalledProcessError,
        ) as error:
            fail(str(error))

        print(
            f"installer verify: PASS — {len(actual)} pipeline files and bytes, "
            f"{python_result['file_count']} Python runtime files and bytes, "
            f"{ffmpeg_result['source_file_count']} FFmpeg source files, "
            "receipt hashes, unsigned x86-64 app and NSIS uninstaller, "
            "sidecars, exact archive inventory, and legal evidence. "
            "Still on-Windows: install run, Python imports, FFmpeg capability, "
            "and smoke render "
            "(docs/launch/windows-build.md § On-Windows verification)."
        )


if __name__ == "__main__":
    main()
