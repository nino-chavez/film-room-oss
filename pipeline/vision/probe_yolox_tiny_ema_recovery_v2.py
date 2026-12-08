#!/usr/bin/env python3
"""Prove exact YOLOX EMA execution and safe fresh-process recovery."""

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
import probe_yolox_tiny_lifecycle_transitions_v2 as lifecycle
import probe_yolox_tiny_synthetic_coco_trainer_v2 as coco
import safe_checkpoint_v2 as safe


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "b57cb43028da4de21a92985e907d87d8a80d2e91"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-lifecycle-transitions-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "ca97b36a5eeb20d5e49171ba7711db1b58b97c4ebe8561a49bdeaf84dc899fed"
)
BASELINE_HARNESS_REVISION = (
    "db689b28a497491d1761c856405566763dbf7759"
)
SAFE_RECOVERY_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-safe-checkpoint-recovery-v2.json"
)
SAFE_RECOVERY_RECEIPT_SHA256 = (
    "53c30f5a85dc8fc76066fa83e8a722603941c8d7da4d7fc94ca8a0f85501db26"
)
SAFE_RECOVERY_HARNESS_REVISION = (
    "131adf5789a666eb0eb530663b427d7a13f43c9f"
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
EMA_PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-ema-checkpoint-recovery-v2.patch"
)
EMA_PATCH_SHA256 = (
    "0edc2ad8bf6aa9ba19d72d9fbeda3c62b426c3aea9ce7baf186be9f9081c80a4"
)
EMA_PORT_TARGETS = (
    {
        "path": "yolox/core/trainer.py",
        "original_sha256": (
            "62eef00b205ed7985fe1fa829dbcdb1483a11744a7facaef5d34cb73c679f904"
        ),
        "patched_sha256": (
            "4972aad434c25a585f547fe8274b7442716e9c3b4a7590126165472a1036bab1"
        ),
    },
)
EMA_SOURCE_PATH = "yolox/utils/ema.py"
EMA_SOURCE_SHA256 = (
    "143214fb779866cbb00b578d2078b5c870a23c9f45b54578c5c6eac4710cf62a"
)
CHECKPOINT_AFTER_STEPS = coco.EXPECTED_ITERATIONS_PER_EPOCH
CHECKPOINT_START_EPOCH = 1
CHECKPOINT_SAMPLER_CURSOR = CHECKPOINT_AFTER_STEPS + 1
WORKER_MODES = {"uninterrupted", "split-save", "split-resume"}
EMA_DECAY = 0.9998
EMA_CHECKPOINT_UPDATES = CHECKPOINT_AFTER_STEPS
EMA_FINAL_UPDATES = coco.EXPECTED_TRAINED_STEPS
TRAINER_STATE_FORMAT = "film-room-yolox-ema-recovery-state-v1"
EMA_STATE_FORMAT = "film-room-yolox-model-ema-state-v1"


def canonical_sha256(value) -> str:
    return hashlib.sha256(safe.canonical_json(value)).hexdigest()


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


def apply_exact_ema_recovery_port(source_root: Path) -> list[dict]:
    patch = boundary.read_regular_file(
        EMA_PATCH_PATH,
        "EMA checkpoint recovery patch",
    )
    if boundary.sha256_bytes(patch) != EMA_PATCH_SHA256:
        raise ValueError("EMA checkpoint recovery patch digest changed")
    ema_source = boundary.read_regular_file(
        source_root / EMA_SOURCE_PATH,
        "exact upstream ModelEMA source",
    )
    if boundary.sha256_bytes(ema_source) != EMA_SOURCE_SHA256:
        raise ValueError("exact upstream ModelEMA source changed")
    for target in EMA_PORT_TARGETS:
        current = boundary.read_regular_file(
            source_root / target["path"],
            f"EMA checkpoint original {target['path']}",
        )
        if boundary.sha256_bytes(current) != target["original_sha256"]:
            raise ValueError(
                f"EMA checkpoint original changed: {target['path']}"
            )
    subprocess.run(
        ["git", "apply", "--check", str(EMA_PATCH_PATH)],
        cwd=source_root,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "apply", str(EMA_PATCH_PATH)],
        cwd=source_root,
        check=True,
        capture_output=True,
        text=True,
    )
    receipts = []
    for target in EMA_PORT_TARGETS:
        patched = boundary.read_regular_file(
            source_root / target["path"],
            f"EMA checkpoint patched {target['path']}",
        )
        if boundary.sha256_bytes(patched) != target["patched_sha256"]:
            raise ValueError(
                f"EMA checkpoint patched bytes changed: {target['path']}"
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
        "mosaic_scale": lifecycle.LIVE_YOLOX_TINY_MOSAIC_SCALE,
        "shear": 2.0,
        "no_aug_epochs": 0,
        "ema": True,
        "ema_decay": EMA_DECAY,
        "ema_checkpoint_updates": EMA_CHECKPOINT_UPDATES,
        "ema_final_updates": EMA_FINAL_UPDATES,
        "ema_update_order": "after-optimizer-before-lr-update",
        "trainer_state_format": TRAINER_STATE_FORMAT,
        "ema_state_format": EMA_STATE_FORMAT,
        "evaluation_execution": False,
        "checkpoint_after_steps": CHECKPOINT_AFTER_STEPS,
        "checkpoint_start_epoch": CHECKPOINT_START_EPOCH,
        "checkpoint_sampler_cursor": CHECKPOINT_SAMPLER_CURSOR,
        "checkpoint_boundary": "completed-epoch-one-before-epoch-two",
    }


def checkpoint_identity(
    harness_revision: str,
    fixture_receipt: dict,
    device: str,
) -> dict:
    return {
        "repository_base_revision": REPOSITORY_BASE_REVISION,
        "harness_revision": harness_revision,
        "source_revision": boundary.SOURCE_REVISION,
        "source_archive_sha256": boundary.SOURCE_ARCHIVE_SHA256,
        "source_file_content_map_sha256": (
            boundary.SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "baseline_receipt_sha256": BASELINE_RECEIPT_SHA256,
        "safe_recovery_receipt_sha256": (
            SAFE_RECOVERY_RECEIPT_SHA256
        ),
        "environment_input_sha256": coco.ENVIRONMENT_INPUT_SHA256,
        "environment_lock_sha256": coco.ENVIRONMENT_LOCK_SHA256,
        "fixture_content_map_sha256": (
            fixture_receipt["content_map_sha256"]
        ),
        "configuration_sha256": canonical_sha256(configuration()),
        "ema_source_sha256": EMA_SOURCE_SHA256,
        "port_sha256": {
            "grid": grid_port.PATCH_SHA256,
            "assignment_loss": assignment_port.PATCH_SHA256,
            "single_device_trainer": trainer_port.PATCH_SHA256,
            "synthetic_coco_trainer": coco.PATCH_SHA256,
            "safe_checkpoint_recovery": PATCH_SHA256,
            "synthetic_lifecycle": lifecycle.PATCH_SHA256,
            "ema_checkpoint_recovery": EMA_PATCH_SHA256,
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
        or not trainer.use_model_ema
        or trainer.ema_model.updates != EMA_CHECKPOINT_UPDATES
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
        "format": TRAINER_STATE_FORMAT,
        "model": trainer.model.state_dict(),
        "optimizer": trainer.optimizer.state_dict(),
        "ema": {
            "format": EMA_STATE_FORMAT,
            "model": trainer.ema_model.ema.state_dict(),
            "updates": trainer.ema_model.updates,
        },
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
        "input_size": list(trainer.input_size),
        "augmentation": {
            "mosaic_enabled": trainer.train_loader.batch_sampler.mosaic,
            "dataset_mosaic_enabled": trainer.exp.dataset.enable_mosaic,
            "dataset_mixup_enabled": trainer.exp.dataset.enable_mixup,
        },
        "best_ap": float(trainer.best_ap),
    }


def validate_ema_record(
    torch,
    record: dict,
    reference_state: dict,
    expected_updates: int,
) -> None:
    if (
        set(record) != {"format", "model", "updates"}
        or record["format"] != EMA_STATE_FORMAT
        or not isinstance(record["updates"], int)
        or isinstance(record["updates"], bool)
        or record["updates"] != expected_updates
        or set(record["model"]) != set(reference_state)
    ):
        raise ValueError("checkpoint EMA record identity changed")
    for name, reference in reference_state.items():
        value = record["model"][name]
        if (
            not isinstance(value, torch.Tensor)
            or list(value.shape) != list(reference.shape)
            or value.dtype != reference.dtype
            or (
                value.dtype.is_floating_point
                and not torch.isfinite(value).all()
            )
        ):
            raise ValueError(
                f"checkpoint EMA tensor changed: {name}"
            )


def restore_ema_record(ema_model, record: dict) -> None:
    if (
        set(record) != {"format", "model", "updates"}
        or record["format"] != EMA_STATE_FORMAT
        or not isinstance(record["updates"], int)
        or isinstance(record["updates"], bool)
        or record["updates"] < 0
    ):
        raise ValueError("EMA restore record is invalid")
    result = ema_model.ema.load_state_dict(
        record["model"],
        strict=True,
    )
    if result.missing_keys or result.unexpected_keys:
        raise ValueError("checkpoint EMA state is incomplete")
    ema_model.updates = record["updates"]


def restore_checkpoint_state(
    torch,
    np,
    state: dict,
    model,
    optimizer,
    device: str,
) -> dict:
    required = {
        "format",
        "model",
        "optimizer",
        "ema",
        "rng",
        "progress",
        "scheduler",
        "prefetched_batch",
        "input_size",
        "augmentation",
        "best_ap",
    }
    if set(state) != required:
        raise ValueError("checkpoint state keys changed")
    if state["format"] != TRAINER_STATE_FORMAT:
        raise ValueError("checkpoint application-state format changed")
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
        set(state["ema"]) != {"format", "model", "updates"}
        or state["ema"]["format"] != EMA_STATE_FORMAT
        or not isinstance(state["ema"]["updates"], int)
        or isinstance(state["ema"]["updates"], bool)
        or state["input_size"] != [coco.INPUT_SIZE, coco.INPUT_SIZE]
        or state["augmentation"]
        != {
            "mosaic_enabled": True,
            "dataset_mosaic_enabled": True,
            "dataset_mixup_enabled": False,
        }
        or state["best_ap"] != 0.0
        or state["ema"]["updates"] != EMA_CHECKPOINT_UPDATES
    ):
        raise ValueError("checkpoint Trainer state identity changed")
    validate_ema_record(
        torch,
        state["ema"],
        model.state_dict(),
        EMA_CHECKPOINT_UPDATES,
    )
    model_result = model.load_state_dict(state["model"], strict=True)
    if model_result.missing_keys or model_result.unexpected_keys:
        raise ValueError("checkpoint model state is incomplete")
    optimizer.load_state_dict(state["optimizer"])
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
            "ema_state_sha256": None,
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
        "ema_state_sha256": safe.state_content_sha256(
            state["ema"],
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
    if (
        not trainer.use_model_ema
        or trainer.ema_model.updates != EMA_CHECKPOINT_UPDATES
    ):
        raise ValueError("restored EMA construction boundary changed")
    restore_ema_record(trainer.ema_model, state["ema"])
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
    live_experiment_configuration = {
        "depth": experiment.depth,
        "width": experiment.width,
        "input_size": list(experiment.input_size),
        "mosaic_scale": list(experiment.mosaic_scale),
        "random_size": list(experiment.random_size),
        "ema": experiment.ema,
        "evaluation_interval": experiment.eval_interval,
    }
    if live_experiment_configuration != {
        "depth": 0.33,
        "width": 0.375,
        "input_size": [coco.INPUT_SIZE, coco.INPUT_SIZE],
        "mosaic_scale": lifecycle.LIVE_YOLOX_TINY_MOSAIC_SCALE,
        "random_size": lifecycle.LIVE_YOLOX_TINY_RANDOM_SIZE,
        "ema": True,
        "evaluation_interval": 10,
    }:
        raise ValueError("live YOLOX-Tiny EMA configuration changed")
    experiment.num_classes = coco.NUM_CLASSES
    experiment.warmup_epochs = 0
    experiment.no_aug_epochs = 0
    experiment.max_epoch = coco.EPOCH_COUNT
    experiment.ema = True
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
        or list(experiment.mosaic_scale)
        != lifecycle.LIVE_YOLOX_TINY_MOSAIC_SCALE
        or experiment.enable_mixup is not False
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
    ema_events = []
    ema_pending: dict = {}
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
                "ema_updates_before_step": trainer.ema_model.updates,
                "ema_state_before_step_sha256": (
                    safe.state_content_sha256(
                        trainer.ema_model.ema.state_dict(),
                        torch,
                        np,
                    )
                ),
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

    def observe_pre_ema(observed_trainer):
        if observed_trainer is not trainer or ema_pending:
            raise ValueError("EMA pre-update observer boundary changed")
        step = completed_before + len(trace)
        if (
            step < 1
            or observed_trainer.ema_model.updates != step - 1
        ):
            raise ValueError("EMA pre-update counter changed")
        live_parameters = dict(observed_trainer.model.named_parameters())
        ema_parameters = dict(
            observed_trainer.ema_model.ema.named_parameters()
        )
        live_buffers = dict(observed_trainer.model.named_buffers())
        ema_buffers = dict(
            observed_trainer.ema_model.ema.named_buffers()
        )
        parameter_name = next(iter(ema_parameters))
        floating_buffer_name = next(
            name
            for name, value in ema_buffers.items()
            if value.dtype.is_floating_point
        )
        integer_buffer_name = next(
            name
            for name, value in ema_buffers.items()
            if not value.dtype.is_floating_point
        )
        decay = observed_trainer.ema_model.decay(step)
        expected_parameter = ema_parameters[
            parameter_name
        ].detach().clone()
        expected_parameter *= decay
        expected_parameter += (
            (1.0 - decay)
            * live_parameters[parameter_name].detach()
        )
        expected_floating_buffer = ema_buffers[
            floating_buffer_name
        ].detach().clone()
        expected_floating_buffer *= decay
        expected_floating_buffer += (
            (1.0 - decay)
            * live_buffers[floating_buffer_name].detach()
        )
        ema_pending.update(
            {
                "step": step,
                "updates_before": (
                    observed_trainer.ema_model.updates
                ),
                "decay": decay,
                "parameter_name": parameter_name,
                "floating_buffer_name": floating_buffer_name,
                "integer_buffer_name": integer_buffer_name,
                "expected_parameter": expected_parameter,
                "expected_floating_buffer": (
                    expected_floating_buffer
                ),
                "integer_buffer_before": ema_buffers[
                    integer_buffer_name
                ].detach().clone(),
                "live_integer_buffer": live_buffers[
                    integer_buffer_name
                ].detach().clone(),
                "live_parameter_sha256": coco.tensor_digest(
                    live_parameters[parameter_name]
                ),
                "ema_parameter_before_sha256": coco.tensor_digest(
                    ema_parameters[parameter_name]
                ),
                "ema_floating_buffer_before_sha256": (
                    coco.tensor_digest(
                        ema_buffers[floating_buffer_name]
                    )
                ),
                "ema_integer_buffer_before_sha256": (
                    coco.tensor_digest(
                        ema_buffers[integer_buffer_name]
                    )
                ),
            }
        )

    def observe_post_ema(observed_trainer):
        if observed_trainer is not trainer or not ema_pending:
            raise ValueError("EMA post-update observer boundary changed")
        ema_parameters = dict(
            observed_trainer.ema_model.ema.named_parameters()
        )
        ema_buffers = dict(
            observed_trainer.ema_model.ema.named_buffers()
        )
        parameter_name = ema_pending["parameter_name"]
        floating_buffer_name = ema_pending["floating_buffer_name"]
        integer_buffer_name = ema_pending["integer_buffer_name"]
        actual_parameter = ema_parameters[parameter_name]
        actual_floating_buffer = ema_buffers[floating_buffer_name]
        actual_integer_buffer = ema_buffers[integer_buffer_name]
        if (
            observed_trainer.ema_model.updates
            != ema_pending["step"]
            or not torch.equal(
                actual_parameter,
                ema_pending["expected_parameter"],
            )
            or not torch.equal(
                actual_floating_buffer,
                ema_pending["expected_floating_buffer"],
            )
            or not torch.equal(
                actual_integer_buffer,
                ema_pending["integer_buffer_before"],
            )
            or torch.equal(
                actual_integer_buffer,
                ema_pending["live_integer_buffer"],
            )
            or observed_trainer.ema_model.ema.training
            or any(
                parameter.requires_grad
                for parameter in observed_trainer.ema_model.ema.parameters()
            )
            or actual_parameter.data_ptr()
            == dict(observed_trainer.model.named_parameters())[
                parameter_name
            ].data_ptr()
            or actual_floating_buffer.data_ptr()
            == dict(observed_trainer.model.named_buffers())[
                floating_buffer_name
            ].data_ptr()
        ):
            raise ValueError("EMA exact update semantics changed")
        for value in observed_trainer.ema_model.ema.state_dict().values():
            if (
                value.dtype.is_floating_point
                and not torch.isfinite(value).all()
            ):
                raise ValueError("EMA state contains a non-finite tensor")
        event = {
            key: value
            for key, value in ema_pending.items()
            if key
            not in {
                "expected_parameter",
                "expected_floating_buffer",
                "integer_buffer_before",
                "live_integer_buffer",
            }
        }
        event.update(
            {
                "updates_after": observed_trainer.ema_model.updates,
                "parameter_equation_exact": True,
                "floating_buffer_equation_exact": True,
                "integer_buffer_unchanged": True,
                "integer_buffer_differs_from_live": True,
                "evaluation_mode": True,
                "parameters_frozen": True,
                "selected_storage_not_aliased": True,
                "all_floating_state_finite": True,
                "ema_parameter_after_sha256": coco.tensor_digest(
                    actual_parameter
                ),
                "ema_floating_buffer_after_sha256": (
                    coco.tensor_digest(actual_floating_buffer)
                ),
                "ema_integer_buffer_after_sha256": (
                    coco.tensor_digest(actual_integer_buffer)
                ),
            }
        )
        ema_events.append(event)
        trace[-1]["ema_update"] = event
        ema_pending.clear()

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
        synthetic_checkpoint_probe=False,
        synthetic_coco_probe=False,
        synthetic_ema_checkpoint_probe=True,
        synthetic_epoch_observer=observe_epoch,
        synthetic_post_ema_observer=observe_post_ema,
        synthetic_post_step_observer=observe_post_step,
        synthetic_pre_ema_observer=observe_pre_ema,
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

    if (
        pending
        or ema_pending
        or write_guards.attempts
        or output_path.exists()
    ):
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
    expected_final_progress = completed_before + len(trace)
    if (
        len(trace) != expected_steps
        or len(ema_events) != expected_steps
        or [
            event["updates_after"] for event in ema_events
        ]
        != list(
            range(
                completed_before + 1,
                completed_before + expected_steps + 1,
            )
        )
        or [
            (step["epoch"], step["iteration"])
            for step in trace
        ]
        != expected_positions
        or trainer.max_iter
        != coco.EXPECTED_ITERATIONS_PER_EPOCH
        or trainer.max_epoch != coco.EPOCH_COUNT
        or list(experiment.dataset.scale)
        != lifecycle.LIVE_YOLOX_TINY_MOSAIC_SCALE
        or any(
            step["ema_updates_before_step"] != step["progress"]
            for step in trace
        )
        or trainer.device != device
        or trainer.scaler.is_enabled()
        or trainer.is_distributed
        or hasattr(trainer, "evaluator")
        or not trainer.use_model_ema
        or trainer.ema_model.updates != expected_final_progress
        or sum(1 for _ in trainer.ema_model.ema.buffers()) == 0
        or trainer.prefetcher.stream is not None
        or len(trainer.optimizer.param_groups)
        != coco.EXPECTED_OPTIMIZER_GROUPS
        or trainer.model.head.synthetic_cpu_fallback_attempts != 0
    ):
        raise ValueError("checkpoint Trainer result state changed")
    if (mode == "split-save") != (captured_state is not None):
        raise ValueError("checkpoint capture count changed")
    final_parameter_digest = backward.parameter_digest(trainer.model)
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
        "format": TRAINER_STATE_FORMAT,
        "model": trainer.model.state_dict(),
        "optimizer": trainer.optimizer.state_dict(),
        "ema": {
            "format": EMA_STATE_FORMAT,
            "model": trainer.ema_model.ema.state_dict(),
            "updates": trainer.ema_model.updates,
        },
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
        "input_size": list(trainer.input_size),
        "augmentation": {
            "mosaic_enabled": (
                trainer.train_loader.batch_sampler.mosaic
            ),
            "dataset_mosaic_enabled": (
                trainer.exp.dataset.enable_mosaic
            ),
            "dataset_mixup_enabled": (
                trainer.exp.dataset.enable_mixup
            ),
        },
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
    final_ema_state_sha256 = safe.state_content_sha256(
        final_training_state["ema"],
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
        "ema_update_events": ema_events,
        "ema_update_equations_exact": True,
        "ema_evaluation_mode_and_frozen": True,
        "ema_selected_storage_not_aliased": True,
        "ema_all_floating_state_finite": True,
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
        "loaded_ema_state_sha256": loaded_state_digests[
            "ema_state_sha256"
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
        "checkpoint_ema_state_sha256": captured_state_digests[
            "ema_state_sha256"
        ],
        "checkpoint_rng_state_sha256": captured_state_digests[
            "rng_state_sha256"
        ],
        "final_model_state_sha256": final_model_state_sha256,
        "final_optimizer_state_sha256": (
            final_optimizer_state_sha256
        ),
        "final_ema_state_sha256": final_ema_state_sha256,
        "final_ema_updates": trainer.ema_model.updates,
        "ema_state_key_count": len(
            trainer.ema_model.ema.state_dict()
        ),
        "ema_parameter_tensor_count": sum(
            1 for _ in trainer.ema_model.ema.parameters()
        ),
        "ema_buffer_tensor_count": sum(
            1 for _ in trainer.ema_model.ema.buffers()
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
        "live_experiment_configuration": (
            live_experiment_configuration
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
    locked_environment = coco.require_exact_locked_environment()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = coco.require_clean_harness_revision()
    backward.require_mps_fallback_disabled()
    baseline_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "lifecycle transitions receipt",
    )
    if boundary.sha256_bytes(baseline_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("lifecycle transitions receipt changed")
    baseline = json.loads(baseline_data)
    if (
        baseline["harness_revision"] != BASELINE_HARNESS_REVISION
        or baseline["result"][
            "live_configuration_derived_and_asserted"
        ]
        != "supported"
        or baseline["result"]["no_mosaic_l1_control_transition"]
        != "supported"
        or baseline["historical_configuration_correction"]["status"]
        != "contradicted"
        or baseline["historical_configuration_correction"][
            "executed_live_mosaic_scale"
        ]
        != lifecycle.LIVE_YOLOX_TINY_MOSAIC_SCALE
    ):
        raise ValueError("lifecycle transitions boundary changed")
    safe_recovery_data = boundary.read_regular_file(
        SAFE_RECOVERY_RECEIPT,
        "safe checkpoint recovery receipt",
    )
    if (
        boundary.sha256_bytes(safe_recovery_data)
        != SAFE_RECOVERY_RECEIPT_SHA256
    ):
        raise ValueError("safe checkpoint recovery receipt changed")
    safe_recovery_baseline = json.loads(safe_recovery_data)
    if (
        safe_recovery_baseline["harness_revision"]
        != SAFE_RECOVERY_HARNESS_REVISION
        or safe_recovery_baseline["result"][
            "cpu_safe_epoch_boundary_resume"
        ]
        != "supported"
        or safe_recovery_baseline["result"][
            "mps_safe_epoch_boundary_resume"
        ]
        != "supported"
    ):
        raise ValueError("safe checkpoint recovery boundary changed")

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
        lifecycle_receipts = lifecycle.apply_exact_lifecycle_port(
            source_root
        )
        ema_recovery_receipts = apply_exact_ema_recovery_port(
            source_root
        )
        fixture_root = temporary_root / "generated-coco"
        fixture_receipt = coco.create_fixture(fixture_root, cv2, np)
        identity = checkpoint_identity(
            harness_revision,
            fixture_receipt,
            device,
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
                    "yolox.utils.ema",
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
        "identity": identity,
        "ports": {
            "grid": grid_receipt,
            "assignment_loss": assignment_receipts,
            "single_device_trainer": trainer_receipts,
            "synthetic_coco_trainer": coco_receipts,
            "safe_checkpoint_recovery": recovery_receipts,
            "synthetic_lifecycle": lifecycle_receipts,
            "ema_checkpoint_recovery": ema_recovery_receipts,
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
) -> list[str]:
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
) -> dict:
    completed = subprocess.run(
        worker_command(
            source_archive,
            mode,
            device,
            checkpoint_path,
            expected_bundle_digest,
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
) -> dict:
    completed = subprocess.run(
        worker_command(
            source_archive,
            "split-resume",
            "cpu",
            checkpoint_path,
            expected_bundle_digest,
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
            "ema_update_events",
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
    split_ema_events = [
        *save_result["ema_update_events"],
        *resume_result["ema_update_events"],
    ]
    exact_ema_events = (
        split_ema_events
        == uninterrupted_result["ema_update_events"]
    )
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
    checkpoint_ema = (
        save_result["checkpoint_ema_state_sha256"]
        == resume_result["loaded_ema_state_sha256"]
        == save_result["final_ema_state_sha256"]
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
    exact_final_ema_state = (
        resume_result["final_ema_state_sha256"]
        == uninterrupted_result["final_ema_state_sha256"]
        and resume_result["final_ema_updates"] == EMA_FINAL_UPDATES
        and uninterrupted_result["final_ema_updates"]
        == EMA_FINAL_UPDATES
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
        "concatenated_ema_events_match_uninterrupted_exactly": (
            exact_ema_events
        ),
        "checkpoint_model_state_matches_loaded_exactly": (
            checkpoint_model
        ),
        "checkpoint_optimizer_state_matches_loaded_exactly": (
            checkpoint_optimizer
        ),
        "checkpoint_ema_state_matches_loaded_exactly": checkpoint_ema,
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
        "final_ema_state_matches_uninterrupted_exactly": (
            exact_final_ema_state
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
                and exact_ema_events
                and checkpoint_model
                and checkpoint_optimizer
                and checkpoint_ema
                and checkpoint_rng
                and checkpoint_full_state
                and exact_final_model_state
                and exact_final_optimizer_state
                and exact_final_ema_state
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
) -> dict:
    checkpoint_path = root / f"{device}.safe-checkpoint"
    uninterrupted = invoke_worker(
        source_archive,
        "uninterrupted",
        device,
    )
    split_save = invoke_worker(
        source_archive,
        "split-save",
        device,
        checkpoint_path,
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
) -> list[dict]:
    checks = [
        require_worker_rejection(
            source_archive,
            checkpoint_path,
            "0" * 64,
            "external bundle digest mismatch",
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


def run_probe(source_archive: Path) -> dict:
    boundary.require_target_platform()
    harness_revision = coco.require_clean_harness_revision()
    archive = boundary.read_regular_file(
        source_archive,
        "YOLOX source archive",
    )
    if boundary.sha256_bytes(archive) != boundary.SOURCE_ARCHIVE_SHA256:
        raise ValueError("YOLOX source archive identity changed")
    baseline = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "lifecycle transitions receipt",
    )
    if boundary.sha256_bytes(baseline) != BASELINE_RECEIPT_SHA256:
        raise ValueError("lifecycle transitions receipt changed")
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-checkpoint-parent-"
    ) as temporary:
        root = Path(temporary).resolve(strict=True)
        cpu_checkpoint = root / "cpu.safe-checkpoint"
        cpu_uninterrupted = invoke_worker(
            source_archive,
            "uninterrupted",
            "cpu",
        )
        cpu_save = invoke_worker(
            source_archive,
            "split-save",
            "cpu",
            cpu_checkpoint,
        )
        cpu_save_receipt = cpu_save["checkpoint_save"]
        cpu_resume = invoke_worker(
            source_archive,
            "split-resume",
            "cpu",
            cpu_checkpoint,
            cpu_save_receipt["bundle_content_sha256"],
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
        corruption = corruption_checks(
            source_archive,
            cpu_checkpoint,
            cpu_save["identity"],
            cpu_save_receipt["bundle_content_sha256"],
            root,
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
            )
        )
        if mps["comparison"]["status"] != "supported":
            raise ValueError(
                f"MPS EMA recovery contradicted: {mps['comparison']}"
            )
        all_workers = [
            cpu["uninterrupted"],
            cpu["split_save"],
            cpu["split_resume"],
            mps["uninterrupted"],
            mps["split_save"],
            mps["split_resume"],
        ]
        unique_worker_process_count = len(
            {worker["process_id"] for worker in all_workers}
        )
        if unique_worker_process_count != 6:
            raise ValueError("EMA recovery did not use six fresh processes")
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-tiny-ema-execution-and-pickle-free-"
            "fresh-process-recovery-not-real-training-or-quality"
        ),
        "recorded_at": "2026-07-29",
        "repository_base_revision": REPOSITORY_BASE_REVISION,
        "harness_revision": harness_revision,
        "candidate": "yolox-tiny",
        "source_revision": boundary.SOURCE_REVISION,
        "source_archive_sha256": boundary.SOURCE_ARCHIVE_SHA256,
        "source_file_content_map_sha256": (
            boundary.SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "baseline_lifecycle_receipt_sha256": BASELINE_RECEIPT_SHA256,
        "safe_recovery_receipt_sha256": (
            SAFE_RECOVERY_RECEIPT_SHA256
        ),
        "configuration": configuration(),
        "safe_checkpoint_format": {
            "name": safe.FORMAT,
            "schema_version": safe.SCHEMA_VERSION,
            "canonical_json": True,
            "numeric_npy_tensors": True,
            "numpy_allow_pickle": False,
            "torch_pickle_serialization_used": False,
            "atomic_directory_commit": True,
            "external_bundle_content_digest_required": True,
            "symlinks_rejected": True,
            "unexpected_entries_rejected": True,
        },
        "result": {
            "cpu": cpu,
            "mps": mps,
            "cpu_safe_ema_epoch_boundary_resume": "supported",
            "mps_safe_ema_epoch_boundary_resume": (
                mps["comparison"]["status"]
            ),
            "ema_execution_and_update_count": "supported",
            "safe_checkpoint_ema_state_extension": "supported",
            "unique_worker_process_count": (
                unique_worker_process_count
            ),
            "corruption_guards": corruption,
            "fresh_process_uninterrupted_split_equivalence": (
                "supported"
            ),
            "mid_epoch_resume": "not-attempted",
            "multi_worker_resume": "not-attempted",
            "upstream_pickle_checkpoint": "rejected-not-used",
            "random_resize_runtime_port": "not-attempted",
            "no_augmentation_l1_transition": "not-attempted",
            "evaluation_port": "not-attempted",
            "amp_training_port": "not-attempted",
            "distributed_training_port": "not-attempted",
        },
        "real_footage_accessed": False,
        "synthetic_coco_fixture_created": True,
        "real_dataset_created": False,
        "human_annotation_used": False,
        "synthetic_checkpoint_saved": True,
        "synthetic_checkpoint_loaded": True,
        "synthetic_ema_state_saved": True,
        "synthetic_ema_state_loaded": True,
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
        receipt = run_probe(args.source_archive)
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
            raise ValueError("EMA worker receipt output is forbidden")
        receipt = run_worker(
            args.source_archive,
            args.worker_mode,
            args.device,
            args.checkpoint_path,
            args.expected_bundle_content_sha256,
        )
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
