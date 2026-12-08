#!/usr/bin/env python3
"""Bind a YOLOX training plan without importing or invoking a trainer.

This is a pre-training publication boundary. It verifies a tracked policy,
an ignored ambiguity-safe detector arm, and an out-of-band numeric budget
contract, then writes one immutable receipt. It never imports Torch or YOLOX,
loads a checkpoint, opens a test split, or authorizes training.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import secrets
import stat
from pathlib import Path, PurePosixPath

from prepare_annotation_pilot import require_ignored_output


ROOT = Path(__file__).resolve().parents[2]
IMPLEMENTATION_PATH = Path(__file__).resolve()
DEFAULT_POLICY = (
    ROOT / "research" / "vision-models" / "yolox-pretraining-freeze-v2.json"
)
DEFAULT_POLICY_SHA256 = (
    "b2bd9e11b06cd77866c144c70ece29370f4c64482907c1c9233781dfec6158bc"
)
OUTPUT_NAME = "TRAINING-FREEZE.json"
FIXED_SEEDS = [1103, 2203, 3301, 4409, 5501]
MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_ARTIFACT_BYTES = 256 * 1024 * 1024
GENERATED_FIXTURE_OUTPUT_SHA256_BY_PATH = {
    "annotations/instances_train.json": (
        "8c13071d3779f8f93fd35f2dc5f09fbcf7bdaee2c16a7fd2409b458f6d174b13"
    ),
    "annotations/instances_val.json": (
        "43fc0d99618eaaa09f32f02c5d6b3b64b1de3f40db7e11d87984418178e97ee2"
    ),
    "images/train/frv-generated-train.jpg": (
        "c4b470fe004a1bd5681bc7364a940abf8eaa1c573ab350095bb720cc2a612b0d"
    ),
    "images/val/frv-generated-validation.jpg": (
        "045ab37b7b860ec8a01c4ebbbb7aac73a8ed9e4d2d9adf8d64f9d0f5fdeef963"
    ),
}
GENERATED_FIXTURE_SOURCE_SHA256_BY_PATH = {
    "RESOLUTION-LEDGER.json": (
        "c5f88733f84a4477b9a71ada026def0e47d4b26a69aa8e985a149dbbd8b96721"
    ),
    **GENERATED_FIXTURE_OUTPUT_SHA256_BY_PATH,
}

POLICY_KEYS = {
    "schema_version",
    "freeze_policy_id",
    "recorded_at",
    "evidence_kind",
    "authority",
    "candidate_provenance",
    "starting_checkpoint",
    "environment",
    "configuration_boundary",
    "search_budget",
    "product_runtime_budget",
    "training_input_boundary",
    "model_export_boundary",
    "gate_ledger",
}
BUDGET_KEYS = {
    "schema_version",
    "contract_id",
    "evidence_kind",
    "candidate_id",
    "starting_point",
    "training_configuration",
    "search_budget",
    "product_runtime_budget",
    "scope_boundary",
}
TRAINING_CONFIGURATION_KEYS = {
    "depth",
    "width",
    "input_size",
    "test_size",
    "class_count",
    "coco_category_ids",
    "loader_internal_labels",
    "device",
    "batch_size",
    "max_epochs",
    "warmup_epochs",
    "no_augmentation_epochs",
    "data_workers",
    "optimizer",
    "scheduler",
    "ema",
    "amp",
    "cache",
    "distributed",
    "mosaic",
    "mixup",
    "random_resize",
    "checkpoint_cadence",
    "validation_during_training",
    "network_access",
    "third_party_logging",
}
DETECTOR_ARM_KEYS = {
    "schema_version",
    "evidence_kind",
    "candidate_id",
    "candidate_source_revision",
    "candidate_source_license",
    "candidate_source_license_sha256",
    "candidate_source_registry_sha256",
    "dataset_id",
    "dataset_manifest_sha256",
    "authorization_id",
    "authorization_sha256",
    "ontology_sha256",
    "iaa_policy_sha256",
    "resolution_ledger_sha256",
    "source_export_boundary_sha256",
    "expected_export_boundary_sha256",
    "source_export_artifact_sha256_by_path",
    "ambiguity_policy",
    "trainer_category_id_mapping",
    "summary",
    "excluded_images",
    "output_sha256_by_path",
    "included_splits",
    "test_split_included",
    "checkpoint_accepted",
    "trainer_configuration_emitted",
    "model_training_performed",
    "production_cutover_eligible",
}
FALSE_SCOPE_KEYS = {
    "validation_evaluation_allowed",
    "locked_test_allowed",
    "onnx_export_allowed",
    "coreml_export_allowed",
    "windows_runtime_export_allowed",
    "public_weight_export_allowed",
    "third_party_transfer_allowed",
    "derived_weight_distribution_allowed",
    "production_package_integration_allowed",
}
WINDOWS_RESERVED_COMPONENTS = {
    "aux",
    "con",
    "nul",
    "prn",
    *(f"com{number}" for number in range(1, 10)),
    *(f"lpt{number}" for number in range(1, 10)),
}


class FreezeError(ValueError):
    """A pre-training input is unsafe, incomplete, or outside policy."""


def require_exact_keys(document: object, expected: set[str], name: str) -> dict:
    if not isinstance(document, dict) or set(document) != expected:
        raise FreezeError(f"{name} fields are invalid")
    return document


def require_hash(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise FreezeError(f"{name} must be a lowercase SHA-256")
    return value


def require_git_revision(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 40
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise FreezeError(f"{name} must be a full lowercase Git revision")
    return value


def require_string(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FreezeError(f"{name} must be a non-empty string")
    return value


def require_positive_int(value: object, name: str) -> int:
    if type(value) is not int or value < 1:
        raise FreezeError(f"{name} must be a positive integer")
    return value


def require_nonnegative_int(value: object, name: str) -> int:
    if type(value) is not int or value < 0:
        raise FreezeError(f"{name} must be a nonnegative integer")
    return value


def require_number(
    value: object,
    name: str,
    *,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FreezeError(f"{name} must be numeric")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise FreezeError(f"{name} must be finite")
    if minimum is not None and numeric < minimum:
        raise FreezeError(f"{name} is below its minimum")
    if maximum is not None and numeric > maximum:
        raise FreezeError(f"{name} exceeds its maximum")
    return numeric


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    document = {}
    for key, value in pairs:
        if key in document:
            raise FreezeError(f"JSON contains duplicate key: {key}")
        document[key] = value
    return document


def _read_descriptor_bytes(
    descriptor: int,
    name: str,
    *,
    maximum_bytes: int = MAX_JSON_BYTES,
) -> bytes:
    before = os.fstat(descriptor)
    if not stat.S_ISREG(before.st_mode) or before.st_size > maximum_bytes:
        raise FreezeError(f"{name} must be a bounded regular file")
    chunks = []
    remaining = maximum_bytes + 1
    while remaining:
        chunk = os.read(descriptor, min(1024 * 1024, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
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
        raise FreezeError(f"{name} changed while it was read")
    data = b"".join(chunks)
    if len(data) != before.st_size or len(data) > maximum_bytes:
        raise FreezeError(f"{name} changed while it was read")
    return data


def regular_file_open_flags() -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_NONBLOCK"):
        flags |= os.O_NONBLOCK
    return flags


def directory_open_flags() -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return flags


def read_regular_bytes(
    path: Path,
    name: str,
    *,
    maximum_bytes: int = MAX_JSON_BYTES,
) -> bytes:
    try:
        descriptor = os.open(Path(path), regular_file_open_flags())
    except OSError as error:
        raise FreezeError(f"{name} must be a regular file") from error
    try:
        return _read_descriptor_bytes(
            descriptor,
            name,
            maximum_bytes=maximum_bytes,
        )
    finally:
        os.close(descriptor)


def read_regular_bytes_at(
    root_descriptor: int,
    relative: str,
    name: str,
    *,
    maximum_bytes: int = MAX_JSON_BYTES,
) -> bytes:
    relative = canonical_relative_path(relative, name)
    parts = PurePosixPath(relative).parts
    current = os.dup(root_descriptor)
    descriptor = None
    try:
        for component in parts[:-1]:
            try:
                next_directory = os.open(
                    component,
                    directory_open_flags(),
                    dir_fd=current,
                )
            except OSError as error:
                raise FreezeError(
                    f"{name} may not traverse a symlink or non-directory"
                ) from error
            os.close(current)
            current = next_directory
        try:
            descriptor = os.open(
                parts[-1],
                regular_file_open_flags(),
                dir_fd=current,
            )
        except OSError as error:
            raise FreezeError(f"{name} must be a regular file") from error
        return _read_descriptor_bytes(
            descriptor,
            name,
            maximum_bytes=maximum_bytes,
        )
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(current)


def load_json_bytes(data: bytes, name: str) -> dict:
    try:
        document = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise FreezeError(f"{name} must be UTF-8 JSON") from error
    if not isinstance(document, dict):
        raise FreezeError(f"{name} must be an object")
    return document


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def publish_atomic_json_no_overwrite(
    output_root: Path,
    document: dict,
) -> None:
    serialized = (json.dumps(document, indent=2) + "\n").encode("utf-8")
    directory_flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        directory_flags |= os.O_DIRECTORY
    if hasattr(os, "O_CLOEXEC"):
        directory_flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        directory_flags |= os.O_NOFOLLOW
    try:
        directory = os.open(output_root, directory_flags)
    except OSError as error:
        raise FreezeError(
            "training freeze output root must be a regular directory"
        ) from error
    temporary_name = (
        f".{OUTPUT_NAME}.{secrets.token_hex(16)}.tmp"
    )
    temporary_descriptor = None
    try:
        file_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_CLOEXEC"):
            file_flags |= os.O_CLOEXEC
        if hasattr(os, "O_NOFOLLOW"):
            file_flags |= os.O_NOFOLLOW
        temporary_descriptor = os.open(
            temporary_name,
            file_flags,
            0o600,
            dir_fd=directory,
        )
        written = 0
        while written < len(serialized):
            count = os.write(temporary_descriptor, serialized[written:])
            if count < 1:
                raise OSError("pre-training freeze publication made no progress")
            written += count
        os.fsync(temporary_descriptor)
        os.close(temporary_descriptor)
        temporary_descriptor = None
        os.link(
            temporary_name,
            OUTPUT_NAME,
            src_dir_fd=directory,
            dst_dir_fd=directory,
            follow_symlinks=False,
        )
        os.fsync(directory)
    finally:
        if temporary_descriptor is not None:
            os.close(temporary_descriptor)
        try:
            os.unlink(temporary_name, dir_fd=directory)
        except FileNotFoundError:
            pass
        os.close(directory)


def canonical_relative_path(value: object, name: str) -> str:
    value = require_string(value, name)
    if "\\" in value or ":" in value:
        raise FreezeError(f"{name} must use canonical POSIX relative syntax")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or not path.parts
        or any(part in {"", ".", ".."} for part in path.parts)
        or path.as_posix() != value
    ):
        raise FreezeError(f"{name} is unsafe")
    for part in path.parts:
        base = part.split(".", 1)[0].casefold()
        if (
            part != part.strip()
            or part.endswith((".", " "))
            or any(ord(character) < 32 for character in part)
            or base in WINDOWS_RESERVED_COMPONENTS
        ):
            raise FreezeError(f"{name} is not portable")
    return value


def tracked_path(value: object, name: str) -> Path:
    relative = canonical_relative_path(value, name)
    path = ROOT / relative
    current = ROOT
    for part in PurePosixPath(relative).parts:
        current = current / part
        if current.is_symlink():
            raise FreezeError(f"{name} may not traverse a symlink")
    try:
        path.resolve(strict=True).relative_to(ROOT.resolve())
    except (FileNotFoundError, ValueError) as error:
        raise FreezeError(f"{name} escapes or is missing from the repository") from error
    return path


def verify_tracked_reference(
    reference: object,
    name: str,
) -> tuple[Path, str, bytes]:
    reference = require_exact_keys(reference, {"path", "sha256"}, name)
    path = tracked_path(reference["path"], f"{name}.path")
    expected = require_hash(reference["sha256"], f"{name}.sha256")
    data = read_regular_bytes(path, name)
    actual = sha256_bytes(data)
    if actual != expected:
        raise FreezeError(f"{name} hash has drifted")
    return path, actual, data


def validate_policy_document(policy: object) -> dict:
    policy = require_exact_keys(policy, POLICY_KEYS, "pre-training policy")
    if (
        policy["schema_version"] != 1
        or policy["freeze_policy_id"] != "film-room-yolox-pretraining-freeze/2"
        or policy["recorded_at"] != "2026-07-29"
        or policy["evidence_kind"]
        != "non-private-yolox-pretraining-freeze-policy-not-training-authorization"
    ):
        raise FreezeError("pre-training policy identity is invalid")

    authority = require_exact_keys(
        policy["authority"],
        {
            "decision",
            "parent_decision",
            "human_calibration_gate",
            "private_annotation_gate",
            "validation_evaluation_authorization",
            "locked_test_state",
        },
        "policy authority",
    )
    decision = require_exact_keys(
        authority["decision"],
        {"id", "path", "sha256"},
        "policy decision",
    )
    parent_decision = require_exact_keys(
        authority["parent_decision"],
        {"id", "path", "sha256"},
        "policy parent decision",
    )
    if (
        decision["id"] != "0056"
        or decision["path"]
        != "decisions/0056-yolox-tiny-pretraining-freeze.md"
        or parent_decision["id"] != "0050"
        or parent_decision["path"]
        != "decisions/0050-film-room-vision-and-windows-rebaseline.md"
        or authority["human_calibration_gate"] != "open"
        or authority["private_annotation_gate"] != "open"
        or authority["validation_evaluation_authorization"] != "undecided"
        or authority["locked_test_state"] != "closed"
    ):
        raise FreezeError("policy authority may not claim a human or data gate")
    require_hash(decision["sha256"], "policy decision sha256")
    require_hash(parent_decision["sha256"], "policy parent decision sha256")

    provenance = require_exact_keys(
        policy["candidate_provenance"],
        {
            "candidate_id",
            "source_revision",
            "source_git_tree_sha1",
            "source_archive_sha256",
            "source_file_content_map_sha256",
            "source_license_observation",
            "source_registry",
            "source_provenance",
            "mechanism_index",
            "safe_checkpoint_receipt",
            "safe_checkpoint_implementation",
            "evaluator_receipt",
            "score_policy",
            "mechanism_evidence_patch_order",
            "mechanism_patch_scope",
            "candidate_eligible",
            "candidate_selected",
            "model_quality_measured",
        },
        "candidate provenance",
    )
    if (
        provenance["candidate_id"] != "yolox-tiny"
        or provenance["source_revision"]
        != "6ddff4824372906469a7fae2dc3206c7aa4bbaee"
        or provenance["source_git_tree_sha1"]
        != "af8a2d5d05d6989497f1eae2b4d4290eccbcc1db"
        or provenance["source_archive_sha256"]
        != "103b59b2d679f2ab829e7f7bf348242c400efa925a4adb262cbf3dd375c4ec0c"
        or provenance["source_file_content_map_sha256"]
        != "3692b6e72bcd24d1f2751369919d1a7b8e140d57157c0d25085c29c8f27c1931"
        or "no checkpoint" not in provenance["source_license_observation"]
        or provenance["mechanism_patch_scope"]
        != "generated-mechanism-evidence-only-not-real-training-source"
        or provenance["candidate_eligible"] is not False
        or provenance["candidate_selected"] is not False
        or provenance["model_quality_measured"] is not False
    ):
        raise FreezeError("candidate provenance boundary is invalid")
    require_git_revision(provenance["source_revision"], "source revision")
    require_hash(provenance["source_archive_sha256"], "source archive sha256")
    require_hash(
        provenance["source_file_content_map_sha256"],
        "source file content map sha256",
    )

    mechanism = require_exact_keys(
        provenance["mechanism_index"],
        {"path", "sha256", "evidence_revision"},
        "mechanism index reference",
    )
    require_git_revision(
        mechanism["evidence_revision"],
        "mechanism evidence revision",
    )
    checkpoint_impl = require_exact_keys(
        provenance["safe_checkpoint_implementation"],
        {"path", "sha256", "format", "native_publication_scope"},
        "safe checkpoint implementation",
    )
    if (
        checkpoint_impl["format"] != "film-room-safe-trainer-checkpoint-v1"
        or checkpoint_impl["native_publication_scope"]
        != "Darwin-and-Linux-no-replace-only-Windows-unproven"
    ):
        raise FreezeError("safe checkpoint platform boundary is invalid")

    patches = provenance["mechanism_evidence_patch_order"]
    if not isinstance(patches, list) or len(patches) != 8:
        raise FreezeError("mechanism patch order is invalid")
    patch_paths = []
    for index, patch in enumerate(patches):
        patch = require_exact_keys(
            patch,
            {"path", "sha256"},
            f"mechanism patch {index}",
        )
        patch_paths.append(
            canonical_relative_path(
                patch["path"],
                f"mechanism patch {index}.path",
            )
        )
        require_hash(patch["sha256"], f"mechanism patch {index}.sha256")
    if len(set(patch_paths)) != len(patch_paths):
        raise FreezeError("mechanism patch order contains a duplicate")

    starting = require_exact_keys(
        policy["starting_checkpoint"],
        {
            "mode",
            "path",
            "sha256",
            "accepted",
            "pretrained_weight_loading_allowed",
            "random_initialization_decision",
        },
        "starting checkpoint",
    )
    if starting != {
        "mode": "unresolved-forbidden",
        "path": None,
        "sha256": None,
        "accepted": False,
        "pretrained_weight_loading_allowed": False,
        "random_initialization_decision": "open",
    }:
        raise FreezeError("starting checkpoint must remain unresolved and forbidden")

    environment = require_exact_keys(
        policy["environment"],
        {
            "status",
            "python",
            "platform",
            "device",
            "mps_cpu_fallback_allowed",
            "network_access_allowed",
            "third_party_logging_allowed",
            "input",
            "lock",
            "runtime_distribution_verification_required",
        },
        "training environment",
    )
    if (
        environment["status"]
        != "purpose-specific-lock-frozen-not-installed-or-training-authorized"
        or environment["python"] != "3.12.11"
        or environment["platform"] != "aarch64-apple-darwin"
        or environment["device"] != "mps"
        or environment["mps_cpu_fallback_allowed"] is not False
        or environment["network_access_allowed"] is not False
        or environment["third_party_logging_allowed"] is not False
        or environment["runtime_distribution_verification_required"] is not True
    ):
        raise FreezeError("training environment boundary is invalid")

    configuration = require_exact_keys(
        policy["configuration_boundary"],
        {
            "architecture",
            "required_exact_fields",
            "safe_recovery_boundary",
            "numeric_configuration_status",
        },
        "configuration boundary",
    )
    architecture = require_exact_keys(
        configuration["architecture"],
        {
            "depth",
            "width",
            "input_size",
            "test_size",
            "class_count",
            "coco_category_ids",
            "loader_internal_labels",
            "mixup",
            "mosaic_scale",
        },
        "architecture boundary",
    )
    if architecture != {
        "depth": 0.33,
        "width": 0.375,
        "input_size": [416, 416],
        "test_size": [416, 416],
        "class_count": 2,
        "coco_category_ids": {"person": 1, "volleyball": 2},
        "loader_internal_labels": {"person": 0, "volleyball": 1},
        "mixup": False,
        "mosaic_scale": [0.5, 1.5],
    }:
        raise FreezeError("architecture boundary is invalid")
    if (
        configuration["required_exact_fields"]
        != [
            "batch_size",
            "max_epochs",
            "warmup_epochs",
            "no_augmentation_epochs",
            "data_workers",
            "optimizer",
            "scheduler",
            "ema",
            "amp",
            "cache",
            "distributed",
            "random_resize",
            "checkpoint_cadence",
        ]
        or configuration["safe_recovery_boundary"]
        != "single-process-zero-worker-epoch-boundary-only"
        or configuration["numeric_configuration_status"]
        != "externally-supplied-before-pretraining-receipt"
    ):
        raise FreezeError("configuration freeze requirements are invalid")

    search = require_exact_keys(
        policy["search_budget"],
        {
            "fixed_run_seeds",
            "trial_count",
            "hyperparameter_search_allowed",
            "retry_outside_budget_allowed",
            "maximum_wall_clock_seconds_per_run",
            "maximum_total_wall_clock_seconds",
            "maximum_checkpoint_bytes_per_run",
            "maximum_output_bytes_total",
            "on_exceed",
            "status",
        },
        "policy search budget",
    )
    if (
        search["fixed_run_seeds"] != FIXED_SEEDS
        or search["trial_count"] != 5
        or search["hyperparameter_search_allowed"] is not False
        or search["retry_outside_budget_allowed"] is not False
        or any(
            search[field] is not None
            for field in (
                "maximum_wall_clock_seconds_per_run",
                "maximum_total_wall_clock_seconds",
                "maximum_checkpoint_bytes_per_run",
                "maximum_output_bytes_total",
            )
        )
        or search["on_exceed"] != "abort-no-retry"
        or search["status"] != "numeric-budget-open"
    ):
        raise FreezeError("policy search budget must remain explicitly open")

    runtime = require_exact_keys(
        policy["product_runtime_budget"],
        {
            "representative_event_alias",
            "maximum_packaged_wall_clock_seconds",
            "maximum_peak_memory_bytes",
            "maximum_native_model_bytes",
            "maximum_package_increase_bytes",
            "status",
        },
        "policy product runtime budget",
    )
    if (
        any(
            runtime[field] is not None
            for field in (
                "representative_event_alias",
                "maximum_packaged_wall_clock_seconds",
                "maximum_peak_memory_bytes",
                "maximum_native_model_bytes",
                "maximum_package_increase_bytes",
            )
        )
        or runtime["status"] != "human-product-budget-open"
    ):
        raise FreezeError("policy product runtime budget must remain open")

    input_boundary = require_exact_keys(
        policy["training_input_boundary"],
        {
            "candidate_id",
            "required_detector_arm_receipt",
            "required_expected_receipt_sha256",
            "included_splits",
            "test_split_included",
            "crowd_or_ignore_policy",
            "tracked_private_export_allowed",
            "materialized_export_present",
        },
        "training input boundary",
    )
    if input_boundary != {
        "candidate_id": "yolox-tiny",
        "required_detector_arm_receipt": "DETECTOR-ARM-BOUNDARY.json",
        "required_expected_receipt_sha256": True,
        "included_splits": ["train", "validation"],
        "test_split_included": False,
        "crowd_or_ignore_policy": "exclude-entire-image",
        "tracked_private_export_allowed": False,
        "materialized_export_present": False,
    }:
        raise FreezeError("training input boundary is invalid")

    model_export = require_exact_keys(
        policy["model_export_boundary"],
        {
            "safe_local_checkpoint_allowed_after_separate_training_authority",
            "onnx_export_allowed",
            "coreml_export_allowed",
            "windows_runtime_export_allowed",
            "public_weight_export_allowed",
            "third_party_transfer_allowed",
            "derived_weight_distribution_allowed",
            "production_package_integration_allowed",
        },
        "model export boundary",
    )
    if (
        model_export[
            "safe_local_checkpoint_allowed_after_separate_training_authority"
        ]
        is not True
        or any(
            model_export[field] is not False
            for field in model_export
            if field
            != "safe_local_checkpoint_allowed_after_separate_training_authority"
        )
    ):
        raise FreezeError("model export boundary is invalid")

    ledger = require_exact_keys(
        policy["gate_ledger"],
        {
            "pretraining_freeze_receipt_emitted",
            "real_training_authorized_by_this_policy",
            "real_training_performed",
            "validation_evaluation_authorized",
            "locked_test_opened",
            "checkpoint_accepted",
            "candidate_eligible",
            "candidate_selected",
            "model_quality_demonstrated",
            "derived_weight_distribution_allowed",
            "production_cutover_eligible",
        },
        "policy gate ledger",
    )
    if any(value is not False for value in ledger.values()):
        raise FreezeError("tracked policy may not close a training or product gate")
    return policy


def load_and_verify_policy() -> tuple[dict, str]:
    data = read_regular_bytes(DEFAULT_POLICY, "pre-training policy")
    digest = sha256_bytes(data)
    if digest != DEFAULT_POLICY_SHA256:
        raise FreezeError("pre-training policy does not match its canonical digest")
    policy = validate_policy_document(load_json_bytes(data, "pre-training policy"))
    authority = policy["authority"]
    for name in ("decision", "parent_decision"):
        reference = authority[name]
        verify_tracked_reference(
            {"path": reference["path"], "sha256": reference["sha256"]},
            f"policy {name.replace('_', ' ')}",
        )
    provenance = policy["candidate_provenance"]
    verified_provenance = {}
    for name in (
        "source_registry",
        "source_provenance",
        "safe_checkpoint_receipt",
        "evaluator_receipt",
        "score_policy",
    ):
        _, _, verified_provenance[name] = verify_tracked_reference(
            provenance[name],
            name.replace("_", " "),
        )
    mechanism = provenance["mechanism_index"]
    _, _, mechanism_bytes = verify_tracked_reference(
        {"path": mechanism["path"], "sha256": mechanism["sha256"]},
        "mechanism index",
    )
    checkpoint_impl = provenance["safe_checkpoint_implementation"]
    verify_tracked_reference(
        {"path": checkpoint_impl["path"], "sha256": checkpoint_impl["sha256"]},
        "safe checkpoint implementation",
    )
    for index, patch in enumerate(provenance["mechanism_evidence_patch_order"]):
        verify_tracked_reference(patch, f"mechanism patch {index}")
    environment = policy["environment"]
    _, _, input_bytes = verify_tracked_reference(
        environment["input"],
        "training environment input",
    )
    _, _, lock_bytes = verify_tracked_reference(
        environment["lock"],
        "training environment lock",
    )

    source_document = load_json_bytes(
        verified_provenance["source_provenance"],
        "source provenance",
    )
    if (
        source_document.get("source_revision") != provenance["source_revision"]
        or source_document.get("source_git_tree_sha1")
        != provenance["source_git_tree_sha1"]
        or source_document.get("revision_archive_sha256")
        != provenance["source_archive_sha256"]
        or source_document.get("verification", {}).get(
            "git_archive_file_content_map_sha256"
        )
        != provenance["source_file_content_map_sha256"]
    ):
        raise FreezeError("source provenance does not match the freeze policy")

    registry = load_json_bytes(
        verified_provenance["source_registry"],
        "source registry",
    )
    matches = [
        candidate
        for candidate in registry.get("candidates", [])
        if isinstance(candidate, dict) and candidate.get("id") == "yolox-tiny"
    ]
    if (
        registry.get("candidate_eligibility_count") != 0
        or len(matches) != 1
        or matches[0].get("eligible") is not False
        or matches[0].get("source_revision") != provenance["source_revision"]
    ):
        raise FreezeError("source registry candidate boundary is invalid")

    mechanism_document = load_json_bytes(
        mechanism_bytes,
        "mechanism index",
    )
    if (
        mechanism_document.get("candidate") != "yolox-tiny"
        or mechanism_document.get("evidence_revision")
        != mechanism["evidence_revision"]
        or mechanism_document.get("candidate_eligible") is not False
        or mechanism_document.get("candidate_selected") is not False
        or mechanism_document.get("real_training_performed") is not False
        or mechanism_document.get("model_quality_measured") is not False
        or mechanism_document.get("production_cutover_eligible") is not False
    ):
        raise FreezeError("mechanism index boundary is invalid")

    input_text = input_bytes.decode("utf-8")
    lock_text = lock_bytes.decode("utf-8")
    for requirement in (
        "torch==2.7.0",
        "torchvision==0.22.0",
        "opencv-python==4.12.0.88",
        "pycocotools==2.0.11",
    ):
        if requirement not in input_text or requirement not in lock_text:
            raise FreezeError(f"training environment lost exact pin: {requirement}")
    if "yolox-training.in" not in lock_text or "yolox-trainer-smoke.in" in lock_text:
        raise FreezeError("training environment lock purpose is invalid")
    return policy, digest


def validate_budget_contract(document: object) -> dict:
    budget = require_exact_keys(document, BUDGET_KEYS, "budget contract")
    if (
        budget["schema_version"] != 1
        or budget["evidence_kind"]
        != "synthetic-yolox-pretraining-freeze-mechanism-test"
        or budget["candidate_id"] != "yolox-tiny"
    ):
        raise FreezeError("budget contract identity is invalid")
    require_string(budget["contract_id"], "budget contract id")

    starting = require_exact_keys(
        budget["starting_point"],
        {"mode", "checkpoint_path", "checkpoint_sha256", "accepted"},
        "budget starting point",
    )
    if starting != {
        "mode": "random-initialization",
        "checkpoint_path": None,
        "checkpoint_sha256": None,
        "accepted": False,
    }:
        raise FreezeError("only explicit random initialization is allowed")

    training = require_exact_keys(
        budget["training_configuration"],
        TRAINING_CONFIGURATION_KEYS,
        "training configuration",
    )
    fixed = {
        "depth": 0.33,
        "width": 0.375,
        "input_size": [416, 416],
        "test_size": [416, 416],
        "class_count": 2,
        "coco_category_ids": {"person": 1, "volleyball": 2},
        "loader_internal_labels": {"person": 0, "volleyball": 1},
        "device": "mps",
        "data_workers": 0,
        "amp": False,
        "cache": False,
        "distributed": False,
        "mixup": False,
        "validation_during_training": False,
        "network_access": False,
        "third_party_logging": False,
    }
    if any(training.get(key) != value for key, value in fixed.items()):
        raise FreezeError("training configuration crossed a frozen boundary")
    batch_size = require_positive_int(training["batch_size"], "batch size")
    max_epochs = require_positive_int(training["max_epochs"], "maximum epochs")
    warmup = require_nonnegative_int(training["warmup_epochs"], "warmup epochs")
    no_aug = require_nonnegative_int(
        training["no_augmentation_epochs"],
        "no-augmentation epochs",
    )
    if warmup + no_aug >= max_epochs:
        raise FreezeError(
            "training lifecycle must retain an epoch after warmup and before no-augmentation"
        )

    optimizer = require_exact_keys(
        training["optimizer"],
        {"name", "momentum", "weight_decay", "basic_learning_rate_per_image"},
        "optimizer",
    )
    if optimizer["name"] != "sgd":
        raise FreezeError("optimizer must be the frozen SGD path")
    require_number(optimizer["momentum"], "optimizer momentum", minimum=0, maximum=1)
    require_number(
        optimizer["weight_decay"],
        "optimizer weight decay",
        minimum=0,
    )
    require_number(
        optimizer["basic_learning_rate_per_image"],
        "basic learning rate per image",
        minimum=1e-12,
    )

    scheduler = require_exact_keys(
        training["scheduler"],
        {"name", "minimum_learning_rate_ratio"},
        "scheduler",
    )
    if scheduler["name"] != "yolox-warm-cosine":
        raise FreezeError("scheduler must be the frozen YOLOX warm cosine path")
    require_number(
        scheduler["minimum_learning_rate_ratio"],
        "minimum learning-rate ratio",
        minimum=0,
        maximum=1,
    )

    ema = require_exact_keys(training["ema"], {"enabled", "decay"}, "EMA")
    if ema["enabled"] is not True or ema["decay"] != 0.9998:
        raise FreezeError("EMA boundary is invalid")
    mosaic = require_exact_keys(
        training["mosaic"],
        {"enabled", "probability", "scale"},
        "Mosaic",
    )
    if (
        mosaic["enabled"] is not True
        or mosaic["probability"] != 1.0
        or mosaic["scale"] != [0.5, 1.5]
    ):
        raise FreezeError("Mosaic boundary is invalid")
    resize = require_exact_keys(
        training["random_resize"],
        {"enabled", "range", "interval_steps"},
        "random resize",
    )
    if (
        resize["enabled"] is not True
        or not isinstance(resize["range"], list)
        or len(resize["range"]) != 2
        or any(type(value) is not int for value in resize["range"])
        or resize["range"][0] < 1
        or resize["range"][0] > resize["range"][1]
    ):
        raise FreezeError("random resize boundary is invalid")
    require_positive_int(resize["interval_steps"], "random resize interval")
    cadence = require_exact_keys(
        training["checkpoint_cadence"],
        {"kind", "every_epochs", "format", "no_overwrite"},
        "checkpoint cadence",
    )
    if (
        cadence["kind"] != "epoch-boundary"
        or cadence["format"] != "film-room-safe-trainer-checkpoint-v1"
        or cadence["no_overwrite"] is not True
    ):
        raise FreezeError("checkpoint cadence crossed the safe recovery boundary")
    checkpoint_interval = require_positive_int(
        cadence["every_epochs"],
        "checkpoint interval",
    )
    if checkpoint_interval > max_epochs:
        raise FreezeError("checkpoint interval exceeds the complete run")

    search = require_exact_keys(
        budget["search_budget"],
        {
            "fixed_run_seeds",
            "trial_count",
            "hyperparameter_search_allowed",
            "retry_count_per_seed",
            "maximum_wall_clock_seconds_per_run",
            "maximum_total_wall_clock_seconds",
            "maximum_checkpoint_bytes_per_run",
            "maximum_output_bytes_total",
            "on_exceed",
        },
        "search budget",
    )
    if (
        search["fixed_run_seeds"] != FIXED_SEEDS
        or search["trial_count"] != len(FIXED_SEEDS)
        or search["hyperparameter_search_allowed"] is not False
        or search["retry_count_per_seed"] != 0
        or search["on_exceed"] != "abort-no-retry"
    ):
        raise FreezeError("search budget is not the fixed five-run boundary")
    per_run_seconds = require_positive_int(
        search["maximum_wall_clock_seconds_per_run"],
        "maximum wall-clock seconds per run",
    )
    total_seconds = require_positive_int(
        search["maximum_total_wall_clock_seconds"],
        "maximum total wall-clock seconds",
    )
    checkpoint_bytes = require_positive_int(
        search["maximum_checkpoint_bytes_per_run"],
        "maximum checkpoint bytes per run",
    )
    output_bytes = require_positive_int(
        search["maximum_output_bytes_total"],
        "maximum total output bytes",
    )
    if total_seconds < per_run_seconds * len(FIXED_SEEDS):
        raise FreezeError("total wall-clock budget cannot cover the five runs")
    checkpoints_per_run = (
        max_epochs + checkpoint_interval - 1
    ) // checkpoint_interval
    if output_bytes < checkpoint_bytes * len(FIXED_SEEDS) * checkpoints_per_run:
        raise FreezeError(
            "total output budget cannot cover the frozen checkpoint cadence"
        )

    runtime = require_exact_keys(
        budget["product_runtime_budget"],
        {
            "representative_event_alias",
            "maximum_packaged_wall_clock_seconds",
            "maximum_peak_memory_bytes",
            "maximum_native_model_bytes",
            "maximum_package_increase_bytes",
            "source_label",
            "source_recorded_at",
        },
        "product runtime budget",
    )
    require_string(
        runtime["representative_event_alias"],
        "representative event alias",
    )
    require_string(runtime["source_label"], "runtime budget source label")
    require_string(
        runtime["source_recorded_at"],
        "runtime budget source recorded_at",
    )
    for field in (
        "maximum_packaged_wall_clock_seconds",
        "maximum_peak_memory_bytes",
        "maximum_native_model_bytes",
        "maximum_package_increase_bytes",
    ):
        require_positive_int(runtime[field], field.replace("_", " "))

    scope = require_exact_keys(
        budget["scope_boundary"],
        FALSE_SCOPE_KEYS,
        "scope boundary",
    )
    if any(value is not False for value in scope.values()):
        raise FreezeError("budget contract may not authorize evaluation or export")
    if batch_size * max_epochs < 1:
        raise FreezeError("training configuration is empty")
    return budget


def allowed_arm_artifact(relative: str) -> bool:
    if relative in {
        "annotations/instances_train.json",
        "annotations/instances_val.json",
    }:
        return True
    path = PurePosixPath(relative)
    return (
        len(path.parts) == 3
        and path.parts[0] == "images"
        and path.parts[1] in {"train", "val"}
        and path.suffix == ".jpg"
        and path.stem.startswith("frv-")
    )


def allowed_source_export_artifact(relative: str) -> bool:
    return relative == "RESOLUTION-LEDGER.json" or allowed_arm_artifact(relative)


def inventory_regular_tree(
    root_descriptor: int,
) -> tuple[set[str], set[str]]:
    files = set()
    directories = set()
    try:
        walker = os.fwalk(
            ".",
            follow_symlinks=False,
            dir_fd=root_descriptor,
        )
        for current, directory_names, filenames, current_descriptor in walker:
            relative_root = (
                PurePosixPath()
                if current == "."
                else PurePosixPath(current.removeprefix("./"))
            )
            for name in directory_names:
                mode = os.stat(
                    name,
                    dir_fd=current_descriptor,
                    follow_symlinks=False,
                ).st_mode
                if stat.S_ISLNK(mode):
                    raise FreezeError("detector arm may not contain symlinks")
                if not stat.S_ISDIR(mode):
                    raise FreezeError(
                        "detector arm may contain only regular directories and files"
                    )
                directories.add((relative_root / name).as_posix())
            for name in filenames:
                mode = os.stat(
                    name,
                    dir_fd=current_descriptor,
                    follow_symlinks=False,
                ).st_mode
                if stat.S_ISLNK(mode):
                    raise FreezeError("detector arm may not contain symlinks")
                if not stat.S_ISREG(mode):
                    raise FreezeError(
                        "detector arm may contain only regular directories and files"
                    )
                files.add((relative_root / name).as_posix())
    except OSError as error:
        raise FreezeError("detector arm changed during tree validation") from error
    return files, directories


def validate_artifact_map(
    root_descriptor: int,
    artifact_map: object,
    *,
    exclude: set[str],
    actual_files: set[str],
    actual_directories: set[str],
) -> tuple[dict[str, str], dict[str, bytes]]:
    if not isinstance(artifact_map, dict) or not artifact_map:
        raise FreezeError("detector arm artifact map is missing")
    normalized = {}
    artifact_bytes = {}
    casefolded = set()
    for relative, expected_hash in artifact_map.items():
        relative = canonical_relative_path(relative, "detector arm artifact path")
        if not allowed_arm_artifact(relative):
            raise FreezeError("detector arm contains a forbidden artifact path")
        folded = relative.casefold()
        if folded in casefolded:
            raise FreezeError("detector arm artifact paths collide by case")
        casefolded.add(folded)
        expected_hash = require_hash(expected_hash, f"artifact hash {relative}")
        data = read_regular_bytes_at(
            root_descriptor,
            relative,
            f"detector arm artifact {relative}",
            maximum_bytes=MAX_ARTIFACT_BYTES,
        )
        actual_hash = sha256_bytes(data)
        if actual_hash != expected_hash:
            raise FreezeError(f"detector arm artifact has drifted: {relative}")
        normalized[relative] = expected_hash
        artifact_bytes[relative] = data
    actual = actual_files - exclude
    if set(normalized) != actual:
        raise FreezeError("detector arm artifact set has drifted")
    expected_directories = {
        parent.as_posix()
        for relative in normalized
        for parent in PurePosixPath(relative).parents
        if parent != PurePosixPath(".")
    }
    if actual_directories != expected_directories:
        raise FreezeError("detector arm directory set has drifted")
    return normalized, artifact_bytes


def validate_detector_coco(
    artifact_bytes: dict[str, bytes],
    receipt: dict,
) -> None:
    categories = [
        {"id": 1, "name": "person", "supercategory": "court"},
        {"id": 2, "name": "volleyball", "supercategory": "court"},
    ]
    included_frame_ids = set()
    expected_artifacts = set()
    observed_category_ids = set()
    summaries = receipt["summary"]
    if not isinstance(summaries, dict) or set(summaries) != {
        "train",
        "validation",
    }:
        raise FreezeError("detector arm summary is invalid")

    for split, coco_split in (("train", "train"), ("validation", "val")):
        annotation_path = f"annotations/instances_{coco_split}.json"
        expected_artifacts.add(annotation_path)
        document = require_exact_keys(
            load_json_bytes(
                artifact_bytes[annotation_path],
                f"{split} detector arm COCO annotations",
            ),
            {"info", "images", "annotations", "categories"},
            f"{split} detector arm COCO annotations",
        )
        info = document["info"]
        if (
            not isinstance(info, dict)
            or info.get("dataset_id") != receipt["dataset_id"]
            or info.get("split") != split
            or info.get("test_split_included") is not False
            or info.get("film_room_detector_arm") != "yolox-tiny"
            or info.get("ambiguous_images_excluded") is not True
            or info.get("source_ignore_regions_encoded") is not True
            or info.get("ignore_regions_encoded") is not False
            or document["categories"] != categories
            or not isinstance(document["images"], list)
            or not isinstance(document["annotations"], list)
        ):
            raise FreezeError(f"{split} detector arm COCO boundary is invalid")

        images = {}
        split_frame_ids = set()
        for image in document["images"]:
            image = require_exact_keys(
                image,
                {
                    "id",
                    "file_name",
                    "width",
                    "height",
                    "film_room_frame_id",
                    "film_room_phase",
                    "film_room_clip_id",
                },
                f"{split} detector arm image",
            )
            image_id = require_positive_int(image["id"], "COCO image id")
            width = require_positive_int(image["width"], "COCO image width")
            height = require_positive_int(image["height"], "COCO image height")
            frame_id = require_string(
                image["film_room_frame_id"],
                "Film Room frame id",
            )
            filename = require_string(image["file_name"], "COCO image filename")
            require_string(image["film_room_phase"], "Film Room phase")
            require_string(image["film_room_clip_id"], "Film Room clip id")
            if (
                image_id in images
                or frame_id in included_frame_ids
                or not frame_id.startswith("frv-")
                or filename != f"{frame_id}.jpg"
                or PurePosixPath(filename).name != filename
            ):
                raise FreezeError(f"{split} detector arm image identity is invalid")
            relative = f"images/{coco_split}/{filename}"
            image_bytes = artifact_bytes.get(relative)
            if (
                image_bytes is None
                or len(image_bytes) < 5
                or not image_bytes.startswith(b"\xff\xd8\xff")
                or not image_bytes.endswith(b"\xff\xd9")
            ):
                raise FreezeError(f"{split} detector arm image bytes are invalid")
            expected_artifacts.add(relative)
            images[image_id] = (width, height)
            split_frame_ids.add(frame_id)
            included_frame_ids.add(frame_id)

        annotation_ids = set()
        for annotation in document["annotations"]:
            annotation = require_exact_keys(
                annotation,
                {
                    "id",
                    "image_id",
                    "category_id",
                    "bbox",
                    "area",
                    "iscrowd",
                    "film_room_visibility",
                    "film_room_truncated",
                },
                f"{split} detector arm annotation",
            )
            annotation_id = require_positive_int(
                annotation["id"],
                "COCO annotation id",
            )
            image_id = require_positive_int(
                annotation["image_id"],
                "COCO annotation image id",
            )
            category_id = require_positive_int(
                annotation["category_id"],
                "COCO annotation category id",
            )
            bbox = annotation["bbox"]
            if (
                annotation_id in annotation_ids
                or image_id not in images
                or category_id not in {1, 2}
                or annotation["iscrowd"] != 0
                or isinstance(annotation["iscrowd"], bool)
                or not isinstance(annotation["film_room_visibility"], str)
                or not isinstance(annotation["film_room_truncated"], bool)
                or not isinstance(bbox, list)
                or len(bbox) != 4
            ):
                raise FreezeError(
                    f"{split} detector arm annotation semantics are invalid"
                )
            x, y, width, height = (
                require_number(value, "COCO bounding box value")
                for value in bbox
            )
            image_width, image_height = images[image_id]
            area = require_number(annotation["area"], "COCO annotation area")
            if (
                x < 0
                or y < 0
                or width <= 0
                or height <= 0
                or x + width > image_width + 1e-6
                or y + height > image_height + 1e-6
                or area <= 0
                or not math.isclose(area, width * height, abs_tol=1e-6)
            ):
                raise FreezeError(
                    f"{split} detector arm annotation geometry is invalid"
                )
            annotation_ids.add(annotation_id)
            observed_category_ids.add(category_id)

        summary = require_exact_keys(
            summaries[split],
            {
                "source_images",
                "included_images",
                "excluded_ambiguous_images",
                "included_annotations",
            },
            f"{split} detector arm summary",
        )
        for field in summary:
            require_nonnegative_int(
                summary[field],
                f"{split} detector arm {field}",
            )
        if (
            not split_frame_ids
            or summary["included_images"] != len(images)
            or summary["included_annotations"] != len(annotation_ids)
            or summary["source_images"]
            != summary["included_images"] + summary["excluded_ambiguous_images"]
        ):
            raise FreezeError(f"{split} detector arm summary does not match COCO")

    excluded = receipt["excluded_images"]
    if not isinstance(excluded, list):
        raise FreezeError("detector arm excluded image ledger is invalid")
    excluded_counts = {"train": 0, "validation": 0}
    excluded_frame_ids = set()
    for row in excluded:
        row = require_exact_keys(
            row,
            {"frame_id", "split", "reasons"},
            "detector arm excluded image",
        )
        frame_id = require_string(row["frame_id"], "excluded frame id")
        reasons = row["reasons"]
        if (
            row["split"] not in excluded_counts
            or frame_id in excluded_frame_ids
            or frame_id in included_frame_ids
            or not isinstance(reasons, list)
            or not reasons
            or any(not isinstance(reason, str) or not reason for reason in reasons)
        ):
            raise FreezeError("detector arm excluded image ledger is invalid")
        excluded_frame_ids.add(frame_id)
        excluded_counts[row["split"]] += 1
    if any(
        summaries[split]["excluded_ambiguous_images"] != excluded_counts[split]
        for split in excluded_counts
    ):
        raise FreezeError("detector arm exclusions do not match the summary")
    if observed_category_ids != {1, 2}:
        raise FreezeError("detector arm must exercise both frozen categories")
    if set(artifact_bytes) != expected_artifacts:
        raise FreezeError("detector arm COCO files do not match the artifact map")


def validate_generated_fixture_identity(
    receipt: dict,
    output_map: dict[str, str],
    source_paths: dict[str, str],
) -> None:
    if (
        receipt["dataset_id"]
        != "generated-yolox-freeze-mechanism-fixture"
        or receipt["dataset_manifest_sha256"] != "1" * 64
        or receipt["authorization_id"] != "auth-generated-mechanism-only"
        or receipt["authorization_sha256"] != "2" * 64
        or receipt["ontology_sha256"] != "3" * 64
        or receipt["iaa_policy_sha256"] != "4" * 64
        or receipt["candidate_source_license_sha256"] != "0" * 64
        or receipt["source_export_boundary_sha256"] != "5" * 64
        or receipt["resolution_ledger_sha256"]
        != GENERATED_FIXTURE_SOURCE_SHA256_BY_PATH["RESOLUTION-LEDGER.json"]
        or receipt["excluded_images"] != []
        or output_map != GENERATED_FIXTURE_OUTPUT_SHA256_BY_PATH
        or source_paths != GENERATED_FIXTURE_SOURCE_SHA256_BY_PATH
    ):
        raise FreezeError(
            "detector arm is not the canonical generated mechanism fixture"
        )


def _validate_detector_arm_open(
    root_descriptor: int,
    expected_receipt_sha256: str,
    policy: dict,
) -> tuple[dict, str]:
    actual_files, actual_directories = inventory_regular_tree(root_descriptor)
    expected_receipt_sha256 = require_hash(
        expected_receipt_sha256,
        "expected detector arm receipt sha256",
    )
    receipt_bytes = read_regular_bytes_at(
        root_descriptor,
        "DETECTOR-ARM-BOUNDARY.json",
        "detector arm receipt",
    )
    receipt_hash = sha256_bytes(receipt_bytes)
    if receipt_hash != expected_receipt_sha256:
        raise FreezeError("detector arm receipt does not match expected digest")
    receipt = require_exact_keys(
        load_json_bytes(receipt_bytes, "detector arm receipt"),
        DETECTOR_ARM_KEYS,
        "detector arm receipt",
    )
    provenance = policy["candidate_provenance"]
    if (
        receipt["schema_version"] != 1
        or receipt["evidence_kind"] != "ambiguity-safe-detector-training-arm"
        or receipt["candidate_id"] != "yolox-tiny"
        or receipt["candidate_source_revision"] != provenance["source_revision"]
        or receipt["candidate_source_license"] != "Apache-2.0"
        or receipt["candidate_source_registry_sha256"]
        != provenance["source_registry"]["sha256"]
        or receipt["source_export_boundary_sha256"]
        != receipt["expected_export_boundary_sha256"]
        or receipt["ambiguity_policy"]
        != "exclude-any-image-containing-crowd-or-ignore-annotation"
        or receipt["trainer_category_id_mapping"] != {"1": 1, "2": 2}
        or receipt["included_splits"] != ["train", "validation"]
        or receipt["test_split_included"] is not False
        or receipt["checkpoint_accepted"] is not False
        or receipt["trainer_configuration_emitted"] is not False
        or receipt["model_training_performed"] is not False
        or receipt["production_cutover_eligible"] is not False
    ):
        raise FreezeError("detector arm receipt crossed the pre-training boundary")
    for field in (
        "candidate_source_license_sha256",
        "dataset_manifest_sha256",
        "authorization_sha256",
        "ontology_sha256",
        "iaa_policy_sha256",
        "resolution_ledger_sha256",
        "source_export_boundary_sha256",
    ):
        require_hash(receipt[field], field.replace("_", " "))
    require_string(receipt["dataset_id"], "detector arm dataset id")
    require_string(receipt["authorization_id"], "detector arm authorization id")
    source_paths = receipt["source_export_artifact_sha256_by_path"]
    if not isinstance(source_paths, dict) or not source_paths:
        raise FreezeError("source export artifact map is missing")
    source_casefolded = set()
    for relative, digest in source_paths.items():
        relative = canonical_relative_path(relative, "source export artifact path")
        if not allowed_source_export_artifact(relative):
            raise FreezeError("source export contains a forbidden artifact path")
        if relative.casefold() in source_casefolded:
            raise FreezeError("source export artifact paths collide by case")
        source_casefolded.add(relative.casefold())
        require_hash(digest, f"source export artifact hash {relative}")
    output_map, artifact_bytes = validate_artifact_map(
        root_descriptor,
        receipt["output_sha256_by_path"],
        exclude={"DETECTOR-ARM-BOUNDARY.json"},
        actual_files=actual_files,
        actual_directories=actual_directories,
    )
    if not {
        "annotations/instances_train.json",
        "annotations/instances_val.json",
    }.issubset(output_map):
        raise FreezeError("detector arm is missing a train or validation annotation file")
    if (
        source_paths.get("RESOLUTION-LEDGER.json")
        != receipt["resolution_ledger_sha256"]
        or any(
            source_paths.get(relative) != digest
            for relative, digest in output_map.items()
            if relative.startswith("images/")
        )
    ):
        raise FreezeError("detector arm does not match its source export artifacts")
    validate_detector_coco(artifact_bytes, receipt)
    validate_generated_fixture_identity(receipt, output_map, source_paths)
    return receipt, receipt_hash


def validate_detector_arm(
    root: Path,
    expected_receipt_sha256: str,
    policy: dict,
) -> tuple[dict, str]:
    root = Path(os.path.abspath(root.expanduser()))
    require_ignored_output(root)
    try:
        root_descriptor = os.open(root, directory_open_flags())
    except OSError as error:
        raise FreezeError(
            "detector arm root must be a regular non-symlink directory"
        ) from error
    try:
        return _validate_detector_arm_open(
            root_descriptor,
            expected_receipt_sha256,
            policy,
        )
    finally:
        os.close(root_descriptor)


def roots_overlap(first: Path, second: Path) -> bool:
    first = first.resolve()
    second = second.resolve()
    return first == second or first in second.parents or second in first.parents


def freeze_training_run(
    detector_arm_root: Path,
    expected_detector_arm_sha256: str,
    budget_contract_path: Path,
    expected_budget_contract_sha256: str,
    output_root: Path,
) -> dict:
    policy, policy_hash = load_and_verify_policy()
    budget_bytes = read_regular_bytes(budget_contract_path, "budget contract")
    budget_hash = sha256_bytes(budget_bytes)
    if budget_hash != require_hash(
        expected_budget_contract_sha256,
        "expected budget contract sha256",
    ):
        raise FreezeError("budget contract does not match expected digest")
    budget = validate_budget_contract(
        load_json_bytes(budget_bytes, "budget contract")
    )
    implementation_bytes = read_regular_bytes(
        IMPLEMENTATION_PATH,
        "pre-training freeze implementation",
    )
    implementation_hash = sha256_bytes(implementation_bytes)
    arm, arm_hash = validate_detector_arm(
        detector_arm_root,
        expected_detector_arm_sha256,
        policy,
    )

    output_root = Path(os.path.abspath(output_root.expanduser()))
    require_ignored_output(output_root)
    if output_root.is_symlink():
        raise FreezeError("training freeze output root may not be a symlink")
    if roots_overlap(Path(detector_arm_root), output_root):
        raise FreezeError("detector arm and training freeze output may not overlap")
    if output_root.exists():
        if not output_root.is_dir():
            raise FreezeError("training freeze output root must be a directory")
        if any(output_root.iterdir()):
            raise FreezeError("training freeze output root is not empty")

    receipt = {
        "schema_version": 1,
        "freeze_format": "film-room-yolox-training-freeze-v1",
        "evidence_kind": "generated-fixture-yolox-pretraining-freeze-mechanism",
        "freeze_policy": {
            "id": policy["freeze_policy_id"],
            "path": DEFAULT_POLICY.relative_to(ROOT).as_posix(),
            "sha256": policy_hash,
        },
        "freeze_implementation": {
            "path": IMPLEMENTATION_PATH.relative_to(ROOT).as_posix(),
            "sha256": implementation_hash,
        },
        "candidate_provenance": {
            "candidate_id": "yolox-tiny",
            "source_revision": policy["candidate_provenance"]["source_revision"],
            "source_git_tree_sha1": policy["candidate_provenance"][
                "source_git_tree_sha1"
            ],
            "source_archive_sha256": policy["candidate_provenance"][
                "source_archive_sha256"
            ],
            "source_file_content_map_sha256": policy["candidate_provenance"][
                "source_file_content_map_sha256"
            ],
            "mechanism_index_sha256": policy["candidate_provenance"][
                "mechanism_index"
            ]["sha256"],
            "candidate_eligible": False,
            "candidate_selected": False,
        },
        "environment": {
            **policy["environment"],
            "installed_or_runtime_verified": False,
        },
        "training_input": {
            "dataset_id": arm["dataset_id"],
            "dataset_manifest_sha256": arm["dataset_manifest_sha256"],
            "authorization_id": arm["authorization_id"],
            "authorization_sha256": arm["authorization_sha256"],
            "ontology_sha256": arm["ontology_sha256"],
            "iaa_policy_sha256": arm["iaa_policy_sha256"],
            "resolution_ledger_sha256": arm["resolution_ledger_sha256"],
            "source_export_boundary_sha256": arm[
                "source_export_boundary_sha256"
            ],
            "detector_arm_boundary_sha256": arm_hash,
            "detector_arm_artifact_sha256_by_path": arm[
                "output_sha256_by_path"
            ],
            "included_splits": ["train", "validation"],
            "test_split_included": False,
            "mechanically_hash_bound": True,
        },
        "budget_contract": {
            "contract_id": budget["contract_id"],
            "sha256": budget_hash,
            "generated_fixture_only": True,
            "human_or_operator_authorship_authenticated": False,
        },
        "starting_point": budget["starting_point"],
        "training_configuration": budget["training_configuration"],
        "search_budget": budget["search_budget"],
        "product_runtime_budget": budget["product_runtime_budget"],
        "scope_boundary": budget["scope_boundary"],
        "gate_ledger": {
            "pretraining_freeze_receipt_emitted": True,
            "budget_contract_hash_bound": True,
            "human_product_budget_authenticated": False,
            "trainer_imported": False,
            "trainer_invocation_emitted": False,
            "real_training_authorized_by_this_receipt": False,
            "real_training_performed": False,
            "validation_evaluation_authorized": False,
            "locked_test_opened": False,
            "checkpoint_loaded": False,
            "checkpoint_accepted": False,
            "weights_retained": False,
            "candidate_eligible": False,
            "candidate_selected": False,
            "model_quality_demonstrated": False,
            "derived_weight_distribution_allowed": False,
            "production_cutover_eligible": False,
            "windows_native_recovery_supported": False,
        },
    }
    output_root.mkdir(parents=True, exist_ok=True)
    if output_root.is_symlink() or not output_root.is_dir():
        raise FreezeError("training freeze output root must be a regular directory")
    publish_atomic_json_no_overwrite(output_root, receipt)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--detector-arm-root", type=Path, required=True)
    parser.add_argument("--expected-detector-arm-sha256", required=True)
    parser.add_argument("--budget-contract", type=Path, required=True)
    parser.add_argument("--expected-budget-contract-sha256", required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    freeze_training_run(
        args.detector_arm_root,
        args.expected_detector_arm_sha256,
        args.budget_contract,
        args.expected_budget_contract_sha256,
        args.output_root,
    )
    published_root = Path(os.path.abspath(args.output_root.expanduser()))
    receipt_bytes = read_regular_bytes(
        published_root / OUTPUT_NAME,
        "published pre-training freeze receipt",
    )
    print(
        json.dumps(
            {
                "receipt": OUTPUT_NAME,
                "sha256": sha256_bytes(receipt_bytes),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
