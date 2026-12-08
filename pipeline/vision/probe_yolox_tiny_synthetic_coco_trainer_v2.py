#!/usr/bin/env python3
"""Exercise the exact YOLOX COCO loader and Trainer on generated data.

The probe builds four disposable non-photographic images, invokes the real
upstream data/augmentation/sampler/prefetch path, and performs two epochs on
CPU and MPS. It does not access footage, load or save checkpoints, retain
weights, measure quality, or authorize real training.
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


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "f2c057f941ba325cac8a829f48076fec14397fdd"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-mps-trainer-loop-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "540812cbef48d00525b75b2ac277bcfe4c652c63a4b7fd28581147fc467a255e"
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
TRAINING_ENVIRONMENT_INPUT = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-training.in"
)
TRAINING_ENVIRONMENT_INPUT_SHA256 = (
    "5f89b7d8b78abd5916797ecd925aae831f75fecd525017ad2f499be6a30195a6"
)
TRAINING_ENVIRONMENT_LOCK = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-training.lock"
)
TRAINING_ENVIRONMENT_LOCK_SHA256 = (
    "acdce200765681441bdab17ea87d8dcd0b76d990bea417588c6de0121ed6058c"
)
ENVIRONMENT_PROFILES = {
    "smoke": {
        "input": ENVIRONMENT_INPUT,
        "input_sha256": ENVIRONMENT_INPUT_SHA256,
        "lock": ENVIRONMENT_LOCK,
        "lock_sha256": ENVIRONMENT_LOCK_SHA256,
    },
    "training": {
        "input": TRAINING_ENVIRONMENT_INPUT,
        "input_sha256": TRAINING_ENVIRONMENT_INPUT_SHA256,
        "lock": TRAINING_ENVIRONMENT_LOCK,
        "lock_sha256": TRAINING_ENVIRONMENT_LOCK_SHA256,
    },
}
PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-synthetic-coco-trainer-observers-v2.patch"
)
PATCH_SHA256 = (
    "89400d287f2ad454918780d38098a72ed56381386d4260d4fe34d06db2866d66"
)
PORT_TARGETS = (
    {
        "path": "yolox/core/trainer.py",
        "original_sha256": (
            "ac960b0b9e84402aae6ded23b27e1cfe12123e4968e296a15030a76a1418d474"
        ),
        "patched_sha256": (
            "458f7fdac4c6ee727f77f8fa53249f886360b589bc63268536448764884847ac"
        ),
    },
    {
        "path": "yolox/exp/yolox_base.py",
        "original_sha256": (
            "9a27f56aed24e6504417b64d2f00cb4005382df333b15da79cfd211d0b46fd5e"
        ),
        "patched_sha256": (
            "a9dd6fec9cc45d8104e1c7a1496a0efb3a232f1abd610cff22a0b6ab3f80a116"
        ),
    },
    {
        "path": "yolox/models/yolo_head.py",
        "original_sha256": (
            "ad65749783f888f967b989f2545c48190b5eb2cc08b8e099aa210c861ff3ebf6"
        ),
        "patched_sha256": (
            "46589936593f0dc9ede72b50aef09072875b0ffa62891a0b6d2063caf717f62b"
        ),
    },
)
MODEL_SEED = 1103
FIXTURE_SEED = 1103
INPUT_SIZE = 416
NUM_CLASSES = 2
BATCH_SIZE = 1
IMAGE_COUNT = 4
EPOCH_COUNT = 2
EXPECTED_ITERATIONS_PER_EPOCH = 4
EXPECTED_TRAINED_STEPS = 8
EXPECTED_OPTIMIZER_GROUPS = 3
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
        raise ValueError("synthetic COCO Trainer revision is invalid")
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
            "synthetic COCO Trainer probe requires a clean exact revision"
        )
    return revision


def environment_profile(profile: str) -> dict:
    try:
        return ENVIRONMENT_PROFILES[profile]
    except KeyError as error:
        raise ValueError("unknown YOLOX environment profile") from error


def require_exact_locked_environment(
    profile: str = "smoke",
) -> dict[str, str]:
    contract = environment_profile(profile)
    if sys.prefix == sys.base_prefix:
        raise ValueError(
            "synthetic COCO Trainer probe requires an isolated environment"
        )
    for path, expected, label in (
        (
            contract["input"],
            contract["input_sha256"],
            "synthetic COCO Trainer environment input",
        ),
        (
            contract["lock"],
            contract["lock_sha256"],
            "synthetic COCO Trainer environment lock",
        ),
    ):
        data = boundary.read_regular_file(path, label)
        if boundary.sha256_bytes(data) != expected:
            raise ValueError(f"{label} does not match its embedded digest")

    lock = boundary.read_regular_file(
        contract["lock"],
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


def apply_exact_coco_port(source_root: Path) -> list[dict]:
    patch = boundary.read_regular_file(
        PATCH_PATH,
        "synthetic COCO Trainer patch",
    )
    if boundary.sha256_bytes(patch) != PATCH_SHA256:
        raise ValueError("synthetic COCO Trainer patch digest changed")
    for target in PORT_TARGETS:
        current = boundary.read_regular_file(
            source_root / target["path"],
            f"synthetic COCO Trainer original {target['path']}",
        )
        if boundary.sha256_bytes(current) != target["original_sha256"]:
            raise ValueError(
                f"synthetic COCO Trainer original changed: {target['path']}"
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
            f"synthetic COCO Trainer patched {target['path']}",
        )
        if boundary.sha256_bytes(patched) != target["patched_sha256"]:
            raise ValueError(
                f"synthetic COCO Trainer patched bytes changed: {target['path']}"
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
    experiment.num_classes = NUM_CLASSES
    experiment.warmup_epochs = 0
    experiment.no_aug_epochs = 0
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
    experiment.output_dir = str(
        fixture_root.parent / f"forbidden-{device}-output"
    )
    model = experiment.get_model()
    if (
        experiment.depth != 0.33
        or experiment.width != 0.375
        or tuple(experiment.input_size) != (INPUT_SIZE, INPUT_SIZE)
        or experiment.enable_mixup is not False
        or model.head.num_classes != NUM_CLASSES
    ):
        raise ValueError("YOLOX-Tiny COCO experiment boundary changed")
    initial_parameter_digest = backward.parameter_digest(model)
    pending: dict = {}
    trace = []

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

    arguments = SimpleNamespace(
        batch_size=BATCH_SIZE,
        cache=None,
        ckpt=None,
        device=device,
        exp_file="exact-yolox-tiny-source",
        experiment_name="synthetic-coco-trainer-probe",
        fp16=False,
        logger="none",
        occupy=False,
        resume=False,
        start_epoch=None,
        synthetic_batch_observer=observe_batch,
        synthetic_coco_probe=True,
        synthetic_post_step_observer=observe_post_step,
        synthetic_probe=False,
        synthetic_step_observer=observe_step,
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
        raise ValueError("synthetic COCO Trainer progress changed")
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
        or not dataset.enable_mosaic
        or dataset.enable_mixup
    ):
        raise ValueError("synthetic COCO dataset semantics changed")
    final_parameter_digest = backward.parameter_digest(trainer.model)
    expected_final_lr = trainer.lr_scheduler.update_lr(
        EXPECTED_TRAINED_STEPS
    )
    final_lrs = [
        float(group["lr"]) for group in trainer.optimizer.param_groups
    ]
    if any(rate != expected_final_lr for rate in final_lrs):
        raise ValueError("Trainer final scheduler state changed")
    result = {
        "status": "supported",
        "device": device,
        "trainer_entry_point": "yolox.core.Trainer.train",
        "loader_chain": loader_chain,
        "epoch_count": EPOCH_COUNT,
        "iterations_per_epoch": EXPECTED_ITERATIONS_PER_EPOCH,
        "trained_step_count": EXPECTED_TRAINED_STEPS,
        "prefetcher_eager_extra_batch_materialization_expected": True,
        "trace": trace,
        "observed_internal_class_ids": observed_classes,
        "initial_parameter_sha256": initial_parameter_digest,
        "final_parameter_sha256": final_parameter_digest,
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


def run_probe(
    source_archive: Path,
    environment_profile_name: str = "smoke",
) -> dict:
    grid_port.require_fresh_runtime_modules()
    boundary.require_target_platform()
    if platform.python_version() != backward.EXPECTED_PYTHON:
        raise ValueError(
            "synthetic COCO Trainer probe requires Python "
            f"{backward.EXPECTED_PYTHON}"
        )
    environment_contract = environment_profile(environment_profile_name)
    locked_environment = require_exact_locked_environment(
        environment_profile_name
    )
    candidate = boundary.require_tracked_boundaries()
    harness_revision = require_clean_harness_revision()
    backward.require_mps_fallback_disabled()
    baseline_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "YOLOX Trainer-loop receipt",
    )
    if boundary.sha256_bytes(baseline_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("YOLOX Trainer-loop receipt changed")
    baseline = json.loads(baseline_data.decode("utf-8"))
    if (
        baseline["harness_revision"]
        != "b22513f72ae1724e1668bb159f78876303e03677"
        or baseline["result"]["mps_single_device_trainer_loop_boundary"]
        != "supported"
    ):
        raise ValueError("YOLOX Trainer-loop baseline changed")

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

    if torch.__version__ != backward.EXPECTED_TORCH:
        raise ValueError("synthetic COCO Trainer torch version changed")
    if torchvision.__version__ != backward.EXPECTED_TORCHVISION:
        raise ValueError(
            "synthetic COCO Trainer torchvision version changed"
        )
    if not torch.backends.mps.is_built() or not torch.backends.mps.is_available():
        raise ValueError("synthetic COCO Trainer requires available MPS")

    runtime_guards = boundary.RuntimeGuards(torch)
    runtime_guards.install()
    imported_source_modules = {}
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-coco-trainer-"
    ) as temporary:
        temporary_root = Path(temporary)
        source_root, symlink_count, materialized_count = (
            boundary.extract_exact_source(source_archive, temporary_root)
        )
        boundary.verify_audited_source(source_root, candidate)
        grid_receipt = grid_port.apply_exact_port(source_root)
        assignment_receipts = (
            assignment_port.apply_exact_assignment_loss_port(source_root)
        )
        trainer_receipts = trainer_port.apply_exact_trainer_port(source_root)
        coco_receipts = apply_exact_coco_port(source_root)
        fixture_root = temporary_root / "generated-coco"
        fixture_receipt = create_fixture(fixture_root, cv2, np)
        previous_sys_path = list(sys.path)
        previous_modules = set(sys.modules)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.exp import get_exp

                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(True)
                cpu_results = [
                    run_device(
                        torch,
                        np,
                        get_exp,
                        source_root,
                        fixture_root,
                        "cpu",
                    )
                    for _ in range(2)
                ]
                if stable_result(cpu_results[0]) != stable_result(
                    cpu_results[1]
                ):
                    raise ValueError(
                        "synthetic COCO CPU trace is not byte reproducible"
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
                torch.use_deterministic_algorithms(False)
                mps_result = capture_mps(
                    lambda: run_device(
                        torch,
                        np,
                        get_exp,
                        source_root,
                        fixture_root,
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
        raise ValueError(
            "synthetic COCO Trainer attempted forbidden runtime operation"
        )
    if mps_result["status"] != "supported":
        raise ValueError(
            "synthetic COCO MPS Trainer boundary is not supported: "
            f"{mps_result}"
        )
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-tiny-production-like-coco-loader-two-epoch-"
            "trainer-smoke-not-real-training-or-model-quality"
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
        "baseline_trainer_receipt_sha256": BASELINE_RECEIPT_SHA256,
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
            "platform": platform.platform(),
            "machine": platform.machine(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "opencv": cv2.__version__,
            "pycocotools": importlib.metadata.version("pycocotools"),
            "pycocotools_module_under_environment": (
                Path(pycocotools.__file__)
                .resolve()
                .relative_to(Path(sys.prefix).resolve())
                .as_posix()
            ),
            "locked_distribution_count": len(locked_environment),
            "all_locked_distribution_versions_matched": True,
            "mps_built": True,
            "mps_available": True,
            "mps_cpu_fallback_disabled_before_torch_import": True,
            "python_bytecode_output_disabled": True,
        },
        "fixture": fixture_receipt,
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
            "mosaic": True,
            "mosaic_probability": 1.0,
            "mixup": False,
            "hsv_probability": 1.0,
            "flip_probability": 0.5,
            "degrees": 10.0,
            "translate": 0.1,
            "mosaic_scale": [0.1, 2.0],
            "shear": 2.0,
        },
        "ports": {
            "grid": grid_receipt,
            "assignment_loss_patch_sha256": assignment_port.PATCH_SHA256,
            "assignment_loss": assignment_receipts,
            "single_device_trainer_patch_sha256": trainer_port.PATCH_SHA256,
            "single_device_trainer": trainer_receipts,
            "synthetic_coco_trainer_patch_sha256": PATCH_SHA256,
            "synthetic_coco_trainer": coco_receipts,
        },
        "executed_source_modules": imported_source_modules,
        "result": {
            "cpu_repetitions": cpu_results,
            "cpu_stable_trace_and_final_digest_match": True,
            "mps": mps_result,
            "synthetic_coco_loader_boundary": "supported",
            "multi_iteration_two_epoch_trainer_boundary": "supported",
            "random_resize_runtime_port": "patched-not-executed",
            "no_augmentation_l1_transition": "not-attempted",
            "checkpoint_resume_save_port": "not-attempted",
            "evaluation_ema_port": "not-attempted",
            "amp_training_port": "not-attempted",
            "distributed_training_port": "not-attempted",
            "decoded_mps_inference_port": "not-attempted",
        },
        "guards": {
            "network_attempt_count": len(runtime_guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                runtime_guards.checkpoint_load_attempts
            ),
            "trainer_output_attempt_count": sum(
                result["output_attempt_count"]
                for result in [*cpu_results, mps_result]
            ),
            "source_cpu_assignment_fallback_attempt_count": sum(
                result["source_cpu_assignment_fallback_attempt_count"]
                for result in [*cpu_results, mps_result]
            ),
            "source_archive_safe_extraction_passed": True,
            "exact_unpatched_source_verified_before_ports": True,
            "source_symlink_count": symlink_count,
            "materialized_regular_file_count": materialized_count,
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-archive", type=Path, required=True)
    parser.add_argument(
        "--environment-profile",
        choices=sorted(ENVIRONMENT_PROFILES),
        default="smoke",
    )
    args = parser.parse_args()
    receipt = run_probe(args.source_archive, args.environment_profile)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
