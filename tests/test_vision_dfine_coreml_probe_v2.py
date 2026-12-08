#!/usr/bin/env python3
"""Boundary tests for the D-FINE-N direct Core ML contradiction probe."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from types import SimpleNamespace
from unittest import mock

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_dfine_n_coreml_v2 as probe  # noqa: E402


class FakeDistribution:
    def __init__(self, name: str, version: str) -> None:
        self.metadata = {"Name": name}
        self.version = version


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def main() -> None:
    assert probe.EXPECTED_PYTHON == "3.12.11"
    assert probe.EXPECTED_SYSTEM == "Darwin"
    assert probe.EXPECTED_MACHINE == "arm64"
    assert probe.EXPECTED_TORCH == "2.7.0"
    assert probe.EXPECTED_TORCHVISION == "0.22.0"
    assert probe.EXPECTED_COREMLTOOLS == "9.0"
    assert probe.MODEL_SEED == 1103
    assert probe.TRACE_INPUT_SEED != probe.CHECK_INPUT_SEED
    assert probe.INPUT_SIZE == 64
    assert probe.QUERY_COUNT == 10

    lock_text = probe.ENVIRONMENT_LOCK.read_text(encoding="utf-8")
    locked = [
        FakeDistribution(name, version)
        for name, version in re.findall(
            r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^ \\\\\n]+)",
            lock_text,
            flags=re.MULTILINE,
        )
    ]
    with (
        mock.patch.object(probe.sys, "prefix", "/tmp/isolated"),
        mock.patch.object(probe.sys, "base_prefix", "/tmp/base"),
        mock.patch.object(
            probe.importlib.metadata,
            "distributions",
            return_value=locked,
        ),
    ):
        exact = probe.require_exact_locked_environment()
    assert len(exact) == 53
    assert exact["torch"] == "2.7.0"
    assert exact["torchvision"] == "0.22.0"
    assert exact["coremltools"] == "9.0"

    with (
        mock.patch.object(probe.sys, "prefix", "/tmp/isolated"),
        mock.patch.object(probe.sys, "base_prefix", "/tmp/base"),
        mock.patch.object(
            probe.importlib.metadata,
            "distributions",
            return_value=locked[:-1],
        ),
    ):
        expect_error(
            probe.require_exact_locked_environment,
            "does not exactly match the lock",
        )

    log = (
        "ERROR - converting 'int' op "
        "(located at: 'model/encoder/0/0/self_attn/951'):\n"
    )
    assert probe.converter_failure_location(log) == {
        "op": "int",
        "location": "model/encoder/0/0/self_attn/<graph-id>",
    }
    assert probe.converter_failure_location("no conversion error") is None

    export_error = (
        "TorchRuntimeError while processing hybrid_encoder.py: "
        "weight of size [21, 21, 1, 1], expected input[1, 128, 4, 4] "
        "to have 21 channels, but got 128 channels instead"
    )
    assert probe.torch_export_failure_details(export_error) == {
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
    assert probe.torch_export_failure_details(
        export_error.replace("hybrid_encoder.py", "other.py")
    ) == probe.torch_export_failure_details(export_error)
    assert probe.torch_export_failure_details("unrelated failure") is None

    caught = [
        SimpleNamespace(
            category=UserWarning,
            message="same warning\nwith whitespace",
        ),
        SimpleNamespace(
            category=UserWarning,
            message="same warning with whitespace",
        ),
    ]
    assert probe.trace_warning_summary(caught) == {
        "count": 2,
        "categories": ["UserWarning"],
        "unique_messages": ["same warning with whitespace"],
    }

    source = (
        fixture.ROOT / "pipeline" / "vision" / "probe_dfine_n_coreml_v2.py"
    ).read_text(encoding="utf-8")
    environment_builder = (
        fixture.ROOT / "scripts" / "vision-dfine-coreml-probe-env.sh"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "docs"
        / "provenance"
        / "archive"
        / "vision-program-2026-07-25"
        / "decisions"
        / "0049-dfine-direct-coreml-compatibility.md"
    ).read_text(encoding="utf-8")
    receipt_text = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "dfine-coreml-compatibility-v2.json"
    ).read_text(encoding="utf-8")
    receipt = json.loads(receipt_text)
    candidate_sources = json.loads(
        (
            fixture.ROOT
            / "research"
            / "vision-models"
            / "candidate-sources-v2.json"
        ).read_text(encoding="utf-8")
    )
    for boundary in (
        'HGNetv2={"pretrained": False}',
        '"num_denoising": 0',
        "torch.jit.trace(",
        "torch.export.export(",
        'convert_to="mlprogram"',
        "minimum_deployment_target=ct.target.macOS12",
        "compute_precision=ct.precision.FLOAT32",
        "compute_units=ct.ComputeUnit.CPU_ONLY",
        '"upstream_deploy_transform_applied": True',
        '"output_boundary_adapter_used": True',
        '"film_room_custom_model_graph_rewrite_performed": False',
        '"coreml_compatibility": "contradicted-for-tested-graph-boundary"',
        "torch_export_failure_details(export_text)",
        '"artifact_emitted": False',
        '"coreml_prediction_performed": False',
        '"model_quality_measured": False',
        '"candidate_selected": False',
        '"production_cutover_eligible": False',
        "require_clean_harness_revision()",
        "require_exact_locked_environment()",
        "guards.install()",
    ):
        assert boundary in source, f"Core ML probe boundary lost: {boundary}"
    for boundary in (
        "Darwin",
        "arm64",
        "uv 0.9.21",
        "--python 3.12.11",
        "--managed-python",
        "--no-python-downloads",
        "--require-hashes",
        "--only-binary :all:",
    ):
        assert boundary in environment_builder, (
            f"Core ML environment boundary lost: {boundary}"
        )
    for boundary in (
        "compatibility contradiction",
        "upstream transform",
        "output-boundary adapter",
        "No Film Room-authored model graph rewrite",
        "No Core ML package",
        "not a model-quality result",
        "candidate remains ineligible",
    ):
        assert boundary in decision, f"Decision 0049 lost: {boundary}"

    registry_receipt = candidate_sources[
        "dfine_coreml_compatibility_receipt"
    ]
    assert registry_receipt["sha256"] == hashlib.sha256(
        receipt_text.encode()
    ).hexdigest()
    assert registry_receipt["harness_revision"] == (
        "e35f34477d29a411a6afbc524c60e9c98df705f2"
    )
    assert registry_receipt["result"] == (
        "exact-upstream-deploy-graph-with-output-adapter-"
        "coreml-compatibility-contradicted"
    )
    assert receipt["product_revision"] == (
        "c264a83ca6c3516d55c1711e5ef0cd175f9c4919"
    )
    assert receipt["source_revision"] == (
        "7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6"
    )
    assert receipt["source_git_tree_sha1"] == (
        "bbe955d3b73f7d8e4e0875571c0040788bd0a869"
    )
    assert receipt["environment"]["torch"] == "2.7.0"
    assert receipt["environment"]["torchvision"] == "0.22.0"
    assert receipt["environment"]["coremltools"] == "9.0"
    assert receipt["configuration"][
        "upstream_deploy_transform_applied"
    ] is True
    assert receipt["configuration"]["output_boundary_adapter_used"] is True
    assert receipt["configuration"][
        "film_room_custom_model_graph_rewrite_performed"
    ] is False
    assert receipt["result"]["tested_graph_boundary"] == (
        "exact-upstream-deploy-graph-with-output-tuple-adapter"
    )
    assert receipt["result"]["coreml_compatibility"] == (
        "contradicted-for-tested-graph-boundary"
    )
    assert receipt["result"]["torchscript_capture_succeeded"] is True
    assert receipt["torchscript"]["eager_to_trace_max_abs"] == [0.0, 0.0]
    assert receipt["result"]["torchscript_coreml_conversion_succeeded"] is False
    assert receipt["coreml_conversion"]["artifact_emitted"] is False
    assert receipt["coreml_conversion"]["parity_measured"] is False
    assert receipt["torch_export_beta"]["export_succeeded"] is False
    assert receipt["torch_export_beta"]["failure"] == {
        "actual_input_channels": 128,
        "convolution_weight_shape": [21, 21, 1, 1],
        "error_message_excerpt": (
            "weight of size [21, 21, 1, 1], expected "
            "input[1, 128, 4, 4] to have 21 channels, but got "
            "128 channels instead"
        ),
        "error_type": "TorchRuntimeError",
        "expected_input_channels": 21,
        "input_shape": [1, 128, 4, 4],
    }
    assert receipt["guards"]["network_attempt_count"] == 0
    assert receipt["guards"]["checkpoint_load_attempt_count"] == 0
    assert receipt["checkpoint_loaded"] is False
    assert receipt["model_quality_measured"] is False
    assert receipt["candidate_selected"] is False
    assert receipt["production_cutover_eligible"] is False

    print("Film Room Vision D-FINE Core ML contradiction boundary: PASS")


if __name__ == "__main__":
    main()
