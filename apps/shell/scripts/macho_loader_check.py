#!/usr/bin/env python3
"""Ask the host's dyld validator whether every Mach-O file in a bundle loads.

macOS 27's dyld refuses an image built against SDK 27 or later when its LINKEDIT
string pool is not 8-byte aligned, and Rust before 1.98.0 writes such images when
it strips them (Decision 0072). Signing, notarization, and Gatekeeper do not
check this, so an app that cannot launch would otherwise pass every other gate.

`dyld_info` applies dyld's own validation and exits non-zero on a rejection. It
enforces exactly what the host's dyld enforces: on a host older than macOS 27 it
cannot see the alignment rule, so a pass there proves less.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

MACHO_MAGICS = {
    b"\xcf\xfa\xed\xfe",  # 64-bit
    b"\xce\xfa\xed\xfe",  # 32-bit
    b"\xca\xfe\xba\xbe",  # universal
    b"\xbe\xba\xfe\xca",  # universal, byte-swapped
}


def macho_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as handle:
            if handle.read(4) in MACHO_MAGICS:
                found.append(path)
    return found


def loader_rejections(root: Path) -> tuple[int, list[str]]:
    """Return how many Mach-O files were checked and each one dyld rejects."""
    files = macho_files(root)
    rejections: list[str] = []
    for path in files:
        try:
            result = subprocess.run(
                ["dyld_info", "-segments", str(path)],
                capture_output=True,
                text=True,
            )
        except FileNotFoundError as error:
            raise SystemExit(
                "loader check: dyld_info is unavailable, so nothing proves the "
                "bundle loads"
            ) from error
        if result.returncode != 0:
            lines = (result.stdout + result.stderr).strip().splitlines()
            reason = lines[-1].strip() if lines else f"exit {result.returncode}"
            rejections.append(f"{path.relative_to(root)}: {reason}")
    return len(files), rejections
