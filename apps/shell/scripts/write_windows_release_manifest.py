#!/usr/bin/env python3
"""Atomically write the declared-input manifest for a clean Windows W2 build."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from windows_build_lock import LockError, acquire_or_reuse
from windows_w2_evidence import (
    EvidenceError,
    RELEASE_MANIFEST_SCHEMA,
    TARGET,
    expected_release_input_paths,
    sha256_file,
    windows_toolchain_document,
)


SHELL = Path(__file__).resolve().parent.parent
ROOT = SHELL.parent.parent
STAGED = SHELL / "build/pipeline-release"
DEFAULT_OUTPUT = SHELL / "build/RELEASE-BUILD-MANIFEST.sha256"
TOOLCHAIN_OUTPUT = SHELL / "build/WINDOWS-TOOLCHAIN.json"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def assert_source_snapshot(revision: str, source_tree: str) -> None:
    dirty = git("status", "--porcelain=v1", "--untracked-files=normal")
    if (
        dirty
        or git("rev-parse", "HEAD") != revision
        or git("rev-parse", "HEAD^{tree}") != source_tree
    ):
        raise SystemExit(
            "windows release manifest: source changed while evidence was "
            "being hashed"
        )


def atomic_write(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def write_toolchain_manifest(revision: str, source_tree: str) -> None:
    try:
        document = windows_toolchain_document(
            ROOT, SHELL, revision, source_tree
        )
    except (EvidenceError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(
            f"windows toolchain manifest: {error}"
        ) from error
    assert_source_snapshot(revision, source_tree)
    atomic_write(
        TOOLCHAIN_OUTPUT,
        json.dumps(document, indent=2, sort_keys=True) + "\n",
    )
    print(
        "windows toolchain manifest: PASS — Apple silicon, "
        f"SDK {document['build_contract']['windows_sdk']}, "
        f"SHA-256 {sha256_file(TOOLCHAIN_OUTPUT)}"
    )


def main() -> None:
    try:
        lock_descriptors = acquire_or_reuse("release")
    except LockError as error:
        raise SystemExit(
            f"windows release manifest: lock unavailable: {error}"
        ) from error
    # Keep the raw file descriptors referenced until publication completes.
    output = (
        Path(sys.argv[1]).resolve()
        if len(sys.argv) == 2
        else DEFAULT_OUTPUT
    )
    if len(sys.argv) > 2:
        raise SystemExit(f"usage: {sys.argv[0]} [output]")
    if not STAGED.is_dir():
        raise SystemExit("windows release manifest: staged pipeline is absent")
    dirty = git("status", "--porcelain=v1", "--untracked-files=normal")
    if dirty:
        raise SystemExit(
            "windows release manifest: tracked/untracked source is dirty; "
            "commit or remove it before binding a build\n" + dirty
        )
    revision = git("rev-parse", "HEAD")
    source_tree = git("rev-parse", "HEAD^{tree}")
    write_toolchain_manifest(revision, source_tree)
    paths = expected_release_input_paths(ROOT, STAGED)
    lines = [
        f"# schema: {RELEASE_MANIFEST_SCHEMA}",
        f"# source_revision: {revision}",
        f"# source_tree: {source_tree}",
        f"# target: {TARGET}",
    ]
    for relative in paths:
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(
                f"windows release manifest: missing build input {relative}"
            )
        lines.append(f"{sha256_file(path)}  {relative}")
    payload = "\n".join(lines) + "\n"

    assert_source_snapshot(revision, source_tree)
    atomic_write(output, payload)
    print(
        "windows release manifest: PASS — "
        f"{len(paths)} inputs at clean revision {revision}"
    )


if __name__ == "__main__":
    main()
