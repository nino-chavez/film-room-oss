#!/usr/bin/env python3
"""Kernel-backed coordination for generated Windows build evidence.

The lock files remain on disk, but flock ownership is held only by live file
descriptors and therefore cannot become stale after a crash or SIGKILL.
"""

from __future__ import annotations

import fcntl
import os
import sys
from pathlib import Path


SHELL = Path(__file__).resolve().parent.parent
LOCK_ROOT = SHELL / "build/windows-locks"
MODE_ENV = "FILM_ROOM_WINDOWS_LOCK_MODE"
FDS_ENV = "FILM_ROOM_WINDOWS_LOCK_FDS"

SHARED = fcntl.LOCK_SH
EXCLUSIVE = fcntl.LOCK_EX
MODE_LOCKS = {
    "python-build": (("global", SHARED), ("python", EXCLUSIVE)),
    "python-verify": (("global", SHARED), ("python", SHARED)),
    "ffmpeg-build": (("global", SHARED), ("ffmpeg", EXCLUSIVE)),
    "ffmpeg-verify": (("global", SHARED), ("ffmpeg", SHARED)),
    "sidecars-verify": (
        ("global", SHARED),
        ("python", SHARED),
        ("ffmpeg", SHARED),
    ),
    "release": (("global", EXCLUSIVE),),
    "receipt": (("global", EXCLUSIVE),),
}


class LockError(RuntimeError):
    """Raised when a conflicting Windows artifact operation is active."""


def _inherited_lock_is_usable(current: str, requested: str) -> bool:
    if current == requested:
        return True
    if current in {"release", "receipt"}:
        return True
    return (
        (current == "python-build" and requested == "python-verify")
        or (current == "ffmpeg-build" and requested == "ffmpeg-verify")
        or (
            current == "sidecars-verify"
            and requested in {"python-verify", "ffmpeg-verify"}
        )
    )


def _validate_inherited_fds(mode: str) -> list[int]:
    raw = os.environ.get(FDS_ENV, "")
    if not raw:
        raise LockError(f"{MODE_ENV} is set without inherited lock descriptors")
    records = raw.split(",")
    expected_names = [name for name, _ in MODE_LOCKS[mode]]
    actual_names = [
        record.partition(":")[2]
        for record in records
        if record.partition(":")[1]
    ]
    if actual_names != expected_names:
        raise LockError(
            f"inherited descriptor set differs for lock mode {mode!r}"
        )
    descriptors: list[int] = []
    for record in records:
        fd_text, separator, name = record.partition(":")
        if not separator or not fd_text.isdigit() or not name:
            raise LockError(f"malformed inherited lock descriptor: {record!r}")
        fd = int(fd_text)
        try:
            descriptor = os.fstat(fd)
            lock_path = os.stat(LOCK_ROOT / f"{name}.lock")
        except OSError as error:
            raise LockError(
                f"inherited Windows lock descriptor is unavailable: {record}"
            ) from error
        if (descriptor.st_dev, descriptor.st_ino) != (
            lock_path.st_dev,
            lock_path.st_ino,
        ):
            raise LockError(
                f"inherited Windows lock descriptor targets another file: {record}"
            )
        descriptors.append(fd)
    return descriptors


def acquire_or_reuse(mode: str) -> list[int]:
    """Acquire *mode* without waiting, or reuse a compatible inherited lock."""

    if mode not in MODE_LOCKS:
        raise LockError(f"unknown Windows lock mode: {mode}")
    current = os.environ.get(MODE_ENV)
    if current:
        if current not in MODE_LOCKS:
            raise LockError(f"unknown inherited Windows lock mode: {current}")
        descriptors = _validate_inherited_fds(current)
        if not _inherited_lock_is_usable(current, mode):
            raise LockError(
                f"inherited Windows lock {current!r} cannot satisfy {mode!r}"
            )
        return descriptors

    LOCK_ROOT.mkdir(parents=True, exist_ok=True)
    descriptors: list[int] = []
    records: list[str] = []
    try:
        for name, operation in MODE_LOCKS[mode]:
            path = LOCK_ROOT / f"{name}.lock"
            fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
            try:
                fcntl.flock(fd, operation | fcntl.LOCK_NB)
            except BlockingIOError as error:
                os.close(fd)
                raise LockError(
                    f"another Windows artifact operation owns {name}.lock"
                ) from error
            os.set_inheritable(fd, True)
            descriptors.append(fd)
            records.append(f"{fd}:{name}")
    except BaseException:
        for fd in reversed(descriptors):
            os.close(fd)
        raise

    os.environ[MODE_ENV] = mode
    os.environ[FDS_ENV] = ",".join(records)
    return descriptors


def main() -> None:
    if len(sys.argv) < 4 or sys.argv[2] != "--":
        modes = "|".join(sorted(MODE_LOCKS))
        raise SystemExit(
            f"usage: {sys.argv[0]} <{modes}> -- <command> [arguments...]"
        )
    mode = sys.argv[1]
    command = sys.argv[3:]
    try:
        acquire_or_reuse(mode)
    except LockError as error:
        raise SystemExit(f"windows build lock: BLOCKED — {error}") from error
    os.execvpe(command[0], command, os.environ)


if __name__ == "__main__":
    main()
