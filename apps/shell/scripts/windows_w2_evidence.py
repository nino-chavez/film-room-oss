#!/usr/bin/env python3
"""Shared hash and PE helpers for the unsigned Windows W2 build.

The functions validate bytes, manifests, PE metadata, and host-readable import
tables without executing Windows code or claiming that Windows code ran.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import struct
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any


TARGET = "x86_64-pc-windows-msvc"
RELEASE_MANIFEST_SCHEMA = "film-room-windows-release-manifest-v2"
FFMPEG_RECEIPT_SCHEMA = "film-room-windows-ffmpeg-sidecars-v1"
FFMPEG_SIDECAR_TARGET = "x86_64-w64-mingw32"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

# These tracked inputs, plus the exact staged pipeline and generated sidecar
# manifests, define the cross-build. Directory specs are expanded through
# git-ls-files so newly tracked Tauri resources cannot silently escape the
# release manifest.
TRACKED_INPUT_SPECS = (
    "package.json",
    "package-lock.json",
    "pyproject.toml",
    "uv.lock",
    "apps/shell/release-profile.yml",
    "apps/shell/src-tauri",
    "apps/shell/ui",
    "apps/shell/legal/FFMPEG-NOTICE-WINDOWS.md",
    "packages/design-tokens/css",
    "research/platform-publishing/policy-ledger.yml",
    "docs/terminology.md",
    "apps/shell/scripts/stage-release.py",
    "apps/shell/scripts/fetch-vendor-windows.sh",
    "apps/shell/scripts/build-ffmpeg-windows.sh",
    "apps/shell/scripts/build-release-windows.sh",
    "apps/shell/scripts/verify-windows-sidecars.py",
    "apps/shell/scripts/verify-installer-windows.py",
    "apps/shell/scripts/write_windows_release_manifest.py",
    "apps/shell/scripts/print_windows_w2_receipt.py",
    "apps/shell/scripts/windows_build_lock.py",
    "apps/shell/scripts/windows_w2_evidence.py",
)
GENERATED_RELEASE_INPUTS = (
    "apps/shell/build/WINDOWS-TOOLCHAIN.json",
    "apps/shell/vendor-windows/BUILD-MANIFEST.sha256",
    "apps/shell/vendor-windows/ffmpeg-bin/BUILD-RECEIPT.json",
    "apps/shell/legal/dist/ffmpeg-source-windows/SOURCE-MANIFEST.sha256",
)
PIPELINE_PREFIX = "apps/shell/build/pipeline-release"
REQUESTED_XWIN_MAJOR = "17"
REQUESTED_WINDOWS_SDK = "10.0.26100"
REQUESTED_XWIN_CRT = "14.44.17.14"
CARGO_XWIN_VERSION = "cargo-xwin 0.23.0"
XWIN_CACHE = Path.home() / "Library/Caches/cargo-xwin/xwin"
PYTHON_PACKAGE_VERSIONS = {
    "pillow": "12.3.0",
    "pyyaml": "6.0.3",
}
PYTHON_BINARY_PACKAGES = {
    "pillow",
}
RETIRED_PYTHON_PACKAGES = {
    "torch",
    "torchvision",
    "ultralytics",
    "ultralytics_thop",
    "numpy",
    "opencv_python",
    "opencv_python_headless",
}
NON_WINDOWS_BINARY_MAGICS = {
    b"\x7fELF": "ELF",
    b"\xfe\xed\xfa\xce": "Mach-O 32-bit",
    b"\xce\xfa\xed\xfe": "Mach-O 32-bit",
    b"\xfe\xed\xfa\xcf": "Mach-O 64-bit",
    b"\xcf\xfa\xed\xfe": "Mach-O 64-bit",
    b"\xca\xfe\xba\xbe": "Mach-O universal",
    b"\xbe\xba\xfe\xca": "Mach-O universal",
    b"\xca\xfe\xba\xbf": "Mach-O universal",
    b"\xbf\xba\xfe\xca": "Mach-O universal",
}
SYSTEM_DLL_RE = re.compile(
    r"^(?:"
    r"ADVAPI32|KERNEL32|msvcrt|USER32|SHELL32|WS2_32|ole32|OLEAUT32|"
    r"bcrypt|CRYPT32|GDI32|IMM32|PSAPI|SETUPAPI|SHLWAPI|VERSION|"
    r"Secur32|Avrt|api-ms-[a-z0-9-]+"
    r")\.dll$",
    re.IGNORECASE,
)


class EvidenceError(ValueError):
    """Raised when evidence bytes do not satisfy the bounded W2 contract."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_entries_sha256(entries: dict[str, str]) -> str:
    payload = "".join(
        f"{entries[path]}  {path}\n" for path in sorted(entries)
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def file_inventory(root: Path) -> set[str]:
    entries: set[str] = set()
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise EvidenceError(
                f"symlink is outside the regular-file evidence contract: "
                f"{relative}"
            )
        if path.is_file():
            entries.add(relative)
        elif not path.is_dir():
            raise EvidenceError(
                f"special filesystem entry is outside the evidence contract: "
                f"{relative}"
            )
    return entries


def tree_evidence(root: Path) -> dict[str, int | str]:
    entries: dict[str, str] = {}
    byte_count = 0
    file_count = symlink_count = 0
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            target = os.readlink(path)
            resolved = (path.parent / target).resolve()
            try:
                resolved.relative_to(root.resolve())
            except ValueError as error:
                raise EvidenceError(
                    f"toolchain symlink escapes its tree: {relative} -> {target}"
                ) from error
            entries[relative] = hashlib.sha256(
                f"symlink\0{target}".encode("utf-8")
            ).hexdigest()
            symlink_count += 1
        elif path.is_file():
            entries[relative] = sha256_file(path)
            byte_count += path.stat().st_size
            file_count += 1
    return {
        "file_count": file_count,
        "symlink_count": symlink_count,
        "byte_count": byte_count,
        "tree_sha256": canonical_entries_sha256(entries),
    }


def command_output(
    *args: str,
    cwd: Path,
    first_nonempty_line: bool = False,
) -> str:
    result = subprocess.run(
        list(args),
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    value = (result.stdout + result.stderr).strip()
    if first_nonempty_line:
        return next(
            (line.strip() for line in value.splitlines() if line.strip()),
            "",
        )
    return value


def windows_toolchain_document(
    root: Path,
    shell: Path,
    revision: str,
    source_tree: str,
) -> dict[str, Any]:
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise EvidenceError(
            "supported Windows cross-build host is Apple-silicon macOS"
        )
    if os.environ.get("XWIN_CACHE_DIR"):
        raise EvidenceError(
            "XWIN_CACHE_DIR overrides are outside this evidence contract"
        )
    sdk = XWIN_CACHE / "sdk"
    crt = XWIN_CACHE / "crt"
    marker = XWIN_CACHE / "DONE"
    if not sdk.is_dir() or not crt.is_dir() or not marker.is_file():
        raise EvidenceError("cargo-xwin cache is absent")
    marker_text = marker.read_text(encoding="utf-8")
    if (
        f"Win11SDK_{REQUESTED_WINDOWS_SDK}_" not in marker_text
        or f"Microsoft.VC.{REQUESTED_XWIN_CRT}.CRT" not in marker_text
    ):
        raise EvidenceError("cached SDK/CRT selection differs")
    for link in (
        sdk / "include" / REQUESTED_WINDOWS_SDK,
        sdk / "lib" / REQUESTED_WINDOWS_SDK,
    ):
        if not link.is_symlink() or os.readlink(link) != ".":
            raise EvidenceError(f"cargo-xwin SDK version link differs: {link}")

    cargo_xwin = command_output("cargo-xwin", "--version", cwd=root)
    if cargo_xwin != CARGO_XWIN_VERSION:
        raise EvidenceError(
            f"cargo-xwin version differs: {cargo_xwin!r} != "
            f"{CARGO_XWIN_VERSION!r}"
        )

    return {
        "schema": "film-room-windows-toolchain-v1",
        "source_revision": revision,
        "source_tree": source_tree,
        "target": TARGET,
        "host": {
            "os": platform.system(),
            "os_version": platform.mac_ver()[0],
            "architecture": platform.machine(),
        },
        "build_contract": {
            "cargo_lock": "required",
            "signing": "disabled",
            "tauri_cli_source": "local package-lock",
            "xwin_major": REQUESTED_XWIN_MAJOR,
            "windows_sdk": REQUESTED_WINDOWS_SDK,
            "xwin_crt": REQUESTED_XWIN_CRT,
            "xwin_cross_compiler": "clang-cl",
            "cargo_xwin_cache": "default macOS cache",
        },
        "versions": {
            "node": command_output("node", "--version", cwd=root),
            "npm": command_output("npm", "--version", cwd=root),
            "tauri_cli": command_output(
                "npx",
                "--no-install",
                "tauri",
                "--version",
                cwd=shell,
            ),
            "rustc": command_output("rustc", "--version", cwd=root),
            "rust_toolchain": command_output(
                "rustup", "show", "active-toolchain", cwd=root
            ),
            "cargo_xwin": cargo_xwin,
            "clang_cl": command_output(
                "/opt/homebrew/opt/llvm/bin/clang-cl",
                "--version",
                cwd=root,
                first_nonempty_line=True,
            ),
            "lld_link": command_output(
                "/opt/homebrew/bin/lld-link",
                "--version",
                cwd=root,
                first_nonempty_line=True,
            ),
            "nsis": command_output(
                "makensis",
                "-VERSION",
                cwd=root,
                first_nonempty_line=True,
            ),
            "seven_zip": command_output(
                "7zz", cwd=root, first_nonempty_line=True
            ),
            "python": command_output(
                "python3",
                "--version",
                cwd=root,
                first_nonempty_line=True,
            ),
        },
        "cargo_xwin_sysroot": {
            "cache_marker_sha256": sha256_file(marker),
            "sdk": tree_evidence(sdk),
            "crt": tree_evidence(crt),
        },
        "execution_evidence": {
            "native_windows": "not_attempted",
            "wine": "not_required_for_installer_build",
        },
    }


def verify_windows_toolchain_manifest(
    path: Path,
    root: Path,
    shell: Path,
    revision: str,
    source_tree: str,
) -> dict[str, Any]:
    recorded = read_json_object(path)
    current = windows_toolchain_document(root, shell, revision, source_tree)
    if recorded != current:
        raise EvidenceError(
            "pre-build Windows toolchain record differs from post-build state"
        )
    return recorded


def parse_sha256_manifest(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise EvidenceError(f"missing SHA-256 manifest: {path}")
    entries: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or not SHA256_RE.fullmatch(parts[0]):
            raise EvidenceError(f"malformed SHA-256 manifest line: {line!r}")
        relative = parts[1].lstrip("* ")
        pure = PurePosixPath(relative)
        if (
            not relative
            or pure.is_absolute()
            or ".." in pure.parts
            or relative in entries
        ):
            raise EvidenceError(
                f"unsafe or duplicate SHA-256 manifest path: {relative!r}"
            )
        entries[relative] = parts[0]
    if not entries:
        raise EvidenceError(f"empty SHA-256 manifest: {path}")
    return entries


def verify_entries(
    entries: dict[str, str], root: Path, *, label: str
) -> tuple[int, int]:
    total = 0
    for relative, expected in entries.items():
        path = root / relative
        if not path.is_file():
            raise EvidenceError(f"{label} missing {relative}")
        actual = sha256_file(path)
        if actual != expected:
            raise EvidenceError(
                f"{label} SHA-256 mismatch for {relative}: "
                f"{actual} != {expected}"
            )
        total += path.stat().st_size
    return len(entries), total


def read_json_object(path: Path) -> dict[str, Any]:
    def reject_duplicate_keys(
        pairs: list[tuple[str, Any]],
    ) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                raise EvidenceError(
                    f"duplicate JSON evidence key {key!r}: {path}"
                )
            value[key] = item
        return value

    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_keys,
        )
    except (OSError, json.JSONDecodeError) as error:
        raise EvidenceError(f"invalid JSON evidence {path}: {error}") from error
    if not isinstance(value, dict):
        raise EvidenceError(f"JSON evidence is not an object: {path}")
    return value


def tracked_input_paths(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--", *TRACKED_INPUT_SPECS],
        cwd=root,
        check=True,
        capture_output=True,
    )
    paths = sorted(
        item.decode("utf-8")
        for item in result.stdout.split(b"\0")
        if item
    )
    missing_specs = [
        spec
        for spec in TRACKED_INPUT_SPECS
        if not any(path == spec or path.startswith(f"{spec}/") for path in paths)
    ]
    if missing_specs:
        raise EvidenceError(
            "release input specs are not tracked: " + ", ".join(missing_specs)
        )
    return paths


def expected_release_input_paths(root: Path, staged: Path) -> list[str]:
    pipeline = sorted(
        f"{PIPELINE_PREFIX}/{relative}"
        for relative in file_inventory(staged)
    )
    return sorted(
        {
            *tracked_input_paths(root),
            *GENERATED_RELEASE_INPUTS,
            *pipeline,
        }
    )


def parse_release_manifest(
    path: Path,
) -> tuple[dict[str, str], dict[str, str]]:
    if not path.is_file():
        raise EvidenceError(f"missing release manifest: {path}")
    metadata: dict[str, str] = {}
    digest_lines: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            key, separator, value = line[2:].partition(": ")
            if not separator or not key or key in metadata:
                raise EvidenceError(
                    f"malformed or duplicate release metadata: {line!r}"
                )
            metadata[key] = value
        elif line:
            digest_lines.append(line)
    entries: dict[str, str] = {}
    for line in digest_lines:
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or not SHA256_RE.fullmatch(parts[0]):
            raise EvidenceError(f"malformed release-manifest line: {line!r}")
        relative = parts[1].lstrip("* ")
        pure = PurePosixPath(relative)
        if (
            not relative
            or pure.is_absolute()
            or ".." in pure.parts
            or relative in entries
        ):
            raise EvidenceError(
                f"unsafe or duplicate release-manifest path: {relative!r}"
            )
        entries[relative] = parts[0]
    if metadata.get("schema") != RELEASE_MANIFEST_SCHEMA:
        raise EvidenceError("release-manifest schema differs")
    if metadata.get("target") != TARGET:
        raise EvidenceError("release-manifest target differs")
    if not SHA256_RE.fullmatch(metadata.get("source_revision", "")):
        # Git SHA-1 is currently expected, but accept SHA-256 repositories too.
        revision = metadata.get("source_revision", "")
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise EvidenceError("release-manifest source revision is invalid")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", metadata.get("source_tree", "")):
        raise EvidenceError("release-manifest source tree is invalid")
    if not entries:
        raise EvidenceError("release manifest has no file entries")
    return metadata, entries


def pe_metadata(path: Path) -> dict[str, int | bool]:
    with path.open("rb") as stream:
        if stream.read(2) != b"MZ":
            raise EvidenceError(f"not an MZ executable: {path}")
        stream.seek(0x3C)
        raw = stream.read(4)
        if len(raw) != 4:
            raise EvidenceError(f"truncated DOS header: {path}")
        pe_offset = struct.unpack("<I", raw)[0]
        stream.seek(pe_offset)
        if stream.read(4) != b"PE\0\0":
            raise EvidenceError(f"missing PE signature: {path}")
        coff = stream.read(20)
        if len(coff) != 20:
            raise EvidenceError(f"truncated COFF header: {path}")
        machine, _, _, _, _, optional_size, _ = struct.unpack(
            "<HHIIIHH", coff
        )
        optional = stream.read(optional_size)
    if len(optional) != optional_size or optional_size < 2:
        raise EvidenceError(f"truncated PE optional header: {path}")
    magic = struct.unpack_from("<H", optional)[0]
    if magic == 0x10B:
        directory_count_offset = 92
        directories_offset = 96
    elif magic == 0x20B:
        directory_count_offset = 108
        directories_offset = 112
    else:
        raise EvidenceError(f"unknown PE optional-header magic {magic:#x}: {path}")
    if len(optional) < directory_count_offset + 4:
        raise EvidenceError(f"PE optional header has no directory count: {path}")
    directory_count = struct.unpack_from("<I", optional, directory_count_offset)[0]
    certificate_offset = certificate_size = 0
    if directory_count > 4:
        security_offset = directories_offset + (4 * 8)
        if len(optional) < security_offset + 8:
            raise EvidenceError(f"truncated PE security directory: {path}")
        certificate_offset, certificate_size = struct.unpack_from(
            "<II", optional, security_offset
        )
    return {
        "machine": machine,
        "optional_magic": magic,
        "certificate_offset": certificate_offset,
        "certificate_size": certificate_size,
        "authenticode_present": bool(certificate_offset or certificate_size),
    }


def verify_system_dll_imports(binary_dir: Path) -> dict[str, list[str]]:
    imports_by_binary: dict[str, list[str]] = {}
    for name in ("ffmpeg.exe", "ffprobe.exe"):
        result = subprocess.run(
            ["x86_64-w64-mingw32-objdump", "-p", str(binary_dir / name)],
            check=True,
            capture_output=True,
            text=True,
        )
        imports = sorted(
            {
                line.split("DLL Name:", 1)[1].strip()
                for line in result.stdout.splitlines()
                if "DLL Name:" in line
            }
        )
        if not imports:
            raise EvidenceError(f"{name} has no readable PE import table")
        unexpected = sorted(
            library
            for library in imports
            if not SYSTEM_DLL_RE.fullmatch(library)
        )
        if unexpected:
            raise EvidenceError(
                f"{name} imports non-system DLLs: {unexpected}"
            )
        imports_by_binary[name] = imports
    return imports_by_binary


def verify_python_runtime(
    manifest_path: Path,
    runtime: Path,
    *,
    downloads: Path | None = None,
) -> dict[str, int | str]:
    entries = parse_sha256_manifest(manifest_path)
    runtime_entries = {
        relative.removeprefix("python-runtime/"): digest
        for relative, digest in entries.items()
        if relative.startswith("python-runtime/")
    }
    expected_downloads = {
        "dl/cpython-windows.tar.gz",
        "dl/requirements.lock.txt",
    }
    if set(entries) != {
        *(f"python-runtime/{relative}" for relative in runtime_entries),
        *expected_downloads,
    }:
        raise EvidenceError(
            "Python vendor manifest contains unexpected or missing paths"
        )
    actual_runtime = file_inventory(runtime)
    if set(runtime_entries) != actual_runtime:
        raise EvidenceError(
            "Python runtime inventory differs; "
            f"missing={sorted(set(runtime_entries) - actual_runtime)[:10]}, "
            f"extra={sorted(actual_runtime - set(runtime_entries))[:10]}"
        )
    count, byte_count = verify_entries(
        runtime_entries, runtime, label="Python runtime"
    )
    python_executable = runtime / "python.exe"
    python_dlls = sorted(runtime.glob("python3*.dll"))
    extensions = sorted(runtime.rglob("*.pyd"))
    if not python_executable.is_file():
        raise EvidenceError("Python runtime has no root python.exe")
    if not python_dlls:
        raise EvidenceError("Python runtime has no root python3*.dll")
    if not extensions:
        raise EvidenceError("Python runtime has no .pyd extension modules")

    native_files = sorted(
        {
            python_executable,
            *runtime.glob("python*.exe"),
            *python_dlls,
            *extensions,
            *runtime.rglob("*.dll"),
        }
    )
    for path in native_files:
        metadata = pe_metadata(path)
        if metadata["machine"] != 0x8664 or metadata["optional_magic"] != 0x20B:
            raise EvidenceError(
                "Python native binary is not PE32+ x86-64: "
                f"{path.relative_to(runtime).as_posix()}"
            )

    non_windows: list[str] = []
    for relative in sorted(actual_runtime):
        path = runtime / relative
        with path.open("rb") as stream:
            magic = stream.read(4)
        if magic in NON_WINDOWS_BINARY_MAGICS:
            non_windows.append(
                f"{relative} ({NON_WINDOWS_BINARY_MAGICS[magic]})"
            )
    if non_windows:
        raise EvidenceError(
            "Python runtime contains non-Windows binary magic: "
            + ", ".join(non_windows[:10])
        )

    site = runtime / "Lib/site-packages"
    infos: dict[str, tuple[str, Path]] = {}
    for directory in site.glob("*.dist-info"):
        name, separator, version = directory.name.removesuffix(
            ".dist-info"
        ).rpartition("-")
        if separator:
            infos[name.lower().replace("-", "_")] = (version, directory)
    mismatched = {
        name: {
            "actual": infos.get(name, ("absent", Path()))[0],
            "expected": expected,
        }
        for name, expected in PYTHON_PACKAGE_VERSIONS.items()
        if infos.get(name, ("", Path()))[0] != expected
    }
    if mismatched:
        raise EvidenceError(
            f"Python dist-info version mismatch or missing: {mismatched}"
        )
    retired = sorted(RETIRED_PYTHON_PACKAGES & infos.keys())
    if retired:
        raise EvidenceError(f"retired Python packages still ship: {retired}")
    weights = sorted(
        path.relative_to(runtime).as_posix() for path in runtime.rglob("*.pt")
    )
    if weights:
        raise EvidenceError(f"YOLO weights still ship: {weights[:5]}")
    for name in sorted(PYTHON_BINARY_PACKAGES):
        wheel = (infos[name][1] / "WHEEL").read_text(encoding="utf-8")
        tags = [
            line.split(":", 1)[1].strip()
            for line in wheel.splitlines()
            if line.startswith("Tag:")
        ]
        if not any("win_amd64" in tag for tag in tags):
            raise EvidenceError(
                f"Python package {name} has no win_amd64 wheel tag: {tags}"
            )
        if any(
            "macosx" in tag or "linux" in tag
            for tag in tags
        ):
            raise EvidenceError(
                f"Python package {name} has a non-Windows wheel tag: {tags}"
            )
    if downloads is not None:
        download_entries = {
            relative.removeprefix("dl/"): entries[relative]
            for relative in expected_downloads
        }
        verify_entries(download_entries, downloads, label="Python input")
    return {
        "file_count": count,
        "byte_count": byte_count,
        "tree_sha256": canonical_entries_sha256(runtime_entries),
        "native_pe_file_count": len(native_files),
        "package_versions": dict(sorted(PYTHON_PACKAGE_VERSIONS.items())),
        "non_windows_binary_magic_files": 0,
    }


def verify_ffmpeg_evidence(
    receipt_path: Path,
    binary_dir: Path,
    source_bundle: Path,
    *,
    expected_recipe: Path | None = None,
) -> dict[str, Any]:
    receipt = read_json_object(receipt_path)
    expected_receipt_keys = {
        "schema",
        "artifact",
        "package_target",
        "sidecar_target",
        "unsigned",
        "versions",
        "build_host",
        "build_tools",
        "binaries",
        "source_manifest_sha256",
        "build_recipe_sha256",
        "verification",
    }
    if set(receipt) != expected_receipt_keys:
        raise EvidenceError("FFmpeg receipt top-level schema differs")
    if receipt.get("schema") != FFMPEG_RECEIPT_SCHEMA:
        raise EvidenceError("FFmpeg receipt schema differs")
    if receipt.get("package_target") != TARGET:
        raise EvidenceError("FFmpeg receipt package target differs")
    if receipt.get("sidecar_target") != FFMPEG_SIDECAR_TARGET:
        raise EvidenceError("FFmpeg receipt sidecar target differs")
    if receipt.get("unsigned") is not True:
        raise EvidenceError("FFmpeg receipt does not record unsigned binaries")
    if receipt.get("artifact") != "film-room windows x64 ffmpeg sidecars":
        raise EvidenceError("FFmpeg receipt artifact label differs")
    versions = receipt.get("versions")
    expected_versions = {
        "ffmpeg": "8.0.1",
        "x264": "b35605ace3ddf7c1a5d67a2eb553f034aef41d55",
        "vidstab": "1.1.1",
        "pkgconf": "2.5.1",
        "zlib": "1.3.1",
    }
    if versions != expected_versions:
        raise EvidenceError("FFmpeg receipt version pins differ")
    build_host = receipt.get("build_host")
    if (
        not isinstance(build_host, dict)
        or set(build_host) != {"os", "architecture"}
        or build_host.get("os") != "Darwin"
        or not isinstance(build_host.get("architecture"), str)
        or not build_host["architecture"]
    ):
        raise EvidenceError("FFmpeg build-host record differs")
    build_tools = receipt.get("build_tools")
    expected_build_tool_keys = {
        "mingw_gcc",
        "cmake",
        "make",
        "nasm",
        "host_python",
    }
    if (
        not isinstance(build_tools, dict)
        or set(build_tools) != expected_build_tool_keys
        or any(
            not isinstance(value, str) or not value
            for value in build_tools.values()
        )
        or FFMPEG_SIDECAR_TARGET not in build_tools["mingw_gcc"]
    ):
        raise EvidenceError("FFmpeg build-tool record differs")

    manifest_path = source_bundle / "SOURCE-MANIFEST.sha256"
    source_entries = parse_sha256_manifest(manifest_path)
    actual_source = file_inventory(source_bundle) - {"SOURCE-MANIFEST.sha256"}
    if set(source_entries) != actual_source:
        raise EvidenceError(
            "FFmpeg source inventory differs; "
            f"missing={sorted(set(source_entries) - actual_source)}, "
            f"extra={sorted(actual_source - set(source_entries))}"
        )
    source_count, source_bytes = verify_entries(
        source_entries, source_bundle, label="FFmpeg source bundle"
    )
    if receipt.get("source_manifest_sha256") != sha256_file(manifest_path):
        raise EvidenceError("FFmpeg receipt source-manifest hash differs")
    if receipt.get("build_recipe_sha256") != sha256_file(
        source_bundle / "BUILD-RECIPE.sh"
    ):
        raise EvidenceError("FFmpeg receipt build-recipe hash differs")
    if expected_recipe is not None and sha256_file(
        source_bundle / "BUILD-RECIPE.sh"
    ) != sha256_file(expected_recipe):
        raise EvidenceError("FFmpeg bundled recipe differs from current builder")

    binaries = receipt.get("binaries")
    if not isinstance(binaries, dict) or set(binaries) != {
        "ffmpeg.exe",
        "ffprobe.exe",
    }:
        raise EvidenceError("FFmpeg receipt binary inventory differs")
    actual_binary_inventory = file_inventory(binary_dir)
    expected_binary_inventory = {
        "BUILD-RECEIPT.json",
        "ffmpeg.exe",
        "ffprobe.exe",
    }
    if actual_binary_inventory != expected_binary_inventory:
        raise EvidenceError(
            "FFmpeg binary inventory differs; "
            f"missing={sorted(expected_binary_inventory - actual_binary_inventory)}, "
            f"extra={sorted(actual_binary_inventory - expected_binary_inventory)}"
        )
    binary_bytes = 0
    for name in ("ffmpeg.exe", "ffprobe.exe"):
        record = binaries.get(name)
        path = binary_dir / name
        if not isinstance(record, dict) or set(record) != {"sha256"}:
            raise EvidenceError(f"FFmpeg receipt binary record differs: {name}")
        expected = record["sha256"]
        if not SHA256_RE.fullmatch(str(expected)) or sha256_file(path) != expected:
            raise EvidenceError(f"FFmpeg receipt binary hash differs: {name}")
        metadata = pe_metadata(path)
        if metadata["machine"] != 0x8664 or metadata["optional_magic"] != 0x20B:
            raise EvidenceError(f"FFmpeg binary is not PE32+ x86-64: {name}")
        if metadata["authenticode_present"]:
            raise EvidenceError(f"FFmpeg binary unexpectedly signed: {name}")
        binary_bytes += path.stat().st_size

    verification = receipt.get("verification")
    if (
        not isinstance(verification, dict)
        or set(verification)
        != {
            "structural",
            "wine_execution",
            "native_windows_execution",
            "detail",
        }
    ):
        raise EvidenceError("FFmpeg verification record is missing")
    if verification.get("structural") != "passed":
        raise EvidenceError("FFmpeg structural verification is not passed")
    if verification.get("native_windows_execution") != "not_attempted":
        raise EvidenceError("FFmpeg receipt overclaims native Windows execution")
    if verification.get("wine_execution") not in {"passed", "not_available"}:
        raise EvidenceError("FFmpeg Wine verification state differs")
    if (
        not isinstance(verification.get("detail"), str)
        or not verification["detail"]
    ):
        raise EvidenceError("FFmpeg verification detail is missing")

    return {
        "binary_byte_count": binary_bytes,
        "source_file_count": source_count,
        "source_byte_count": source_bytes,
        "source_tree_sha256": canonical_entries_sha256(source_entries),
        "verification": verification,
    }
