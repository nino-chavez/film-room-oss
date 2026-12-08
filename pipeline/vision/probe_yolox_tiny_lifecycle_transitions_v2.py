#!/usr/bin/env python3
"""Exercise YOLOX resize and no-augmentation/L1 lifecycle transitions.

The probe also records an append-only correction: D0050/D0051 described the
YOLOX-Tiny mosaic scale inaccurately. It derives and asserts the live exact
experiment/dataset configuration before running generated data on CPU/MPS.
It does not access footage, load or save checkpoints, retain weights, measure
quality, or authorize real training.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import random
import re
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
import probe_yolox_tiny_safe_checkpoint_recovery_v2 as recovery
import probe_yolox_tiny_synthetic_coco_trainer_v2 as coco


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "45f7c5a08746b8ce2e45821a9c2a118831f79552"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-safe-checkpoint-recovery-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "53c30f5a85dc8fc76066fa83e8a722603941c8d7da4d7fc94ca8a0f85501db26"
)
BASELINE_HARNESS_REVISION = (
    "131adf5789a666eb0eb530663b427d7a13f43c9f"
)
ENVIRONMENT_INPUT = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-trainer-smoke.in"
)
ENVIRONMENT_INPUT_SHA256 = (
    "9b7fb759dc3ec0b745ff0b866a6504513f07c5ab299dcaeba918ed257aaac3d8"
)
ENVIRONMENT_LOCK = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-trainer-smoke.lock"
)
ENVIRONMENT_LOCK_SHA256 = (
    "77134dd45686ba10ebf1ec72dc31889466159a32bd0f2746c930f7a8f2778577"
)
PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-synthetic-lifecycle-transitions-v2.patch"
)
PATCH_SHA256 = (
    "0c2edaec7335d22206bbc759f9c505aaa98d34a0796ba9f6e937f30c79c89e6a"
)
PORT_TARGETS = (
    {
        "path": "yolox/core/trainer.py",
        "original_sha256": (
            "6e1c39da917ffd0f4566c0aee6afcc4bdfcdc3869403f6dcc2ed94993f9561f1"
        ),
        "patched_sha256": (
            "62eef00b205ed7985fe1fa829dbcdb1483a11744a7facaef5d34cb73c679f904"
        ),
    },
    {
        "path": "yolox/data/datasets/mosaicdetection.py",
        "original_sha256": (
            "91f205b369a6ae642fea0a9381515359209a96e4164da86d0977e1d2d8e33aed"
        ),
        "patched_sha256": (
            "318842b38738c0dd58932eea20428cd4b9c8055197ce9843278079cf9edd6e27"
        ),
    },
)
MODEL_SEED = 1103
FIXTURE_SEED = 1103
INPUT_SIZE = 416
NUM_CLASSES = 2
BATCH_SIZE = 1
IMAGE_COUNT = 4
EPOCH_COUNT = 4
EXPECTED_ITERATIONS_PER_EPOCH = 4
EXPECTED_TRAINED_STEPS = 16
EXPECTED_OPTIMIZER_GROUPS = 3
NO_AUG_EPOCHS = 1
NO_AUG_TRANSITION_EPOCH = 3
NO_AUG_TRANSITION_STEP = 9
RANDOM_RESIZE_AFTER_STEP = 10
RANDOM_SIZE = (12, 12)
LIVE_YOLOX_TINY_RANDOM_SIZE = [10, 20]
RESIZED_INPUT_SIZE = 384
HISTORICAL_DECLARED_MOSAIC_SCALE = [0.1, 2.0]
LIVE_YOLOX_TINY_MOSAIC_SCALE = [0.5, 1.5]
LOSS_NAMES = (
    "total_loss",
    "iou_loss",
    "conf_loss",
    "cls_loss",
    "num_fg",
)


def require_clean_harness_revision() -> str:
    revision = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("synthetic lifecycle revision is invalid")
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
            "synthetic lifecycle probe requires a clean exact revision"
        )
    return revision


def require_exact_locked_environment() -> dict[str, str]:
    if sys.prefix == sys.base_prefix:
        raise ValueError(
            "synthetic COCO Trainer probe requires an isolated environment"
        )
    for path, expected, label in (
        (
            ENVIRONMENT_INPUT,
            ENVIRONMENT_INPUT_SHA256,
            "synthetic COCO Trainer environment input",
        ),
        (
            ENVIRONMENT_LOCK,
            ENVIRONMENT_LOCK_SHA256,
            "synthetic COCO Trainer environment lock",
        ),
    ):
        data = boundary.read_regular_file(path, label)
        if boundary.sha256_bytes(data) != expected:
            raise ValueError(f"{label} does not match its embedded digest")

    lock = boundary.read_regular_file(
        ENVIRONMENT_LOCK,
        "synthetic COCO Trainer environment lock",
    ).decode("utf-8")
    locked = {}
    for name, version in re.findall(
        r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^ \\\\\n]+)",
        lock,
        flags=re.MULTILINE,
    ):
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in locked:
            raise ValueError("Trainer lock has a duplicate distribution")
        locked[normalized] = version
    installed = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if not name:
            raise ValueError("Trainer environment has unnamed distribution")
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in installed:
            raise ValueError(
                "Trainer environment has duplicate distribution"
            )
        installed[normalized] = distribution.version
    if installed != locked:
        missing = sorted(set(locked) - set(installed))
        extra = sorted(set(installed) - set(locked))
        mismatched = sorted(
            name
            for name in set(locked) & set(installed)
            if locked[name] != installed[name]
        )
        raise ValueError(
            "Trainer environment does not exactly match lock: "
            f"missing={missing}, extra={extra}, mismatched={mismatched}"
        )
    return locked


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


def apply_exact_lifecycle_port(source_root: Path) -> list[dict]:
    patch = boundary.read_regular_file(
        PATCH_PATH,
        "synthetic lifecycle transitions patch",
    )
    if boundary.sha256_bytes(patch) != PATCH_SHA256:
        raise ValueError("synthetic lifecycle patch digest changed")
    for target in PORT_TARGETS:
        current = boundary.read_regular_file(
            source_root / target["path"],
            f"synthetic lifecycle original {target['path']}",
        )
        if boundary.sha256_bytes(current) != target["original_sha256"]:
            raise ValueError(
                f"synthetic lifecycle original changed: {target['path']}"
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
            f"synthetic lifecycle patched {target['path']}",
        )
        if boundary.sha256_bytes(patched) != target["patched_sha256"]:
            raise ValueError(
                f"synthetic lifecycle patched bytes changed: {target['path']}"
            )
        receipts.append({**target, "temporary_extracted_source_only": True})
    return receipts


def fixture_content_map(root: Path) -> dict:
    records = []
    for path in sorted(
        (path for path in root.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(root).as_posix().encode("utf-8"),
    ):
        relative = path.relative_to(root).as_posix()
        digest = boundary.sha256_bytes(
            boundary.read_regular_file(path, f"fixture {relative}")
        )
        records.append({"path": relative, "sha256": digest})
    payload = "".join(
        f"{record['sha256']}  ./{record['path']}\n"
        for record in records
    ).encode("utf-8")
    return {
        "file_count": len(records),
        "files": records,
        "content_map_sha256": boundary.sha256_bytes(payload),
    }


def create_fixture(root: Path, cv2, np) -> dict:
    image_root = root / "images" / "train"
    annotations_root = root / "annotations"
    image_root.mkdir(parents=True)
    annotations_root.mkdir()
    images = []
    annotations = []
    annotation_id = 1
    for index in range(IMAGE_COUNT):
        image_id = index + 1
        filename = f"generated-{image_id:03d}.png"
        pixels = np.full(
            (INPUT_SIZE, INPUT_SIZE, 3),
            (30 + index * 17, 48 + index * 13, 72 + index * 11),
            dtype=np.uint8,
        )
        person_x = 92 + index * 5
        person_y = 72 + index * 3
        person_w = 112
        person_h = 260
        ball_x = 258 - index * 4
        ball_y = 96 + index * 7
        ball_size = 38
        cv2.rectangle(
            pixels,
            (person_x, person_y),
            (person_x + person_w, person_y + person_h),
            (45 + index * 20, 180 - index * 12, 220),
            thickness=-1,
        )
        cv2.circle(
            pixels,
            (ball_x + ball_size // 2, ball_y + ball_size // 2),
            ball_size // 2,
            (30, 215, 245),
            thickness=-1,
        )
        if not cv2.imwrite(str(image_root / filename), pixels):
            raise ValueError("generated fixture image could not be written")
        images.append(
            {
                "id": image_id,
                "file_name": filename,
                "width": INPUT_SIZE,
                "height": INPUT_SIZE,
            }
        )
        for category_id, box in (
            (
                1,
                [person_x, person_y, person_w, person_h],
            ),
            (
                2,
                [ball_x, ball_y, ball_size, ball_size],
            ),
        ):
            annotations.append(
                {
                    "id": annotation_id,
                    "image_id": image_id,
                    "category_id": category_id,
                    "bbox": box,
                    "area": box[2] * box[3],
                    "iscrowd": 0,
                    "segmentation": [],
                }
            )
            annotation_id += 1
    coco = {
        "info": {
            "description": (
                "Film Room procedural non-photographic Trainer smoke"
            )
        },
        "licenses": [],
        "images": images,
        "annotations": annotations,
        "categories": [
            {"id": 1, "name": "person", "supercategory": "subject"},
            {"id": 2, "name": "volleyball", "supercategory": "object"},
        ],
    }
    annotation_path = annotations_root / "instances_train.json"
    annotation_path.write_text(
        json.dumps(coco, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    receipt = fixture_content_map(root)
    if receipt["file_count"] != IMAGE_COUNT + 1:
        raise ValueError("generated fixture file count changed")
    return {
        **receipt,
        "image_count": IMAGE_COUNT,
        "annotation_count": len(annotations),
        "coco_category_ids": [1, 2],
        "coco_category_names": ["person", "volleyball"],
        "image_layout": "images/train",
        "annotation_path": "annotations/instances_train.json",
        "procedural_non_photographic": True,
        "temporary_only": True,
    }


def tensor_digest(tensor) -> str:
    value = tensor.detach().cpu().contiguous()
    digest = hashlib.sha256()
    metadata = json.dumps(
        {
            "dtype": str(value.dtype),
            "shape": list(value.shape),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    for section in (metadata, value.numpy().tobytes()):
        digest.update(len(section).to_bytes(8, "big"))
        digest.update(section)
    return digest.hexdigest()


def array_digest(array) -> str:
    value = array.copy(order="C")
    digest = hashlib.sha256()
    metadata = json.dumps(
        {
            "dtype": str(value.dtype),
            "shape": list(value.shape),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    for section in (metadata, value.tobytes(order="C")):
        digest.update(len(section).to_bytes(8, "big"))
        digest.update(section)
    return digest.hexdigest()


def gradient_receipt(torch, model) -> dict:
    parameter_count = 0
    nonzero_count = 0
    squared_sum = 0.0
    for parameter in model.parameters():
        if parameter.grad is None:
            continue
        parameter_count += 1
        gradient = parameter.grad.detach()
        if not torch.isfinite(gradient).all():
            raise ValueError("synthetic COCO Trainer gradient is not finite")
        if torch.count_nonzero(gradient).item() > 0:
            nonzero_count += 1
        squared_sum += float(
            gradient.float().square().sum().detach().cpu().item()
        )
    norm = math.sqrt(squared_sum)
    if (
        parameter_count == 0
        or nonzero_count == 0
        or not math.isfinite(norm)
        or norm <= 0
    ):
        raise ValueError("synthetic COCO Trainer produced no usable gradient")
    return {
        "parameter_count": parameter_count,
        "nonzero_parameter_count": nonzero_count,
        "l2_norm": norm,
    }


def require_losses(outputs: dict) -> dict[str, float]:
    losses = {
        name: backward.require_finite_scalar(outputs[name], name)
        for name in LOSS_NAMES
    }
    if losses["total_loss"] <= 0:
        raise ValueError("synthetic COCO Trainer loss must be positive")
    return losses


def run_device(
    torch,
    np,
    get_exp,
    source_root: Path,
    fixture_root: Path,
    device: str,
) -> dict:
    started = time.monotonic()
    random.seed(MODEL_SEED)
    np.random.seed(MODEL_SEED)
    torch.manual_seed(MODEL_SEED)
    experiment = get_exp(
        str(source_root / "exps" / "default" / "yolox_tiny.py"),
        None,
    )
    live_experiment_configuration = {
        "depth": experiment.depth,
        "width": experiment.width,
        "input_size": list(experiment.input_size),
        "test_size": list(experiment.test_size),
        "mosaic_probability": experiment.mosaic_prob,
        "mosaic_scale": list(experiment.mosaic_scale),
        "mixup": experiment.enable_mixup,
        "hsv_probability": experiment.hsv_prob,
        "flip_probability": experiment.flip_prob,
        "degrees": experiment.degrees,
        "translate": experiment.translate,
        "shear": experiment.shear,
        "random_size": list(experiment.random_size),
        "evaluation_interval": experiment.eval_interval,
    }
    if live_experiment_configuration != {
        "depth": 0.33,
        "width": 0.375,
        "input_size": [INPUT_SIZE, INPUT_SIZE],
        "test_size": [INPUT_SIZE, INPUT_SIZE],
        "mosaic_probability": 1.0,
        "mosaic_scale": LIVE_YOLOX_TINY_MOSAIC_SCALE,
        "mixup": False,
        "hsv_probability": 1.0,
        "flip_probability": 0.5,
        "degrees": 10.0,
        "translate": 0.1,
        "shear": 2.0,
        "random_size": LIVE_YOLOX_TINY_RANDOM_SIZE,
        "evaluation_interval": 10,
    }:
        raise ValueError("live YOLOX-Tiny experiment configuration changed")
    experiment.num_classes = NUM_CLASSES
    experiment.warmup_epochs = 0
    experiment.no_aug_epochs = NO_AUG_EPOCHS
    experiment.max_epoch = EPOCH_COUNT
    experiment.ema = False
    experiment.save_history_ckpt = False
    experiment.print_interval = 100
    experiment.data_dir = str(fixture_root)
    experiment.train_name = "images/train"
    experiment.train_ann = "instances_train.json"
    experiment.data_num_workers = 0
    experiment.data_loader_pin_memory = False
    experiment.seed = FIXTURE_SEED
    experiment.random_size = RANDOM_SIZE
    experiment.output_dir = str(
        fixture_root.parent / f"forbidden-{device}-output"
    )
    model = experiment.get_model()
    if (
        experiment.depth != 0.33
        or experiment.width != 0.375
        or tuple(experiment.input_size) != (INPUT_SIZE, INPUT_SIZE)
        or list(experiment.mosaic_scale)
        != LIVE_YOLOX_TINY_MOSAIC_SCALE
        or experiment.enable_mixup is not False
        or model.head.num_classes != NUM_CLASSES
    ):
        raise ValueError("YOLOX-Tiny lifecycle experiment boundary changed")
    initial_parameter_digest = backward.parameter_digest(model)
    pending: dict = {}
    trace = []
    no_aug_events = []
    resize_events = []
    materialization_events = []
    preprocess_events = []
    suppressed_checkpoint_events = []

    def observe_step(observed_model, observed_optimizer):
        if pending:
            raise ValueError("Trainer observer step overlap")
        progress = len(trace)
        learning_rates = [
            float(group["lr"])
            for group in observed_optimizer.param_groups
        ]
        if progress == 0:
            expected = experiment.basic_lr_per_img * BATCH_SIZE
        else:
            expected = trainer.lr_scheduler.update_lr(progress)
        if any(rate != expected for rate in learning_rates):
            raise ValueError("Trainer pre-step learning rate changed")
        pending.update(
            {
                "progress": progress,
                "pre_step_parameter_sha256": (
                    backward.parameter_digest(observed_model)
                ),
                "optimizer_learning_rates": learning_rates,
                "expected_optimizer_learning_rate": expected,
                "gradient": gradient_receipt(torch, observed_model),
            }
        )

    def observe_batch(observed_trainer, inputs, targets, outputs):
        if observed_trainer is not trainer:
            raise ValueError("Trainer batch observer identity changed")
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
            raise ValueError("YOLOX internal class IDs changed")
        progress = pending["progress"]
        pending.update(
            {
                "epoch": observed_trainer.epoch + 1,
                "iteration": observed_trainer.iter + 1,
                "input_sha256": tensor_digest(inputs),
                "target_sha256": tensor_digest(targets),
                "input_shape": list(inputs.shape),
                "target_shape": list(targets.shape),
                "valid_target_count": int(valid.shape[0]),
                "internal_class_ids": class_ids,
                "losses": require_losses(outputs),
                "l1_loss": backward.require_finite_scalar(
                    outputs["l1_loss"],
                    "l1_loss",
                ),
                "input_size": list(observed_trainer.input_size),
                "mosaic_enabled": (
                    observed_trainer.train_loader.batch_sampler.mosaic
                ),
                "dataset_mosaic_enabled": (
                    observed_trainer.exp.dataset.enable_mosaic
                ),
                "l1_enabled": observed_trainer.model.head.use_l1,
                "scheduled_next_learning_rate": (
                    observed_trainer.lr_scheduler.update_lr(progress + 1)
                ),
            }
        )

    def observe_post_step(observed_model, observed_optimizer):
        post = backward.parameter_digest(observed_model)
        if post == pending["pre_step_parameter_sha256"]:
            raise ValueError("Trainer optimizer did not update parameters")
        pending["post_step_parameter_sha256"] = post
        pending["parameter_update_observed"] = True
        pending["optimizer_group_count"] = len(
            observed_optimizer.param_groups
        )
        trace.append(dict(pending))
        pending.clear()

    def observe_materialization(observed_dataset, branch, image, labels):
        if observed_dataset is not experiment.dataset:
            raise ValueError("materialization dataset identity changed")
        materialization_events.append(
            {
                "materialization": len(materialization_events) + 1,
                "branch": branch,
                "dataset_enable_mosaic": (
                    observed_dataset.enable_mosaic
                ),
                "dataset_enable_mixup": (
                    observed_dataset.enable_mixup
                ),
                "input_dimension": list(observed_dataset.input_dim),
                "image_shape": list(image.shape),
                "label_shape": list(labels.shape),
                "image_sha256": array_digest(image),
                "label_sha256": array_digest(labels),
            }
        )

    def observe_preprocess(
        observed_trainer,
        raw_inputs,
        raw_targets,
        processed_inputs,
        processed_targets,
    ):
        if observed_trainer is not trainer:
            raise ValueError("preprocess Trainer identity changed")
        step = len(preprocess_events) + 1
        target_size = list(observed_trainer.input_size)
        scale_y = target_size[0] / INPUT_SIZE
        scale_x = target_size[1] / INPUT_SIZE
        expected_targets = raw_targets.clone()
        expected_targets[..., 1::2] *= scale_x
        expected_targets[..., 2::2] *= scale_y
        if not torch.equal(expected_targets, processed_targets):
            raise ValueError("preprocess target scaling changed")
        preprocess_events.append(
            {
                "step": step,
                "raw_input_shape": list(raw_inputs.shape),
                "processed_input_shape": list(processed_inputs.shape),
                "target_size": target_size,
                "scale_x": scale_x,
                "scale_y": scale_y,
                "targets_scaled_exactly": True,
                "raw_input_sha256": tensor_digest(raw_inputs),
                "processed_input_sha256": tensor_digest(
                    processed_inputs
                ),
                "raw_target_sha256": tensor_digest(raw_targets),
                "processed_target_sha256": tensor_digest(
                    processed_targets
                ),
            }
        )

    def observe_no_aug(
        observed_trainer,
        previous_mosaic,
        previous_l1,
        previous_eval_interval,
    ):
        no_aug_events.append(
            {
                "epoch": observed_trainer.epoch + 1,
                "next_step": (
                    observed_trainer.epoch
                    * observed_trainer.max_iter
                    + 1
                ),
                "batch_sampler_mosaic_before": previous_mosaic,
                "batch_sampler_mosaic_after": (
                    observed_trainer.train_loader.batch_sampler.mosaic
                ),
                "dataset_mosaic_at_transition": (
                    observed_trainer.exp.dataset.enable_mosaic
                ),
                "l1_before": previous_l1,
                "l1_after": observed_trainer.model.head.use_l1,
                "evaluation_interval_before": previous_eval_interval,
                "evaluation_interval_after": (
                    observed_trainer.exp.eval_interval
                ),
            }
        )

    def observe_resize(observed_trainer, previous_size):
        resize_events.append(
            {
                "after_step": observed_trainer.progress_in_iter + 1,
                "previous_input_size": list(previous_size),
                "next_input_size": list(observed_trainer.input_size),
                "device": str(observed_trainer.device),
            }
        )

    def observe_suppressed_checkpoint(observed_trainer, name):
        suppressed_checkpoint_events.append(
            {
                "epoch": observed_trainer.epoch + 1,
                "before_step": (
                    observed_trainer.epoch
                    * observed_trainer.max_iter
                    + 1
                ),
                "checkpoint_name": name,
                "suppressed": True,
            }
        )

    arguments = SimpleNamespace(
        batch_size=BATCH_SIZE,
        cache=None,
        ckpt=None,
        device=device,
        exp_file="exact-yolox-tiny-source",
        experiment_name="synthetic-lifecycle-transitions-probe",
        fp16=False,
        logger="none",
        occupy=False,
        resume=False,
        start_epoch=None,
        synthetic_batch_observer=observe_batch,
        synthetic_checkpoint_probe=False,
        synthetic_coco_probe=False,
        synthetic_lifecycle_probe=True,
        synthetic_materialization_observer=observe_materialization,
        synthetic_no_aug_observer=observe_no_aug,
        synthetic_post_step_observer=observe_post_step,
        synthetic_preprocess_observer=observe_preprocess,
        synthetic_probe=False,
        synthetic_resize_observer=observe_resize,
        synthetic_step_observer=observe_step,
        synthetic_suppressed_checkpoint_observer=(
            observe_suppressed_checkpoint
        ),
    )
    output_path = Path(experiment.output_dir)
    if output_path.exists():
        raise ValueError("synthetic COCO Trainer output pre-exists")
    write_guards = trainer_port.WriteGuards(torch)
    write_guards.install()
    try:
        try:
            trainer = experiment.get_trainer(arguments)
            trainer.train()
        except Exception as error:
            if write_guards.attempts:
                raise trainer_port.ProbeGuardViolation(
                    "synthetic COCO Trainer attempted forbidden output"
                ) from error
            if model.head.synthetic_cpu_fallback_attempts:
                raise trainer_port.ProbeGuardViolation(
                    "synthetic COCO Trainer attempted CPU fallback"
                ) from error
            raise
    finally:
        write_guards.restore()

    if pending:
        raise ValueError("synthetic COCO Trainer observer was incomplete")
    if write_guards.attempts or output_path.exists():
        raise ValueError("synthetic COCO Trainer emitted output")
    if (
        trainer.max_epoch != EPOCH_COUNT
        or trainer.max_iter != EXPECTED_ITERATIONS_PER_EPOCH
        or len(trace) != EXPECTED_TRAINED_STEPS
        or trainer.epoch != EPOCH_COUNT - 1
        or trainer.iter != EXPECTED_ITERATIONS_PER_EPOCH - 1
        or trainer.device != device
        or trainer.scaler.is_enabled()
        or trainer.is_distributed
        or hasattr(trainer, "evaluator")
        or trainer.prefetcher.stream is not None
        or len(trainer.optimizer.param_groups)
        != EXPECTED_OPTIMIZER_GROUPS
        or trainer.model.head.synthetic_cpu_fallback_attempts != 0
    ):
        raise ValueError("synthetic COCO Trainer state changed")
    expected_positions = [
        (epoch, iteration)
        for epoch in range(1, EPOCH_COUNT + 1)
        for iteration in range(1, EXPECTED_ITERATIONS_PER_EPOCH + 1)
    ]
    if [
        (step["epoch"], step["iteration"])
        for step in trace
    ] != expected_positions:
        raise ValueError("synthetic lifecycle progress changed")
    expected_no_aug_event = {
        "epoch": NO_AUG_TRANSITION_EPOCH,
        "next_step": NO_AUG_TRANSITION_STEP,
        "batch_sampler_mosaic_before": True,
        "batch_sampler_mosaic_after": False,
        "dataset_mosaic_at_transition": True,
        "l1_before": False,
        "l1_after": True,
        "evaluation_interval_before": 10,
        "evaluation_interval_after": 1,
    }
    if no_aug_events != [expected_no_aug_event]:
        raise ValueError("no-mosaic/L1 transition changed")
    if suppressed_checkpoint_events != [
        {
            "epoch": NO_AUG_TRANSITION_EPOCH,
            "before_step": NO_AUG_TRANSITION_STEP,
            "checkpoint_name": "last_mosaic_epoch",
            "suppressed": True,
        }
    ]:
        raise ValueError("suppressed transition checkpoint changed")
    if resize_events != [
        {
            "after_step": RANDOM_RESIZE_AFTER_STEP,
            "previous_input_size": [INPUT_SIZE, INPUT_SIZE],
            "next_input_size": [
                RESIZED_INPUT_SIZE,
                RESIZED_INPUT_SIZE,
            ],
            "device": device,
        }
    ]:
        raise ValueError("device-local random resize transition changed")
    expected_materialization_branches = (
        ["mosaic-affine"] * 9
        + ["single-image-hsv-flip"] * 8
    )
    if [
        event["branch"] for event in materialization_events
    ] != expected_materialization_branches:
        raise ValueError("prefetch materialization crossover changed")
    if len(preprocess_events) != EXPECTED_TRAINED_STEPS:
        raise ValueError("preprocess event count changed")
    for step_number, (step, preprocess) in enumerate(
        zip(trace, preprocess_events),
        start=1,
    ):
        l1_expected = step_number >= NO_AUG_TRANSITION_STEP
        post_size = (
            RESIZED_INPUT_SIZE
            if step_number > RANDOM_RESIZE_AFTER_STEP
            else INPUT_SIZE
        )
        if (
            step["l1_enabled"] is not l1_expected
            or (step["l1_loss"] > 0) is not l1_expected
            or step["input_size"] != [post_size, post_size]
            or step["input_shape"]
            != [BATCH_SIZE, 3, post_size, post_size]
            or preprocess["step"] != step_number
            or preprocess["raw_input_shape"]
            != [BATCH_SIZE, 3, INPUT_SIZE, INPUT_SIZE]
            or preprocess["processed_input_shape"]
            != [BATCH_SIZE, 3, post_size, post_size]
            or preprocess["target_size"] != [post_size, post_size]
            or preprocess["targets_scaled_exactly"] is not True
        ):
            raise ValueError(
                f"lifecycle step oracle changed at step {step_number}"
            )
        expected_scale = post_size / INPUT_SIZE
        if (
            preprocess["scale_x"] != expected_scale
            or preprocess["scale_y"] != expected_scale
        ):
            raise ValueError(
                f"lifecycle preprocess scale changed at step {step_number}"
            )
    observed_classes = sorted(
        {
            class_id
            for step in trace
            for class_id in step["internal_class_ids"]
        }
    )
    if observed_classes != [0, 1]:
        raise ValueError("both synthetic classes were not trained")
    loader = trainer.train_loader
    dataset = experiment.dataset
    loader_chain = {
        "dataset": type(dataset._dataset).__name__,
        "mosaic_wrapper": type(dataset).__name__,
        "transform": type(dataset.preproc).__name__,
        "sampler": type(loader.batch_sampler.sampler).__name__,
        "batch_sampler": type(loader.batch_sampler).__name__,
        "data_loader": type(loader).__name__,
        "prefetcher": type(trainer.prefetcher).__name__,
    }
    if loader_chain != {
        "dataset": "COCODataset",
        "mosaic_wrapper": "MosaicDetection",
        "transform": "TrainTransform",
        "sampler": "InfiniteSampler",
        "batch_sampler": "YoloBatchSampler",
        "data_loader": "DataLoader",
        "prefetcher": "DataPrefetcher",
    }:
        raise ValueError("synthetic COCO production loader chain changed")
    if (
        dataset._dataset.name != "images/train"
        or dataset._dataset.json_file != "instances_train.json"
        or list(dataset._dataset.class_ids) != [1, 2]
        or list(dataset._dataset._classes) != ["person", "volleyball"]
        or list(dataset.scale) != LIVE_YOLOX_TINY_MOSAIC_SCALE
        or dataset.enable_mosaic
        or dataset.enable_mixup
        or loader.batch_sampler.mosaic
        or not trainer.model.head.use_l1
    ):
        raise ValueError("synthetic lifecycle dataset semantics changed")
    final_parameter_digest = backward.parameter_digest(trainer.model)
    expected_final_lr = trainer.lr_scheduler.update_lr(
        EXPECTED_TRAINED_STEPS
    )
    final_lrs = [
        float(group["lr"]) for group in trainer.optimizer.param_groups
    ]
    if any(rate != expected_final_lr for rate in final_lrs):
        raise ValueError("lifecycle final scheduler state changed")
    final_rng_state = recovery.capture_rng_state(torch, np, device)
    final_training_state = {
        "model": trainer.model.state_dict(),
        "optimizer": trainer.optimizer.state_dict(),
        "rng": final_rng_state,
        "input_size": list(trainer.input_size),
        "mosaic_enabled": loader.batch_sampler.mosaic,
        "dataset_mosaic_enabled": dataset.enable_mosaic,
        "l1_enabled": trainer.model.head.use_l1,
        "evaluation_interval": trainer.exp.eval_interval,
    }
    result = {
        "status": "supported",
        "device": device,
        "trainer_entry_point": "yolox.core.Trainer.train",
        "loader_chain": loader_chain,
        "epoch_count": EPOCH_COUNT,
        "iterations_per_epoch": EXPECTED_ITERATIONS_PER_EPOCH,
        "trained_step_count": EXPECTED_TRAINED_STEPS,
        "prefetcher_eager_extra_batch_materialization_expected": True,
        "materialization_count": len(materialization_events),
        "materialization_events": materialization_events,
        "no_mosaic_control_effective_from_materialization": 10,
        "step_nine_prefetched_mosaic_l1_hybrid": True,
        "single_image_branch_retains_hsv_and_flip": True,
        "no_augmentation_events": no_aug_events,
        "suppressed_checkpoint_events": suppressed_checkpoint_events,
        "random_resize_events": resize_events,
        "preprocess_events": preprocess_events,
        "trace": trace,
        "observed_internal_class_ids": observed_classes,
        "initial_parameter_sha256": initial_parameter_digest,
        "final_parameter_sha256": final_parameter_digest,
        "final_model_state_sha256": (
            recovery.safe.state_content_sha256(
                final_training_state["model"],
                torch,
                np,
            )
        ),
        "final_optimizer_state_sha256": (
            recovery.safe.state_content_sha256(
                final_training_state["optimizer"],
                torch,
                np,
            )
        ),
        "final_rng_state_sha256": (
            recovery.safe.state_content_sha256(
                final_training_state["rng"],
                torch,
                np,
            )
        ),
        "final_training_state_sha256": (
            recovery.safe.state_content_sha256(
                final_training_state,
                torch,
                np,
            )
        ),
        "all_steps_updated_parameters": all(
            step["parameter_update_observed"] for step in trace
        ),
        "all_losses_and_gradients_finite": True,
        "final_learning_rates": final_lrs,
        "expected_final_learning_rate": expected_final_lr,
        "optimizer": "torch.optim.SGD",
        "optimizer_group_count": len(trainer.optimizer.param_groups),
        "amp_enabled": False,
        "distributed": False,
        "data_workers": experiment.data_num_workers,
        "pin_memory": experiment.data_loader_pin_memory,
        "cache": False,
        "output_attempt_count": len(write_guards.attempts),
        "output_path_created": False,
        "source_cpu_assignment_fallback_attempt_count": (
            trainer.model.head.synthetic_cpu_fallback_attempts
        ),
        "live_experiment_configuration": (
            live_experiment_configuration
        ),
        "probe_random_size_override": list(RANDOM_SIZE),
        "elapsed_seconds_observed": round(time.monotonic() - started, 6),
    }
    del trainer, model, experiment, loader, dataset
    if device == "mps":
        torch.mps.synchronize()
        torch.mps.empty_cache()
    return result


def stable_result(result: dict) -> dict:
    return {
        key: value
        for key, value in result.items()
        if key not in {"device", "elapsed_seconds_observed"}
    }


def capture_mps(callable_) -> dict:
    try:
        return callable_()
    except trainer_port.ProbeGuardViolation:
        raise
    except (NotImplementedError, RuntimeError, ValueError) as error:
        return {
            "status": "contradicted",
            "error_type": type(error).__name__,
            "error": backward.normalized_error(error),
        }


def require_recovery_baseline() -> None:
    baseline_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "safe checkpoint recovery receipt",
    )
    if boundary.sha256_bytes(baseline_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("safe checkpoint recovery receipt changed")
    baseline = json.loads(baseline_data.decode("utf-8"))
    if (
        baseline["harness_revision"] != BASELINE_HARNESS_REVISION
        or baseline["result"]["cpu_safe_epoch_boundary_resume"]
        != "supported"
        or baseline["result"]["mps_safe_epoch_boundary_resume"]
        != "supported"
    ):
        raise ValueError("safe checkpoint recovery baseline changed")


def run_worker(source_archive: Path, device: str) -> dict:
    if device not in {"cpu", "mps"}:
        raise ValueError("synthetic lifecycle worker device is invalid")
    grid_port.require_fresh_runtime_modules()
    boundary.require_target_platform()
    if platform.python_version() != backward.EXPECTED_PYTHON:
        raise ValueError(
            "synthetic lifecycle worker requires Python "
            f"{backward.EXPECTED_PYTHON}"
        )
    locked_environment = require_exact_locked_environment()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = require_clean_harness_revision()
    backward.require_mps_fallback_disabled()
    require_recovery_baseline()

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["YOLOX_SYNTHETIC_COCO_TRAINER_PROBE"] = "1"
    os.environ.pop("YOLOX_SYNTHETIC_TRAINER_PROBE", None)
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
        raise ValueError("synthetic lifecycle worker runtime changed")

    runtime_guards = boundary.RuntimeGuards(torch)
    runtime_guards.install()
    imported_source_modules = {}
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-lifecycle-worker-"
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
        recovery_receipts = recovery.apply_exact_recovery_port(source_root)
        lifecycle_receipts = apply_exact_lifecycle_port(source_root)
        fixture_root = temporary_root / "generated-coco"
        fixture_receipt = create_fixture(fixture_root, cv2, np)
        previous_sys_path = list(sys.path)
        previous_modules = set(sys.modules)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.exp import get_exp

                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(device == "cpu")
                device_result = run_device(
                    torch,
                    np,
                    get_exp,
                    source_root,
                    fixture_root,
                    device,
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

    if (
        runtime_guards.network_attempts
        or runtime_guards.checkpoint_load_attempts
    ):
        raise ValueError(
            "synthetic lifecycle worker attempted forbidden operation"
        )
    return {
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
        "ports": {
            "grid": grid_receipt,
            "assignment_loss": assignment_receipts,
            "single_device_trainer": trainer_receipts,
            "synthetic_coco_trainer": coco_receipts,
            "safe_checkpoint_recovery": recovery_receipts,
            "synthetic_lifecycle": lifecycle_receipts,
        },
        "executed_source_modules": imported_source_modules,
        "result": device_result,
        "guards": {
            "network_attempt_count": len(runtime_guards.network_attempts),
            "ambient_checkpoint_load_attempt_count": len(
                runtime_guards.checkpoint_load_attempts
            ),
            "trainer_output_attempt_count": (
                device_result["output_attempt_count"]
            ),
            "source_cpu_assignment_fallback_attempt_count": (
                device_result[
                    "source_cpu_assignment_fallback_attempt_count"
                ]
            ),
            "source_archive_safe_extraction_passed": True,
            "source_symlink_count": symlink_count,
            "materialized_regular_file_count": materialized_count,
        },
    }


def worker_command(source_archive: Path, device: str) -> list[str]:
    return [
        sys.executable,
        str(Path(__file__).resolve()),
        "--source-archive",
        str(source_archive),
        "--worker-device",
        device,
    ]


def invoke_worker(source_archive: Path, device: str) -> dict:
    completed = subprocess.run(
        worker_command(source_archive, device),
        check=False,
        capture_output=True,
        text=True,
        env=worker_environment(),
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"synthetic lifecycle {device} worker failed: "
            f"{completed.stderr[-4000:]}"
        )
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ValueError(
            "synthetic lifecycle worker returned invalid JSON"
        ) from error


def stable_worker(worker: dict) -> dict:
    return {
        "environment": worker["environment"],
        "fixture": worker["fixture"],
        "ports": worker["ports"],
        "executed_source_modules": worker["executed_source_modules"],
        "result": stable_result(worker["result"]),
        "guards": worker["guards"],
    }


def run_probe(source_archive: Path) -> dict:
    boundary.require_target_platform()
    harness_revision = require_clean_harness_revision()
    archive = boundary.read_regular_file(
        source_archive,
        "YOLOX source archive",
    )
    if boundary.sha256_bytes(archive) != boundary.SOURCE_ARCHIVE_SHA256:
        raise ValueError("YOLOX source archive identity changed")
    require_recovery_baseline()
    cpu_repetitions = [
        invoke_worker(source_archive, "cpu")
        for _ in range(2)
    ]
    if stable_worker(cpu_repetitions[0]) != stable_worker(
        cpu_repetitions[1]
    ):
        raise ValueError(
            "fresh-process CPU lifecycle results are not exact"
        )
    mps = invoke_worker(source_archive, "mps")
    process_ids = [
        cpu_repetitions[0]["process_id"],
        cpu_repetitions[1]["process_id"],
        mps["process_id"],
    ]
    if len(set(process_ids)) != 3:
        raise ValueError("lifecycle workers were not fresh processes")
    workers = [*cpu_repetitions, mps]
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-tiny-exact-lifecycle-transition-and-fixed-"
            "choice-multiscale-smoke-not-real-training-or-model-quality"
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
        "baseline_recovery_receipt_sha256": BASELINE_RECEIPT_SHA256,
        "configuration": {
            "model_seed": MODEL_SEED,
            "fixture_and_sampler_seed": FIXTURE_SEED,
            "input_size": [INPUT_SIZE, INPUT_SIZE],
            "class_count": NUM_CLASSES,
            "batch_size": BATCH_SIZE,
            "image_count": IMAGE_COUNT,
            "epochs": EPOCH_COUNT,
            "iterations_per_epoch": EXPECTED_ITERATIONS_PER_EPOCH,
            "trained_steps": EXPECTED_TRAINED_STEPS,
            "workers": 0,
            "pin_memory": False,
            "cache": False,
            "mosaic_probability": 1.0,
            "mosaic_scale": LIVE_YOLOX_TINY_MOSAIC_SCALE,
            "mixup": False,
            "hsv_probability": 1.0,
            "flip_probability": 0.5,
            "degrees": 10.0,
            "translate": 0.1,
            "shear": 2.0,
            "no_aug_epochs": NO_AUG_EPOCHS,
            "no_mosaic_l1_transition_epoch": (
                NO_AUG_TRANSITION_EPOCH
            ),
            "probe_fixed_random_size": list(RANDOM_SIZE),
            "resized_input_size": [
                RESIZED_INPUT_SIZE,
                RESIZED_INPUT_SIZE,
            ],
            "ema": False,
            "evaluation_execution": False,
            "amp": False,
            "distributed": False,
        },
        "historical_configuration_correction": {
            "status": "contradicted",
            "affected_receipts": [
                {
                    "path": (
                        "research/vision-models/"
                        "yolox-synthetic-coco-trainer-v2.json"
                    ),
                    "sha256": (
                        "93e6aa01bf5d48be3d5e3923cd9baa7a"
                        "7d0e8fe09e5d87ebe7282fa4f41dfa8a"
                    ),
                },
                {
                    "path": (
                        "research/vision-models/"
                        "yolox-safe-checkpoint-recovery-v2.json"
                    ),
                    "sha256": BASELINE_RECEIPT_SHA256,
                },
            ],
            "authored_mosaic_scale": (
                HISTORICAL_DECLARED_MOSAIC_SCALE
            ),
            "executed_live_mosaic_scale": (
                LIVE_YOLOX_TINY_MOSAIC_SCALE
            ),
            "mechanism_results_preserved": True,
            "exact_authored_configuration_identity_preserved": False,
            "historical_receipts_rewritten": False,
        },
        "ports": {
            "grid_patch_sha256": grid_port.PATCH_SHA256,
            "assignment_loss_patch_sha256": assignment_port.PATCH_SHA256,
            "single_device_trainer_patch_sha256": trainer_port.PATCH_SHA256,
            "synthetic_coco_trainer_patch_sha256": coco.PATCH_SHA256,
            "safe_checkpoint_recovery_patch_sha256": (
                recovery.PATCH_SHA256
            ),
            "synthetic_lifecycle_patch_sha256": PATCH_SHA256,
        },
        "result": {
            "cpu_repetitions": cpu_repetitions,
            "cpu_fresh_process_exact_result_match": True,
            "mps": mps,
            "unique_worker_process_count": len(set(process_ids)),
            "live_configuration_derived_and_asserted": "supported",
            "materialization_prefetch_crossover": "supported",
            "no_mosaic_l1_control_transition": "supported",
            "all_augmentation_disabled": "contradicted",
            "device_local_fixed_choice_random_resize": "supported",
            "checkpoint_recovery_under_lifecycle": "not-attempted",
            "evaluation_ema_port": "not-attempted",
            "amp_training_port": "not-attempted",
            "distributed_training_port": "not-attempted",
            "decoded_mps_inference_port": "not-attempted",
        },
        "guards": {
            "network_attempt_count": sum(
                worker["guards"]["network_attempt_count"]
                for worker in workers
            ),
            "ambient_checkpoint_load_attempt_count": sum(
                worker["guards"][
                    "ambient_checkpoint_load_attempt_count"
                ]
                for worker in workers
            ),
            "trainer_output_attempt_count": sum(
                worker["guards"]["trainer_output_attempt_count"]
                for worker in workers
            ),
            "source_cpu_assignment_fallback_attempt_count": sum(
                worker["guards"][
                    "source_cpu_assignment_fallback_attempt_count"
                ]
                for worker in workers
            ),
        },
        "real_footage_accessed": False,
        "synthetic_coco_fixture_created": True,
        "real_dataset_created": False,
        "human_annotation_used": False,
        "checkpoint_loaded": False,
        "checkpoint_saved": False,
        "synthetic_training_smoke_performed": True,
        "real_training_run_performed": False,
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
        "--worker-device",
        choices=["cpu", "mps"],
    )
    return parser


def write_receipt_output(path: Path, receipt: dict) -> dict:
    data = recovery.safe.canonical_json(receipt)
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
    if args.worker_device is None:
        receipt = run_probe(args.source_archive)
        if args.receipt_output is not None:
            output = write_receipt_output(
                args.receipt_output,
                receipt,
            )
            print(json.dumps(output, indent=2, sort_keys=True))
            return
    else:
        if args.receipt_output is not None:
            raise ValueError("lifecycle worker receipt output is forbidden")
        receipt = run_worker(args.source_archive, args.worker_device)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
