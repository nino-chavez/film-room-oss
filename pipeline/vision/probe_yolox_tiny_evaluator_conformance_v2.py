#!/usr/bin/env python3
"""Prove generated YOLOX evaluator mechanics on CPU and Apple MPS."""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import probe_yolox_tiny_coreml_v2 as boundary
import probe_yolox_tiny_ema_recovery_v2 as ema
import probe_yolox_tiny_local_backward_v2 as backward
import probe_yolox_tiny_lifecycle_transitions_v2 as lifecycle
import probe_yolox_tiny_synthetic_coco_trainer_v2 as coco


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_BASE_REVISION = (
    "05eb906831611b249bd57335a6794ba8f470d160"
)
BASELINE_RECEIPT = (
    ROOT
    / "research"
    / "vision-models"
    / "yolox-ema-recovery-v2.json"
)
BASELINE_RECEIPT_SHA256 = (
    "058b4b4762712db3cbf522e98977eeb78c7546e832c363efd60bad167fa823f4"
)
BASELINE_HARNESS_REVISION = (
    "e57f8e3347a0c268906bbc21c9e9e13d31032fae"
)
BASELINE_DECISION = (
    ROOT / "decisions" / "0053-yolox-tiny-ema-recovery.md"
)
BASELINE_DECISION_SHA256 = (
    "2d0ace16408c7dbb73d548b900b8254198a3e4d2ae14a872c976d6e8271f1bf7"
)
PATCH_PATH = (
    ROOT
    / "research"
    / "vision-models"
    / "patches"
    / "yolox-generated-evaluator-conformance-v2.patch"
)
PATCH_SHA256 = (
    "6deb5c5081c0a6592c1d68f84d63a5d04a62ffb0d79529f489086b624fa22385"
)
PORT_TARGET = {
    "path": "yolox/evaluators/coco_evaluator.py",
    "original_sha256": (
        "f04617b29ca44c2fddb8779a7a29ee91c402e9237134af16e4beb737d41c6102"
    ),
    "patched_sha256": (
        "27fe387d8b20a3748c289c8fc1a398983e07098540bb3a5f7ac921c0067e2ce8"
    ),
}
IMAGE_SIZE = 208
TEST_SIZE = 416
IMAGE_COUNT = 2
BATCH_SIZE = 2
NUM_CLASSES = 2
TEST_CONF = 0.01
NMS_THRESHOLD = 0.65
EXPECTED_AP = 1.0
EXPECTED_COCO_RECORDS = [
    {
        "image_id": image_id,
        "category_id": category_id,
        "bbox": bbox,
        "score": score,
        "segmentation": [],
    }
    for image_id in (1, 2)
    for category_id, bbox, score in (
        (1, [30.0, 35.0, 40.0, 30.0], 0.5625),
        (2, [140.0, 112.5, 20.0, 25.0], 0.4375),
    )
]
WORKER_MODES = {"patched", "unpatched-control"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: object) -> bytes:
    return (
        json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        + b"\n"
    )


def require_supported_mode(
    *,
    distributed: bool,
    half: bool,
    trt_file,
    decoder,
    testdev: bool,
) -> None:
    if distributed:
        raise ValueError("generated evaluator probe rejects distributed mode")
    if half:
        raise ValueError("generated evaluator probe rejects half precision")
    if trt_file is not None:
        raise ValueError("generated evaluator probe rejects TensorRT")
    if decoder is not None:
        raise ValueError("generated evaluator probe rejects decoder expansion")
    if testdev:
        raise ValueError("generated evaluator probe rejects testdev output")


def require_baseline() -> dict:
    receipt_data = boundary.read_regular_file(
        BASELINE_RECEIPT,
        "D0053 EMA receipt",
    )
    decision_data = boundary.read_regular_file(
        BASELINE_DECISION,
        "D0053 decision",
    )
    if sha256_bytes(receipt_data) != BASELINE_RECEIPT_SHA256:
        raise ValueError("D0053 EMA receipt changed")
    if sha256_bytes(decision_data) != BASELINE_DECISION_SHA256:
        raise ValueError("D0053 decision changed")
    receipt = json.loads(receipt_data)
    if (
        receipt["harness_revision"] != BASELINE_HARNESS_REVISION
        or receipt["result"]["cpu_safe_ema_epoch_boundary_resume"]
        != "supported"
        or receipt["result"]["mps_safe_ema_epoch_boundary_resume"]
        != "supported"
        or receipt["model_quality_measured"] is not False
        or receipt["candidate_selected"] is not False
    ):
        raise ValueError("D0053 semantic boundary changed")
    return receipt


def apply_exact_evaluator_port(source_root: Path) -> list[dict]:
    patch = boundary.read_regular_file(PATCH_PATH, "evaluator port patch")
    if sha256_bytes(patch) != PATCH_SHA256:
        raise ValueError("evaluator port patch changed")
    target_path = source_root / PORT_TARGET["path"]
    original = boundary.read_regular_file(
        target_path,
        "upstream evaluator target",
    )
    if sha256_bytes(original) != PORT_TARGET["original_sha256"]:
        raise ValueError("upstream evaluator target changed")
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
    patched = boundary.read_regular_file(
        target_path,
        "patched evaluator target",
    )
    if sha256_bytes(patched) != PORT_TARGET["patched_sha256"]:
        raise ValueError("patched evaluator target changed")
    return [
        {
            **PORT_TARGET,
            "temporary_extracted_source_only": True,
        }
    ]


def fixture_content_map(root: Path) -> dict:
    records = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("generated evaluator fixture contains a symlink")
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        records.append(
            {
                "path": relative,
                "sha256": sha256_bytes(path.read_bytes()),
            }
        )
    payload = "".join(
        f"{record['sha256']}  ./{record['path']}\n"
        for record in records
    ).encode("utf-8")
    return {
        "file_count": len(records),
        "files": records,
        "content_map_sha256": sha256_bytes(payload),
    }


def create_validation_fixture(root: Path, cv2, np) -> dict:
    image_root = root / "validation"
    annotation_root = root / "annotations"
    image_root.mkdir(parents=True)
    annotation_root.mkdir()
    images = []
    annotations = []
    annotation_id = 1
    for image_id in (1, 2):
        filename = f"generated-validation-{image_id:03d}.png"
        pixels = np.full(
            (IMAGE_SIZE, IMAGE_SIZE, 3),
            (32 + image_id * 9, 64 + image_id * 7, 96 + image_id * 5),
            dtype=np.uint8,
        )
        cv2.rectangle(pixels, (30, 35), (70, 65), (40, 180, 230), -1)
        cv2.rectangle(pixels, (140, 112), (160, 138), (25, 220, 245), -1)
        if not cv2.imwrite(str(image_root / filename), pixels):
            raise ValueError("generated validation image write failed")
        images.append(
            {
                "id": image_id,
                "file_name": filename,
                "width": IMAGE_SIZE,
                "height": IMAGE_SIZE,
            }
        )
        for category_id, box in (
            (1, [30.0, 35.0, 40.0, 30.0]),
            (2, [140.0, 112.5, 20.0, 25.0]),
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
    document = {
        "info": {
            "description": (
                "Film Room procedural non-photographic evaluator oracle"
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
    annotation_path = annotation_root / "instances_validation.json"
    annotation_path.write_bytes(
        json.dumps(document, indent=2, sort_keys=True).encode("utf-8")
        + b"\n"
    )
    content = fixture_content_map(root)
    if content["file_count"] != 3:
        raise ValueError("generated evaluator fixture file count changed")
    return {
        **content,
        "image_count": 2,
        "annotation_count": 4,
        "image_size": [IMAGE_SIZE, IMAGE_SIZE],
        "evaluation_size": [TEST_SIZE, TEST_SIZE],
        "resize_scale": 2.0,
        "category_ids": [1, 2],
        "category_names": ["person", "volleyball"],
        "procedural_non_photographic": True,
        "temporary_only": True,
    }


def raw_oracle(torch):
    rows = [
        [100.0, 100.0, 80.0, 60.0, 0.75, 0.75, 0.0],
        [100.0, 100.0, 80.0, 60.0, 0.5, 0.5, 0.0],
        [300.0, 250.0, 40.0, 50.0, 0.5, 0.0, 0.875],
        [200.0, 200.0, 10.0, 10.0, 0.125, 0.0625, 0.0],
    ]
    return torch.tensor([rows, rows], dtype=torch.float32)


def require_plain_python(value: object) -> None:
    if value is None or isinstance(value, (str, int, float, bool)):
        return
    if isinstance(value, list):
        for item in value:
            require_plain_python(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, (str, int)):
                raise ValueError("transport contains a non-plain key")
            require_plain_python(item)
        return
    raise ValueError(
        f"transport contains a non-plain value: {type(value).__name__}"
    )


def normalize_coco_records(records: list[dict]) -> list[dict]:
    normalized = []
    for record in records:
        normalized.append(
            {
                "image_id": int(record["image_id"]),
                "category_id": int(record["category_id"]),
                "bbox": [float(value) for value in record["bbox"]],
                "score": float(record["score"]),
                "segmentation": list(record["segmentation"]),
            }
        )
    return normalized


def locked_module_origin(module, label: str) -> str:
    return ema.locked_module_origin(module, label)


def run_evaluation(
    torch,
    source_root: Path,
    fixture_root: Path,
    temporary_root: Path,
    device: str,
    get_exp,
    COCODataset,
    ValTransform,
    COCOEvaluator,
    evaluator_module,
) -> dict:
    require_supported_mode(
        distributed=False,
        half=False,
        trt_file=None,
        decoder=None,
        testdev=False,
    )
    experiment = get_exp(
        str(source_root / "exps" / "default" / "yolox_tiny.py"),
        None,
    )
    live_configuration = {
        "depth": experiment.depth,
        "width": experiment.width,
        "test_size": list(experiment.test_size),
        "test_conf": experiment.test_conf,
        "nms_threshold": experiment.nmsthre,
        "mosaic_scale": list(experiment.mosaic_scale),
    }
    if live_configuration != {
        "depth": 0.33,
        "width": 0.375,
        "test_size": [TEST_SIZE, TEST_SIZE],
        "test_conf": TEST_CONF,
        "nms_threshold": NMS_THRESHOLD,
        "mosaic_scale": lifecycle.LIVE_YOLOX_TINY_MOSAIC_SCALE,
    }:
        raise ValueError("live YOLOX-Tiny evaluator configuration changed")
    dataset = COCODataset(
        data_dir=str(fixture_root),
        json_file="instances_validation.json",
        name="validation",
        img_size=(TEST_SIZE, TEST_SIZE),
        preproc=ValTransform(legacy=False),
    )
    sampler = torch.utils.data.SequentialSampler(dataset)
    loader = torch.utils.data.DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        sampler=sampler,
        num_workers=0,
        pin_memory=False,
    )
    evaluator = COCOEvaluator(
        dataloader=loader,
        img_size=(TEST_SIZE, TEST_SIZE),
        confthre=TEST_CONF,
        nmsthre=NMS_THRESHOLD,
        num_classes=NUM_CLASSES,
        testdev=False,
        per_class_AP=True,
        per_class_AR=True,
    )
    observations = {
        "model_input_devices": [],
        "raw_output_devices": [],
        "postprocess_input_devices": [],
        "postprocess_output_devices": [],
        "temporary_paths": [],
        "temporary_descriptors": [],
    }

    class OracleModel(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.anchor = torch.nn.Parameter(torch.zeros(1))
            self.register_buffer("oracle", raw_oracle(torch))

        def forward(self, inputs):
            if (
                list(inputs.shape)
                != [BATCH_SIZE, 3, TEST_SIZE, TEST_SIZE]
                or inputs.dtype != torch.float32
                or inputs.device.type != device
            ):
                raise ValueError("evaluator input device contract changed")
            observations["model_input_devices"].append(inputs.device.type)
            outputs = self.oracle.clone()
            observations["raw_output_devices"].append(
                outputs.device.type
            )
            return outputs

    model = OracleModel().to(device)
    original_postprocess = evaluator_module.postprocess

    def observed_postprocess(prediction, *args, **kwargs):
        observations["postprocess_input_devices"].append(
            prediction.device.type
        )
        result = original_postprocess(prediction, *args, **kwargs)
        observations["postprocess_output_devices"].extend(
            output.device.type
            for output in result
            if output is not None
        )
        return result

    captured = {}
    original_evaluate_prediction = evaluator.evaluate_prediction

    def observed_evaluate_prediction(data_list, statistics):
        captured["records"] = copy.deepcopy(data_list)
        captured["statistics_device"] = statistics.device.type
        captured["statistics"] = [
            float(value)
            for value in statistics.detach().cpu().tolist()
        ]
        return original_evaluate_prediction(data_list, statistics)

    owned_temp = temporary_root / "owned-evaluator-temp"
    owned_temp.mkdir()
    original_tempdir = tempfile.tempdir
    original_mkstemp = evaluator_module.tempfile.mkstemp

    def observed_mkstemp(*args, **kwargs):
        descriptor, path = original_mkstemp(*args, **kwargs)
        observations["temporary_paths"].append(path)
        observations["temporary_descriptors"].append(descriptor)
        return descriptor, path

    evaluator_module.postprocess = observed_postprocess
    evaluator.evaluate_prediction = observed_evaluate_prediction
    evaluator_module.tempfile.mkstemp = observed_mkstemp
    tempfile.tempdir = str(owned_temp)
    try:
        eval_results, output_data = evaluator.evaluate(
            model,
            distributed=False,
            half=False,
            trt_file=None,
            decoder=None,
            test_size=None,
            return_outputs=True,
        )
    finally:
        tempfile.tempdir = original_tempdir
        evaluator_module.tempfile.mkstemp = original_mkstemp
        evaluator_module.postprocess = original_postprocess
    if len(observations["temporary_paths"]) != 1:
        raise ValueError("evaluator temporary-file count changed")
    temporary_path = Path(observations["temporary_paths"][0])
    if (
        temporary_path.parent != owned_temp
        or temporary_path.exists()
        or list(owned_temp.iterdir())
    ):
        raise ValueError("evaluator temporary file was not removed")
    for descriptor in observations["temporary_descriptors"]:
        try:
            os.fstat(descriptor)
        except OSError:
            continue
        raise ValueError("evaluator temporary descriptor remains open")
    records = normalize_coco_records(captured["records"])
    require_plain_python(records)
    require_plain_python(output_data)
    if records != EXPECTED_COCO_RECORDS:
        raise ValueError(f"COCO transport oracle changed: {records}")
    expected_devices = [device]
    if (
        observations["model_input_devices"] != expected_devices
        or observations["raw_output_devices"] != expected_devices
        or observations["postprocess_input_devices"] != expected_devices
        or observations["postprocess_output_devices"] != [device, device]
        or captured["statistics_device"] != device
    ):
        raise ValueError("device-local evaluator path changed")
    ap50_95, ap50, info = eval_results
    if (
        float(ap50_95) != EXPECTED_AP
        or float(ap50) != EXPECTED_AP
        or "person" not in info
        or "volleyball" not in info
        or captured["statistics"] != [0.0, 0.0, 1.0]
    ):
        raise ValueError("synthetic COCO metric oracle changed")
    output_plain = {
        str(image_id): {
            "bboxes": [
                [float(value) for value in box]
                for box in value["bboxes"]
            ],
            "scores": [float(score) for score in value["scores"]],
            "categories": [
                int(category) for category in value["categories"]
            ],
        }
        for image_id, value in sorted(output_data.items())
    }
    expected_output = {
        str(image_id): {
            "bboxes": [
                [30.0, 35.0, 70.0, 65.0],
                [140.0, 112.5, 160.0, 137.5],
            ],
            "scores": [0.5625, 0.4375],
            "categories": [1, 2],
        }
        for image_id in (1, 2)
    }
    if output_plain != expected_output:
        raise ValueError(f"image-wise output oracle changed: {output_plain}")
    semantic = {
        "records": records,
        "output_data": output_plain,
        "ap50_95": float(ap50_95),
        "ap50": float(ap50),
        "statistics": captured["statistics"],
        "category_names_observed": ["person", "volleyball"],
    }
    return {
        "status": "supported",
        "device": device,
        "loader_chain": {
            "dataset": type(dataset).__name__,
            "transform": type(dataset.preproc).__name__,
            "sampler": type(sampler).__name__,
            "data_loader": type(loader).__name__,
            "workers": loader.num_workers,
            "pin_memory": loader.pin_memory,
            "batch_count": len(loader),
        },
        "live_configuration": live_configuration,
        "observations": {
            **observations,
            "temporary_paths": ["owned-evaluator-temp/<removed>.json"],
            "temporary_descriptors_closed": True,
            "temporary_directory_empty": True,
            "post_nms_cpu_transport_observed": True,
            "plain_python_transport_only": True,
        },
        "semantic": semantic,
        "semantic_sha256": sha256_bytes(canonical_json(semantic)),
        "prediction_record_count": len(records),
        "detections_per_image": [2, 2],
        "duplicate_suppressed": True,
        "below_threshold_filtered": True,
        "inverse_resize_scale": 2.0,
        "timing_performance_measured": False,
    }


def apply_cumulative_ports(source_root: Path) -> dict:
    return {
        "grid": ema.grid_port.apply_exact_port(source_root),
        "assignment_loss": (
            ema.assignment_port.apply_exact_assignment_loss_port(
                source_root
            )
        ),
        "single_device_trainer": (
            ema.trainer_port.apply_exact_trainer_port(source_root)
        ),
        "synthetic_coco_trainer": coco.apply_exact_coco_port(source_root),
        "safe_checkpoint_recovery": ema.apply_exact_recovery_port(
            source_root
        ),
        "synthetic_lifecycle": lifecycle.apply_exact_lifecycle_port(
            source_root
        ),
        "ema_checkpoint_recovery": (
            ema.apply_exact_ema_recovery_port(source_root)
        ),
    }


def run_worker(
    source_archive: Path,
    device: str,
    worker_mode: str,
) -> dict:
    if device not in {"cpu", "mps"} or worker_mode not in WORKER_MODES:
        raise ValueError("evaluator worker boundary is invalid")
    ema.grid_port.require_fresh_runtime_modules()
    boundary.require_target_platform()
    if platform.python_version() != backward.EXPECTED_PYTHON:
        raise ValueError("evaluator worker Python version changed")
    locked_environment = coco.require_exact_locked_environment()
    candidate = boundary.require_tracked_boundaries()
    harness_revision = coco.require_clean_harness_revision()
    backward.require_mps_fallback_disabled()
    baseline = require_baseline()

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.dont_write_bytecode = True

    import cv2
    import numpy as np
    import pycocotools
    import torch
    import torchvision

    if (
        torch.__version__ != backward.EXPECTED_TORCH
        or torchvision.__version__ != backward.EXPECTED_TORCHVISION
        or not torch.backends.mps.is_built()
        or not torch.backends.mps.is_available()
    ):
        raise ValueError("evaluator worker runtime changed")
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
    runtime_guards = boundary.RuntimeGuards(torch)
    runtime_guards.install()
    imported_source_modules = {}
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-evaluator-worker-"
    ) as temporary:
        temporary_root = Path(temporary).resolve(strict=True)
        source_root, symlink_count, materialized_count = (
            boundary.extract_exact_source(source_archive, temporary_root)
        )
        boundary.verify_audited_source(source_root, candidate)
        ports = apply_cumulative_ports(source_root)
        original_evaluator = boundary.read_regular_file(
            source_root / PORT_TARGET["path"],
            "unpatched evaluator source",
        )
        if (
            sha256_bytes(original_evaluator)
            != PORT_TARGET["original_sha256"]
            or b"torch.cuda.FloatTensor" not in original_evaluator
            or b"torch.cuda.HalfTensor" not in original_evaluator
        ):
            raise ValueError("unpatched CUDA evaluator boundary changed")
        evaluator_port = None
        if worker_mode == "patched":
            evaluator_port = apply_exact_evaluator_port(source_root)
        fixture_root = temporary_root / "generated-validation"
        fixture = create_validation_fixture(fixture_root, cv2, np)
        previous_sys_path = list(sys.path)
        previous_modules = set(sys.modules)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.data import COCODataset, ValTransform
                from yolox.evaluators import COCOEvaluator
                from yolox.evaluators import coco_evaluator as evaluator_module
                from yolox.exp import get_exp

                if worker_mode == "unpatched-control":
                    try:
                        run_evaluation(
                            torch,
                            source_root,
                            fixture_root,
                            temporary_root,
                            device,
                            get_exp,
                            COCODataset,
                            ValTransform,
                            COCOEvaluator,
                            evaluator_module,
                        )
                    except (RuntimeError, TypeError) as error:
                        message = str(error).lower()
                        if "cuda" not in message:
                            raise
                        result = {
                            "status": "contradicted",
                            "expected_cuda_constructor_failure": True,
                            "error_type": type(error).__name__,
                            "error_mentions_cuda": True,
                        }
                    else:
                        raise ValueError(
                            "unpatched CUDA evaluator unexpectedly executed"
                        )
                else:
                    result = run_evaluation(
                        torch,
                        source_root,
                        fixture_root,
                        temporary_root,
                        device,
                        get_exp,
                        COCODataset,
                        ValTransform,
                        COCOEvaluator,
                        evaluator_module,
                    )
                for module_name in (
                    "yolox",
                    "yolox.data",
                    "yolox.data.datasets.coco",
                    "yolox.evaluators",
                    "yolox.evaluators.coco_evaluator",
                    "yolox.exp.yolox_base",
                    "yolox.utils.boxes",
                    "yolox_tiny",
                ):
                    imported_source_modules[module_name] = (
                        ema.grid_port.require_imported_module_under_source(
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
        final_fixture = fixture_content_map(fixture_root)
        if (
            final_fixture["content_map_sha256"]
            != fixture["content_map_sha256"]
            or final_fixture["file_count"] != fixture["file_count"]
        ):
            raise ValueError("evaluator changed the generated fixture")
    if (
        runtime_guards.network_attempts
        or runtime_guards.checkpoint_load_attempts
    ):
        raise ValueError("evaluator worker attempted forbidden operation")
    return {
        "worker_mode": worker_mode,
        "device": device,
        "process_id": os.getpid(),
        "harness_revision": harness_revision,
        "baseline_harness_revision": baseline["harness_revision"],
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
        "fixture": fixture,
        "ports": {
            **ports,
            "generated_evaluator": evaluator_port,
        },
        "executed_source_modules": imported_source_modules,
        "result": result,
        "guards": {
            "network_attempt_count": len(runtime_guards.network_attempts),
            "ambient_checkpoint_load_attempt_count": len(
                runtime_guards.checkpoint_load_attempts
            ),
            "source_archive_safe_extraction_passed": True,
            "source_symlink_count": symlink_count,
            "materialized_regular_file_count": materialized_count,
        },
    }


def worker_environment() -> dict[str, str]:
    return ema.worker_environment()


def worker_command(
    source_archive: Path,
    worker_mode: str,
    device: str,
) -> list[str]:
    return [
        sys.executable,
        str(Path(__file__).resolve()),
        "--source-archive",
        str(source_archive),
        "--worker-mode",
        worker_mode,
        "--device",
        device,
    ]


def invoke_worker(
    source_archive: Path,
    worker_mode: str,
    device: str,
) -> dict:
    completed = subprocess.run(
        worker_command(source_archive, worker_mode, device),
        check=False,
        capture_output=True,
        text=True,
        env=worker_environment(),
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"evaluator {worker_mode}/{device} failed: "
            f"{completed.stderr[-4000:]}"
        )
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"evaluator worker returned invalid JSON: {completed.stdout!r}"
        ) from error


def run_probe(source_archive: Path) -> dict:
    boundary.require_target_platform()
    harness_revision = coco.require_clean_harness_revision()
    archive = boundary.read_regular_file(
        source_archive,
        "YOLOX source archive",
    )
    if sha256_bytes(archive) != boundary.SOURCE_ARCHIVE_SHA256:
        raise ValueError("YOLOX source archive changed")
    require_baseline()
    control = invoke_worker(
        source_archive,
        "unpatched-control",
        "cpu",
    )
    cpu_first = invoke_worker(source_archive, "patched", "cpu")
    cpu_second = invoke_worker(source_archive, "patched", "cpu")
    mps = invoke_worker(source_archive, "patched", "mps")
    workers = [control, cpu_first, cpu_second, mps]
    process_ids = {worker["process_id"] for worker in workers}
    if len(process_ids) != 4:
        raise ValueError("evaluator proof did not use four fresh processes")
    patched = [cpu_first, cpu_second, mps]
    semantic_digests = {
        worker["result"]["semantic_sha256"] for worker in patched
    }
    if (
        control["result"]["status"] != "contradicted"
        or len(semantic_digests) != 1
        or any(worker["result"]["status"] != "supported" for worker in patched)
        or any(
            worker["guards"]["network_attempt_count"] != 0
            or worker["guards"]["ambient_checkpoint_load_attempt_count"] != 0
            for worker in workers
        )
    ):
        raise ValueError("generated evaluator comparison contradicted")
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-yolox-generated-evaluator-conformance-"
            "not-real-model-quality"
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
        "baseline_ema_receipt_sha256": BASELINE_RECEIPT_SHA256,
        "baseline_ema_decision_sha256": BASELINE_DECISION_SHA256,
        "evaluator_patch_sha256": PATCH_SHA256,
        "configuration": {
            "fixture_image_count": IMAGE_COUNT,
            "fixture_image_size": [IMAGE_SIZE, IMAGE_SIZE],
            "evaluation_size": [TEST_SIZE, TEST_SIZE],
            "resize_scale": 2.0,
            "batch_size": BATCH_SIZE,
            "batch_count": 1,
            "workers": 0,
            "pin_memory": False,
            "classes": ["person", "volleyball"],
            "test_conf": TEST_CONF,
            "nms_threshold": NMS_THRESHOLD,
            "half": False,
            "distributed": False,
            "testdev": False,
            "timing_performance_measured": False,
        },
        "result": {
            "unpatched_cpu_control": control,
            "cpu_first": cpu_first,
            "cpu_second": cpu_second,
            "mps": mps,
            "fresh_process_count": 4,
            "patched_fresh_process_count": 3,
            "all_processes_distinct": True,
            "cpu_repeat_semantic_exact": True,
            "cpu_mps_semantic_exact": True,
            "synthetic_yolox_evaluator_conformance": "supported",
            "device_local_postprocess_and_nms": "supported",
            "prediction_cpu_json_transport": "supported",
            "synthetic_perfect_fixture_coco_metric_oracle": "supported",
            "actual_yolox_tiny_prediction_quality": "not-attempted",
            "timing_performance": "not-attempted",
        },
        "real_footage_accessed": False,
        "real_dataset_created": False,
        "real_labels_used": False,
        "real_training_run_performed": False,
        "ema_model_evaluated": False,
        "checkpoint_loaded": False,
        "checkpoint_retained": False,
        "trained_weights_retained": False,
        "film_room_common_evaluator_integrated": False,
        "coreml_decoded_parity_measured": False,
        "model_quality_measured": False,
        "useful_ap_claimed": False,
        "candidate_selected": False,
        "packaging_performed": False,
        "production_cutover_eligible": False,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-archive", type=Path, required=True)
    parser.add_argument("--receipt-output", type=Path)
    parser.add_argument("--worker-mode", choices=sorted(WORKER_MODES))
    parser.add_argument("--device", choices=["cpu", "mps"])
    return parser


def write_receipt_output(path: Path, receipt: dict) -> dict:
    data = canonical_json(receipt)
    path = Path(path)
    path.parent.resolve(strict=True)
    with path.open("xb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    return {
        "path": str(path),
        "sha256": sha256_bytes(data),
        "bytes": len(data),
        "exclusive_create": True,
    }


def main() -> None:
    args = build_parser().parse_args()
    if (args.worker_mode is None) != (args.device is None):
        raise ValueError("worker mode and device must be provided together")
    if args.worker_mode is not None:
        if args.receipt_output is not None:
            raise ValueError("evaluator worker receipt output is forbidden")
        receipt = run_worker(
            args.source_archive,
            args.device,
            args.worker_mode,
        )
    else:
        receipt = run_probe(args.source_archive)
        if args.receipt_output is not None:
            output = write_receipt_output(
                args.receipt_output,
                receipt,
            )
            print(json.dumps(output, indent=2, sort_keys=True))
            return
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
