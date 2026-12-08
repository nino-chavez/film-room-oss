#!/usr/bin/env python3
"""Print a canonical receipt for an already verified, clean-source W2 build."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

from windows_build_lock import LockError, acquire_or_reuse
from windows_w2_evidence import (
    EvidenceError,
    GENERATED_RELEASE_INPUTS,
    PIPELINE_PREFIX,
    RELEASE_MANIFEST_SCHEMA,
    TARGET,
    canonical_entries_sha256,
    file_inventory,
    parse_release_manifest,
    pe_metadata,
    read_json_object,
    sha256_file,
    tracked_input_paths,
    verify_ffmpeg_evidence,
    verify_python_runtime,
    verify_windows_toolchain_manifest,
)


SHELL = Path(__file__).resolve().parent.parent
ROOT = SHELL.parent.parent
STAGED = SHELL / "build/pipeline-release"
RELEASE_MANIFEST = SHELL / "build/RELEASE-BUILD-MANIFEST.sha256"
TOOLCHAIN_MANIFEST = SHELL / "build/WINDOWS-TOOLCHAIN.json"


def run(
    *command: str,
    cwd: Path = ROOT,
    first_nonempty_line: bool = False,
    pass_fds: tuple[int, ...] = (),
) -> str:
    result = subprocess.run(
        list(command),
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        pass_fds=pass_fds,
    )
    value = (result.stdout + result.stderr).strip()
    if first_nonempty_line:
        return next((line.strip() for line in value.splitlines() if line.strip()), "")
    return value


def git_snapshot() -> tuple[str, str, str]:
    return (
        run("git", "status", "--porcelain=v1", "--untracked-files=normal"),
        run("git", "rev-parse", "HEAD"),
        run("git", "rev-parse", "HEAD^{tree}"),
    )


def assert_source_snapshot(revision: str, source_tree: str) -> None:
    dirty, current_revision, current_tree = git_snapshot()
    if dirty or current_revision != revision or current_tree != source_tree:
        raise SystemExit(
            "windows W2 receipt: source changed while evidence was verified"
        )


def assert_portal_candidate_absent(
    installer_name: str,
    installer_sha256: str,
    *,
    root: Path = ROOT,
) -> None:
    """Reject tracked portal source that names this exact W2 candidate."""
    portal_paths = run(
        "git",
        "ls-files",
        "-z",
        "--",
        "apps/portal/src",
        "apps/portal/public",
        cwd=root,
    ).encode("utf-8").split(b"\0")
    portal_needles = (
        installer_name.encode("utf-8"),
        installer_sha256.encode("utf-8"),
    )
    exposed_paths = []
    for raw_relative in portal_paths:
        if not raw_relative:
            continue
        relative = raw_relative.decode("utf-8")
        payload = (root / relative).read_bytes()
        if any(needle in payload for needle in portal_needles):
            exposed_paths.append(relative)
    if exposed_paths:
        raise SystemExit(
            "windows W2 receipt: repository portal source references the W2 "
            f"artifact: {exposed_paths}"
        )


def publish_no_overwrite(path: Path, payload: str) -> None:
    if not path.parent.is_dir():
        raise SystemExit(
            f"windows W2 receipt: output parent is absent: {path.parent}"
        )
    temporary = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise SystemExit(
                f"windows W2 receipt: refusing to overwrite {path}"
            ) from error
        temporary.unlink()
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installer", type=Path)
    parser.add_argument(
        "--receipt-output",
        type=Path,
        help=(
            "atomically publish to an absent path; unlike shell redirection, "
            "the file is created only after the clean-source recheck"
        ),
    )
    args = parser.parse_args()
    installer = args.installer.resolve()
    receipt_output = (
        args.receipt_output.resolve()
        if args.receipt_output is not None
        else None
    )
    if receipt_output is not None and receipt_output.exists():
        raise SystemExit(
            f"windows W2 receipt: refusing to overwrite {receipt_output}"
        )
    try:
        lock_descriptors = acquire_or_reuse("receipt")
    except LockError as error:
        raise SystemExit(f"windows W2 receipt: {error}") from error
    if not installer.is_file():
        raise SystemExit(f"windows W2 receipt: installer is absent: {installer}")

    tauri_config = json.loads(
        (SHELL / "src-tauri/tauri.conf.json").read_text(encoding="utf-8")
    )
    expected_installer = (
        SHELL
        / "src-tauri/target"
        / TARGET
        / "release/bundle/nsis"
        / (
            f"{tauri_config['productName']}_{tauri_config['version']}"
            "_x64-setup.exe"
        )
    ).resolve()
    if installer != expected_installer:
        raise SystemExit(
            "windows W2 receipt: installer path/name differs from the exact "
            f"product contract: {expected_installer}"
        )
    try:
        installer_relative = installer.relative_to(ROOT).as_posix()
    except ValueError as error:
        raise SystemExit("windows W2 receipt: installer is outside the repository") from error

    dirty, revision, source_tree = git_snapshot()
    if dirty:
        raise SystemExit(
            "windows W2 receipt: source is dirty; receipt must name a clean "
            "build revision\n" + dirty
        )
    branch = run("git", "branch", "--show-current")
    metadata, release_entries = parse_release_manifest(RELEASE_MANIFEST)
    if (
        metadata["schema"] != RELEASE_MANIFEST_SCHEMA
        or metadata["source_revision"] != revision
        or metadata["source_tree"] != source_tree
        or metadata["target"] != TARGET
    ):
        raise SystemExit(
            "windows W2 receipt: release manifest is not bound to current HEAD"
        )

    verifier = run(
        sys.executable,
        str(SHELL / "scripts/verify-installer-windows.py"),
        str(installer),
        pass_fds=tuple(lock_descriptors),
    )
    if not verifier.startswith("installer verify: PASS"):
        raise SystemExit("windows W2 receipt: installer verifier did not pass")

    python_result = verify_python_runtime(
        SHELL / "vendor-windows/BUILD-MANIFEST.sha256",
        SHELL / "vendor-windows/python-runtime",
        downloads=SHELL / "vendor-windows/dl",
    )
    ffmpeg_result = verify_ffmpeg_evidence(
        SHELL / "vendor-windows/ffmpeg-bin/BUILD-RECEIPT.json",
        SHELL / "vendor-windows/ffmpeg-bin",
        SHELL / "legal/dist/ffmpeg-source-windows",
        expected_recipe=SHELL / "scripts/build-ffmpeg-windows.sh",
    )

    pipeline_entries = {
        relative.removeprefix(f"{PIPELINE_PREFIX}/"): digest
        for relative, digest in release_entries.items()
        if relative.startswith(f"{PIPELINE_PREFIX}/")
    }
    if set(pipeline_entries) != file_inventory(STAGED):
        raise SystemExit(
            "windows W2 receipt: release manifest pipeline inventory differs"
        )
    tracked = set(tracked_input_paths(ROOT))
    tracked_entries = {
        path: release_entries[path] for path in sorted(tracked)
    }
    generated_entries = {
        path: release_entries[path] for path in GENERATED_RELEASE_INPUTS
    }

    installer_sha256 = sha256_file(installer)
    assert_portal_candidate_absent(installer.name, installer_sha256)

    outer_pe = pe_metadata(installer)
    if outer_pe["authenticode_present"]:
        raise SystemExit("windows W2 receipt: installer is unexpectedly signed")
    file_classification = run("file", "-b", str(installer))
    toolchain = read_json_object(TOOLCHAIN_MANIFEST)

    ffmpeg_receipt_path = (
        SHELL / "vendor-windows/ffmpeg-bin/BUILD-RECEIPT.json"
    )
    source_manifest_path = (
        SHELL / "legal/dist/ffmpeg-source-windows/SOURCE-MANIFEST.sha256"
    )
    vendor_manifest_path = SHELL / "vendor-windows/BUILD-MANIFEST.sha256"
    stable_artifact_hashes = {
        RELEASE_MANIFEST: sha256_file(RELEASE_MANIFEST),
        TOOLCHAIN_MANIFEST: sha256_file(TOOLCHAIN_MANIFEST),
        vendor_manifest_path: sha256_file(vendor_manifest_path),
        ffmpeg_receipt_path: sha256_file(ffmpeg_receipt_path),
        source_manifest_path: sha256_file(source_manifest_path),
    }
    installer_bytes = installer.stat().st_size

    receipt = {
        "schema": "film-room-windows-unsigned-w2-receipt-v1",
        "artifact": "film-room-windows-unsigned-w2",
        "evidence_class": "implementation-and-structural-build-evidence",
        "receipt_created_at_utc": dt.datetime.now(
            dt.timezone.utc
        ).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "source": {
            "revision": revision,
            "tree": source_tree,
            "branch": branch,
            "clean": True,
        },
        "target": {
            "triple": TARGET,
            "os": "windows",
            "architecture": "x86_64",
            "installer_format": "nsis",
            "product_name": tauri_config["productName"],
            "product_version": tauri_config["version"],
            "unsigned": True,
        },
        "toolchain": {
            "manifest_path": TOOLCHAIN_MANIFEST.relative_to(ROOT).as_posix(),
            "manifest_sha256": stable_artifact_hashes[TOOLCHAIN_MANIFEST],
            "record": toolchain,
        },
        "inputs": {
            "release_manifest_schema": metadata["schema"],
            "release_manifest_sha256": stable_artifact_hashes[
                RELEASE_MANIFEST
            ],
            "tracked": tracked_entries,
            "generated": generated_entries,
        },
        "generated_artifacts": {
            "python_runtime": python_result,
            "vendor_manifest": {
                "path": vendor_manifest_path.relative_to(ROOT).as_posix(),
                "sha256": stable_artifact_hashes[vendor_manifest_path],
            },
            "ffmpeg_receipt": {
                "path": ffmpeg_receipt_path.relative_to(ROOT).as_posix(),
                "sha256": stable_artifact_hashes[ffmpeg_receipt_path],
            },
            "ffmpeg_source_manifest": {
                "path": source_manifest_path.relative_to(ROOT).as_posix(),
                "sha256": stable_artifact_hashes[source_manifest_path],
                "tree_sha256": ffmpeg_result["source_tree_sha256"],
            },
            "staged_pipeline": {
                "file_count": len(pipeline_entries),
                "tree_sha256": canonical_entries_sha256(pipeline_entries),
            },
            "installer": {
                "path": installer_relative,
                "bytes": installer_bytes,
                "sha256": installer_sha256,
                "file_classification": file_classification,
                "authenticode_certificate_table": False,
            },
        },
        "verification": {
            "python_runtime": (
                "full packaged inventory and bytes matched the generated "
                "vendor manifest; imports not attempted"
            ),
            "ffmpeg": ffmpeg_result["verification"],
            "installer_verifier": verifier,
            "pipeline_paths_and_bytes_match": True,
            "forbidden_path_and_text_gates": "passed",
            "required_sidecars_and_legal_evidence": "present_and_hash_valid",
            "native_windows_execution": "not_attempted",
        },
        "claims": {
            "exact_installer_matches_macos_cross_build_contract": True,
            "structural_verification_passed": True,
            "unsigned": True,
            "distribution_action_performed": False,
            "external_distribution_state": "not_verified",
            "repository_portal_exact_filename_or_sha256_reference_absent": True,
            "native_windows_execution": False,
            "windows_supported": False,
            "beta_ready": False,
            "release_ready": False,
        },
        "open_gates": [
            "native Windows install and launch",
            "Windows Python imports",
            "Windows FFmpeg filters, libx264, and smoke render",
            "folder picker and process-tree behavior",
            "Ingest, Review, Deliver, and Handoff workflow encounters",
            "interruption, recovery, uninstall, and performance",
            "supported-window, accessibility, and native-feel encounters",
            "detection-hint disposition and Windows-native model recovery",
            "Authenticode signing and SmartScreen behavior",
            "upload, public readback, distribution, and beta compatibility",
        ],
        "build_scope_attestation": {
            "basis": (
                "bounded W2 commands and declared build-input contract; "
                "not a machine-wide access audit"
            ),
            "inputs": "repository source plus generated pinned public inputs",
            "private_footage_used_by_this_workflow": False,
            "human_annotations_used_by_this_workflow": False,
            "locked_test_opened_by_this_workflow": False,
            "production_analysis_mutated_by_this_workflow": False,
        },
    }

    # Re-evaluate the mutable toolchain cache last, then prove the clean source,
    # exact installer, and evidence-manifest identities did not change while
    # the receipt was assembled. The exclusive global lock prevents the
    # repository's sidecar/release writers from racing these checks.
    latest_toolchain = verify_windows_toolchain_manifest(
        TOOLCHAIN_MANIFEST,
        ROOT,
        SHELL,
        revision,
        source_tree,
    )
    if latest_toolchain != toolchain:
        raise SystemExit(
            "windows W2 receipt: toolchain record changed during verification"
        )
    assert_source_snapshot(revision, source_tree)
    latest_metadata, latest_entries = parse_release_manifest(RELEASE_MANIFEST)
    if latest_metadata != metadata or latest_entries != release_entries:
        raise SystemExit(
            "windows W2 receipt: release manifest changed during verification"
        )
    for path, expected_sha256 in stable_artifact_hashes.items():
        if sha256_file(path) != expected_sha256:
            raise SystemExit(
                f"windows W2 receipt: evidence changed during verification: "
                f"{path}"
            )
    if (
        installer.stat().st_size != installer_bytes
        or sha256_file(installer) != installer_sha256
    ):
        raise SystemExit(
            "windows W2 receipt: installer changed during verification"
        )
    assert_source_snapshot(revision, source_tree)

    payload = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    if receipt_output is None:
        print(payload, end="")
    else:
        publish_no_overwrite(receipt_output, payload)
        print(f"windows W2 receipt: wrote {receipt_output}")


if __name__ == "__main__":
    try:
        main()
    except (
        EvidenceError,
        LockError,
        OSError,
        subprocess.CalledProcessError,
    ) as error:
        raise SystemExit(f"windows W2 receipt: BLOCKED — {error}") from error
