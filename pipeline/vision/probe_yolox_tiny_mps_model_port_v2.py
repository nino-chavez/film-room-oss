#!/usr/bin/env python3
"""Probe one hash-pinned YOLOX-Tiny MPS model/loss source port.

The exact upstream archive is validated first. One tracked patch is then
applied only to the disposable extracted source. This does not port or invoke
the upstream Trainer, access footage, load a checkpoint, or retain weights.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import platform
import stat
import sys
import tempfile
from pathlib import Path

import probe_yolox_tiny_coreml_v2 as boundary
import probe_yolox_tiny_local_backward_v2 as backward


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "f1e098a821209b1cc6fcf02e4b6c6c884575ba35"
)
PORT_TARGET = "yolox/models/yolo_head.py"
ORIGINAL_SOURCE_SHA256 = (
    "0275bcdeb1b1d5dbd3172fc4897c75cb161f707843983bf582fb087676f969c2"
)
PATCHED_SOURCE_SHA256 = (
    "a0b13ef37fb17e802cd7ac3a1ef40b1aeb5b296a636cee1c9df69a7769c19bb6"
)
PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-mps-grid-device-v2.patch"
)
PATCH_SHA256 = (
    "2d09fb7c6cd07fc532aa561ca11aed505965d673e60cd4bd5abbcb755e0f59dc"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-local-backward-feasibility-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "936e0a590d1dfc70ec3df193a5f2afebc98f101744ab600e3abde29017f04858"
)
ORIGINAL_FRAGMENT = (
    b"grid = torch.stack((xv, yv), 2).view(1, 1, hsize, wsize, "
    b"2).type(dtype)"
)
PATCHED_FRAGMENT = (
    b"grid = torch.stack((xv, yv), 2).view(1, 1, hsize, wsize, "
    b"2).type_as(output)"
)
CPU_PARITY_FIELDS = (
    "losses",
    "gradient_parameter_count",
    "nonzero_gradient_parameter_count",
    "gradient_l2_norm",
    "initial_parameter_sha256",
    "pre_step_parameter_sha256",
    "post_step_parameter_sha256",
    "parameter_update_observed",
)


def require_fresh_runtime_modules() -> None:
    forbidden = sorted(
        name
        for name in sys.modules
        if name == "torch"
        or name.startswith("torch.")
        or name == "yolox"
        or name.startswith("yolox.")
        or name == "yolox_tiny"
    )
    if forbidden:
        raise ValueError(
            "YOLOX MPS port requires a fresh process before Torch/YOLOX "
            f"imports: {forbidden}"
        )


def require_imported_module_under_source(
    module_name: str,
    source_root: Path,
) -> str:
    module = sys.modules.get(module_name)
    module_file = getattr(module, "__file__", None)
    if module is None or not module_file:
        raise ValueError(
            f"YOLOX MPS port did not import required module {module_name}"
        )
    resolved_root = source_root.resolve(strict=True)
    resolved_file = Path(module_file).resolve(strict=True)
    try:
        relative = resolved_file.relative_to(resolved_root)
    except ValueError as error:
        raise ValueError(
            f"YOLOX MPS port imported {module_name} outside exact source"
        ) from error
    return relative.as_posix()


def replace_exact_fragment(data: bytes) -> bytes:
    if data.count(ORIGINAL_FRAGMENT) != 1:
        raise ValueError(
            "YOLOX MPS port requires exactly one original grid conversion"
        )
    if PATCHED_FRAGMENT in data:
        raise ValueError("YOLOX MPS port target is already patched")
    return data.replace(ORIGINAL_FRAGMENT, PATCHED_FRAGMENT, 1)


def write_pinned_temporary_source(path: Path, data: bytes) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("YOLOX MPS port target must be a regular file")
        written = 0
        while written < len(data):
            count = os.write(descriptor, data[written:])
            if count <= 0:
                raise ValueError("YOLOX MPS port target write failed")
            written += count
        os.fsync(descriptor)
        after = os.fstat(descriptor)
        if after.st_size != len(data):
            raise ValueError("YOLOX MPS port target write was incomplete")
    finally:
        os.close(descriptor)


def apply_exact_port(source_root: Path) -> dict:
    patch_data = boundary.read_regular_file(
        PATCH_PATH,
        "YOLOX MPS model/loss port patch",
    )
    if boundary.sha256_bytes(patch_data) != PATCH_SHA256:
        raise ValueError("YOLOX MPS model/loss port patch digest changed")
    target = source_root / PORT_TARGET
    original = boundary.read_regular_file(
        target,
        "YOLOX MPS model/loss port target",
    )
    if boundary.sha256_bytes(original) != ORIGINAL_SOURCE_SHA256:
        raise ValueError("YOLOX MPS model/loss port target digest changed")
    patched = replace_exact_fragment(original)
    if boundary.sha256_bytes(patched) != PATCHED_SOURCE_SHA256:
        raise ValueError("YOLOX MPS model/loss patched digest changed")
    write_pinned_temporary_source(target, patched)
    verified = boundary.read_regular_file(
        target,
        "patched YOLOX MPS model/loss port target",
    )
    if verified != patched:
        raise ValueError("YOLOX MPS model/loss patch did not persist exactly")
    return {
        "target": PORT_TARGET,
        "original_sha256": ORIGINAL_SOURCE_SHA256,
        "patched_sha256": PATCHED_SOURCE_SHA256,
        "patch_sha256": PATCH_SHA256,
        "replacement_count": 1,
        "temporary_extracted_source_only": True,
    }


def stable_cpu_result(result: dict) -> dict:
    return {field: result[field] for field in CPU_PARITY_FIELDS}


def run_probe(source_archive: Path) -> dict:
    require_fresh_runtime_modules()
    boundary.require_target_platform()
    if platform.python_version() != backward.EXPECTED_PYTHON:
        raise ValueError(
            "YOLOX MPS model/loss port requires Python "
            f"{backward.EXPECTED_PYTHON}"
        )
    locked_environment = boundary.require_exact_locked_environment()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = backward.require_clean_harness_revision()
    backward.require_mps_fallback_disabled()

    baseline_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "YOLOX unpatched local-backward receipt",
    )
    if boundary.sha256_bytes(baseline_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("YOLOX unpatched local-backward receipt changed")
    baseline = json.loads(baseline_data.decode("utf-8"))
    if (
        baseline["result"]["cpu_local_backward_boundary"] != "supported"
        or baseline["result"]["mps_local_backward_boundary"]
        != "contradicted"
        or baseline["harness_revision"]
        != "295cc2360b4f93512cf953d5e1d972b4185da627"
    ):
        raise ValueError("YOLOX unpatched local-backward boundary changed")

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

    import torch
    import torchvision

    if torch.__version__ != backward.EXPECTED_TORCH:
        raise ValueError("YOLOX MPS model/loss port torch version changed")
    if torchvision.__version__ != backward.EXPECTED_TORCHVISION:
        raise ValueError(
            "YOLOX MPS model/loss port torchvision version changed"
        )
    if not torch.backends.mps.is_built() or not torch.backends.mps.is_available():
        raise ValueError("YOLOX MPS model/loss port requires available MPS")

    guards = boundary.RuntimeGuards(torch)
    guards.install()
    imported_source_modules = {}
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-mps-model-port-"
    ) as temporary:
        source_root, symlink_count, materialized_count = (
            boundary.extract_exact_source(
                source_archive,
                Path(temporary),
            )
        )
        boundary.verify_audited_source(source_root, candidate)
        port = apply_exact_port(source_root)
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
                baseline_cpu = baseline["result"]["cpu"]["repetitions"][0]
                cpu_parity = (
                    stable_cpu_result(cpu_result)
                    == stable_cpu_result(baseline_cpu)
                )
                if not cpu_parity:
                    raise ValueError(
                        "YOLOX MPS port changed the frozen CPU oracle"
                    )
                for module_name in (
                    "yolox",
                    "yolox.models.yolo_head",
                    "yolox_tiny",
                ):
                    imported_source_modules[module_name] = (
                        require_imported_module_under_source(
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
            "YOLOX MPS model/loss port attempted a forbidden operation"
        )
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-tiny-hash-pinned-mps-model-loss-port-"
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
        "unpatched_receipt_sha256": BASELINE_RECEIPT_SHA256,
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
        "port": port,
        "executed_source_modules": imported_source_modules,
        "result": {
            "cpu": cpu_result,
            "cpu_oracle_byte_identical_to_unpatched_receipt": cpu_parity,
            "mps": mps_result,
            "mps_model_loss_port_boundary": mps_result["status"],
            "full_upstream_trainer_port": "not-attempted",
            "decoded_mps_inference_port": "not-attempted",
        },
        "guards": {
            "network_attempt_count": len(guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                guards.checkpoint_load_attempts
            ),
            "source_archive_safe_extraction_passed": True,
            "exact_unpatched_source_verified_before_port": True,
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
