#!/usr/bin/env python3
"""Re-verify generated Windows sidecars without executing Windows code."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from windows_build_lock import LockError, acquire_or_reuse
from windows_w2_evidence import (
    EvidenceError,
    verify_ffmpeg_evidence,
    verify_python_runtime,
    verify_system_dll_imports,
)


SHELL = Path(__file__).resolve().parent.parent
def fail(message: str) -> None:
    raise SystemExit("windows sidecar verify: BLOCKED — " + message)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--python-only", action="store_true")
    group.add_argument("--ffmpeg-only", action="store_true")
    args = parser.parse_args()

    try:
        if args.python_only:
            lock_mode = "python-verify"
        elif args.ffmpeg_only:
            lock_mode = "ffmpeg-verify"
        else:
            lock_mode = "sidecars-verify"
        lock_descriptors = acquire_or_reuse(lock_mode)
        if not args.ffmpeg_only:
            python_result = verify_python_runtime(
                SHELL / "vendor-windows/BUILD-MANIFEST.sha256",
                SHELL / "vendor-windows/python-runtime",
                downloads=SHELL / "vendor-windows/dl",
            )
            print(
                "windows sidecar verify: Python PASS — "
                f"{python_result['file_count']} files, "
                f"tree {python_result['tree_sha256']}, retired vision packages "
                "and YOLO weights absent"
            )
        if not args.python_only:
            binary_dir = SHELL / "vendor-windows/ffmpeg-bin"
            ffmpeg_result = verify_ffmpeg_evidence(
                binary_dir / "BUILD-RECEIPT.json",
                binary_dir,
                SHELL / "legal/dist/ffmpeg-source-windows",
                expected_recipe=SHELL / "scripts/build-ffmpeg-windows.sh",
            )
            verify_system_dll_imports(binary_dir)
            print(
                "windows sidecar verify: FFmpeg PASS — receipt hashes, "
                f"{ffmpeg_result['source_file_count']} source files, "
                "PE32+ x86-64, unsigned, system-DLL-only imports"
            )
    except (
        EvidenceError,
        LockError,
        OSError,
        subprocess.CalledProcessError,
    ) as error:
        fail(str(error))
    finally:
        # Raw descriptors stay open until process exit; keep an explicit
        # reference so the lock lifetime is obvious.
        _ = locals().get("lock_descriptors")

    print(
        "windows sidecar verify: native imports, capabilities, and render "
        "remain open"
    )


if __name__ == "__main__":
    main()
