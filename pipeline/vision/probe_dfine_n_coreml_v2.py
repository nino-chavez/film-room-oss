#!/usr/bin/env python3
"""Probe exact random-init D-FINE-N source against Apple's Core ML paths.

This is a compatibility contradiction probe, not a converter workaround. It
does not load weights, train, read footage, edit upstream source, rewrite the
captured graph, emit a Core ML artifact, or change Film Room's runtime.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import smoke_dfine_n_v2 as smoke


ROOT = Path(__file__).resolve().parents[2]
ENVIRONMENT_INPUT = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "dfine-coreml-probe.in"
)
ENVIRONMENT_INPUT_SHA256 = (
    "416be8eb4c580e793dffce729139cd72a30cd6d0630a332f8e90978853722aa9"
)
ENVIRONMENT_LOCK = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "dfine-coreml-probe.lock"
)
ENVIRONMENT_LOCK_SHA256 = (
    "078e25f33937b65419511fd14bdb3965a05cbbfcc5bd088ddda25034bf8aaec6"
)
EXPECTED_PYTHON = "3.12.11"
EXPECTED_SYSTEM = "Darwin"
EXPECTED_MACHINE = "arm64"
EXPECTED_TORCH = "2.7.0"
EXPECTED_TORCHVISION = "0.22.0"
EXPECTED_COREMLTOOLS = "9.0"
MODEL_SEED = 1103
TRACE_INPUT_SEED = 7101
CHECK_INPUT_SEED = 7102
INPUT_SIZE = 64
QUERY_COUNT = 10
PRODUCT_REVISION = "c264a83ca6c3516d55c1711e5ef0cd175f9c4919"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require_exact_locked_environment() -> dict[str, str]:
    if sys.prefix == sys.base_prefix:
        raise ValueError("D-FINE Core ML probe requires an isolated environment")
    for path, expected, label in (
        (
            ENVIRONMENT_INPUT,
            ENVIRONMENT_INPUT_SHA256,
            "D-FINE Core ML environment input",
        ),
        (
            ENVIRONMENT_LOCK,
            ENVIRONMENT_LOCK_SHA256,
            "D-FINE Core ML environment lock",
        ),
    ):
        if sha256_bytes(smoke.read_regular_file(path, label)) != expected:
            raise ValueError(f"{label} does not match its embedded digest")

    lock = smoke.read_regular_file(
        ENVIRONMENT_LOCK,
        "D-FINE Core ML environment lock",
    ).decode("utf-8")
    locked = {}
    for name, version in re.findall(
        r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^ \\\\\n]+)",
        lock,
        flags=re.MULTILINE,
    ):
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in locked:
            raise ValueError("D-FINE Core ML lock has a duplicate distribution")
        locked[normalized] = version
    if not locked:
        raise ValueError("D-FINE Core ML lock has no distributions")

    installed = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if not name:
            raise ValueError(
                "D-FINE Core ML environment has an unnamed distribution"
            )
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in installed:
            raise ValueError(
                "D-FINE Core ML environment has a duplicate distribution"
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
            "D-FINE Core ML environment does not exactly match the lock: "
            f"missing={missing}, extra={extra}, mismatched={mismatched}"
        )
    return locked


def require_clean_harness_revision() -> str:
    revision = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("D-FINE Core ML harness revision is invalid")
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
        raise ValueError("D-FINE Core ML probe requires a clean exact revision")
    return revision


def state_dict_digest(model) -> str:
    digest = hashlib.sha256()
    state = model.state_dict()
    for name in sorted(state):
        tensor = state[name].detach().cpu().contiguous()
        metadata = json.dumps(
            {
                "name": name,
                "dtype": str(tensor.dtype),
                "shape": list(tensor.shape),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        digest.update(len(metadata).to_bytes(8, "big"))
        digest.update(metadata)
        payload = tensor.numpy().tobytes()
        digest.update(len(payload).to_bytes(8, "big"))
        digest.update(payload)
    return digest.hexdigest()


def tensor_digest(tensor) -> str:
    return sha256_bytes(
        tensor.detach().cpu().contiguous().numpy().tobytes()
    )


def converter_failure_location(log: str) -> dict[str, str] | None:
    match = re.search(
        r"ERROR - converting '([^']+)' op "
        r"\(located at: '([^']+)'\):",
        log,
    )
    if match is None:
        return None
    location = re.sub(r"/[0-9]+$", "/<graph-id>", match.group(2))
    return {"op": match.group(1), "location": location}


def torch_export_failure_details(error_text: str) -> dict | None:
    match = re.search(
        r"(weight of size \[([0-9, ]+)\], "
        r"expected input\[([0-9, ]+)\] to have ([0-9]+) channels, "
        r"but got ([0-9]+) channels instead)",
        error_text,
    )
    if match is None:
        return None
    return {
        "error_message_excerpt": match.group(1),
        "convolution_weight_shape": [
            int(value.strip()) for value in match.group(2).split(",")
        ],
        "input_shape": [
            int(value.strip()) for value in match.group(3).split(",")
        ],
        "expected_input_channels": int(match.group(4)),
        "actual_input_channels": int(match.group(5)),
    }


def trace_warning_summary(caught) -> dict:
    messages = sorted(
        {
            re.sub(r"\s+", " ", str(item.message)).strip()
            for item in caught
        }
    )
    return {
        "count": len(caught),
        "categories": sorted(
            {item.category.__name__ for item in caught}
        ),
        "unique_messages": messages,
    }


def run_probe(source_archive: Path) -> dict:
    smoke.require_target_platform()
    if platform.python_version() != EXPECTED_PYTHON:
        raise ValueError(
            f"D-FINE Core ML probe requires Python {EXPECTED_PYTHON}, "
            f"not {platform.python_version()}"
        )
    locked_environment = require_exact_locked_environment()
    harness_revision = require_clean_harness_revision()
    candidate = smoke.require_tracked_boundaries()

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        import coremltools as ct
    import numpy as np
    import safetensors
    import safetensors.torch as safetensors_torch
    import torch
    import torchvision

    if torch.__version__ != EXPECTED_TORCH:
        raise ValueError("D-FINE Core ML torch version does not match the lock")
    if torchvision.__version__ != EXPECTED_TORCHVISION:
        raise ValueError(
            "D-FINE Core ML torchvision version does not match the lock"
        )
    if ct.__version__ != EXPECTED_COREMLTOOLS:
        raise ValueError(
            "D-FINE Core ML coremltools version does not match the lock"
        )

    guards = smoke.RuntimeGuards(
        torch,
        safetensors_module=safetensors,
        safetensors_torch_module=safetensors_torch,
    )
    guards.install()

    class RawOutputs(torch.nn.Module):
        def __init__(self, model):
            super().__init__()
            self.model = model

        def forward(self, pixels):
            output = self.model(pixels)
            return output["pred_logits"], output["pred_boxes"]

    with tempfile.TemporaryDirectory(
        prefix="film-room-dfine-coreml-source-"
    ) as temporary:
        source_root = smoke.extract_exact_source(
            source_archive,
            Path(temporary),
        )
        smoke.verify_full_source_tree(source_root)
        smoke.verify_audited_source(source_root, candidate)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                import src  # noqa: F401
                from src.core import YAMLConfig

                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(True)
                torch.manual_seed(MODEL_SEED)
                config = YAMLConfig(
                    str(
                        source_root
                        / "configs"
                        / "dfine"
                        / "custom"
                        / "dfine_hgnetv2_n_custom.yml"
                    ),
                    num_classes=2,
                    eval_spatial_size=[INPUT_SIZE, INPUT_SIZE],
                    device="cpu",
                    use_amp=False,
                    use_ema=False,
                    HGNetv2={"pretrained": False},
                    DFINETransformer={
                        "num_queries": QUERY_COUNT,
                        "num_denoising": 0,
                    },
                    DFINEPostProcessor={"num_top_queries": QUERY_COUNT},
                )
                model = config.model.to("cpu").eval().deploy().eval()
                wrapper = RawOutputs(model).to("cpu").eval()
                trace_generator = torch.Generator(device="cpu").manual_seed(
                    TRACE_INPUT_SEED
                )
                trace_input = torch.rand(
                    (1, 3, INPUT_SIZE, INPUT_SIZE),
                    generator=trace_generator,
                    dtype=torch.float32,
                    device="cpu",
                )
                check_generator = torch.Generator(device="cpu").manual_seed(
                    CHECK_INPUT_SEED
                )
                check_input = torch.rand(
                    (1, 3, INPUT_SIZE, INPUT_SIZE),
                    generator=check_generator,
                    dtype=torch.float32,
                    device="cpu",
                )
                with warnings.catch_warnings(record=True) as trace_warnings:
                    warnings.simplefilter("always")
                    traced = torch.jit.trace(
                        wrapper,
                        (trace_input,),
                        strict=True,
                        check_trace=True,
                        check_inputs=[(check_input,)],
                        check_tolerance=1e-5,
                    )
                with torch.inference_mode():
                    eager_outputs = wrapper(check_input)
                    trace_outputs = traced(check_input)

                conversion_stdout = io.StringIO()
                conversion_stderr = io.StringIO()
                try:
                    with (
                        contextlib.redirect_stdout(conversion_stdout),
                        contextlib.redirect_stderr(conversion_stderr),
                    ):
                        ct.convert(
                            traced,
                            source="pytorch",
                            convert_to="mlprogram",
                            minimum_deployment_target=ct.target.macOS12,
                            inputs=[
                                ct.TensorType(
                                    name="pixels",
                                    shape=(1, 3, INPUT_SIZE, INPUT_SIZE),
                                    dtype=np.float32,
                                )
                            ],
                            outputs=[
                                ct.TensorType(
                                    name="pred_logits",
                                    dtype=np.float32,
                                ),
                                ct.TensorType(
                                    name="pred_boxes",
                                    dtype=np.float32,
                                ),
                            ],
                            compute_precision=ct.precision.FLOAT32,
                            compute_units=ct.ComputeUnit.CPU_ONLY,
                        )
                    conversion_error = None
                except Exception as error:
                    conversion_error = error

                export_stderr = io.StringIO()
                try:
                    with contextlib.redirect_stderr(export_stderr):
                        torch.export.export(
                            wrapper,
                            (trace_input,),
                            strict=True,
                        )
                    export_error = None
                except Exception as error:
                    export_error = error
        finally:
            sys.path.remove(str(source_root))

    if len(eager_outputs) != 2 or len(trace_outputs) != 2:
        raise ValueError("D-FINE Core ML raw-output wrapper changed")
    expected_shapes = ([1, QUERY_COUNT, 2], [1, QUERY_COUNT, 4])
    if tuple(list(tensor.shape) for tensor in eager_outputs) != expected_shapes:
        raise ValueError("D-FINE Core ML eager output shape changed")
    if tuple(list(tensor.shape) for tensor in trace_outputs) != expected_shapes:
        raise ValueError("D-FINE Core ML trace output shape changed")
    if not all(torch.isfinite(tensor).all() for tensor in eager_outputs):
        raise ValueError("D-FINE Core ML eager output is non-finite")
    if not all(torch.isfinite(tensor).all() for tensor in trace_outputs):
        raise ValueError("D-FINE Core ML trace output is non-finite")
    trace_max_abs = [
        float((eager - captured).abs().max())
        for eager, captured in zip(eager_outputs, trace_outputs)
    ]
    if any(value != 0.0 for value in trace_max_abs):
        raise ValueError("D-FINE Core ML trace changed raw outputs")
    if conversion_error is None:
        raise ValueError(
            "D-FINE direct Core ML conversion unexpectedly succeeded; "
            "a package/parity receipt is required instead"
        )
    conversion_log = (
        conversion_stdout.getvalue() + "\n" + conversion_stderr.getvalue()
    )
    conversion_location = converter_failure_location(conversion_log)
    if (
        type(conversion_error).__name__ != "TypeError"
        or str(conversion_error)
        != "only 0-dimensional arrays can be converted to Python scalars"
        or conversion_location
        != {
            "op": "int",
            "location": (
                "model/encoder/0/0/self_attn/<graph-id>"
            ),
        }
    ):
        raise ValueError("D-FINE Core ML conversion failure changed")
    if export_error is None:
        raise ValueError(
            "D-FINE torch.export unexpectedly succeeded; Core ML conversion "
            "must be attempted and recorded"
        )
    export_text = str(export_error)
    export_failure_details = torch_export_failure_details(export_text)
    if (
        type(export_error).__name__ != "TorchRuntimeError"
        or export_failure_details
        != {
            "error_message_excerpt": (
                "weight of size [21, 21, 1, 1], expected "
                "input[1, 128, 4, 4] to have 21 channels, but got "
                "128 channels instead"
            ),
            "convolution_weight_shape": [21, 21, 1, 1],
            "input_shape": [1, 128, 4, 4],
            "expected_input_channels": 21,
            "actual_input_channels": 128,
        }
    ):
        raise ValueError("D-FINE torch.export failure changed")
    if guards.network_attempts or guards.checkpoint_load_attempts:
        raise ValueError(
            "D-FINE Core ML probe attempted a forbidden external operation"
        )

    graph_text = str(traced.inlined_graph)
    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-random-init-d-fine-n-direct-coreml-"
            "compatibility-contradiction-not-model-quality"
        ),
        "recorded_at": "2026-07-25",
        "product_revision": PRODUCT_REVISION,
        "harness_revision": harness_revision,
        "candidate": "d-fine-n",
        "source_revision": smoke.SOURCE_REVISION,
        "source_git_tree_sha1": smoke.SOURCE_GIT_TREE_SHA1,
        "source_archive_sha256": smoke.SOURCE_ARCHIVE_SHA256,
        "source_file_count": smoke.SOURCE_FILE_COUNT,
        "source_file_content_map_sha256": (
            smoke.SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "source_provenance_sha256": smoke.SOURCE_PROVENANCE_SHA256,
        "environment_input_sha256": ENVIRONMENT_INPUT_SHA256,
        "environment_lock_sha256": ENVIRONMENT_LOCK_SHA256,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "target_system_enforced": EXPECTED_SYSTEM,
            "target_machine_enforced": EXPECTED_MACHINE,
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "coremltools": ct.__version__,
            "locked_distribution_count": len(locked_environment),
            "all_locked_distribution_versions_matched": True,
            "device_used": "cpu",
        },
        "configuration": {
            "model_seed": MODEL_SEED,
            "trace_input_seed": TRACE_INPUT_SEED,
            "check_input_seed": CHECK_INPUT_SEED,
            "input_shape": [1, 3, INPUT_SIZE, INPUT_SIZE],
            "input_dtype": "float32",
            "num_classes": 2,
            "class_order": ["person", "volleyball"],
            "query_count_reduced_for_mechanism_probe": QUERY_COUNT,
            "random_initialization": True,
            "backbone_pretrained": False,
            "checkpoint": None,
            "trainer_invoked": False,
            "training_performed": False,
            "upstream_source_edited": False,
            "upstream_deploy_transform_applied": True,
            "upstream_deploy_transform_scope": (
                "upstream-defined module fusion replacement deletion and "
                "decoder slicing"
            ),
            "output_boundary_adapter_used": True,
            "output_boundary_adapter_scope": (
                "extract pred_logits and pred_boxes from the upstream "
                "dictionary as an ordered tensor tuple"
            ),
            "film_room_custom_model_graph_rewrite_performed": False,
        },
        "model": {
            "parameter_count": sum(
                parameter.numel() for parameter in model.parameters()
            ),
            "state_dict_sha256": state_dict_digest(model),
        },
        "inputs": {
            "trace_input_sha256": tensor_digest(trace_input),
            "check_input_sha256": tensor_digest(check_input),
            "trace_and_check_inputs_are_distinct": (
                tensor_digest(trace_input) != tensor_digest(check_input)
            ),
        },
        "torchscript": {
            "capture_path": "torch.jit.trace",
            "stable_path_per_apple": True,
            "strict": True,
            "check_trace": True,
            "independent_check_input_count": 1,
            "capture_succeeded": True,
            "warning_summary": trace_warning_summary(trace_warnings),
            "graph_aten_int_count": graph_text.count("aten::Int"),
            "raw_output_names": ["pred_logits", "pred_boxes"],
            "raw_output_shapes": [
                list(tensor.shape) for tensor in trace_outputs
            ],
            "raw_output_dtypes": [
                str(tensor.dtype) for tensor in trace_outputs
            ],
            "eager_to_trace_max_abs": trace_max_abs,
            "eager_output_sha256": [
                tensor_digest(tensor) for tensor in eager_outputs
            ],
            "trace_output_sha256": [
                tensor_digest(tensor) for tensor in trace_outputs
            ],
        },
        "coreml_conversion": {
            "attempted": True,
            "succeeded": False,
            "source": "pytorch",
            "captured_model_kind": "TorchScript",
            "convert_to": "mlprogram",
            "minimum_deployment_target": "macOS12",
            "input_name": "pixels",
            "input_shape": [1, 3, INPUT_SIZE, INPUT_SIZE],
            "input_dtype": "float32",
            "output_names": ["pred_logits", "pred_boxes"],
            "output_dtype": "float32",
            "compute_precision": "FLOAT32",
            "compute_units": "CPU_ONLY",
            "failure": {
                "error_type": type(conversion_error).__name__,
                "error_message": str(conversion_error),
                **conversion_location,
            },
            "artifact_emitted": False,
            "package_reload_performed": False,
            "coreml_prediction_performed": False,
            "parity_measured": False,
        },
        "torch_export_beta": {
            "attempted": True,
            "strict": True,
            "export_succeeded": False,
            "coreml_conversion_attempted": False,
            "failure": {
                "error_type": type(export_error).__name__,
                **export_failure_details,
            },
        },
        "result": {
            "tested_graph_boundary": (
                "exact-upstream-deploy-graph-with-output-tuple-adapter"
            ),
            "coreml_compatibility": "contradicted-for-tested-graph-boundary",
            "torchscript_capture_succeeded": True,
            "torchscript_coreml_conversion_succeeded": False,
            "torch_export_succeeded": False,
            "coreml_artifact_emitted": False,
        },
        "guards": {
            "network_attempt_count": len(guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                guards.checkpoint_load_attempts
            ),
            "offline_environment_flags_set": True,
            "source_archive_safe_extraction_passed": True,
            "full_source_tree_hash_passed": True,
            "audited_source_hashes_passed": True,
        },
        "real_footage_accessed": False,
        "dataset_created": False,
        "checkpoint_loaded": False,
        "model_quality_measured": False,
        "coreml_artifact_available": False,
        "vision_request_performed": False,
        "packaging_performed": False,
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
