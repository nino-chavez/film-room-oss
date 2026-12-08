#!/usr/bin/env python3
"""Copy one selected footage batch, verify it, then optionally analyze it.

The copy contract is intentionally stricter than the archive-copy utility:

- the operator-selected source is never changed;
- every promoted destination file is SHA-256 verified;
- partial files use a dot-prefixed temporary name and are never trusted;
- reruns verify and skip completed files, so interruption is resumable; and
- analysis begins only after every selected original is verified.

The job runner supervises this process and records its stdout. Lines beginning
with ``[n/total]`` are a progress contract with ``jobs.py``.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from filmroom import DEFAULT_RAW_GLOBS, matching_raws


PIPELINE = Path(__file__).resolve().parent
CHUNK_SIZE = 8 * 1024 * 1024


class CopyVerifyError(RuntimeError):
    """A recoverable copy or verification refusal."""


def safe_component(value: str, fallback: str) -> str:
    """Return a human-readable single path component."""
    cleaned = re.sub(r"[\x00-\x1f/\\:]+", "-", value.strip()).strip(" .")
    if cleaned in {"", ".", ".."}:
        cleaned = fallback
    return cleaned[:160]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def _inside(candidate: Path, parent: Path) -> bool:
    try:
        candidate.relative_to(parent)
        return True
    except ValueError:
        return False


def destination_for(source: Path, destination_root: Path, event: str) -> Path:
    source = source.expanduser().resolve()
    destination_root = destination_root.expanduser().resolve()
    destination = (
        destination_root
        / safe_component(event, "Untitled event")
        / safe_component(source.name, "Footage batch")
    )
    resolved_destination = destination.resolve()
    if resolved_destination == source or _inside(resolved_destination, source):
        raise CopyVerifyError(
            "verified-originals destination cannot be the selected source or "
            "a folder inside it"
        )
    return destination


def _available_space(path: Path) -> int:
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return shutil.disk_usage(probe).free


def copy_and_verify(
    source: Path,
    destination_root: Path,
    event: str,
    raw_globs: list[str],
    *,
    exact_destination: Path | None = None,
) -> Path:
    source = source.expanduser().resolve()
    raws = matching_raws(source, raw_globs)
    if not raws:
        raise CopyVerifyError(
            f"no footage matching {'/'.join(raw_globs)} in {source}"
        )

    destination = (
        exact_destination.expanduser().resolve()
        if exact_destination is not None
        else destination_for(source, destination_root, event)
    )
    if destination == source or _inside(destination, source):
        raise CopyVerifyError(
            "verified-originals destination cannot be the selected source or "
            "a folder inside it"
        )
    required = sum(
        original.stat().st_size
        for original in raws
        if not (destination / original.name).is_file()
        or (destination / original.name).stat().st_size != original.stat().st_size
    )
    if _available_space(destination) < required:
        raise CopyVerifyError(
            f"not enough free space to copy {required} bytes into "
            f"{destination_root.expanduser()}"
        )
    destination.mkdir(parents=True, exist_ok=True)
    print(f"COPY_DESTINATION {destination}", flush=True)

    for index, original in enumerate(raws, 1):
        target = destination / original.name
        temporary = destination / f".{original.name}.filmroom-copying"
        temporary.unlink(missing_ok=True)

        if target.is_file() and target.stat().st_size == original.stat().st_size:
            if sha256(original) == sha256(target):
                print(
                    f"[{index}/{len(raws)}] verified existing {original.name}",
                    flush=True,
                )
                continue

        try:
            with original.open("rb") as reader, temporary.open("wb") as writer:
                while block := reader.read(CHUNK_SIZE):
                    writer.write(block)
                writer.flush()
                os.fsync(writer.fileno())
            shutil.copystat(original, temporary, follow_symlinks=True)
            source_hash = sha256(original)
            copied_hash = sha256(temporary)
            if source_hash != copied_hash:
                raise CopyVerifyError(
                    f"verification failed for {original.name}; verified files "
                    "from this batch are preserved"
                )
            os.replace(temporary, target)
            print(
                f"[{index}/{len(raws)}] copied and verified {original.name}",
                flush=True,
            )
        finally:
            temporary.unlink(missing_ok=True)

    print(
        f"COPY_COMPLETE {len(raws)} files verified in {destination}",
        flush=True,
    )
    return destination


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True, type=Path)
    parser.add_argument("--dest-root", required=True, type=Path)
    parser.add_argument("--dest", type=Path,
                        help="exact batch destination allocated by the job runner")
    parser.add_argument("--event", required=True)
    parser.add_argument("--shot-date", default="")
    parser.add_argument("--venue", default="")
    parser.add_argument("--raw-glob", action="append", dest="raw_globs")
    parser.add_argument("--analyze", action="store_true")
    args = parser.parse_args()
    raw_globs = args.raw_globs or list(DEFAULT_RAW_GLOBS)

    print("== Copy & verify", flush=True)
    try:
        destination = copy_and_verify(
            args.src, args.dest_root, args.event, raw_globs,
            exact_destination=args.dest,
        )
    except (CopyVerifyError, OSError, ValueError) as error:
        sys.exit(str(error))

    if not args.analyze:
        return
    command = [
        sys.executable,
        str(PIPELINE / "analyze.py"),
        str(destination),
        args.event,
        args.shot_date,
        args.venue,
        *raw_globs,
    ]
    raise SystemExit(subprocess.run(command).returncode)


if __name__ == "__main__":
    main()
