#!/usr/bin/env python3
"""Probe hash-pinned YOLOX MPS assignment/loss type conversions.

This applies the preserved grid port plus two additional device/dtype
conversions only to exact disposable source. It remains a model/loss mechanism
probe, not a Trainer port, dataset run, checkpoint run, or quality evaluation.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import platform
import sys
import tempfile
from pathlib import Path

import probe_yolox_tiny_coreml_v2 as boundary
import probe_yolox_tiny_local_backward_v2 as backward
import probe_yolox_tiny_mps_model_port_v2 as grid_port


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "1a144de9253b4b3e73242142b59ef235dc4637d2"
)
PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-mps-assignment-loss-types-v2.patch"
)
PATCH_SHA256 = (
    "ea42d9744a62231ec760e70f0f0fabc1a2e4f75b259cf51bad870651c33d1ec5"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-mps-model-port-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "33d2240531b413dec1eb74002080643569e7d92781802aff4cfa1bdd79c4124b"
)
PORT_TARGETS = (
    {
        "path": "yolox/utils/boxes.py",
        "original_sha256": (
            "564fc1605b14ebe7414c42f7098adb70647e27f3d796df8dc4611795e78e3a86"
        ),
        "patched_sha256": (
            "4093c208d17dd771bb60a007c30bc05ec7b3eb875556f1cfae214a2ea28a5eea"
        ),
        "original": b"(tl < br).type(tl.type()).prod(dim=2)",
        "patched": b"(tl < br).type_as(tl).prod(dim=2)",
    },
    {
        "path": "yolox/models/losses.py",
        "original_sha256": (
            "7fa685fb4653bab69d5880c3f749edeb8a4cabfe71fadf0acc5151c2eaa75702"
        ),
        "patched_sha256": (
            "f0379a4e6d6b637b79035cb6579834123e169ce9ecd264d1ed8e57e58d65887d"
        ),
        "original": b"(tl < br).type(tl.type()).prod(dim=1)",
        "patched": b"(tl < br).type_as(tl).prod(dim=1)",
    },
)


def replace_exact_target(data: bytes, target: dict) -> bytes:
    original = target["original"]
    patched = target["patched"]
    if data.count(original) != 1:
        raise ValueError(
            f"YOLOX MPS port requires one exact site in {target['path']}"
        )
    if patched in data:
        raise ValueError(
            f"YOLOX MPS port target is already patched: {target['path']}"
        )
    return data.replace(original, patched, 1)


def apply_exact_assignment_loss_port(source_root: Path) -> list[dict]:
    patch_data = boundary.read_regular_file(
        PATCH_PATH,
        "YOLOX MPS assignment/loss patch",
    )
    if boundary.sha256_bytes(patch_data) != PATCH_SHA256:
        raise ValueError("YOLOX MPS assignment/loss patch digest changed")

    receipts = []
    for target in PORT_TARGETS:
        path = source_root / target["path"]
        original = boundary.read_regular_file(
            path,
            f"YOLOX MPS port target {target['path']}",
        )
        if (
            boundary.sha256_bytes(original)
            != target["original_sha256"]
        ):
            raise ValueError(
                f"YOLOX MPS original digest changed: {target['path']}"
            )
        patched = replace_exact_target(original, target)
        if (
            boundary.sha256_bytes(patched)
            != target["patched_sha256"]
        ):
            raise ValueError(
                f"YOLOX MPS patched digest changed: {target['path']}"
            )
        grid_port.write_pinned_temporary_source(path, patched)
        if boundary.read_regular_file(
            path,
            f"patched YOLOX MPS port target {target['path']}",
        ) != patched:
            raise ValueError(
                f"YOLOX MPS patch did not persist: {target['path']}"
            )
        receipts.append(
            {
                "target": target["path"],
                "original_sha256": target["original_sha256"],
                "patched_sha256": target["patched_sha256"],
                "replacement_count": 1,
                "temporary_extracted_source_only": True,
            }
        )
    return receipts


def run_probe(source_archive: Path) -> dict:
    grid_port.require_fresh_runtime_modules()
    boundary.require_target_platform()
    if platform.python_version() != backward.EXPECTED_PYTHON:
        raise ValueError(
            "YOLOX MPS assignment/loss port requires Python "
            f"{backward.EXPECTED_PYTHON}"
        )
    locked_environment = boundary.require_exact_locked_environment()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = backward.require_clean_harness_revision()
    backward.require_mps_fallback_disabled()

    baseline_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "YOLOX one-line MPS port receipt",
    )
    if boundary.sha256_bytes(baseline_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("YOLOX one-line MPS port receipt changed")
    baseline = json.loads(baseline_data.decode("utf-8"))
    if (
        baseline["result"]["cpu_oracle_byte_identical_to_unpatched_receipt"]
        is not True
        or baseline["result"]["mps_model_loss_port_boundary"]
        != "contradicted"
        or baseline["harness_revision"]
        != "700f3dae8a73aef2fabdab1c663c047f88fb61fa"
    ):
        raise ValueError("YOLOX one-line MPS port boundary changed")

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

    import torch
    import torchvision

    if torch.__version__ != backward.EXPECTED_TORCH:
        raise ValueError("YOLOX MPS assignment/loss torch version changed")
    if torchvision.__version__ != backward.EXPECTED_TORCHVISION:
        raise ValueError(
            "YOLOX MPS assignment/loss torchvision version changed"
        )
    if not torch.backends.mps.is_built() or not torch.backends.mps.is_available():
        raise ValueError("YOLOX MPS assignment/loss port requires MPS")

    guards = boundary.RuntimeGuards(torch)
    guards.install()
    imported_source_modules = {}
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-mps-assignment-loss-port-"
    ) as temporary:
        source_root, symlink_count, materialized_count = (
            boundary.extract_exact_source(
                source_archive,
                Path(temporary),
            )
        )
        boundary.verify_audited_source(source_root, candidate)
        grid_receipt = grid_port.apply_exact_port(source_root)
        assignment_loss_receipts = apply_exact_assignment_loss_port(
            source_root
        )
        previous_sys_path = list(sys.path)
        previous_modules = set(sys.modules)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.exp import get_exp

                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(True)
                cpu_result = backward.run_device_step(
                    torch,
                    get_exp,
                    source_root,
                    "cpu",
                )
                baseline_cpu = baseline["result"]["cpu"]
                cpu_parity = (
                    grid_port.stable_cpu_result(cpu_result)
                    == grid_port.stable_cpu_result(baseline_cpu)
                )
                if not cpu_parity:
                    raise ValueError(
                        "YOLOX assignment/loss port changed CPU oracle"
                    )
                for module_name in (
                    "yolox",
                    "yolox.models.yolo_head",
                    "yolox.models.losses",
                    "yolox.utils.boxes",
                    "yolox_tiny",
                ):
                    imported_source_modules[module_name] = (
                        grid_port.require_imported_module_under_source(
                            module_name,
                            source_root,
                        )
                    )

                torch.use_deterministic_algorithms(False)
                mps_result = backward.capture_mps_result(
                    lambda: backward.run_device_step(
                        torch,
                        get_exp,
                        source_root,
                        "mps",
                    )
                )
        finally:
            sys.path[:] = previous_sys_path
            for module_name in set(sys.modules) - previous_modules:
                if (
                    module_name == "yolox"
                    or module_name.startswith("yolox.")
                    or module_name == "yolox_tiny"
                ):
                    del sys.modules[module_name]

    if guards.network_attempts or guards.checkpoint_load_attempts:
        raise ValueError(
            "YOLOX MPS assignment/loss port attempted forbidden operation"
        )
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-tiny-hash-pinned-mps-assignment-loss-port-"
            "not-full-trainer-or-model-quality"
        ),
        "recorded_at": "2026-07-25",
        "repository_base_revision": REPOSITORY_BASE_REVISION,
        "harness_revision": harness_revision,
        "candidate": "yolox-tiny",
        "source_revision": boundary.SOURCE_REVISION,
        "source_archive_sha256": boundary.SOURCE_ARCHIVE_SHA256,
        "source_file_content_map_sha256": (
            boundary.SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "one_line_port_receipt_sha256": BASELINE_RECEIPT_SHA256,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "locked_distribution_count": len(locked_environment),
            "all_locked_distribution_versions_matched": True,
            "mps_built": True,
            "mps_available": True,
            "pytorch_mps_cpu_fallback_disabled_before_torch_import": True,
        },
        "ports": {
            "grid": grid_receipt,
            "assignment_loss_patch_sha256": PATCH_SHA256,
            "assignment_loss": assignment_loss_receipts,
        },
        "executed_source_modules": imported_source_modules,
        "result": {
            "cpu": cpu_result,
            "stable_cpu_oracle_fields_match_one_line_port": cpu_parity,
            "mps": mps_result,
            "mps_assignment_loss_port_boundary": mps_result["status"],
            "full_upstream_trainer_port": "not-attempted",
            "decoded_mps_inference_port": "not-attempted",
        },
        "guards": {
            "network_attempt_count": len(guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                guards.checkpoint_load_attempts
            ),
            "source_archive_safe_extraction_passed": True,
            "exact_unpatched_source_verified_before_ports": True,
            "source_symlink_count": symlink_count,
            "materialized_regular_file_count": materialized_count,
        },
        "real_footage_accessed": False,
        "dataset_created": False,
        "human_annotation_used": False,
        "checkpoint_loaded": False,
        "synthetic_optimizer_step_performed": True,
        "real_training_run_performed": False,
        "trained_weights_retained": False,
        "model_quality_measured": False,
        "candidate_selected": False,
        "production_cutover_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-archive", type=Path, required=True)
    args = parser.parse_args()
    receipt = run_probe(args.source_archive)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
