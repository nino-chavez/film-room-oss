#!/usr/bin/env python3
"""Probe one exact YOLOX-Tiny Trainer iteration on CPU and MPS.

The probe applies four audited device ports only to exact disposable upstream
source and invokes the real ``Trainer.train()`` entry point. A fail-closed
synthetic mode disables all production side effects and optional services. This
is not a dataset run, checkpoint run, distributed/AMP port, or quality result.
"""

from __future__ import annotations

import argparse
import builtins
import contextlib
import io
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path
from types import SimpleNamespace

import probe_yolox_tiny_coreml_v2 as boundary
import probe_yolox_tiny_local_backward_v2 as backward
import probe_yolox_tiny_mps_assignment_loss_port_v2 as assignment_port
import probe_yolox_tiny_mps_model_port_v2 as grid_port


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "7af71e45cba64bd48598246d3b689723e637c5b7"
)
PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-mps-single-device-trainer-v2.patch"
)
PATCH_SHA256 = (
    "980746e0eea405d5593fa7bb9a828f0aec3ce3ce62bdedfb3917a4f57d7a3a86"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-mps-assignment-loss-port-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "9bcc273bd4d94fd8a3993f1eca05fadbf4118946acfdef48f457f8dc488e202b"
)
PORT_TARGETS = (
    {
        "path": "yolox/core/trainer.py",
        "original_sha256": (
            "70582ffa9bd084ccd43b2f4cc12f8313a33339a2b8d4b4b80da12b2b2472c41d"
        ),
        "patched_sha256": (
            "ac960b0b9e84402aae6ded23b27e1cfe12123e4968e296a15030a76a1418d474"
        ),
    },
    {
        "path": "yolox/data/__init__.py",
        "original_sha256": (
            "397dc999e094620a9ebcc4c87554522138aea449a98c3bc8b5563843530b4f47"
        ),
        "patched_sha256": (
            "76b4d6768ac69a21448a6bd16ddc27d0ba2959d5e5a8fb8b0d123462a166b270"
        ),
    },
    {
        "path": "yolox/data/data_prefetcher.py",
        "original_sha256": (
            "37f3040017e2dace43072aa14ea3457a9d374c825a43cc02c09f6fa0ee576942"
        ),
        "patched_sha256": (
            "2e55c7b97c4cfce18c0746cbd6892e311cf50de9b847d96a89e6b99ccb60dc29"
        ),
    },
    {
        "path": "yolox/exp/yolox_base.py",
        "original_sha256": (
            "09044d977cb729f42a4a123f6b37c46a8dfeab7e2cc6ba200cbfec4b883fe73c"
        ),
        "patched_sha256": (
            "9a27f56aed24e6504417b64d2f00cb4005382df333b15da79cfd211d0b46fd5e"
        ),
    },
    {
        "path": "yolox/models/yolo_head.py",
        "original_sha256": grid_port.PATCHED_SOURCE_SHA256,
        "patched_sha256": (
            "ad65749783f888f967b989f2545c48190b5eb2cc08b8e099aa210c861ff3ebf6"
        ),
    },
)
LOSS_NAMES = (
    "total_loss",
    "iou_loss",
    "conf_loss",
    "cls_loss",
    "num_fg",
)


class ProbeGuardViolation(Exception):
    """A hard probe-boundary violation that device capture must not absorb."""


class WriteGuards:
    """Block any output or checkpoint write during Trainer construction/run."""

    def __init__(self, torch_module) -> None:
        self.torch = torch_module
        self.attempts: list[str] = []
        self._originals = {}
        self.active = False

    def _block(self, operation: str):
        self.attempts.append(operation)
        raise ProbeGuardViolation(
            f"file output is forbidden in YOLOX Trainer probe: {operation}"
        )

    def audit(self, event: str, args) -> None:
        if not self.active:
            return
        if event == "open":
            mode = args[1] if len(args) > 1 else "r"
            flags = args[2] if len(args) > 2 else 0
            if (
                isinstance(mode, str)
                and any(flag in mode for flag in ("w", "a", "x", "+"))
            ) or (
                isinstance(flags, int)
                and flags
                & (
                    os.O_WRONLY
                    | os.O_RDWR
                    | os.O_CREAT
                    | os.O_TRUNC
                    | os.O_APPEND
                )
            ):
                self._block("audit:open")
        if event in {
            "os.chmod",
            "os.chown",
            "os.link",
            "os.mkdir",
            "os.remove",
            "os.rename",
            "os.rmdir",
            "os.symlink",
            "os.truncate",
            "os.utime",
        }:
            self._block(f"audit:{event}")

    def guarded_open(self, file, mode="r", *args, **kwargs):
        if any(flag in mode for flag in ("w", "a", "x", "+")):
            return self._block(f"open:{mode}")
        return self._originals["open"](file, mode, *args, **kwargs)

    def guarded_os_open(self, path, flags, *args, **kwargs):
        write_flags = (
            os.O_WRONLY
            | os.O_RDWR
            | os.O_CREAT
            | os.O_TRUNC
            | os.O_APPEND
        )
        if flags & write_flags:
            return self._block("os.open")
        return self._originals["os.open"](path, flags, *args, **kwargs)

    def guarded_mkdir(self, *args, **kwargs):
        return self._block("os.mkdir")

    def guarded_makedirs(self, *args, **kwargs):
        return self._block("os.makedirs")

    def guarded_torch_save(self, *args, **kwargs):
        return self._block("torch.save")

    def install(self) -> None:
        self._originals = {
            "open": builtins.open,
            "io.open": io.open,
            "os.open": os.open,
            "os.mkdir": os.mkdir,
            "os.makedirs": os.makedirs,
            "torch.save": self.torch.save,
            "torch.serialization.save": self.torch.serialization.save,
        }
        sys.addaudithook(self.audit)
        self.active = True
        builtins.open = self.guarded_open
        io.open = self.guarded_open
        os.open = self.guarded_os_open
        os.mkdir = self.guarded_mkdir
        os.makedirs = self.guarded_makedirs
        self.torch.save = self.guarded_torch_save
        self.torch.serialization.save = self.guarded_torch_save

    def restore(self) -> None:
        self.active = False
        builtins.open = self._originals["open"]
        io.open = self._originals["io.open"]
        os.open = self._originals["os.open"]
        os.mkdir = self._originals["os.mkdir"]
        os.makedirs = self._originals["os.makedirs"]
        self.torch.save = self._originals["torch.save"]
        self.torch.serialization.save = self._originals[
            "torch.serialization.save"
        ]


class SyntheticLoader:
    """One already-batched item with the shape expected by DataPrefetcher."""

    def __init__(self, pixels, targets) -> None:
        self.pixels = pixels
        self.targets = targets

    def __iter__(self):
        yield self.pixels, self.targets, None, None

    def __len__(self) -> int:
        return 1


def apply_exact_trainer_port(source_root: Path) -> list[dict]:
    patch = boundary.read_regular_file(
        PATCH_PATH,
        "YOLOX single-device Trainer patch",
    )
    if boundary.sha256_bytes(patch) != PATCH_SHA256:
        raise ValueError("YOLOX single-device Trainer patch digest changed")

    for target in PORT_TARGETS:
        current = boundary.read_regular_file(
            source_root / target["path"],
            f"YOLOX Trainer port original {target['path']}",
        )
        if boundary.sha256_bytes(current) != target["original_sha256"]:
            raise ValueError(
                f"YOLOX Trainer port original changed: {target['path']}"
            )
    subprocess.run(
        ["git", "apply", "--check", str(PATCH_PATH)],
        cwd=source_root,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "apply", str(PATCH_PATH)],
        cwd=source_root,
        check=True,
        capture_output=True,
        text=True,
    )

    receipts = []
    for target in PORT_TARGETS:
        patched = boundary.read_regular_file(
            source_root / target["path"],
            f"YOLOX Trainer port patched {target['path']}",
        )
        if boundary.sha256_bytes(patched) != target["patched_sha256"]:
            raise ValueError(
                f"YOLOX Trainer port patched bytes changed: {target['path']}"
            )
        receipts.append(
            {
                **target,
                "temporary_extracted_source_only": True,
            }
        )
    return receipts


def require_finite_losses(trainer) -> dict[str, float]:
    losses = {}
    for name in LOSS_NAMES:
        value = trainer.meter[name].latest
        losses[name] = backward.require_finite_scalar(value, name)
    if losses["total_loss"] <= 0:
        raise ValueError("YOLOX Trainer total loss must be positive")
    return losses


def gradient_receipt(torch, model) -> tuple[int, int, float]:
    gradient_parameter_count = 0
    nonzero_gradient_parameter_count = 0
    gradient_squared_sum = 0.0
    for parameter in model.parameters():
        if parameter.grad is None:
            continue
        gradient_parameter_count += 1
        gradient = parameter.grad.detach()
        if not torch.isfinite(gradient).all():
            raise ValueError("YOLOX Trainer gradient is not finite")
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
        raise ValueError("YOLOX Trainer produced no usable gradient")
    return (
        gradient_parameter_count,
        nonzero_gradient_parameter_count,
        math.sqrt(gradient_squared_sum),
    )


def run_trainer_iteration(
    torch,
    get_exp,
    source_root: Path,
    device: str,
) -> dict:
    started = time.monotonic()
    torch.manual_seed(backward.MODEL_SEED)
    experiment = get_exp(
        str(source_root / "exps" / "default" / "yolox_tiny.py"),
        None,
    )
    experiment.num_classes = backward.NUM_CLASSES
    experiment.warmup_epochs = 0
    experiment.no_aug_epochs = 0
    experiment.max_epoch = 1
    experiment.ema = False
    experiment.save_history_ckpt = False
    experiment.print_interval = 100
    experiment.output_dir = str(source_root / "forbidden-trainer-output")
    model = experiment.get_model()
    if (
        experiment.depth != 0.33
        or experiment.width != 0.375
        or tuple(experiment.input_size)
        != (backward.INPUT_SIZE, backward.INPUT_SIZE)
        or experiment.enable_mixup is not False
        or model.head.num_classes != backward.NUM_CLASSES
    ):
        raise ValueError("YOLOX-Tiny Trainer experiment boundary changed")

    initial_parameter_digest = backward.parameter_digest(model)
    pixels = torch.rand(
        (
            backward.BATCH_SIZE,
            3,
            backward.INPUT_SIZE,
            backward.INPUT_SIZE,
        ),
        generator=torch.Generator(device="cpu").manual_seed(
            backward.PIXEL_SEED
        ),
        dtype=torch.float32,
        device="cpu",
    )
    targets = torch.tensor(
        [backward.SYNTHETIC_TARGETS],
        dtype=torch.float32,
        device="cpu",
    )
    loader = SyntheticLoader(pixels, targets)

    def get_synthetic_loader(self, **kwargs):
        if kwargs != {
            "batch_size": backward.BATCH_SIZE,
            "is_distributed": False,
            "no_aug": False,
            "cache_img": False,
        }:
            raise ValueError("YOLOX Trainer loader request changed")
        return loader

    experiment.get_data_loader = types.MethodType(
        get_synthetic_loader,
        experiment,
    )
    pre_step = {}

    def observe_step(observed_model, observed_optimizer):
        if observed_model is not model:
            raise ValueError("YOLOX Trainer observer model changed")
        pre_step["call_count"] = pre_step.get("call_count", 0) + 1
        pre_step["learning_rates"] = [
            float(group["lr"])
            for group in observed_optimizer.param_groups
        ]
        pre_step["parameter_sha256"] = backward.parameter_digest(
            observed_model
        )
    arguments = SimpleNamespace(
        batch_size=backward.BATCH_SIZE,
        cache=False,
        ckpt=None,
        device=device,
        exp_file="exact-yolox-tiny-source",
        experiment_name="synthetic-trainer-probe",
        fp16=False,
        logger="none",
        occupy=False,
        resume=False,
        start_epoch=None,
        synthetic_probe=True,
        synthetic_step_observer=observe_step,
    )

    output_path = Path(experiment.output_dir)
    if output_path.exists():
        raise ValueError("YOLOX Trainer probe output pre-exists")
    write_guards = WriteGuards(torch)
    write_guards.install()
    try:
        try:
            trainer = experiment.get_trainer(arguments)
            trainer.train()
        except Exception as error:
            fallback_attempts = (
                model.head.synthetic_cpu_fallback_attempts
            )
            if write_guards.attempts:
                raise ProbeGuardViolation(
                    "YOLOX Trainer attempted forbidden output"
                ) from error
            if fallback_attempts:
                raise ProbeGuardViolation(
                    "YOLOX Trainer attempted CPU assignment fallback"
                ) from error
            raise
    finally:
        write_guards.restore()

    if write_guards.attempts:
        raise ValueError("YOLOX Trainer attempted an output side effect")
    if output_path.exists():
        raise ValueError("YOLOX Trainer emitted an output path")
    source_cpu_fallback_attempts = (
        trainer.model.head.synthetic_cpu_fallback_attempts
    )
    if (
        trainer.max_iter != 1
        or trainer.max_epoch != 1
        or trainer.epoch != 0
        or trainer.iter != 0
        or trainer.device != device
        or trainer.scaler.is_enabled()
        or trainer.is_distributed
        or hasattr(trainer, "evaluator")
        or trainer.prefetcher.stream is not None
        or len(trainer.optimizer.param_groups)
        != backward.EXPECTED_OPTIMIZER_GROUPS
        or source_cpu_fallback_attempts != 0
    ):
        raise ValueError("YOLOX Trainer single-iteration state changed")

    losses = require_finite_losses(trainer)
    (
        gradient_parameter_count,
        nonzero_gradient_parameter_count,
        gradient_l2_norm,
    ) = gradient_receipt(torch, trainer.model)
    pre_step_digest = pre_step.get("parameter_sha256")
    post_step_digest = backward.parameter_digest(trainer.model)
    if (
        not pre_step_digest
        or pre_step.get("call_count") != 1
        or pre_step_digest == post_step_digest
        or initial_parameter_digest != pre_step_digest
    ):
        raise ValueError(
            "YOLOX Trainer optimizer did not perform the expected first step"
        )

    del trainer, model, loader, targets, pixels, experiment
    if device == "mps":
        torch.mps.synchronize()
        torch.mps.empty_cache()
    return {
        "status": "supported",
        "device": device,
        "trainer_entry_point": "yolox.core.Trainer.train",
        "epoch_count": 1,
        "iteration_count": 1,
        "input_shape": [
            backward.BATCH_SIZE,
            3,
            backward.INPUT_SIZE,
            backward.INPUT_SIZE,
        ],
        "target_shape": [
            backward.BATCH_SIZE,
            len(backward.SYNTHETIC_TARGETS),
            5,
        ],
        "losses": losses,
        "gradient_parameter_count": gradient_parameter_count,
        "nonzero_gradient_parameter_count": (
            nonzero_gradient_parameter_count
        ),
        "gradient_l2_norm": gradient_l2_norm,
        "initial_parameter_sha256": initial_parameter_digest,
        "pre_step_parameter_sha256": pre_step_digest,
        "post_step_parameter_sha256": post_step_digest,
        "parameter_update_observed": True,
        "finite_losses_and_gradients": True,
        "optimizer": "torch.optim.SGD",
        "optimizer_group_count": backward.EXPECTED_OPTIMIZER_GROUPS,
        "initial_learning_rate": backward.LEARNING_RATE,
        "optimizer_step_learning_rates": pre_step["learning_rates"],
        "optimizer_step_call_count": pre_step["call_count"],
        "amp_enabled": False,
        "distributed": False,
        "prefetcher_mode": "synchronous-device-neutral",
        "output_attempt_count": len(write_guards.attempts),
        "output_path_created": False,
        "source_cpu_assignment_fallback_attempt_count": (
            source_cpu_fallback_attempts
        ),
        "elapsed_seconds_observed": round(time.monotonic() - started, 6),
    }


def run_probe(source_archive: Path) -> dict:
    grid_port.require_fresh_runtime_modules()
    boundary.require_target_platform()
    if platform.python_version() != backward.EXPECTED_PYTHON:
        raise ValueError(
            "YOLOX Trainer probe requires Python "
            f"{backward.EXPECTED_PYTHON}"
        )
    locked_environment = boundary.require_exact_locked_environment()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = backward.require_clean_harness_revision()
    backward.require_mps_fallback_disabled()

    baseline_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "YOLOX MPS assignment/loss support receipt",
    )
    if boundary.sha256_bytes(baseline_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("YOLOX MPS assignment/loss receipt changed")
    baseline = json.loads(baseline_data.decode("utf-8"))
    if (
        baseline["harness_revision"]
        != "e14317209c5d512b2a3149b7a7e5de002ff8b323"
        or baseline["result"]["mps_assignment_loss_port_boundary"]
        != "supported"
        or baseline["result"][
            "stable_cpu_oracle_fields_match_one_line_port"
        ]
        is not True
    ):
        raise ValueError("YOLOX MPS assignment/loss boundary changed")

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["YOLOX_SYNTHETIC_TRAINER_PROBE"] = "1"
    sys.dont_write_bytecode = True

    import torch
    import torchvision

    if torch.__version__ != backward.EXPECTED_TORCH:
        raise ValueError("YOLOX Trainer torch version changed")
    if torchvision.__version__ != backward.EXPECTED_TORCHVISION:
        raise ValueError("YOLOX Trainer torchvision version changed")
    if not torch.backends.mps.is_built() or not torch.backends.mps.is_available():
        raise ValueError("YOLOX Trainer probe requires available MPS")

    runtime_guards = boundary.RuntimeGuards(torch)
    runtime_guards.install()
    imported_source_modules = {}
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-mps-trainer-loop-"
    ) as temporary:
        source_root, symlink_count, materialized_count = (
            boundary.extract_exact_source(
                source_archive,
                Path(temporary),
            )
        )
        boundary.verify_audited_source(source_root, candidate)
        grid_receipt = grid_port.apply_exact_port(source_root)
        assignment_loss_receipts = (
            assignment_port.apply_exact_assignment_loss_port(source_root)
        )
        trainer_receipts = apply_exact_trainer_port(source_root)
        previous_sys_path = list(sys.path)
        previous_modules = set(sys.modules)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.exp import get_exp

                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(True)
                cpu_result = run_trainer_iteration(
                    torch,
                    get_exp,
                    source_root,
                    "cpu",
                )
                cpu_parity = (
                    grid_port.stable_cpu_result(cpu_result)
                    == grid_port.stable_cpu_result(
                        baseline["result"]["cpu"]
                    )
                )
                if not cpu_parity:
                    raise ValueError(
                        "YOLOX Trainer changed the stable CPU oracle"
                    )

                for module_name in (
                    "yolox",
                    "yolox.core.trainer",
                    "yolox.data",
                    "yolox.data.data_prefetcher",
                    "yolox.exp.yolox_base",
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
                    lambda: run_trainer_iteration(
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

    if (
        runtime_guards.network_attempts
        or runtime_guards.checkpoint_load_attempts
    ):
        raise ValueError("YOLOX Trainer attempted a forbidden operation")
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-tiny-hash-pinned-single-device-trainer-loop-"
            "not-production-training-or-model-quality"
        ),
        "recorded_at": "2026-07-26",
        "repository_base_revision": REPOSITORY_BASE_REVISION,
        "harness_revision": harness_revision,
        "candidate": "yolox-tiny",
        "source_revision": boundary.SOURCE_REVISION,
        "source_archive_sha256": boundary.SOURCE_ARCHIVE_SHA256,
        "source_file_content_map_sha256": (
            boundary.SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "assignment_loss_receipt_sha256": BASELINE_RECEIPT_SHA256,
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
            "python_bytecode_output_disabled": True,
            "dataset_dependencies_skipped_only_in_synthetic_probe": True,
        },
        "ports": {
            "grid": grid_receipt,
            "assignment_loss_patch_sha256": assignment_port.PATCH_SHA256,
            "assignment_loss": assignment_loss_receipts,
            "single_device_trainer_patch_sha256": PATCH_SHA256,
            "single_device_trainer": trainer_receipts,
        },
        "executed_source_modules": imported_source_modules,
        "result": {
            "cpu": cpu_result,
            "stable_cpu_oracle_fields_match_assignment_loss_receipt": (
                cpu_parity
            ),
            "mps": mps_result,
            "mps_single_device_trainer_loop_boundary": mps_result["status"],
            "production_trainer_port": "open",
            "amp_training_port": "not-attempted",
            "distributed_training_port": "not-attempted",
            "checkpoint_resume_save_port": "not-attempted",
            "evaluation_ema_port": "not-attempted",
            "random_resize_runtime_port": "patched-not-executed",
            "oom_fallback_port": "not-attempted",
            "multi_iteration_epoch_stability": "not-attempted",
            "decoded_mps_inference_port": "not-attempted",
        },
        "guards": {
            "network_attempt_count": len(runtime_guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                runtime_guards.checkpoint_load_attempts
            ),
            "trainer_output_attempt_count": (
                cpu_result["output_attempt_count"]
                + mps_result.get("output_attempt_count", 0)
            ),
            "source_cpu_assignment_fallback_attempt_count": (
                cpu_result[
                    "source_cpu_assignment_fallback_attempt_count"
                ]
                + mps_result.get(
                    "source_cpu_assignment_fallback_attempt_count",
                    0,
                )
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
        "synthetic_trainer_iteration_performed": True,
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
