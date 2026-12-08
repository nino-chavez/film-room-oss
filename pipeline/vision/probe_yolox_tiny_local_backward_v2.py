#!/usr/bin/env python3
"""Probe one exact YOLOX-Tiny synthetic optimizer step on CPU and MPS.

This is a local training-mechanism probe. It does not invoke the upstream
Trainer, read footage, build a dataset, load a checkpoint, retain weights,
measure detector quality, or change Film Room's shipped detector.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import probe_yolox_tiny_coreml_v2 as boundary


ROOT = Path(__file__).resolve().parents[2]
SOURCE_REVISION = boundary.SOURCE_REVISION
SOURCE_ARCHIVE_SHA256 = boundary.SOURCE_ARCHIVE_SHA256
SOURCE_GIT_TREE_SHA1 = boundary.SOURCE_GIT_TREE_SHA1
SOURCE_FILE_COUNT = boundary.SOURCE_FILE_COUNT
SOURCE_FILE_CONTENT_MAP_SHA256 = boundary.SOURCE_FILE_CONTENT_MAP_SHA256
SOURCE_PROVENANCE_SHA256 = boundary.SOURCE_PROVENANCE_SHA256
TRAINER_MANIFEST_SHA256 = boundary.TRAINER_MANIFEST_SHA256
ENVIRONMENT_INPUT_SHA256 = boundary.ENVIRONMENT_INPUT_SHA256
ENVIRONMENT_LOCK_SHA256 = boundary.ENVIRONMENT_LOCK_SHA256
EXPECTED_PYTHON = boundary.EXPECTED_PYTHON
EXPECTED_TORCH = boundary.EXPECTED_TORCH
EXPECTED_TORCHVISION = boundary.EXPECTED_TORCHVISION
REPOSITORY_BASE_REVISION = "46943a5027f9df6576cf2b4c8eb2dbce845b0345"
MODEL_SEED = 1103
PIXEL_SEED = 8201
INPUT_SIZE = 416
NUM_CLASSES = 2
BATCH_SIZE = 1
LEARNING_RATE = 0.01 / 64.0
EXPECTED_OPTIMIZER_GROUPS = 3
CPU_REPETITIONS = 2
SYNTHETIC_TARGETS = (
    (0.0, 104.0, 120.0, 56.0, 80.0),
    (1.0, 300.0, 300.0, 40.0, 40.0),
)


def require_clean_harness_revision() -> str:
    revision = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("YOLOX local-backward harness revision is invalid")
    status = subprocess.run(
        [
            "git",
            "-C",
            str(ROOT),
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    if status:
        raise ValueError(
            "YOLOX local-backward probe requires a clean exact revision"
        )
    return revision


def parameter_digest(model) -> str:
    digest = hashlib.sha256()
    for name, parameter in sorted(model.named_parameters()):
        tensor = parameter.detach().cpu().contiguous()
        metadata = json.dumps(
            {
                "name": name,
                "dtype": str(tensor.dtype),
                "shape": list(tensor.shape),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        payload = tensor.numpy().tobytes()
        for section in (metadata, payload):
            digest.update(len(section).to_bytes(8, "big"))
            digest.update(section)
    return digest.hexdigest()


def require_finite_scalar(value, label: str) -> float:
    if hasattr(value, "detach"):
        scalar = float(value.detach().cpu().item())
    else:
        scalar = float(value)
    if not math.isfinite(scalar):
        raise ValueError(f"YOLOX {label} is not finite")
    return scalar


def normalized_error(error: Exception) -> str:
    return re.sub(r"\s+", " ", str(error)).strip()[:1000]


def require_mps_fallback_disabled() -> None:
    inherited = os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK", "0")
    if inherited not in ("", "0"):
        raise ValueError(
            "YOLOX local-backward probe forbids MPS CPU fallback"
        )
    os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "0"


def run_device_step(torch, get_exp, source_root: Path, device: str) -> dict:
    started = time.monotonic()
    torch.manual_seed(MODEL_SEED)
    experiment = get_exp(
        str(source_root / "exps" / "default" / "yolox_tiny.py"),
        None,
    )
    experiment.num_classes = NUM_CLASSES
    experiment.warmup_epochs = 0
    model = experiment.get_model()
    if (
        experiment.depth != 0.33
        or experiment.width != 0.375
        or tuple(experiment.input_size) != (INPUT_SIZE, INPUT_SIZE)
        or tuple(experiment.test_size) != (INPUT_SIZE, INPUT_SIZE)
        or experiment.enable_mixup is not False
        or model.head.num_classes != NUM_CLASSES
    ):
        raise ValueError("YOLOX-Tiny experiment boundary changed")

    initial_parameter_digest = parameter_digest(model)
    model = model.to(device).train()
    pixels = torch.rand(
        (BATCH_SIZE, 3, INPUT_SIZE, INPUT_SIZE),
        generator=torch.Generator(device="cpu").manual_seed(PIXEL_SEED),
        dtype=torch.float32,
        device="cpu",
    ).to(device)
    targets = torch.tensor(
        [SYNTHETIC_TARGETS],
        dtype=torch.float32,
        device=device,
    )
    optimizer = experiment.get_optimizer(BATCH_SIZE)
    if len(optimizer.param_groups) != EXPECTED_OPTIMIZER_GROUPS:
        raise ValueError("YOLOX optimizer parameter groups changed")
    learning_rates = {
        float(group["lr"]) for group in optimizer.param_groups
    }
    if learning_rates != {LEARNING_RATE}:
        raise ValueError("YOLOX optimizer learning rate changed")

    optimizer.zero_grad(set_to_none=True)
    output = model(pixels, targets)
    loss_names = (
        "total_loss",
        "iou_loss",
        "conf_loss",
        "cls_loss",
        "num_fg",
    )
    losses = {
        name: require_finite_scalar(output[name], name)
        for name in loss_names
    }
    total_loss = output["total_loss"]
    if total_loss.ndim != 0 or losses["total_loss"] <= 0:
        raise ValueError("YOLOX total loss has an unexpected shape or value")
    total_loss.backward()

    gradient_parameter_count = 0
    nonzero_gradient_parameter_count = 0
    gradient_squared_sum = 0.0
    for parameter in model.parameters():
        if parameter.grad is None:
            continue
        gradient_parameter_count += 1
        gradient = parameter.grad.detach()
        if not torch.isfinite(gradient).all():
            raise ValueError("YOLOX gradient contains a non-finite value")
        if torch.count_nonzero(gradient).item() > 0:
            nonzero_gradient_parameter_count += 1
        gradient_squared_sum += float(
            gradient.float().square().sum().detach().cpu().item()
        )
    if (
        gradient_parameter_count == 0
        or nonzero_gradient_parameter_count == 0
        or not math.isfinite(gradient_squared_sum)
        or gradient_squared_sum <= 0
    ):
        raise ValueError("YOLOX backward pass produced no usable gradient")

    pre_step_parameter_digest = parameter_digest(model)
    optimizer.step()
    post_step_parameter_digest = parameter_digest(model)
    if pre_step_parameter_digest == post_step_parameter_digest:
        raise ValueError("YOLOX optimizer step changed no trainable parameter")

    del optimizer, output, total_loss, targets, pixels, model
    if device == "mps":
        torch.mps.synchronize()
        torch.mps.empty_cache()
    return {
        "status": "supported",
        "device": device,
        "input_shape": [BATCH_SIZE, 3, INPUT_SIZE, INPUT_SIZE],
        "target_shape": [BATCH_SIZE, len(SYNTHETIC_TARGETS), 5],
        "losses": losses,
        "gradient_parameter_count": gradient_parameter_count,
        "nonzero_gradient_parameter_count": (
            nonzero_gradient_parameter_count
        ),
        "gradient_l2_norm": math.sqrt(gradient_squared_sum),
        "initial_parameter_sha256": initial_parameter_digest,
        "pre_step_parameter_sha256": pre_step_parameter_digest,
        "post_step_parameter_sha256": post_step_parameter_digest,
        "optimizer": "torch.optim.SGD",
        "optimizer_group_count": EXPECTED_OPTIMIZER_GROUPS,
        "learning_rate": LEARNING_RATE,
        "parameter_update_observed": True,
        "finite_losses_and_gradients": True,
        "elapsed_seconds_observed": round(time.monotonic() - started, 6),
    }


def require_cpu_reproducibility(results: list[dict]) -> None:
    if len(results) != CPU_REPETITIONS:
        raise ValueError("YOLOX CPU repetition count changed")
    stable_fields = (
        "losses",
        "gradient_parameter_count",
        "nonzero_gradient_parameter_count",
        "gradient_l2_norm",
        "initial_parameter_sha256",
        "pre_step_parameter_sha256",
        "post_step_parameter_sha256",
        "parameter_update_observed",
    )
    first = {key: results[0][key] for key in stable_fields}
    second = {key: results[1][key] for key in stable_fields}
    if first != second:
        raise ValueError("YOLOX CPU optimizer step is not byte reproducible")


def capture_mps_result(callable_) -> dict:
    try:
        return callable_()
    except (NotImplementedError, RuntimeError, ValueError) as error:
        return {
            "status": "contradicted",
            "error_type": type(error).__name__,
            "error": normalized_error(error),
        }


def run_probe(source_archive: Path) -> dict:
    boundary.require_target_platform()
    if platform.python_version() != EXPECTED_PYTHON:
        raise ValueError(
            f"YOLOX local-backward probe requires Python {EXPECTED_PYTHON}, "
            f"not {platform.python_version()}"
        )
    locked_environment = boundary.require_exact_locked_environment()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = require_clean_harness_revision()

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    require_mps_fallback_disabled()

    import torch
    import torchvision

    if torch.__version__ != EXPECTED_TORCH:
        raise ValueError("YOLOX local-backward torch version changed")
    if torchvision.__version__ != EXPECTED_TORCHVISION:
        raise ValueError("YOLOX local-backward torchvision version changed")

    guards = boundary.RuntimeGuards(torch)
    guards.install()
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-local-backward-"
    ) as temporary:
        source_root, symlink_count, materialized_count = (
            boundary.extract_exact_source(
                source_archive,
                Path(temporary),
            )
        )
        boundary.verify_audited_source(source_root, candidate)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.exp import get_exp

                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(True)
                cpu_results = [
                    run_device_step(torch, get_exp, source_root, "cpu")
                    for _ in range(CPU_REPETITIONS)
                ]
                require_cpu_reproducibility(cpu_results)

                if not torch.backends.mps.is_built():
                    mps_result = {
                        "status": "open",
                        "reason": "torch-mps-backend-not-built",
                    }
                elif not torch.backends.mps.is_available():
                    mps_result = {
                        "status": "open",
                        "reason": "mps-not-available-to-probe-process",
                    }
                else:
                    torch.use_deterministic_algorithms(False)
                    mps_result = capture_mps_result(
                        lambda: run_device_step(
                            torch,
                            get_exp,
                            source_root,
                            "mps",
                        )
                    )
        finally:
            sys.path.remove(str(source_root))

    if guards.network_attempts or guards.checkpoint_load_attempts:
        raise ValueError(
            "YOLOX local-backward probe attempted a forbidden operation"
        )
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-random-init-yolox-tiny-local-optimizer-step-"
            "not-trainer-or-model-quality"
        ),
        "recorded_at": "2026-07-25",
        "repository_base_revision": REPOSITORY_BASE_REVISION,
        "harness_revision": harness_revision,
        "candidate": "yolox-tiny",
        "source_revision": SOURCE_REVISION,
        "source_git_tree_sha1": SOURCE_GIT_TREE_SHA1,
        "source_archive_sha256": SOURCE_ARCHIVE_SHA256,
        "source_file_count": SOURCE_FILE_COUNT,
        "source_file_content_map_sha256": SOURCE_FILE_CONTENT_MAP_SHA256,
        "source_provenance_sha256": SOURCE_PROVENANCE_SHA256,
        "trainer_manifest_sha256": TRAINER_MANIFEST_SHA256,
        "environment_input_sha256": ENVIRONMENT_INPUT_SHA256,
        "environment_lock_sha256": ENVIRONMENT_LOCK_SHA256,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "locked_distribution_count": len(locked_environment),
            "all_locked_distribution_versions_matched": True,
            "mps_built": bool(torch.backends.mps.is_built()),
            "mps_available": bool(torch.backends.mps.is_available()),
            "pytorch_mps_cpu_fallback_disabled_before_torch_import": True,
        },
        "configuration": {
            "model_seed": MODEL_SEED,
            "pixel_seed": PIXEL_SEED,
            "input_size": [INPUT_SIZE, INPUT_SIZE],
            "batch_size": BATCH_SIZE,
            "num_classes": NUM_CLASSES,
            "class_order": ["person", "volleyball"],
            "synthetic_targets_cxcywh": [
                list(target) for target in SYNTHETIC_TARGETS
            ],
            "depth": 0.33,
            "width": 0.375,
            "mixup_enabled": False,
            "random_initialization": True,
            "checkpoint": None,
            "upstream_optimizer_factory_used": True,
            "upstream_trainer_invoked": False,
            "cpu_repetitions": CPU_REPETITIONS,
            "cpu_deterministic_algorithms_required": True,
            "mps_deterministic_algorithms_required": False,
        },
        "result": {
            "cpu": {
                "status": "supported",
                "byte_reproducible_across_repetitions": True,
                "repetitions": cpu_results,
            },
            "mps": mps_result,
            "cpu_local_backward_boundary": "supported",
            "mps_local_backward_boundary": mps_result["status"],
            "full_upstream_trainer_port": "not-attempted",
        },
        "guards": {
            "network_attempt_count": len(guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                guards.checkpoint_load_attempts
            ),
            "offline_environment_flags_set": True,
            "source_archive_safe_extraction_passed": True,
            "source_documentation_symlinks_validated_not_materialized": True,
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
