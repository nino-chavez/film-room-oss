#!/usr/bin/env python3
"""Prove pickle-free epoch-boundary recovery on generated YOLOX data."""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.metadata
import json
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import probe_yolox_tiny_coreml_v2 as boundary
import probe_yolox_tiny_local_backward_v2 as backward
import probe_yolox_tiny_mps_assignment_loss_port_v2 as assignment_port
import probe_yolox_tiny_mps_model_port_v2 as grid_port
import probe_yolox_tiny_mps_trainer_loop_v2 as trainer_port
import probe_yolox_tiny_synthetic_coco_trainer_v2 as coco
import safe_checkpoint_v2 as safe


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "55c0a9ec89b29672979d00a5f1fcef9edd11e81f"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-synthetic-coco-trainer-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "93e6aa01bf5d48be3d5e3923cd9baa7a7d0e8fe09e5d87ebe7282fa4f41dfa8a"
)
SCORE_POLICY = (
    ROOT
    / "research"
    / "vision-models"
    / "score-policy-v2.json"
)
SCORE_POLICY_SHA256 = (
    "51eb6658dd5c7b7686eb661f5a6f47962593b652d1173f4e3ad42c076bf7827a"
)
PRETRAINING_FREEZE_POLICY = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-pretraining-freeze-v2.json"
)
PRETRAINING_FREEZE_POLICY_SHA256 = (
    "b2bd9e11b06cd77866c144c70ece29370f4c64482907c1c9233781dfec6158bc"
)
TRAINING_ENVIRONMENT_DECISION = (
    ROOT
    / "decisions"
    / "0060-yolox-training-environment-execution.md"
)
TRAINING_ENVIRONMENT_DECISION_SHA256 = (
    "b3909f67d70d15f7d9d67279c0240bbe3ebad232e400499bc2ec128522ad9178"
)
TRAINING_ENVIRONMENT_MATERIALIZER = (
    ROOT / "scripts" / "vision-yolox-training-env.sh"
)
TRAINING_ENVIRONMENT_MATERIALIZER_SHA256 = (
    "33c5843d1d08f4aa7ca5c14da12b5b6a54934a1d16c36b80710f4d85c195f0bd"
)
TRAINING_ENVIRONMENT_VERIFIER = (
    ROOT
    / "pipeline"
    / "vision"
    / "verify_yolox_training_environment_v2.py"
)
TRAINING_ENVIRONMENT_VERIFIER_SHA256 = (
    "6f352568826b9e48b61b9c4211c8e0b468a5f8744e02188f576f650f1ffb2f0e"
)
PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-safe-checkpoint-resume-v2.patch"
)
PATCH_SHA256 = (
    "42e3b71a1f58911e8c3af90d00aba43fb29cd2189a47c3ec3a8f5bfcec8a7fe6"
)
PORT_TARGETS = (
    {
        "path": "yolox/core/trainer.py",
        "original_sha256": (
            "458f7fdac4c6ee727f77f8fa53249f886360b589bc63268536448764884847ac"
        ),
        "patched_sha256": (
            "6e1c39da917ffd0f4566c0aee6afcc4bdfcdc3869403f6dcc2ed94993f9561f1"
        ),
    },
    {
        "path": "yolox/data/data_prefetcher.py",
        "original_sha256": (
            "2e55c7b97c4cfce18c0746cbd6892e311cf50de9b847d96a89e6b99ccb60dc29"
        ),
        "patched_sha256": (
            "3cf282f3bc12fc508ccf1fd9684a8d461e1e4882e89fd89795354fe39a13c937"
        ),
    },
    {
        "path": "yolox/data/samplers.py",
        "original_sha256": (
            "5b523db350449181c63bb51b6f4cfd1f10e08c50ef363501fc86f3a52e033c74"
        ),
        "patched_sha256": (
            "afb95ea33fbdacba1250c7417ef3f666698d0a11d0b6d41d77a989b2ab67a127"
        ),
    },
    {
        "path": "yolox/exp/yolox_base.py",
        "original_sha256": (
            "a9dd6fec9cc45d8104e1c7a1496a0efb3a232f1abd610cff22a0b6ab3f80a116"
        ),
        "patched_sha256": (
            "2e5590ad431c982a6e74d5c7dc9664b23ee5e45a818148d7e9c5ca55b349a397"
        ),
    },
)
CHECKPOINT_AFTER_STEPS = coco.EXPECTED_ITERATIONS_PER_EPOCH
CHECKPOINT_START_EPOCH = 1
CHECKPOINT_SAMPLER_CURSOR = CHECKPOINT_AFTER_STEPS + 1
WORKER_MODES = {"uninterrupted", "split-save", "split-resume"}


def canonical_sha256(value) -> str:
    return hashlib.sha256(safe.canonical_json(value)).hexdigest()


def require_score_policy() -> dict:
    data = boundary.read_regular_file(
        SCORE_POLICY,
        "frozen detector score policy",
    )
    if boundary.sha256_bytes(data) != SCORE_POLICY_SHA256:
        raise ValueError("frozen detector score policy changed")
    policy = json.loads(data)
    if (
        policy.get("schema_version") != 1
        or policy.get("score_policy_id")
        != "frv-detector-score-policy/2"
        or policy.get("status") != "frozen-before-training"
    ):
        raise ValueError("frozen detector score policy identity changed")
    return policy


def require_training_environment_authority() -> dict:
    for path, expected, label in (
        (
            PRETRAINING_FREEZE_POLICY,
            PRETRAINING_FREEZE_POLICY_SHA256,
            "pre-training freeze policy",
        ),
        (
            TRAINING_ENVIRONMENT_DECISION,
            TRAINING_ENVIRONMENT_DECISION_SHA256,
            "training environment decision",
        ),
        (
            TRAINING_ENVIRONMENT_MATERIALIZER,
            TRAINING_ENVIRONMENT_MATERIALIZER_SHA256,
            "training environment materializer",
        ),
        (
            TRAINING_ENVIRONMENT_VERIFIER,
            TRAINING_ENVIRONMENT_VERIFIER_SHA256,
            "training environment verifier",
        ),
    ):
        data = boundary.read_regular_file(path, label)
        if boundary.sha256_bytes(data) != expected:
            raise ValueError(f"{label} changed")
    policy = json.loads(
        boundary.read_regular_file(
            PRETRAINING_FREEZE_POLICY,
            "pre-training freeze policy",
        )
    )
    environment = policy.get("environment")
    if (
        policy.get("freeze_policy_id")
        != "film-room-yolox-pretraining-freeze/2"
        or not isinstance(environment, dict)
        or environment.get("input", {}).get("sha256")
        != coco.TRAINING_ENVIRONMENT_INPUT_SHA256
        or environment.get("lock", {}).get("sha256")
        != coco.TRAINING_ENVIRONMENT_LOCK_SHA256
    ):
        raise ValueError("pre-training freeze environment boundary changed")
    return policy


def locked_module_origin(module, label: str) -> str:
    module_file = getattr(module, "__file__", None)
    if not isinstance(module_file, str):
        raise ValueError(f"{label} module origin is unavailable")
    try:
        return (
            Path(module_file)
            .resolve(strict=True)
            .relative_to(Path(sys.prefix).resolve(strict=True))
            .as_posix()
        )
    except (FileNotFoundError, ValueError) as error:
        raise ValueError(
            f"{label} module did not load from the locked environment"
        ) from error


def worker_environment() -> dict[str, str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in {"PYTHONHOME", "PYTHONPATH"}
    }
    environment.update(
        {
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTORCH_ENABLE_MPS_FALLBACK": "0",
        }
    )
    return environment


def apply_exact_recovery_port(source_root: Path) -> list[dict]:
    patch = boundary.read_regular_file(
        PATCH_PATH,
        "safe checkpoint recovery patch",
    )
    if boundary.sha256_bytes(patch) != PATCH_SHA256:
        raise ValueError("safe checkpoint recovery patch digest changed")
    for target in PORT_TARGETS:
        current = boundary.read_regular_file(
            source_root / target["path"],
            f"safe checkpoint original {target['path']}",
        )
        if boundary.sha256_bytes(current) != target["original_sha256"]:
            raise ValueError(
                f"safe checkpoint original changed: {target['path']}"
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
            f"safe checkpoint patched {target['path']}",
        )
        if boundary.sha256_bytes(patched) != target["patched_sha256"]:
            raise ValueError(
                f"safe checkpoint patched bytes changed: {target['path']}"
            )
        receipts.append({**target, "temporary_extracted_source_only": True})
    return receipts


def configuration() -> dict:
    return {
        "model_seed": coco.MODEL_SEED,
        "fixture_and_sampler_seed": coco.FIXTURE_SEED,
        "input_size": [coco.INPUT_SIZE, coco.INPUT_SIZE],
        "class_count": coco.NUM_CLASSES,
        "batch_size": coco.BATCH_SIZE,
        "image_count": coco.IMAGE_COUNT,
        "epochs": coco.EPOCH_COUNT,
        "iterations_per_epoch": coco.EXPECTED_ITERATIONS_PER_EPOCH,
        "trained_steps": coco.EXPECTED_TRAINED_STEPS,
        "workers": 0,
        "pin_memory": False,
        "cache": False,
        "mosaic": True,
        "mosaic_probability": 1.0,
        "mixup": False,
        "hsv_probability": 1.0,
        "flip_probability": 0.5,
        "degrees": 10.0,
        "translate": 0.1,
        "mosaic_scale": [0.1, 2.0],
        "shear": 2.0,
        "multiscale_range": 5,
        "random_resize_executed": False,
        "no_augmentation_epochs": 0,
        "no_augmentation_transition_executed": False,
        "l1_transition_executed": False,
        "checkpoint_after_steps": CHECKPOINT_AFTER_STEPS,
        "checkpoint_start_epoch": CHECKPOINT_START_EPOCH,
        "checkpoint_sampler_cursor": CHECKPOINT_SAMPLER_CURSOR,
        "checkpoint_boundary": "completed-epoch-one-before-epoch-two",
    }


def checkpoint_identity(
    harness_revision: str,
    fixture_receipt: dict,
    device: str,
    environment_profile_name: str = "smoke",
) -> dict:
    environment_contract = coco.environment_profile(
        environment_profile_name
    )
    identity = {
        "repository_base_revision": REPOSITORY_BASE_REVISION,
        "harness_revision": harness_revision,
        "source_revision": boundary.SOURCE_REVISION,
        "source_archive_sha256": boundary.SOURCE_ARCHIVE_SHA256,
        "source_file_content_map_sha256": (
            boundary.SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "baseline_receipt_sha256": BASELINE_RECEIPT_SHA256,
        "environment_input_sha256": environment_contract[
            "input_sha256"
        ],
        "environment_lock_sha256": environment_contract["lock_sha256"],
        "score_policy_sha256": SCORE_POLICY_SHA256,
        "fixture_content_map_sha256": (
            fixture_receipt["content_map_sha256"]
        ),
        "configuration_sha256": canonical_sha256(configuration()),
        "port_sha256": {
            "grid": grid_port.PATCH_SHA256,
            "assignment_loss": assignment_port.PATCH_SHA256,
            "single_device_trainer": trainer_port.PATCH_SHA256,
            "synthetic_coco_trainer": coco.PATCH_SHA256,
            "safe_checkpoint_recovery": PATCH_SHA256,
        },
        "device": device,
        "progress": {
            "completed_steps": CHECKPOINT_AFTER_STEPS,
            "start_epoch": CHECKPOINT_START_EPOCH,
            "next_iteration": 0,
            "sampler_cursor_after_prefetch": (
                CHECKPOINT_SAMPLER_CURSOR
            ),
        },
    }
    if environment_profile_name == "training":
        identity.update(
            {
                "environment_profile": "training",
                "pretraining_freeze_policy_sha256": (
                    PRETRAINING_FREEZE_POLICY_SHA256
                ),
                "training_environment_decision_sha256": (
                    TRAINING_ENVIRONMENT_DECISION_SHA256
                ),
            }
        )
    return identity


def capture_rng_state(torch, np, device: str) -> dict:
    state = {
        "python": random.getstate(),
        "numpy": np.random.get_state(),
        "torch_cpu": torch.get_rng_state(),
        "torch_mps": None,
    }
    if device == "mps":
        torch.mps.synchronize()
        state["torch_mps"] = torch.mps.get_rng_state()
    return state


def restore_rng_state(torch, np, state: dict, device: str) -> None:
    if set(state) != {"python", "numpy", "torch_cpu", "torch_mps"}:
        raise ValueError("checkpoint RNG state keys changed")
    random.setstate(state["python"])
    np.random.set_state(state["numpy"])
    torch.set_rng_state(state["torch_cpu"])
    if device == "mps":
        if state["torch_mps"] is None:
            raise ValueError("MPS checkpoint RNG state is missing")
        torch.mps.set_rng_state(state["torch_mps"])
    elif state["torch_mps"] is not None:
        raise ValueError("CPU checkpoint unexpectedly contains MPS RNG state")


def resize_state(trainer) -> dict:
    random_size = getattr(trainer.exp, "random_size", None)
    return {
        "input_size": list(trainer.input_size),
        "multiscale_range": int(trainer.exp.multiscale_range),
        "random_size": (
            list(random_size) if random_size is not None else None
        ),
    }


def augmentation_state(trainer) -> dict:
    return {
        "no_aug_active": bool(trainer.no_aug),
        "batch_sampler_mosaic_enabled": bool(
            trainer.train_loader.batch_sampler.mosaic
        ),
        "dataset_mosaic_enabled": bool(
            trainer.exp.dataset.enable_mosaic
        ),
        "dataset_mixup_enabled": bool(
            trainer.exp.dataset.enable_mixup
        ),
        "l1_loss_enabled": bool(trainer.model.head.use_l1),
        "evaluation_interval": int(trainer.exp.eval_interval),
    }


def checkpoint_state(torch, np, trainer, device: str) -> dict:
    if device == "mps":
        torch.mps.synchronize()
    completed_steps = trainer.progress_in_iter + 1
    if (
        completed_steps != CHECKPOINT_AFTER_STEPS
        or trainer.epoch != 0
        or trainer.iter != coco.EXPECTED_ITERATIONS_PER_EPOCH - 1
        or trainer.prefetcher.next_input is None
        or trainer.prefetcher.next_target is None
    ):
        raise ValueError("checkpoint boundary progress changed")
    learning_rates = [
        float(group["lr"])
        for group in trainer.optimizer.param_groups
    ]
    expected_learning_rate = trainer.lr_scheduler.update_lr(
        completed_steps
    )
    if any(rate != expected_learning_rate for rate in learning_rates):
        raise ValueError("checkpoint scheduler position changed")
    return {
        "model": trainer.model.state_dict(),
        "optimizer": trainer.optimizer.state_dict(),
        "rng": capture_rng_state(torch, np, device),
        "progress": {
            "completed_steps": completed_steps,
            "start_epoch": CHECKPOINT_START_EPOCH,
            "next_iteration": 0,
            "max_epoch": trainer.max_epoch,
            "max_iter": trainer.max_iter,
            "sampler_cursor": CHECKPOINT_SAMPLER_CURSOR,
        },
        "scheduler": {
            "optimizer_learning_rates": learning_rates,
            "expected_learning_rate": expected_learning_rate,
        },
        "prefetched_batch": {
            "input": trainer.prefetcher.next_input,
            "target": trainer.prefetcher.next_target,
            "input_sha256": coco.tensor_digest(
                trainer.prefetcher.next_input
            ),
            "target_sha256": coco.tensor_digest(
                trainer.prefetcher.next_target
            ),
        },
        "resize": resize_state(trainer),
        "augmentation": augmentation_state(trainer),
        "best_ap": float(trainer.best_ap),
    }


def restore_checkpoint_state(
    torch,
    np,
    state: dict,
    trainer,
    model,
    optimizer,
    device: str,
) -> dict:
    required = {
        "model",
        "optimizer",
        "rng",
        "progress",
        "scheduler",
        "prefetched_batch",
        "resize",
        "augmentation",
        "best_ap",
    }
    if set(state) != required:
        raise ValueError("checkpoint state keys changed")
    progress = state["progress"]
    if progress != {
        "completed_steps": CHECKPOINT_AFTER_STEPS,
        "start_epoch": CHECKPOINT_START_EPOCH,
        "next_iteration": 0,
        "max_epoch": coco.EPOCH_COUNT,
        "max_iter": coco.EXPECTED_ITERATIONS_PER_EPOCH,
        "sampler_cursor": CHECKPOINT_SAMPLER_CURSOR,
    }:
        raise ValueError("checkpoint progress identity changed")
    if (
        state["resize"]
        != {
            "input_size": [coco.INPUT_SIZE, coco.INPUT_SIZE],
            "multiscale_range": 5,
            "random_size": [10, 20],
        }
        or state["augmentation"]
        != {
            "no_aug_active": False,
            "batch_sampler_mosaic_enabled": True,
            "dataset_mosaic_enabled": True,
            "dataset_mixup_enabled": False,
            "l1_loss_enabled": False,
            "evaluation_interval": 10,
        }
        or state["best_ap"] != 0.0
    ):
        raise ValueError("checkpoint Trainer state identity changed")
    model_result = model.load_state_dict(state["model"], strict=True)
    if model_result.missing_keys or model_result.unexpected_keys:
        raise ValueError("checkpoint model state is incomplete")
    optimizer.load_state_dict(state["optimizer"])
    trainer.input_size = tuple(state["resize"]["input_size"])
    trainer.exp.multiscale_range = state["resize"]["multiscale_range"]
    trainer.exp.random_size = list(state["resize"]["random_size"])
    trainer.exp.eval_interval = state["augmentation"][
        "evaluation_interval"
    ]
    model.head.use_l1 = state["augmentation"]["l1_loss_enabled"]
    return {
        "start_epoch": progress["start_epoch"],
        "sampler_cursor": progress["sampler_cursor"],
        "prefetched_batch": (
            state["prefetched_batch"]["input"],
            state["prefetched_batch"]["target"],
        ),
        "state": state,
        "device": device,
        "numpy": np,
        "torch": torch,
    }


def recovery_state_digests(
    state: dict | None,
    torch,
    np,
) -> dict[str, str | None]:
    if state is None:
        return {
            "checkpoint_state_sha256": None,
            "model_state_sha256": None,
            "optimizer_state_sha256": None,
            "rng_state_sha256": None,
        }
    return {
        "checkpoint_state_sha256": safe.state_content_sha256(
            state,
            torch,
            np,
        ),
        "model_state_sha256": safe.state_content_sha256(
            state["model"],
            torch,
            np,
        ),
        "optimizer_state_sha256": safe.state_content_sha256(
            state["optimizer"],
            torch,
            np,
        ),
        "rng_state_sha256": safe.state_content_sha256(
            state["rng"],
            torch,
            np,
        ),
    }


def finalize_restore(trainer, safe_resume: dict) -> None:
    state = safe_resume["state"]
    completed_steps = state["progress"]["completed_steps"]
    if (
        trainer.max_iter != coco.EXPECTED_ITERATIONS_PER_EPOCH
        or trainer.start_epoch != CHECKPOINT_START_EPOCH
        or trainer.train_loader.batch_sampler.sampler._start_index
        != CHECKPOINT_SAMPLER_CURSOR
        or resize_state(trainer) != state["resize"]
        or augmentation_state(trainer) != state["augmentation"]
    ):
        raise ValueError("restored loader progress changed")
    expected_learning_rate = trainer.lr_scheduler.update_lr(
        completed_steps
    )
    learning_rates = [
        float(group["lr"])
        for group in trainer.optimizer.param_groups
    ]
    if (
        expected_learning_rate
        != state["scheduler"]["expected_learning_rate"]
        or learning_rates
        != state["scheduler"]["optimizer_learning_rates"]
        or any(rate != expected_learning_rate for rate in learning_rates)
    ):
        raise ValueError("restored scheduler identity changed")
    prefetched = state["prefetched_batch"]
    if (
        coco.tensor_digest(trainer.prefetcher.next_input)
        != prefetched["input_sha256"]
        or coco.tensor_digest(trainer.prefetcher.next_target)
        != prefetched["target_sha256"]
    ):
        raise ValueError("restored prefetched batch identity changed")
    restore_rng_state(
        safe_resume["torch"],
        safe_resume["numpy"],
        state["rng"],
        safe_resume["device"],
    )


def run_training_phase(
    torch,
    np,
    get_exp,
    source_root: Path,
    fixture_root: Path,
    device: str,
    mode: str,
    loaded_state: dict | None,
) -> tuple[dict, dict | None]:
    started = time.monotonic()
    random.seed(coco.MODEL_SEED)
    np.random.seed(coco.MODEL_SEED)
    torch.manual_seed(coco.MODEL_SEED)
    experiment = get_exp(
        str(source_root / "exps" / "default" / "yolox_tiny.py"),
        None,
    )
    experiment.num_classes = coco.NUM_CLASSES
    experiment.warmup_epochs = 0
    experiment.no_aug_epochs = 0
    experiment.multiscale_range = 5
    experiment.max_epoch = coco.EPOCH_COUNT
    experiment.ema = False
    experiment.eval_interval = 10
    experiment.save_history_ckpt = False
    experiment.print_interval = 100
    experiment.data_dir = str(fixture_root)
    experiment.train_name = "images/train"
    experiment.train_ann = "instances_train.json"
    experiment.data_num_workers = 0
    experiment.data_loader_pin_memory = False
    experiment.seed = coco.FIXTURE_SEED
    experiment.output_dir = str(
        fixture_root.parent / f"forbidden-checkpoint-{device}-output"
    )
    model = experiment.get_model()
    if (
        experiment.depth != 0.33
        or experiment.width != 0.375
        or tuple(experiment.input_size)
        != (coco.INPUT_SIZE, coco.INPUT_SIZE)
        or experiment.enable_mixup is not False
        or experiment.no_aug_epochs != 0
        or experiment.multiscale_range != 5
        or experiment.eval_interval != 10
        or model.head.num_classes != coco.NUM_CLASSES
    ):
        raise ValueError("checkpoint YOLOX-Tiny boundary changed")
    initial_parameter_digest = backward.parameter_digest(model)
    completed_before = (
        loaded_state["progress"]["completed_steps"]
        if loaded_state is not None
        else 0
    )
    pending: dict = {}
    trace = []
    captured_state = None
    loaded_state_digests = recovery_state_digests(
        loaded_state,
        torch,
        np,
    )

    def observe_step(observed_model, observed_optimizer):
        if pending:
            raise ValueError("checkpoint Trainer observer step overlap")
        progress = completed_before + len(trace)
        learning_rates = [
            float(group["lr"])
            for group in observed_optimizer.param_groups
        ]
        expected = (
            experiment.basic_lr_per_img * coco.BATCH_SIZE
            if progress == 0
            else trainer.lr_scheduler.update_lr(progress)
        )
        if any(rate != expected for rate in learning_rates):
            raise ValueError("checkpoint pre-step learning rate changed")
        pending.update(
            {
                "progress": progress,
                "pre_step_parameter_sha256": (
                    backward.parameter_digest(observed_model)
                ),
                "optimizer_learning_rates": learning_rates,
                "expected_optimizer_learning_rate": expected,
                "gradient": coco.gradient_receipt(
                    torch,
                    observed_model,
                ),
            }
        )

    def observe_batch(observed_trainer, inputs, targets, outputs):
        if observed_trainer is not trainer:
            raise ValueError("checkpoint batch observer identity changed")
        valid = targets[
            (targets[..., 3] > 0) & (targets[..., 4] > 0)
        ]
        class_ids = sorted(
            {
                int(value)
                for value in valid[..., 0].detach().cpu().tolist()
            }
        )
        if not class_ids or not set(class_ids).issubset({0, 1}):
            raise ValueError("checkpoint internal class IDs changed")
        progress = pending["progress"]
        pending.update(
            {
                "epoch": observed_trainer.epoch + 1,
                "iteration": observed_trainer.iter + 1,
                "input_sha256": coco.tensor_digest(inputs),
                "target_sha256": coco.tensor_digest(targets),
                "input_shape": list(inputs.shape),
                "target_shape": list(targets.shape),
                "valid_target_count": int(valid.shape[0]),
                "internal_class_ids": class_ids,
                "losses": coco.require_losses(outputs),
                "scheduled_next_learning_rate": (
                    observed_trainer.lr_scheduler.update_lr(progress + 1)
                ),
            }
        )

    def observe_post_step(observed_model, observed_optimizer):
        post = backward.parameter_digest(observed_model)
        if post == pending["pre_step_parameter_sha256"]:
            raise ValueError(
                "checkpoint Trainer did not update parameters"
            )
        pending["post_step_parameter_sha256"] = post
        pending["parameter_update_observed"] = True
        pending["optimizer_group_count"] = len(
            observed_optimizer.param_groups
        )
        trace.append(dict(pending))
        pending.clear()

    def observe_epoch(observed_trainer) -> bool:
        nonlocal captured_state
        if mode != "split-save":
            return False
        if observed_trainer.epoch != 0 or captured_state is not None:
            raise ValueError("checkpoint epoch observer boundary changed")
        captured_state = checkpoint_state(
            torch,
            np,
            observed_trainer,
            device,
        )
        return True

    def safe_restore(observed_trainer, observed_model, observed_optimizer):
        if observed_trainer.device != device or loaded_state is None:
            raise ValueError("checkpoint restore callback changed")
        return restore_checkpoint_state(
            torch,
            np,
            loaded_state,
            observed_trainer,
            observed_model,
            observed_optimizer,
            device,
        )

    arguments = SimpleNamespace(
        batch_size=coco.BATCH_SIZE,
        cache=None,
        ckpt=None,
        device=device,
        exp_file="exact-yolox-tiny-source",
        experiment_name="safe-checkpoint-recovery-probe",
        fp16=False,
        logger="none",
        occupy=False,
        resume=False,
        start_epoch=None,
        synthetic_batch_observer=observe_batch,
        synthetic_checkpoint_probe=True,
        synthetic_coco_probe=False,
        synthetic_epoch_observer=observe_epoch,
        synthetic_post_step_observer=observe_post_step,
        synthetic_probe=False,
        synthetic_resume_finalize=finalize_restore,
        synthetic_safe_restore=(
            safe_restore if loaded_state is not None else None
        ),
        synthetic_step_observer=observe_step,
    )
    output_path = Path(experiment.output_dir)
    if output_path.exists():
        raise ValueError("checkpoint Trainer output pre-exists")
    write_guards = trainer_port.WriteGuards(torch)
    write_guards.install()
    try:
        try:
            trainer = experiment.get_trainer(arguments)
            trainer.train()
        except Exception as error:
            if write_guards.attempts:
                raise trainer_port.ProbeGuardViolation(
                    "checkpoint Trainer attempted forbidden output"
                ) from error
            if model.head.synthetic_cpu_fallback_attempts:
                raise trainer_port.ProbeGuardViolation(
                    "checkpoint Trainer attempted CPU fallback"
                ) from error
            raise
    finally:
        write_guards.restore()

    if pending or write_guards.attempts or output_path.exists():
        raise ValueError("checkpoint Trainer side-effect boundary changed")
    expected_steps = {
        "uninterrupted": coco.EXPECTED_TRAINED_STEPS,
        "split-save": CHECKPOINT_AFTER_STEPS,
        "split-resume": (
            coco.EXPECTED_TRAINED_STEPS - CHECKPOINT_AFTER_STEPS
        ),
    }[mode]
    expected_positions = {
        "uninterrupted": [
            (epoch, iteration)
            for epoch in range(1, coco.EPOCH_COUNT + 1)
            for iteration in range(
                1,
                coco.EXPECTED_ITERATIONS_PER_EPOCH + 1,
            )
        ],
        "split-save": [
            (1, iteration)
            for iteration in range(
                1,
                coco.EXPECTED_ITERATIONS_PER_EPOCH + 1,
            )
        ],
        "split-resume": [
            (2, iteration)
            for iteration in range(
                1,
                coco.EXPECTED_ITERATIONS_PER_EPOCH + 1,
            )
        ],
    }[mode]
    if (
        len(trace) != expected_steps
        or [
            (step["epoch"], step["iteration"])
            for step in trace
        ]
        != expected_positions
        or trainer.max_iter
        != coco.EXPECTED_ITERATIONS_PER_EPOCH
        or trainer.max_epoch != coco.EPOCH_COUNT
        or trainer.device != device
        or trainer.scaler.is_enabled()
        or trainer.is_distributed
        or hasattr(trainer, "evaluator")
        or trainer.prefetcher.stream is not None
        or len(trainer.optimizer.param_groups)
        != coco.EXPECTED_OPTIMIZER_GROUPS
        or trainer.model.head.synthetic_cpu_fallback_attempts != 0
    ):
        raise ValueError("checkpoint Trainer result state changed")
    if (mode == "split-save") != (captured_state is not None):
        raise ValueError("checkpoint capture count changed")
    final_parameter_digest = backward.parameter_digest(trainer.model)
    expected_final_progress = completed_before + len(trace)
    expected_final_lr = trainer.lr_scheduler.update_lr(
        expected_final_progress
    )
    final_lrs = [
        float(group["lr"]) for group in trainer.optimizer.param_groups
    ]
    if any(rate != expected_final_lr for rate in final_lrs):
        raise ValueError("checkpoint final scheduler state changed")
    final_rng_state = capture_rng_state(torch, np, device)
    final_training_state = {
        "model": trainer.model.state_dict(),
        "optimizer": trainer.optimizer.state_dict(),
        "rng": final_rng_state,
        "progress": {
            "completed_steps": expected_final_progress,
            "max_epoch": trainer.max_epoch,
            "max_iter": trainer.max_iter,
        },
        "scheduler": {
            "optimizer_learning_rates": final_lrs,
            "expected_learning_rate": expected_final_lr,
        },
        "resize": resize_state(trainer),
        "augmentation": augmentation_state(trainer),
        "best_ap": float(trainer.best_ap),
    }
    final_model_state_sha256 = safe.state_content_sha256(
        final_training_state["model"],
        torch,
        np,
    )
    final_optimizer_state_sha256 = safe.state_content_sha256(
        final_training_state["optimizer"],
        torch,
        np,
    )
    final_rng_state_sha256 = safe.state_content_sha256(
        final_rng_state,
        torch,
        np,
    )
    final_training_state_sha256 = safe.state_content_sha256(
        final_training_state,
        torch,
        np,
    )
    captured_state_digests = recovery_state_digests(
        captured_state,
        torch,
        np,
    )
    result = {
        "status": "supported",
        "mode": mode,
        "device": device,
        "process_id": os.getpid(),
        "trainer_entry_point": "yolox.core.Trainer.train",
        "loader_chain": {
            "dataset": type(experiment.dataset._dataset).__name__,
            "mosaic_wrapper": type(experiment.dataset).__name__,
            "transform": type(experiment.dataset.preproc).__name__,
            "sampler": type(
                trainer.train_loader.batch_sampler.sampler
            ).__name__,
            "batch_sampler": type(
                trainer.train_loader.batch_sampler
            ).__name__,
            "data_loader": type(trainer.train_loader).__name__,
            "prefetcher": type(trainer.prefetcher).__name__,
        },
        "start_epoch": trainer.start_epoch,
        "completed_steps_before": completed_before,
        "trained_step_count": len(trace),
        "trace": trace,
        "initial_parameter_sha256": initial_parameter_digest,
        "loaded_parameter_sha256": (
            trace[0]["pre_step_parameter_sha256"]
            if loaded_state is not None
            else None
        ),
        "final_parameter_sha256": final_parameter_digest,
        "loaded_checkpoint_state_sha256": loaded_state_digests[
            "checkpoint_state_sha256"
        ],
        "loaded_model_state_sha256": loaded_state_digests[
            "model_state_sha256"
        ],
        "loaded_optimizer_state_sha256": loaded_state_digests[
            "optimizer_state_sha256"
        ],
        "loaded_rng_state_sha256": loaded_state_digests[
            "rng_state_sha256"
        ],
        "checkpoint_state_sha256": captured_state_digests[
            "checkpoint_state_sha256"
        ],
        "checkpoint_model_state_sha256": captured_state_digests[
            "model_state_sha256"
        ],
        "checkpoint_optimizer_state_sha256": captured_state_digests[
            "optimizer_state_sha256"
        ],
        "checkpoint_rng_state_sha256": captured_state_digests[
            "rng_state_sha256"
        ],
        "final_model_state_sha256": final_model_state_sha256,
        "final_optimizer_state_sha256": (
            final_optimizer_state_sha256
        ),
        "final_rng_state_sha256": final_rng_state_sha256,
        "final_training_state_sha256": (
            final_training_state_sha256
        ),
        "final_learning_rates": final_lrs,
        "expected_final_learning_rate": expected_final_lr,
        "all_steps_updated_parameters": all(
            step["parameter_update_observed"] for step in trace
        ),
        "all_losses_and_gradients_finite": True,
        "optimizer_group_count": len(trainer.optimizer.param_groups),
        "amp_enabled": False,
        "distributed": False,
        "output_attempt_count": len(write_guards.attempts),
        "source_cpu_assignment_fallback_attempt_count": (
            trainer.model.head.synthetic_cpu_fallback_attempts
        ),
        "elapsed_seconds_observed": round(time.monotonic() - started, 6),
    }
    del trainer, model, experiment
    if device == "mps":
        torch.mps.synchronize()
        torch.mps.empty_cache()
    return result, captured_state


def run_worker(
    source_archive: Path,
    mode: str,
    device: str,
    checkpoint_path: Path | None,
    expected_bundle_digest: str | None,
    environment_profile_name: str = "smoke",
) -> dict:
    if mode not in WORKER_MODES:
        raise ValueError("checkpoint worker mode is invalid")
    if device not in {"cpu", "mps"}:
        raise ValueError("checkpoint worker device is invalid")
    grid_port.require_fresh_runtime_modules()
    boundary.require_target_platform()
    if platform.python_version() != backward.EXPECTED_PYTHON:
        raise ValueError(
            f"checkpoint worker requires Python {backward.EXPECTED_PYTHON}"
        )
    environment_contract = coco.environment_profile(
        environment_profile_name
    )
    locked_environment = coco.require_exact_locked_environment(
        environment_profile_name
    )
    if environment_profile_name == "training":
        require_training_environment_authority()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = coco.require_clean_harness_revision()
    score_policy = require_score_policy()
    backward.require_mps_fallback_disabled()
    baseline_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "production-like Trainer receipt",
    )
    if boundary.sha256_bytes(baseline_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("production-like Trainer receipt changed")
    baseline = json.loads(baseline_data)
    if (
        baseline["harness_revision"]
        != "fae31a70051fdfd27e55d060fa4feaeb02beb66d"
        or baseline["result"]["synthetic_coco_loader_boundary"]
        != "supported"
        or baseline["result"][
            "multi_iteration_two_epoch_trainer_boundary"
        ]
        != "supported"
    ):
        raise ValueError("production-like Trainer boundary changed")

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["YOLOX_SYNTHETIC_COCO_TRAINER_PROBE"] = "1"
    sys.dont_write_bytecode = True

    import cv2
    import numpy as np
    import pycocotools
    import torch
    import torchvision

    module_origins = {
        "cv2": locked_module_origin(cv2, "cv2"),
        "numpy": locked_module_origin(np, "NumPy"),
        "pycocotools": locked_module_origin(
            pycocotools,
            "pycocotools",
        ),
        "torch": locked_module_origin(torch, "Torch"),
        "torchvision": locked_module_origin(
            torchvision,
            "Torchvision",
        ),
    }
    if (
        torch.__version__ != backward.EXPECTED_TORCH
        or torchvision.__version__ != backward.EXPECTED_TORCHVISION
        or not torch.backends.mps.is_built()
        or not torch.backends.mps.is_available()
    ):
        raise ValueError("checkpoint worker runtime changed")
    runtime_guards = boundary.RuntimeGuards(torch)
    runtime_guards.install()
    imported_source_modules = {}
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-checkpoint-worker-"
    ) as temporary:
        temporary_root = Path(temporary).resolve(strict=True)
        source_root, symlink_count, materialized_count = (
            boundary.extract_exact_source(source_archive, temporary_root)
        )
        boundary.verify_audited_source(source_root, candidate)
        grid_receipt = grid_port.apply_exact_port(source_root)
        assignment_receipts = (
            assignment_port.apply_exact_assignment_loss_port(source_root)
        )
        trainer_receipts = trainer_port.apply_exact_trainer_port(source_root)
        coco_receipts = coco.apply_exact_coco_port(source_root)
        recovery_receipts = apply_exact_recovery_port(source_root)
        fixture_root = temporary_root / "generated-coco"
        fixture_receipt = coco.create_fixture(fixture_root, cv2, np)
        identity = checkpoint_identity(
            harness_revision,
            fixture_receipt,
            device,
            environment_profile_name,
        )
        loaded_state = None
        load_receipt = None
        if mode == "split-resume":
            if checkpoint_path is None or expected_bundle_digest is None:
                raise ValueError("checkpoint resume inputs are missing")
            loaded_state, load_receipt = safe.read_bundle(
                checkpoint_path,
                identity,
                expected_bundle_digest,
                torch,
                np,
            )
        previous_sys_path = list(sys.path)
        previous_modules = set(sys.modules)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.exp import get_exp

                torch.set_num_threads(1)
                if device == "cpu":
                    torch.use_deterministic_algorithms(True)
                result, captured_state = run_training_phase(
                    torch,
                    np,
                    get_exp,
                    source_root,
                    fixture_root,
                    device,
                    mode,
                    loaded_state,
                )
                for module_name in (
                    "yolox",
                    "yolox.core.trainer",
                    "yolox.data",
                    "yolox.data.data_augment",
                    "yolox.data.data_prefetcher",
                    "yolox.data.dataloading",
                    "yolox.data.samplers",
                    "yolox.data.datasets.coco",
                    "yolox.data.datasets.mosaicdetection",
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
        finally:
            sys.path[:] = previous_sys_path
            for module_name in set(sys.modules) - previous_modules:
                if (
                    module_name == "yolox"
                    or module_name.startswith("yolox.")
                    or module_name == "yolox_tiny"
                ):
                    del sys.modules[module_name]
        save_receipt = None
        if mode == "split-save":
            if checkpoint_path is None or captured_state is None:
                raise ValueError("checkpoint save state is missing")
            save_receipt = safe.write_bundle(
                checkpoint_path,
                identity,
                captured_state,
                torch,
                np,
            )
    if (
        runtime_guards.network_attempts
        or runtime_guards.checkpoint_load_attempts
    ):
        raise ValueError(
            "checkpoint worker attempted forbidden runtime operation"
        )
    return {
        "mode": mode,
        "device": device,
        "harness_revision": harness_revision,
        "process_id": os.getpid(),
        "environment": {
            **(
                {
                    "profile": "training",
                    "input_sha256": environment_contract[
                        "input_sha256"
                    ],
                    "lock_sha256": environment_contract["lock_sha256"],
                }
                if environment_profile_name == "training"
                else {}
            ),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "opencv": cv2.__version__,
            "pycocotools": importlib.metadata.version("pycocotools"),
            "locked_distribution_count": len(locked_environment),
            "all_locked_distribution_versions_matched": True,
            "module_origins_under_locked_prefix": module_origins,
        },
        "fixture": fixture_receipt,
        "score_policy": {
            "path": SCORE_POLICY.relative_to(ROOT).as_posix(),
            "sha256": SCORE_POLICY_SHA256,
            "score_policy_id": score_policy["score_policy_id"],
            "status": score_policy["status"],
        },
        "identity": identity,
        "ports": {
            "grid": grid_receipt,
            "assignment_loss": assignment_receipts,
            "single_device_trainer": trainer_receipts,
            "synthetic_coco_trainer": coco_receipts,
            "safe_checkpoint_recovery": recovery_receipts,
        },
        "executed_source_modules": imported_source_modules,
        "result": result,
        "checkpoint_save": save_receipt,
        "checkpoint_load": load_receipt,
        "guards": {
            "network_attempt_count": len(runtime_guards.network_attempts),
            "ambient_checkpoint_load_attempt_count": len(
                runtime_guards.checkpoint_load_attempts
            ),
            "trainer_output_attempt_count": result["output_attempt_count"],
            "source_cpu_assignment_fallback_attempt_count": (
                result["source_cpu_assignment_fallback_attempt_count"]
            ),
            "source_archive_safe_extraction_passed": True,
            "source_symlink_count": symlink_count,
            "materialized_regular_file_count": materialized_count,
        },
    }


def worker_command(
    source_archive: Path,
    mode: str,
    device: str,
    checkpoint_path: Path | None = None,
    expected_bundle_digest: str | None = None,
    environment_profile_name: str = "smoke",
) -> list[str]:
    coco.environment_profile(environment_profile_name)
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--source-archive",
        str(source_archive),
        "--worker-mode",
        mode,
        "--device",
        device,
    ]
    if environment_profile_name != "smoke":
        command.extend(
            ["--environment-profile", environment_profile_name]
        )
    if checkpoint_path is not None:
        command.extend(["--checkpoint-path", str(checkpoint_path)])
    if expected_bundle_digest is not None:
        command.extend(
            [
                "--expected-bundle-content-sha256",
                expected_bundle_digest,
            ]
        )
    return command


def invoke_worker(
    source_archive: Path,
    mode: str,
    device: str,
    checkpoint_path: Path | None = None,
    expected_bundle_digest: str | None = None,
    environment_profile_name: str = "smoke",
) -> dict:
    completed = subprocess.run(
        worker_command(
            source_archive,
            mode,
            device,
            checkpoint_path,
            expected_bundle_digest,
            environment_profile_name,
        ),
        check=False,
        capture_output=True,
        text=True,
        env=worker_environment(),
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"checkpoint {device} {mode} worker failed: "
            f"{completed.stderr[-2000:]}"
        )
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"checkpoint worker returned invalid JSON: {completed.stdout!r}"
        ) from error


def require_worker_rejection(
    source_archive: Path,
    checkpoint_path: Path,
    expected_bundle_digest: str,
    label: str,
    environment_profile_name: str = "smoke",
) -> dict:
    completed = subprocess.run(
        worker_command(
            source_archive,
            "split-resume",
            "cpu",
            checkpoint_path,
            expected_bundle_digest,
            environment_profile_name,
        ),
        check=False,
        capture_output=True,
        text=True,
        env=worker_environment(),
    )
    if completed.returncode == 0:
        raise ValueError(f"unsafe checkpoint was accepted: {label}")
    return {
        "label": label,
        "rejected": True,
        "return_code_nonzero": True,
        "safe_checkpoint_error_observed": (
            "SafeCheckpointError" in completed.stderr
        ),
    }


def require_worker_save_rejection(
    source_archive: Path,
    checkpoint_path: Path,
    label: str,
    environment_profile_name: str = "smoke",
) -> dict:
    completed = subprocess.run(
        worker_command(
            source_archive,
            "split-save",
            "cpu",
            checkpoint_path,
            None,
            environment_profile_name,
        ),
        check=False,
        capture_output=True,
        text=True,
        env=worker_environment(),
    )
    if completed.returncode == 0:
        raise ValueError(f"unsafe checkpoint publication succeeded: {label}")
    return {
        "label": label,
        "rejected": True,
        "return_code_nonzero": True,
        "safe_checkpoint_error_observed": (
            "SafeCheckpointError" in completed.stderr
        ),
    }


def stable_phase(result: dict) -> dict:
    return {
        key: value
        for key, value in result.items()
        if not key.startswith(("loaded_", "checkpoint_"))
        and key not in {
            "mode",
            "process_id",
            "elapsed_seconds_observed",
            "start_epoch",
            "completed_steps_before",
            "trained_step_count",
            "trace",
            "initial_parameter_sha256",
        }
    }


def compare_trial(
    uninterrupted: dict,
    split_save: dict,
    split_resume: dict,
) -> dict:
    uninterrupted_result = uninterrupted["result"]
    save_result = split_save["result"]
    resume_result = split_resume["result"]
    split_trace = [
        *save_result["trace"],
        *resume_result["trace"],
    ]
    exact_trace = split_trace == uninterrupted_result["trace"]
    checkpoint_model = (
        save_result["checkpoint_model_state_sha256"]
        == resume_result["loaded_model_state_sha256"]
        == save_result["final_model_state_sha256"]
    )
    checkpoint_optimizer = (
        save_result["checkpoint_optimizer_state_sha256"]
        == resume_result["loaded_optimizer_state_sha256"]
        == save_result["final_optimizer_state_sha256"]
    )
    checkpoint_rng = (
        save_result["checkpoint_rng_state_sha256"]
        == resume_result["loaded_rng_state_sha256"]
        == save_result["final_rng_state_sha256"]
    )
    checkpoint_full_state = (
        save_result["checkpoint_state_sha256"]
        == resume_result["loaded_checkpoint_state_sha256"]
    )
    exact_final_model_state = (
        resume_result["final_model_state_sha256"]
        == uninterrupted_result["final_model_state_sha256"]
    )
    exact_final_optimizer_state = (
        resume_result["final_optimizer_state_sha256"]
        == uninterrupted_result["final_optimizer_state_sha256"]
    )
    exact_final_rng_state = (
        resume_result["final_rng_state_sha256"]
        == uninterrupted_result["final_rng_state_sha256"]
    )
    exact_final_training_state = (
        resume_result["final_training_state_sha256"]
        == uninterrupted_result["final_training_state_sha256"]
    )
    stable_result_match = (
        stable_phase(resume_result)
        == stable_phase(uninterrupted_result)
    )
    process_ids = {
        uninterrupted["process_id"],
        split_save["process_id"],
        split_resume["process_id"],
    }
    return {
        "fresh_process_count": len(process_ids),
        "all_phases_used_distinct_processes": len(process_ids) == 3,
        "concatenated_trace_matches_uninterrupted_exactly": exact_trace,
        "checkpoint_model_state_matches_loaded_exactly": (
            checkpoint_model
        ),
        "checkpoint_optimizer_state_matches_loaded_exactly": (
            checkpoint_optimizer
        ),
        "checkpoint_rng_state_matches_loaded_exactly": checkpoint_rng,
        "checkpoint_full_state_matches_loaded_exactly": (
            checkpoint_full_state
        ),
        "final_model_state_matches_uninterrupted_exactly": (
            exact_final_model_state
        ),
        "final_optimizer_state_matches_uninterrupted_exactly": (
            exact_final_optimizer_state
        ),
        "final_rng_state_matches_uninterrupted_exactly": (
            exact_final_rng_state
        ),
        "final_training_state_matches_uninterrupted_exactly": (
            exact_final_training_state
        ),
        "stable_final_result_matches_uninterrupted": stable_result_match,
        "status": (
            "supported"
            if (
                len(process_ids) == 3
                and exact_trace
                and checkpoint_model
                and checkpoint_optimizer
                and checkpoint_rng
                and checkpoint_full_state
                and exact_final_model_state
                and exact_final_optimizer_state
                and exact_final_rng_state
                and exact_final_training_state
                and stable_result_match
            )
            else "contradicted"
        ),
    }


def run_device_trial(
    source_archive: Path,
    root: Path,
    device: str,
    environment_profile_name: str = "smoke",
) -> dict:
    checkpoint_path = root / f"{device}.safe-checkpoint"
    uninterrupted = invoke_worker(
        source_archive,
        "uninterrupted",
        device,
        environment_profile_name=environment_profile_name,
    )
    split_save = invoke_worker(
        source_archive,
        "split-save",
        device,
        checkpoint_path,
        environment_profile_name=environment_profile_name,
    )
    save_receipt = split_save["checkpoint_save"]
    if save_receipt is None:
        raise ValueError("checkpoint save receipt is missing")
    split_resume = invoke_worker(
        source_archive,
        "split-resume",
        device,
        checkpoint_path,
        save_receipt["bundle_content_sha256"],
        environment_profile_name,
    )
    comparison = compare_trial(
        uninterrupted,
        split_save,
        split_resume,
    )
    return {
        "device": device,
        "uninterrupted": uninterrupted,
        "split_save": split_save,
        "split_resume": split_resume,
        "comparison": comparison,
        "checkpoint_retained": False,
    }


def corruption_checks(
    source_archive: Path,
    checkpoint_path: Path,
    identity: dict,
    bundle_digest: str,
    root: Path,
    environment_profile_name: str = "smoke",
) -> list[dict]:
    checks = [
        require_worker_rejection(
            source_archive,
            checkpoint_path,
            "0" * 64,
            "external bundle digest mismatch",
            environment_profile_name,
        )
    ]

    extra = root / "extra.safe-checkpoint"
    shutil.copytree(checkpoint_path, extra)
    (extra / "unexpected.txt").write_text("reject\n", encoding="utf-8")
    checks.append(
        require_worker_rejection(
            source_archive,
            extra,
            bundle_digest,
            "unexpected top-level entry",
            environment_profile_name,
        )
    )

    corrupt = root / "corrupt.safe-checkpoint"
    shutil.copytree(checkpoint_path, corrupt)
    artifact = sorted(
        (corrupt / safe.TENSOR_DIRECTORY).iterdir()
    )[0]
    data = bytearray(artifact.read_bytes())
    data[-1] ^= 1
    artifact.write_bytes(data)
    checks.append(
        require_worker_rejection(
            source_archive,
            corrupt,
            bundle_digest,
            "tensor digest mismatch",
            environment_profile_name,
        )
    )

    wrong_identity = root / "identity.safe-checkpoint"
    shutil.copytree(checkpoint_path, wrong_identity)
    manifest_path = wrong_identity / safe.MANIFEST_NAME
    manifest = json.loads(manifest_path.read_bytes())
    if manifest["identity"] != identity:
        raise ValueError("checkpoint identity fixture changed")
    manifest["identity"]["device"] = "mps"
    manifest_path.write_bytes(safe.canonical_json(manifest))
    checks.append(
        require_worker_rejection(
            source_archive,
            wrong_identity,
            bundle_digest,
            "manifest identity mismatch",
            environment_profile_name,
        )
    )
    if not all(
        check["rejected"]
        and check["return_code_nonzero"]
        and check["safe_checkpoint_error_observed"]
        for check in checks
    ):
        raise ValueError("checkpoint corruption guards changed")
    return checks


def capture_mps_trial(callable_) -> dict:
    try:
        return callable_()
    except (NotImplementedError, RuntimeError, ValueError) as error:
        return {
            "device": "mps",
            "comparison": {
                "status": "contradicted",
                "error_type": type(error).__name__,
                "error": backward.normalized_error(error),
            },
            "checkpoint_retained": False,
        }


def run_probe(
    source_archive: Path,
    environment_profile_name: str = "smoke",
) -> dict:
    boundary.require_target_platform()
    environment_contract = coco.environment_profile(
        environment_profile_name
    )
    if environment_profile_name == "training":
        require_training_environment_authority()
    harness_revision = coco.require_clean_harness_revision()
    score_policy = require_score_policy()
    archive = boundary.read_regular_file(
        source_archive,
        "YOLOX source archive",
    )
    if boundary.sha256_bytes(archive) != boundary.SOURCE_ARCHIVE_SHA256:
        raise ValueError("YOLOX source archive identity changed")
    baseline = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "production-like Trainer receipt",
    )
    if boundary.sha256_bytes(baseline) != BASELINE_RECEIPT_SHA256:
        raise ValueError("production-like Trainer receipt changed")
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-checkpoint-parent-"
    ) as temporary:
        root = Path(temporary).resolve(strict=True)
        cpu_checkpoint = root / "cpu.safe-checkpoint"
        cpu_uninterrupted = invoke_worker(
            source_archive,
            "uninterrupted",
            "cpu",
            environment_profile_name=environment_profile_name,
        )
        cpu_save = invoke_worker(
            source_archive,
            "split-save",
            "cpu",
            cpu_checkpoint,
            environment_profile_name=environment_profile_name,
        )
        cpu_save_receipt = cpu_save["checkpoint_save"]
        if cpu_save_receipt is None:
            raise ValueError("CPU checkpoint save receipt is missing")
        cpu_resume = invoke_worker(
            source_archive,
            "split-resume",
            "cpu",
            cpu_checkpoint,
            cpu_save_receipt["bundle_content_sha256"],
            environment_profile_name,
        )
        cpu_comparison = compare_trial(
            cpu_uninterrupted,
            cpu_save,
            cpu_resume,
        )
        if cpu_comparison["status"] != "supported":
            raise ValueError(
                f"CPU checkpoint recovery contradicted: {cpu_comparison}"
            )
        no_overwrite = require_worker_save_rejection(
            source_archive,
            cpu_checkpoint,
            "pre-existing checkpoint destination",
            environment_profile_name,
        )
        cpu_resume_after_rejection = invoke_worker(
            source_archive,
            "split-resume",
            "cpu",
            cpu_checkpoint,
            cpu_save_receipt["bundle_content_sha256"],
            environment_profile_name,
        )
        no_overwrite.update(
            {
                "original_bundle_load_receipt_unchanged": (
                    cpu_resume_after_rejection["checkpoint_load"]
                    == cpu_resume["checkpoint_load"]
                ),
                "original_bundle_trace_unchanged": (
                    cpu_resume_after_rejection["result"]["trace"]
                    == cpu_resume["result"]["trace"]
                ),
                "original_bundle_final_state_unchanged": (
                    cpu_resume_after_rejection["result"][
                        "final_training_state_sha256"
                    ]
                    == cpu_resume["result"][
                        "final_training_state_sha256"
                    ]
                ),
            }
        )
        if not all(
            (
                no_overwrite["rejected"],
                no_overwrite["return_code_nonzero"],
                no_overwrite["safe_checkpoint_error_observed"],
                no_overwrite[
                    "original_bundle_load_receipt_unchanged"
                ],
                no_overwrite["original_bundle_trace_unchanged"],
                no_overwrite["original_bundle_final_state_unchanged"],
            )
        ):
            raise ValueError("checkpoint no-overwrite guard changed")
        publication_guards = [no_overwrite]
        corruption = corruption_checks(
            source_archive,
            cpu_checkpoint,
            cpu_save["identity"],
            cpu_save_receipt["bundle_content_sha256"],
            root,
            environment_profile_name,
        )
        cpu = {
            "device": "cpu",
            "uninterrupted": cpu_uninterrupted,
            "split_save": cpu_save,
            "split_resume": cpu_resume,
            "comparison": cpu_comparison,
            "checkpoint_retained": False,
        }
        mps_root = root / "mps"
        mps_root.mkdir()
        mps = capture_mps_trial(
            lambda: run_device_trial(
                source_archive,
                mps_root,
                "mps",
                environment_profile_name,
            )
        )
    receipt = {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-tiny-pickle-free-epoch-boundary-"
            "fresh-process-checkpoint-recovery-not-real-training"
        ),
        "recorded_at": (
            "2026-08-02"
            if environment_profile_name == "training"
            else "2026-07-29"
        ),
        "repository_base_revision": REPOSITORY_BASE_REVISION,
        "harness_revision": harness_revision,
        "candidate": "yolox-tiny",
        "source_revision": boundary.SOURCE_REVISION,
        "source_archive_sha256": boundary.SOURCE_ARCHIVE_SHA256,
        "source_file_content_map_sha256": (
            boundary.SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "baseline_trainer_receipt_sha256": BASELINE_RECEIPT_SHA256,
        "score_policy": {
            "path": SCORE_POLICY.relative_to(ROOT).as_posix(),
            "sha256": SCORE_POLICY_SHA256,
            "score_policy_id": score_policy["score_policy_id"],
            "status": score_policy["status"],
        },
        "configuration": configuration(),
        "safe_checkpoint_format": {
            "name": safe.FORMAT,
            "schema_version": safe.SCHEMA_VERSION,
            "canonical_json": True,
            "numeric_npy_tensors": True,
            "numpy_allow_pickle": False,
            "torch_pickle_serialization_used": False,
            "atomic_directory_commit": True,
            "no_overwrite_publication": True,
            "external_bundle_content_digest_required": True,
            "symlinks_rejected": True,
            "unexpected_entries_rejected": True,
        },
        "result": {
            "cpu": cpu,
            "mps": mps,
            "cpu_safe_epoch_boundary_resume": "supported",
            "mps_safe_epoch_boundary_resume": (
                mps["comparison"]["status"]
            ),
            "corruption_guards": corruption,
            "publication_guards": publication_guards,
            "atomic_no_overwrite_publication": "supported",
            "fresh_process_uninterrupted_split_equivalence": (
                "supported"
            ),
            "mid_epoch_resume": "not-attempted",
            "multi_worker_resume": "not-attempted",
            "upstream_pickle_checkpoint": "rejected-not-used",
            "random_resize_runtime_port": "not-attempted",
            "no_augmentation_l1_transition": "not-attempted",
            "evaluation_ema_port": "not-attempted",
            "amp_training_port": "not-attempted",
            "distributed_training_port": "not-attempted",
        },
        "real_footage_accessed": False,
        "synthetic_coco_fixture_created": True,
        "real_dataset_created": False,
        "human_annotation_used": False,
        "synthetic_checkpoint_saved": True,
        "synthetic_checkpoint_loaded": True,
        "upstream_checkpoint_loaded": False,
        "upstream_checkpoint_saved": False,
        "synthetic_training_smoke_performed": True,
        "real_training_run_performed": False,
        "checkpoint_retained": False,
        "trained_weights_retained": False,
        "model_quality_measured": False,
        "candidate_selected": False,
        "production_cutover_eligible": False,
    }
    if environment_profile_name == "training":
        receipt.update(
            {
                "evidence_kind": (
                    "synthetic-yolox-tiny-purpose-specific-training-"
                    "environment-execution-and-fresh-process-checkpoint-"
                    "recovery-not-real-training"
                ),
                "environment_execution": {
                    "profile": "training",
                    "input_path": environment_contract[
                        "input"
                    ].relative_to(ROOT).as_posix(),
                    "input_sha256": environment_contract[
                        "input_sha256"
                    ],
                    "lock_path": environment_contract[
                        "lock"
                    ].relative_to(ROOT).as_posix(),
                    "lock_sha256": environment_contract["lock_sha256"],
                    "pretraining_freeze_policy_path": (
                        PRETRAINING_FREEZE_POLICY.relative_to(ROOT).as_posix()
                    ),
                    "pretraining_freeze_policy_sha256": (
                        PRETRAINING_FREEZE_POLICY_SHA256
                    ),
                    "decision_path": (
                        TRAINING_ENVIRONMENT_DECISION.relative_to(
                            ROOT
                        ).as_posix()
                    ),
                    "decision_sha256": (
                        TRAINING_ENVIRONMENT_DECISION_SHA256
                    ),
                    "materializer_path": (
                        TRAINING_ENVIRONMENT_MATERIALIZER.relative_to(
                            ROOT
                        ).as_posix()
                    ),
                    "materializer_sha256": (
                        TRAINING_ENVIRONMENT_MATERIALIZER_SHA256
                    ),
                    "verifier_path": (
                        TRAINING_ENVIRONMENT_VERIFIER.relative_to(
                            ROOT
                        ).as_posix()
                    ),
                    "verifier_sha256": (
                        TRAINING_ENVIRONMENT_VERIFIER_SHA256
                    ),
                    "exact_locked_environment_executed": True,
                    "runtime_network_attempt_count": 0,
                    "private_data_accessed": False,
                },
                "training_execution_authorized": False,
                "actual_training_freeze_emitted": False,
            }
        )
    return receipt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-archive", type=Path, required=True)
    parser.add_argument("--receipt-output", type=Path)
    parser.add_argument(
        "--worker-mode",
        choices=sorted(WORKER_MODES),
    )
    parser.add_argument("--device", choices=["cpu", "mps"])
    parser.add_argument("--checkpoint-path", type=Path)
    parser.add_argument("--expected-bundle-content-sha256")
    parser.add_argument(
        "--environment-profile",
        choices=sorted(coco.ENVIRONMENT_PROFILES),
        default="smoke",
    )
    return parser


def write_receipt_output(path: Path, receipt: dict) -> dict:
    data = safe.canonical_json(receipt)
    path = Path(path)
    path.parent.resolve(strict=True)
    with path.open("xb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    return {
        "path": str(path),
        "sha256": boundary.sha256_bytes(data),
        "bytes": len(data),
        "exclusive_create": True,
    }


def main() -> None:
    args = build_parser().parse_args()
    if args.worker_mode is None:
        if (
            args.device is not None
            or args.checkpoint_path is not None
            or args.expected_bundle_content_sha256 is not None
        ):
            raise ValueError("checkpoint parent arguments are invalid")
        if args.receipt_output is not None and args.receipt_output.exists():
            raise FileExistsError(
                "checkpoint receipt destination already exists"
            )
        receipt = run_probe(
            args.source_archive,
            args.environment_profile,
        )
        if args.receipt_output is not None:
            output = write_receipt_output(
                args.receipt_output,
                receipt,
            )
            print(json.dumps(output, indent=2, sort_keys=True))
            return
    else:
        if args.device is None:
            raise ValueError("checkpoint worker device is required")
        if args.receipt_output is not None:
            raise ValueError("checkpoint worker receipt output is forbidden")
        receipt = run_worker(
            args.source_archive,
            args.worker_mode,
            args.device,
            args.checkpoint_path,
            args.expected_bundle_content_sha256,
            args.environment_profile,
        )
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
