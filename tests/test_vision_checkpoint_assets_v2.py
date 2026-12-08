#!/usr/bin/env python3
"""Synthetic-only mechanism tests for checkpoint byte inspection."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import verify_checkpoint_assets_v2 as verifier  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def write_checkpoint(path: Path, *, unsafe: bool = False) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr(
            "../escape" if unsafe else "archive/data.pkl",
            b"synthetic pickle payload that is never loaded",
        )
        archive.writestr("archive/data/0", b"synthetic tensor bytes")
        archive.writestr("archive/version", b"3\n")


def asset_record(path: Path, number: int) -> dict:
    return {
        "id": f"synthetic-checkpoint-{number}",
        "candidate_id": f"synthetic-candidate-{number}",
        "file_name": path.name,
        "official_repository": "synthetic/mechanism-test",
        "release_tag": "synthetic-v1",
        "release_tag_commit": f"{number:x}" * 40,
        "release_tag_commit_github_verified": True,
        "release_published_at": "2026-07-25T00:00:00Z",
        "release_asset_id": number,
        "release_asset_created_at": "2026-07-25T00:00:00Z",
        "release_asset_updated_at": "2026-07-25T00:00:00Z",
        "download_url": (
            "https://github.com/synthetic/mechanism-test/releases/"
            f"download/v1/{path.name}"
        ),
        "bytes": path.stat().st_size,
        "sha256": fixture.sha256(path),
        "github_asset_digest": None,
        "repository_tag_license": {
            "spdx_claim": "Apache-2.0",
            "git_blob_sha1": f"{number + 1:x}" * 40,
            "sha256": f"{number + 2:x}" * 64,
        },
        "asset_license_status": "synthetic-test-no-license-conclusion",
        "claimed_training_datasets": [],
        "accepted": False,
    }


def build_manifest(assets: list[dict]) -> dict:
    return {
        "schema_version": 1,
        "evidence_kind": (
            "mechanical-public-release-asset-inspection-not-license-approval"
        ),
        "recorded_at": "2026-07-25",
        "product_revision": "4d7a082331a0686c5b685716dcd936b140594729",
        "inspection_policy": {
            "download_location": "synthetic local fixture",
            "archive_metadata_only": True,
            "pickle_or_framework_load_performed": False,
            "checkpoint_accepted": False,
            "license_conclusion": "synthetic-test-only",
        },
        "assets": assets,
        "github_asset_digest_count": 0,
        "checkpoint_acceptance_count": 0,
        "eligible_candidate_count": 0,
        "production_cutover_eligible": False,
    }


def verify_assets(
    asset_root: Path,
    output_root: Path,
    manifest_path: Path,
) -> dict:
    return verifier.verify_assets(
        asset_root,
        output_root,
        manifest_path,
        expected_manifest_sha256=fixture.sha256(manifest_path),
    )


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        assets_root = root / "assets"
        assets_root.mkdir()
        first = assets_root / "first.pth"
        second = assets_root / "second.pth"
        write_checkpoint(first)
        write_checkpoint(second)
        manifest_path = root / "manifest.json"
        fixture.write_json(
            manifest_path,
            build_manifest(
                [
                    asset_record(first, 1),
                    asset_record(second, 2),
                ]
            ),
        )

        expect_error(
            lambda: verify_assets(
                assets_root,
                fixture.ROOT / "tracked-checkpoint-inspection-v2",
                manifest_path,
            ),
            "not gitignored",
        )
        expect_error(
            lambda: verify_assets(
                assets_root,
                assets_root / "receipt",
                manifest_path,
            ),
            "must be separate",
        )

        expect_error(
            lambda: verifier.verify_assets(
                assets_root,
                root / "substituted-manifest-receipt",
                manifest_path,
            ),
            "does not match expected digest",
        )

        output_root = root / "receipt"
        receipt = verify_assets(
            assets_root,
            output_root,
            manifest_path,
        )
        assert receipt["asset_count"] == 2
        assert receipt["checkpoint_acceptance_count"] == 0
        assert receipt["checkpoint_code_executed"] is False
        assert receipt["model_training_performed"] is False
        assert receipt["eligible_candidate_count"] == 0
        assert receipt["production_cutover_eligible"] is False
        assert receipt["canonical_manifest_bound"] is False
        assert (
            receipt["evidence_kind"]
            == "synthetic-checkpoint-inspection-mechanism-test"
        )
        assert all(
            item["archive_metadata_only"] is True
            and item["pickle_or_framework_load_performed"] is False
            and item["checkpoint_accepted"] is False
            and item["pickle_payload_paths"]
            for item in receipt["assets"]
        )

        original = first.read_bytes()
        first.write_bytes(original + b"tampered")
        expect_error(
            lambda: verify_assets(
                assets_root,
                root / "tampered-receipt",
                manifest_path,
            ),
            "bytes do not match",
        )
        first.write_bytes(original)

        first_backup = assets_root / "first.backup"
        first.rename(first_backup)
        os.symlink(first_backup, first)
        expect_error(
            lambda: verify_assets(
                assets_root,
                root / "symlink-receipt",
                manifest_path,
            ),
            "must be a regular file",
        )
        first.unlink()
        first_backup.rename(first)

        unsafe = assets_root / "unsafe.pth"
        write_checkpoint(unsafe, unsafe=True)
        unsafe_manifest_path = root / "unsafe-manifest.json"
        fixture.write_json(
            unsafe_manifest_path,
            build_manifest([asset_record(unsafe, 3)]),
        )
        expect_error(
            lambda: verify_assets(
                assets_root,
                root / "unsafe-receipt",
                unsafe_manifest_path,
            ),
            "ZIP entry is unsafe",
        )

        accepted_manifest = build_manifest([asset_record(first, 4)])
        accepted_manifest["assets"][0]["accepted"] = True
        accepted_manifest_path = root / "accepted-manifest.json"
        fixture.write_json(accepted_manifest_path, accepted_manifest)
        expect_error(
            lambda: verify_assets(
                assets_root,
                root / "accepted-receipt",
                accepted_manifest_path,
            ),
            "identity or state is invalid",
        )

    print("Film Room Vision checkpoint assets v2: PASS")


if __name__ == "__main__":
    main()
