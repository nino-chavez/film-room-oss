#!/usr/bin/env python3
"""Verify exact trainer source surfaces without importing or executing them."""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import stat
from pathlib import Path, PurePosixPath

from prepare_annotation_pilot import require_ignored_output
from verify_checkpoint_assets_v2 import (
    require_git_revision,
    require_hash,
    read_regular_file,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = (
    ROOT / "research" / "vision-models" / "trainer-preflight-v2.json"
)
DEFAULT_MANIFEST_SHA256 = (
    "7316f5174cdc2c30fc6f1e9545d0556d01770c65a695db5c25475ef50f92ab86"
)
EXPECTED_REVISIONS = {
    "d-fine-n": "7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6",
    "yolox-tiny": "6ddff4824372906469a7fae2dc3206c7aa4bbaee",
}


def load_manifest(data: bytes) -> dict:
    try:
        manifest = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("trainer preflight manifest must be UTF-8 JSON") from error
    if (
        not isinstance(manifest, dict)
        or manifest.get("schema_version") != 1
        or manifest.get("evidence_kind")
        != (
            "exact-upstream-training-surface-and-local-toolchain-preflight-"
            "not-trainer-configuration"
        )
        or manifest.get("candidate_eligibility_count") != 0
        or manifest.get("dependency_installed") is not False
        or manifest.get("trainer_configuration_emitted") is not False
        or manifest.get("checkpoint_code_executed") is not False
        or manifest.get("model_training_performed") is not False
        or manifest.get("production_cutover_eligible") is not False
        or not isinstance(manifest.get("candidates"), list)
        or len(manifest["candidates"]) != 2
    ):
        raise ValueError("trainer preflight manifest boundary is invalid")
    require_git_revision(manifest.get("product_revision"), "product revision")
    by_id = {}
    for candidate in manifest["candidates"]:
        if not isinstance(candidate, dict):
            raise ValueError("trainer preflight candidate is invalid")
        candidate_id = candidate.get("id")
        if (
            candidate_id not in EXPECTED_REVISIONS
            or candidate_id in by_id
            or candidate.get("source_revision")
            != EXPECTED_REVISIONS[candidate_id]
            or candidate.get("checkpoint_accepted") is not False
            or candidate.get("trainer_configuration_emitted") is not False
            or candidate.get("eligible") is not False
            or not isinstance(candidate.get("audited_files"), dict)
            or not candidate["audited_files"]
            or not isinstance(candidate.get("upstream_defaults_requiring_override"), list)
            or not candidate["upstream_defaults_requiring_override"]
            or not isinstance(candidate.get("required_future_configuration"), dict)
            or not isinstance(candidate.get("dependency_record"), dict)
            or candidate["dependency_record"].get("isolated_lock_emitted") is not False
        ):
            raise ValueError("trainer preflight candidate boundary is invalid")
        for relative_path, expected_sha256 in candidate["audited_files"].items():
            path = PurePosixPath(relative_path)
            if (
                not isinstance(relative_path, str)
                or path.is_absolute()
                or ".." in path.parts
                or not path.parts
                or any(part in ("", ".") for part in path.parts)
            ):
                raise ValueError("trainer source path is unsafe")
            require_hash(expected_sha256, f"trainer source hash {relative_path}")
        by_id[candidate_id] = candidate
    if set(by_id) != set(EXPECTED_REVISIONS):
        raise ValueError("trainer preflight candidate set is invalid")
    if (
        manifest.get("selection_boundary", {}).get("active_preflight_candidates")
        != ["d-fine-n", "yolox-tiny"]
        or manifest.get("common_experiment_contract", {}).get("fixed_run_seeds")
        != [1103, 2203, 3301, 4409, 5501]
        or manifest["common_experiment_contract"].get("trainer_invocation") is not None
        or manifest["common_experiment_contract"].get("test_split_included")
        is not False
        or manifest["common_experiment_contract"].get(
            "network_access_during_training_allowed"
        )
        is not False
    ):
        raise ValueError("trainer preflight common contract is invalid")
    dfine_config = by_id["d-fine-n"]["required_future_configuration"]
    yolox_config = by_id["yolox-tiny"]["required_future_configuration"]
    if (
        dfine_config.get("num_classes") != 2
        or dfine_config.get("remap_mscoco_category") is not False
        or dfine_config.get("coco_category_ids")
        != {"person": 0, "volleyball": 1}
        or dfine_config.get("loader_internal_labels")
        != {"person": 0, "volleyball": 1}
        or dfine_config.get("HGNetv2.pretrained") is not False
        or dfine_config.get("tuning_checkpoint") is not None
        or dfine_config.get("resume_checkpoint") is not None
        or yolox_config.get("num_classes") != 2
        or yolox_config.get("coco_category_ids")
        != {"person": 1, "volleyball": 2}
        or yolox_config.get("loader_internal_labels")
        != {"person": 0, "volleyball": 1}
        or yolox_config.get("dataset_loader_override_required") is not True
        or yolox_config.get("dataset_name_arguments")
        != {"train": "images/train", "validation": "images/val"}
        or yolox_config.get("data_dir") != "detector-arm-root"
        or yolox_config.get("annotation_directory") != "annotations"
        or yolox_config.get("train_annotation_argument")
        != "instances_train.json"
        or yolox_config.get("validation_annotation_argument")
        != "instances_val.json"
        or yolox_config.get("checkpoint") is not None
        or yolox_config.get("resume") is not False
        or yolox_config.get("execution_backend_status")
        != "blocked-pinned-upstream-trainer-is-cuda-only"
    ):
        raise ValueError("trainer preflight future configuration is invalid")
    return manifest


def directory_flags() -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return flags


def read_relative_regular(root_fd: int, relative_path: str) -> bytes:
    path = PurePosixPath(relative_path)
    opened_directories = []
    parent_fd = root_fd
    try:
        for part in path.parts[:-1]:
            descriptor = os.open(
                part,
                directory_flags(),
                dir_fd=parent_fd,
            )
            opened_directories.append(descriptor)
            parent_fd = descriptor
        flags = os.O_RDONLY
        if hasattr(os, "O_CLOEXEC"):
            flags |= os.O_CLOEXEC
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        try:
            descriptor = os.open(path.name, flags, dir_fd=parent_fd)
        except OSError as error:
            if error.errno in (errno.ELOOP, errno.ENOENT, errno.ENOTDIR):
                raise ValueError(
                    f"trainer source must be a regular file: {relative_path}"
                ) from error
            raise
        try:
            before = os.fstat(descriptor)
            if not stat.S_ISREG(before.st_mode):
                raise ValueError(
                    f"trainer source must be a regular file: {relative_path}"
                )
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
                raise ValueError(
                    f"trainer source changed during inspection: {relative_path}"
                )
            data = b"".join(chunks)
            if len(data) != before.st_size:
                raise ValueError(
                    f"trainer source changed during inspection: {relative_path}"
                )
            return data
        finally:
            os.close(descriptor)
    finally:
        for descriptor in reversed(opened_directories):
            os.close(descriptor)


def require_source_semantics(candidate_id: str, captured: dict[str, bytes]) -> None:
    def source(path: str) -> str:
        try:
            return captured[path].decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"trainer source is not UTF-8 text: {path}") from error

    if candidate_id == "d-fine-n":
        if (
            "pretrained: True"
            not in source("configs/dfine/include/dfine_hgnetv2.yml")
            or "PPHGNetV2_B0_stage1.pth"
            not in source("src/nn/backbone/hgnetv2.py")
            or "torch.hub.load_state_dict_from_url"
            not in source("src/nn/backbone/hgnetv2.py")
            or "torch.load"
            not in source("src/nn/backbone/hgnetv2.py")
            or "torch.load"
            not in source("src/solver/_solver.py")
            or "num_classes: 777"
            not in source("configs/dataset/custom_detection.yml")
            or "remap_mscoco_category: False"
            not in source("configs/dataset/custom_detection.yml")
        ):
            raise ValueError("D-FINE preflight semantics have drifted")
    elif candidate_id == "yolox-tiny":
        trainer = source("yolox/core/trainer.py")
        base = source("yolox/exp/yolox_base.py")
        if (
            "self.num_classes = 80" not in base
            or "self.width = 0.375" not in source("exps/default/yolox_tiny.py")
            or "torch.load" not in trainer
            or '"cuda:{}".format' not in trainer
            or "torch.cuda.set_device" not in trainer
            or ".cuda()" not in base
            or "self.num_classes = 71"
            not in source("exps/example/custom/yolox_s.py")
        ):
            raise ValueError("YOLOX preflight semantics have drifted")


def verify_sources(
    source_roots: dict[str, Path],
    manifest_path: Path = DEFAULT_MANIFEST,
    expected_manifest_sha256: str | None = None,
) -> dict:
    if set(source_roots) != set(EXPECTED_REVISIONS):
        raise ValueError("trainer source roots must match the active candidate set")
    manifest_bytes = read_regular_file(
        manifest_path,
        "trainer preflight manifest",
    )
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    if expected_manifest_sha256 is None:
        expected_manifest_sha256 = DEFAULT_MANIFEST_SHA256
    require_hash(expected_manifest_sha256, "expected trainer manifest sha256")
    if manifest_sha256 != expected_manifest_sha256:
        raise ValueError("trainer preflight manifest does not match expected digest")
    canonical_manifest_bound = (
        manifest_path.resolve() == DEFAULT_MANIFEST.resolve()
        and expected_manifest_sha256 == DEFAULT_MANIFEST_SHA256
    )
    manifest = load_manifest(manifest_bytes)
    candidate_by_id = {
        candidate["id"]: candidate for candidate in manifest["candidates"]
    }
    verified = []
    for candidate_id in ("d-fine-n", "yolox-tiny"):
        root = source_roots[candidate_id]
        if root.is_symlink():
            raise ValueError("trainer source root may not be a symlink")
        root = root.resolve()
        if not root.is_dir():
            raise ValueError("trainer source root must be a directory")
        require_ignored_output(root)
        root_fd = os.open(root, directory_flags())
        try:
            captured = {}
            for relative_path, expected_sha256 in candidate_by_id[candidate_id][
                "audited_files"
            ].items():
                data = read_relative_regular(root_fd, relative_path)
                if hashlib.sha256(data).hexdigest() != expected_sha256:
                    raise ValueError(
                        f"trainer source hash mismatch: {candidate_id}/{relative_path}"
                    )
                captured[relative_path] = data
            require_source_semantics(candidate_id, captured)
        finally:
            os.close(root_fd)
        verified.append(
            {
                "id": candidate_id,
                "source_revision": candidate_by_id[candidate_id][
                    "source_revision"
                ],
                "verified_file_count": len(captured),
                "audited_file_sha256": candidate_by_id[candidate_id][
                    "audited_files"
                ],
                "trainer_source_imported": False,
                "trainer_source_executed": False,
            }
        )
    return {
        "schema_version": 1,
        "evidence_kind": (
            "exact-trainer-source-surface-verification"
            if canonical_manifest_bound
            else "synthetic-trainer-source-verifier-mechanism-test"
        ),
        "manifest_sha256": manifest_sha256,
        "expected_manifest_sha256": expected_manifest_sha256,
        "canonical_manifest_bound": canonical_manifest_bound,
        "candidates": verified,
        "candidate_count": len(verified),
        "dependency_installed": False,
        "checkpoint_code_executed": False,
        "trainer_configuration_emitted": False,
        "model_training_performed": False,
        "production_cutover_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dfine-source-root", type=Path, required=True)
    parser.add_argument("--yolox-source-root", type=Path, required=True)
    args = parser.parse_args()
    receipt = verify_sources(
        {
            "d-fine-n": args.dfine_source_root,
            "yolox-tiny": args.yolox_source_root,
        }
    )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
