#!/usr/bin/env python3
"""Verify exact public checkpoint bytes without loading model code or pickle."""

from __future__ import annotations

import argparse
import errno
import hashlib
import io
import json
import os
import secrets
import stat
import zipfile
from pathlib import Path, PurePosixPath

from annotation_server import within
from prepare_annotation_pilot import require_ignored_output


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = (
    ROOT / "research" / "vision-models" / "checkpoint-assets-v2.json"
)
DEFAULT_MANIFEST_SHA256 = (
    "b00d809460ec0d0eb8aaab052a622999f47480323828c9b9cad046a6e4f4ee81"
)
MANIFEST_KEYS = {
    "schema_version",
    "evidence_kind",
    "recorded_at",
    "product_revision",
    "inspection_policy",
    "assets",
    "github_asset_digest_count",
    "checkpoint_acceptance_count",
    "eligible_candidate_count",
    "production_cutover_eligible",
}
ASSET_KEYS = {
    "id",
    "candidate_id",
    "file_name",
    "official_repository",
    "release_tag",
    "release_tag_commit",
    "release_tag_commit_github_verified",
    "release_published_at",
    "release_asset_id",
    "release_asset_created_at",
    "release_asset_updated_at",
    "download_url",
    "bytes",
    "sha256",
    "github_asset_digest",
    "repository_tag_license",
    "asset_license_status",
    "claimed_training_datasets",
    "accepted",
}


def require_hash(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be a lowercase SHA-256")
    return value


def require_git_revision(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 40
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be a full lowercase Git revision")
    return value


def require_string(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value


def read_regular_file(
    path: Path,
    name: str,
    *,
    dir_fd: int | None = None,
) -> bytes:
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(
            path if dir_fd is None else path.name,
            flags,
            dir_fd=dir_fd,
        )
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.ENOENT, errno.ENOTDIR):
            raise ValueError(f"{name} must be a regular file") from error
        raise
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"{name} must be a regular file")
        chunks = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
        if (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
            before.st_ctime_ns,
        ) != (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
            after.st_ctime_ns,
        ):
            raise ValueError(f"{name} changed during inspection")
        data = b"".join(chunks)
        if len(data) != before.st_size:
            raise ValueError(f"{name} changed during inspection")
        return data
    finally:
        os.close(descriptor)


def load_json_bytes(data: bytes, name: str) -> object:
    try:
        return json.loads(data.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"{name} must be valid UTF-8 JSON") from error


def validate_manifest(data: bytes) -> dict:
    manifest = load_json_bytes(data, "checkpoint asset manifest")
    if (
        not isinstance(manifest, dict)
        or set(manifest) != MANIFEST_KEYS
        or manifest.get("schema_version") != 1
        or manifest.get("evidence_kind")
        != "mechanical-public-release-asset-inspection-not-license-approval"
        or manifest.get("github_asset_digest_count") != 0
        or manifest.get("checkpoint_acceptance_count") != 0
        or manifest.get("eligible_candidate_count") != 0
        or manifest.get("production_cutover_eligible") is not False
        or not isinstance(manifest.get("inspection_policy"), dict)
        or manifest["inspection_policy"].get("archive_metadata_only") is not True
        or manifest["inspection_policy"].get(
            "pickle_or_framework_load_performed"
        )
        is not False
        or manifest["inspection_policy"].get("checkpoint_accepted") is not False
        or not isinstance(manifest.get("assets"), list)
        or not manifest["assets"]
    ):
        raise ValueError("checkpoint asset manifest boundary is invalid")
    require_git_revision(manifest.get("product_revision"), "product revision")
    ids = set()
    file_names = set()
    for asset in manifest["assets"]:
        if not isinstance(asset, dict) or set(asset) != ASSET_KEYS:
            raise ValueError("checkpoint asset fields are invalid")
        asset_id = require_string(asset.get("id"), "asset id")
        file_name = require_string(asset.get("file_name"), "asset file name")
        if (
            asset_id in ids
            or file_name in file_names
            or Path(file_name).name != file_name
            or not file_name.endswith(".pth")
            or asset.get("accepted") is not False
            or asset.get("github_asset_digest") is not None
            or type(asset.get("bytes")) is not int
            or asset["bytes"] < 1
            or type(asset.get("release_asset_id")) is not int
            or asset["release_asset_id"] < 1
            or asset.get("release_tag_commit_github_verified") is not True
            or not isinstance(asset.get("claimed_training_datasets"), list)
            or len(asset["claimed_training_datasets"])
            != len(set(asset["claimed_training_datasets"]))
        ):
            raise ValueError("checkpoint asset identity or state is invalid")
        require_git_revision(
            asset.get("release_tag_commit"),
            "release tag commit",
        )
        require_hash(asset.get("sha256"), "checkpoint asset sha256")
        require_string(asset.get("official_repository"), "official repository")
        require_string(asset.get("release_tag"), "release tag")
        require_string(asset.get("asset_license_status"), "asset license status")
        if not asset.get("download_url", "").startswith("https://github.com/"):
            raise ValueError("checkpoint asset URL must use official GitHub HTTPS")
        license_record = asset.get("repository_tag_license")
        if (
            not isinstance(license_record, dict)
            or set(license_record)
            != {"spdx_claim", "git_blob_sha1", "sha256"}
            or license_record.get("spdx_claim") != "Apache-2.0"
            or not isinstance(license_record.get("git_blob_sha1"), str)
            or len(license_record["git_blob_sha1"]) != 40
            or any(
                character not in "0123456789abcdef"
                for character in license_record["git_blob_sha1"]
            )
        ):
            raise ValueError("repository tag license record is invalid")
        require_hash(license_record.get("sha256"), "license sha256")
        ids.add(asset_id)
        file_names.add(file_name)
    return manifest


def inspect_zip_metadata(data: bytes, file_name: str, expected_bytes: int) -> dict:
    buffer = io.BytesIO(data)
    if not zipfile.is_zipfile(buffer):
        raise ValueError(
            f"checkpoint is not a ZIP-based PyTorch container: {file_name}"
        )
    buffer.seek(0)
    with zipfile.ZipFile(buffer, "r") as archive:
        entries = archive.infolist()
        if not entries or len(entries) > 10000:
            raise ValueError(f"checkpoint ZIP entry count is unsafe: {file_name}")
        names = [entry.filename for entry in entries]
        if len(names) != len(set(names)):
            raise ValueError(f"checkpoint ZIP has duplicate paths: {file_name}")
        total_uncompressed_bytes = 0
        pickle_payload_paths = []
        for entry in entries:
            member = PurePosixPath(entry.filename)
            mode = (entry.external_attr >> 16) & 0xFFFF
            if (
                member.is_absolute()
                or ".." in member.parts
                or entry.flag_bits & 0x1
                or stat.S_ISLNK(mode)
            ):
                raise ValueError(f"checkpoint ZIP entry is unsafe: {file_name}")
            total_uncompressed_bytes += entry.file_size
            if entry.filename.endswith("/data.pkl"):
                pickle_payload_paths.append(entry.filename)
        if (
            not pickle_payload_paths
            or total_uncompressed_bytes > expected_bytes * 2
        ):
            raise ValueError(f"checkpoint ZIP layout is invalid: {file_name}")
    return {
        "zip_entry_count": len(entries),
        "zip_uncompressed_bytes": total_uncompressed_bytes,
        "pickle_payload_paths": sorted(pickle_payload_paths),
        "archive_metadata_only": True,
        "pickle_or_framework_load_performed": False,
    }


def verify_assets(
    asset_root: Path,
    output_root: Path,
    manifest_path: Path = DEFAULT_MANIFEST,
    expected_manifest_sha256: str | None = None,
) -> dict:
    if asset_root.is_symlink() or output_root.is_symlink():
        raise ValueError("checkpoint asset and receipt roots may not be symlinks")
    asset_root = asset_root.resolve()
    output_root = output_root.resolve()
    if (
        not asset_root.is_dir()
        or within(asset_root, output_root)
        or within(output_root, asset_root)
    ):
        raise ValueError("checkpoint asset and receipt roots must be separate")
    require_ignored_output(asset_root)
    require_ignored_output(output_root)
    if output_root.exists():
        raise ValueError("checkpoint inspection output root must not exist")

    manifest_bytes = read_regular_file(manifest_path, "checkpoint asset manifest")
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    if expected_manifest_sha256 is None:
        expected_manifest_sha256 = DEFAULT_MANIFEST_SHA256
    require_hash(expected_manifest_sha256, "expected manifest sha256")
    if manifest_sha256 != expected_manifest_sha256:
        raise ValueError("checkpoint asset manifest does not match expected digest")
    canonical_manifest_bound = (
        manifest_path.resolve() == DEFAULT_MANIFEST.resolve()
        and expected_manifest_sha256 == DEFAULT_MANIFEST_SHA256
    )
    manifest = validate_manifest(manifest_bytes)

    directory_flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        directory_flags |= os.O_DIRECTORY
    if hasattr(os, "O_CLOEXEC"):
        directory_flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        directory_flags |= os.O_NOFOLLOW
    asset_root_fd = os.open(asset_root, directory_flags)
    try:
        inspected = []
        for asset in manifest["assets"]:
            data = read_regular_file(
                Path(asset["file_name"]),
                f"checkpoint asset {asset['id']}",
                dir_fd=asset_root_fd,
            )
            if (
                len(data) != asset["bytes"]
                or hashlib.sha256(data).hexdigest() != asset["sha256"]
            ):
                raise ValueError(
                    f"checkpoint asset bytes do not match manifest: {asset['id']}"
                )
            inspected.append(
                {
                    "id": asset["id"],
                    "candidate_id": asset["candidate_id"],
                    "file_name": asset["file_name"],
                    "bytes": asset["bytes"],
                    "sha256": asset["sha256"],
                    **inspect_zip_metadata(
                        data,
                        asset["file_name"],
                        asset["bytes"],
                    ),
                    "checkpoint_accepted": False,
                }
            )
    finally:
        os.close(asset_root_fd)
    receipt = {
        "schema_version": 1,
        "evidence_kind": (
            "local-checkpoint-byte-and-archive-metadata-verification"
            if canonical_manifest_bound
            else "synthetic-checkpoint-inspection-mechanism-test"
        ),
        "manifest_sha256": manifest_sha256,
        "expected_manifest_sha256": expected_manifest_sha256,
        "canonical_manifest_bound": canonical_manifest_bound,
        "assets": inspected,
        "asset_count": len(inspected),
        "checkpoint_acceptance_count": 0,
        "checkpoint_code_executed": False,
        "model_training_performed": False,
        "eligible_candidate_count": 0,
        "production_cutover_eligible": False,
    }
    output_parent = output_root.parent
    if not output_parent.is_dir() or output_parent.is_symlink():
        raise ValueError("checkpoint inspection output parent must be a regular directory")
    output_parent_fd = os.open(output_parent, directory_flags)
    output_root_fd = None
    temporary_name = None
    try:
        os.mkdir(output_root.name, mode=0o700, dir_fd=output_parent_fd)
        output_root_fd = os.open(
            output_root.name,
            directory_flags,
            dir_fd=output_parent_fd,
        )
        final_name = "CHECKPOINT-INSPECTION.json"
        try:
            os.stat(final_name, dir_fd=output_root_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise ValueError("checkpoint inspection receipt already exists")
        temporary_name = f".checkpoint-inspection-{secrets.token_hex(12)}.tmp"
        file_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_CLOEXEC"):
            file_flags |= os.O_CLOEXEC
        if hasattr(os, "O_NOFOLLOW"):
            file_flags |= os.O_NOFOLLOW
        receipt_fd = os.open(
            temporary_name,
            file_flags,
            0o600,
            dir_fd=output_root_fd,
        )
        try:
            payload = (
                json.dumps(receipt, indent=2, sort_keys=True) + "\n"
            ).encode("utf-8")
            view = memoryview(payload)
            while view:
                written = os.write(receipt_fd, view)
                view = view[written:]
            os.fsync(receipt_fd)
        finally:
            os.close(receipt_fd)
        os.link(
            temporary_name,
            final_name,
            src_dir_fd=output_root_fd,
            dst_dir_fd=output_root_fd,
            follow_symlinks=False,
        )
        os.unlink(temporary_name, dir_fd=output_root_fd)
        temporary_name = None
        os.fsync(output_root_fd)
    except FileExistsError as error:
        raise ValueError("checkpoint inspection output root must not exist") from error
    finally:
        if output_root_fd is not None:
            if temporary_name is not None:
                try:
                    os.unlink(temporary_name, dir_fd=output_root_fd)
                except FileNotFoundError:
                    pass
            os.close(output_root_fd)
        os.close(output_parent_fd)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            verify_assets(
                args.asset_root,
                args.output_root,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
