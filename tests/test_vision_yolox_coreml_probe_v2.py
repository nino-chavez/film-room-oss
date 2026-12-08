#!/usr/bin/env python3
"""Boundary tests for the YOLOX-Tiny Core ML feasibility probe."""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tarfile
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_coreml_v2 as probe  # noqa: E402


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
    assert probe.INPUT_SIZE == 416
    assert probe.NUM_CLASSES == 2
    assert probe.RAW_PREDICTION_COUNT == 3549
    assert probe.RAW_ATTRIBUTE_COUNT == 7
    assert probe.PARITY_ATOL == 1e-5
    assert probe.PARITY_RTOL == 1e-5
    assert probe.REPEATED_PREDICTION_COUNT == 3
    assert probe.MATERIALIZED_REGULAR_FILE_COUNT == 70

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
    assert len(exact) == 25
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

    probe.require_target_platform("Darwin", "arm64")
    expect_error(
        lambda: probe.require_target_platform("Linux", "arm64"),
        "requires Darwin",
    )
    expect_error(
        lambda: probe.require_target_platform("Darwin", "x86_64"),
        "requires arm64",
    )
    assert probe.validate_member_name(
        f"{probe.SOURCE_TOP_LEVEL}/yolox/models/yolox.py"
    )[-1] == "yolox.py"
    expect_error(
        lambda: probe.validate_member_name(
            f"{probe.SOURCE_TOP_LEVEL}/../outside"
        ),
        "unsafe YOLOX archive member",
    )

    members = {
        f"{probe.SOURCE_TOP_LEVEL}/docs/link.md",
        f"{probe.SOURCE_TOP_LEVEL}/README.md",
    }
    safe_link = tarfile.TarInfo(
        f"{probe.SOURCE_TOP_LEVEL}/docs/link.md"
    )
    safe_link.type = tarfile.SYMTYPE
    safe_link.linkname = "../README.md"
    probe.validate_symlink(safe_link, members)
    unsafe_link = tarfile.TarInfo(
        f"{probe.SOURCE_TOP_LEVEL}/docs/link.md"
    )
    unsafe_link.type = tarfile.SYMTYPE
    unsafe_link.linkname = "../../../outside"
    expect_error(
        lambda: probe.validate_symlink(unsafe_link, members),
        "escapes its root",
    )

    manifest = {
        "fileFormatVersion": "1.0.0",
        "itemInfoEntries": {
            "random-model-id": {
                "author": "com.apple.CoreML",
                "description": "CoreML Model Specification",
                "name": "model.mlmodel",
                "path": "com.apple.CoreML/model.mlmodel",
            },
            "random-weights-id": {
                "author": "com.apple.CoreML",
                "description": "CoreML Model Weights",
                "name": "weights",
                "path": "com.apple.CoreML/weights",
            },
        },
        "rootModelIdentifier": "random-model-id",
    }
    normalized = probe.normalized_manifest_semantics(manifest)
    assert normalized == {
        "file_format_version": "1.0.0",
        "generated_uuid_keys_excluded_from_reproducibility_hash": True,
        "items": [
            {
                "author": "com.apple.CoreML",
                "description": "CoreML Model Specification",
                "name": "model.mlmodel",
                "path": "com.apple.CoreML/model.mlmodel",
                "root_model": True,
            },
            {
                "author": "com.apple.CoreML",
                "description": "CoreML Model Weights",
                "name": "weights",
                "path": "com.apple.CoreML/weights",
                "root_model": False,
            },
        ],
    }
    renamed_manifest = json.loads(json.dumps(manifest))
    renamed_manifest["itemInfoEntries"] = {
        "different-model-id": manifest["itemInfoEntries"]["random-model-id"],
        "different-weights-id": (
            manifest["itemInfoEntries"]["random-weights-id"]
        ),
    }
    renamed_manifest["rootModelIdentifier"] = "different-model-id"
    assert probe.normalized_manifest_semantics(
        renamed_manifest
    ) == normalized

    class FakeSpecification:
        def SerializeToString(self, *, deterministic: bool) -> bytes:
            assert deterministic is True
            return b"stable-model-specification"

    with tempfile.TemporaryDirectory() as temporary:
        package = Path(temporary)
        model_path = (
            package / "Data" / "com.apple.CoreML" / "model.mlmodel"
        )
        weight_path = (
            package
            / "Data"
            / "com.apple.CoreML"
            / "weights"
            / "weight.bin"
        )
        model_path.parent.mkdir(parents=True)
        weight_path.parent.mkdir(parents=True)
        model_path.write_bytes(b"non-stable-raw-protobuf")
        weight_path.write_bytes(b"stable-weight-bytes")
        (package / "Manifest.json").write_text(
            json.dumps(manifest),
            encoding="utf-8",
        )
        fake_coremltools = SimpleNamespace(
            utils=SimpleNamespace(
                load_spec=lambda _: FakeSpecification()
            )
        )
        payload = probe.package_payload_receipt(
            package,
            fake_coremltools,
        )
    assert payload["stable_payload_files"] == [
        {
            "path": "Data/com.apple.CoreML/model.mlmodel",
            "representation": (
                "parsed-protobuf-deterministic-serialization"
            ),
            "source_file_bytes": len(b"non-stable-raw-protobuf"),
            "normalized_bytes": len(b"stable-model-specification"),
            "sha256": probe.sha256_bytes(
                b"stable-model-specification"
            ),
        },
        {
            "path": "Data/com.apple.CoreML/weights/weight.bin",
            "representation": "raw-bytes",
            "bytes": len(b"stable-weight-bytes"),
            "sha256": probe.sha256_bytes(b"stable-weight-bytes"),
        },
    ]
    assert payload[
        "raw_model_spec_file_hash_excluded_from_reproducibility_claim"
    ] is True

    warnings = [
        SimpleNamespace(category=UserWarning, message="same\nwarning"),
        SimpleNamespace(category=UserWarning, message="same warning"),
    ]
    assert probe.warning_summary(warnings) == {
        "count": 2,
        "categories": ["UserWarning"],
        "unique_messages": ["same warning"],
    }

    source = (
        fixture.ROOT
        / "pipeline"
        / "vision"
        / "probe_yolox_tiny_coreml_v2.py"
    ).read_text(encoding="utf-8")
    environment_builder = (
        fixture.ROOT / "scripts" / "vision-yolox-coreml-probe-env.sh"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "docs"
        / "provenance"
        / "archive"
        / "vision-program-2026-07-25"
        / "decisions"
        / "0050-yolox-tiny-coreml-feasibility.md"
    ).read_text(encoding="utf-8")
    provenance = json.loads(
        (
            fixture.ROOT
            / "research"
            / "vision-models"
            / "yolox-source-provenance-v2.json"
        ).read_text(encoding="utf-8")
    )
    receipt_text = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "yolox-coreml-feasibility-v2.json"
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
        "model.head.decode_in_inference = False",
        "torch.jit.trace(",
        'convert_to="mlprogram"',
        "minimum_deployment_target=ct.target.macOS12",
        "compute_precision=ct.precision.FLOAT32",
        "compute_units=ct.ComputeUnit.CPU_ONLY",
        "converted.save(",
        "ct.models.MLModel(",
        "SerializeToString(deterministic=True)",
        "raw_model_spec_file_hash_excluded_from_reproducibility_claim",
        "REPEATED_PREDICTION_COUNT = 3",
        "np.allclose(",
        "max_abs > PARITY_ATOL",
        '"output_boundary_adapter_used": False',
        '"film_room_custom_model_graph_rewrite_performed": False',
        '"production_preprocessing_parity_measured": False',
        '"film_room_application_packaging_performed": False',
        '"materialized_scope": (',
        '"checkpoint_loaded": False',
        '"model_quality_measured": False',
        '"candidate_selected": False',
        '"production_cutover_eligible": False',
        "require_clean_harness_revision()",
        "require_exact_locked_environment()",
        "guards.install()",
    ):
        assert boundary in source, f"YOLOX Core ML boundary lost: {boundary}"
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
            f"YOLOX Core ML environment boundary lost: {boundary}"
        )
    for boundary in (
        "synthetic mechanism proof",
        "upstream TorchScript export setting",
        "without a Film Room wrapper",
        "70 regular files",
        "Delete the disposable package",
        "does not prove",
        "production preprocessing parity",
        "remains ineligible",
        "pose-provider",
    ):
        assert boundary in decision, f"Decision 0050 lost: {boundary}"
    assert provenance["source_revision"] == probe.SOURCE_REVISION
    assert provenance["source_git_tree_sha1"] == (
        probe.SOURCE_GIT_TREE_SHA1
    )
    assert provenance["verification"]["git_archive_file_count"] == 161
    assert provenance["verification"]["github_archive_file_count"] == 161
    assert provenance["verification"][
        "git_archive_file_content_map_sha256"
    ] == provenance["verification"][
        "github_archive_file_content_map_sha256"
    ]
    assert provenance["verification"]["result"] == (
        "all-paths-and-file-bytes-identical"
    )
    registry_receipt = candidate_sources[
        "yolox_coreml_feasibility_receipt"
    ]
    source_by_id = {
        candidate["id"]: candidate
        for candidate in candidate_sources["candidates"]
    }
    yolox_candidate = source_by_id["yolox-tiny"]
    expected_receipt_path = (
        "research/vision-models/yolox-coreml-feasibility-v2.json"
    )
    assert registry_receipt["path"] == expected_receipt_path
    assert yolox_candidate["conversion"][
        "feasibility_receipt"
    ] == expected_receipt_path
    assert registry_receipt["sha256"] == hashlib.sha256(
        receipt_text.encode()
    ).hexdigest()
    assert yolox_candidate["conversion"][
        "feasibility_receipt_sha256"
    ] == registry_receipt["sha256"]
    assert registry_receipt["harness_revision"] == (
        "52f4b4c2e336102ae9a06a4b1e5fce88d2f9302f"
    )
    assert receipt["candidate"] == yolox_candidate["id"]
    assert receipt["harness_revision"] == registry_receipt[
        "harness_revision"
    ]
    assert receipt["product_revision"] == registry_receipt[
        "product_revision"
    ] == candidate_sources["product_revision"]
    assert receipt["environment_input_sha256"] == hashlib.sha256(
        probe.ENVIRONMENT_INPUT.read_bytes()
    ).hexdigest()
    assert receipt["environment_lock_sha256"] == hashlib.sha256(
        probe.ENVIRONMENT_LOCK.read_bytes()
    ).hexdigest()
    assert registry_receipt["result"] == yolox_candidate["conversion"][
        "status"
    ] == (
        "random-init-raw-undecoded-graph-coreml-save-reload-"
        "cpu-parity-passed"
    )
    assert receipt["source_revision"] == probe.SOURCE_REVISION
    assert receipt["source_provenance_sha256"] == (
        probe.SOURCE_PROVENANCE_SHA256
    )
    assert receipt["environment"]["locked_distribution_count"] == 25
    assert receipt["configuration"][
        "upstream_torchscript_export_setting_applied"
    ] == "model.head.decode_in_inference=False"
    assert receipt["configuration"]["checkpoint"] is None
    assert receipt["configuration"]["output_boundary_adapter_used"] is False
    assert receipt["configuration"][
        "film_room_custom_model_graph_rewrite_performed"
    ] is False
    assert receipt["configuration"]["synthetic_input_distribution"] == (
        "torch.rand-uniform-[0,1)-not-production-preprocessing"
    )
    assert receipt["torchscript"]["raw_output_shape"] == [1, 3549, 7]
    assert receipt["torchscript"]["eager_to_trace_exact_equal"] is True
    assert receipt["coreml_conversion"]["succeeded"] is True
    assert receipt["coreml_conversion"][
        "repeated_predictions_byte_identical"
    ] is True
    assert receipt["coreml_conversion"]["parity"]["allclose"] is True
    assert receipt["coreml_conversion"]["parity"]["max_abs"] <= 1e-5
    assert receipt["coreml_conversion"][
        "raw_model_spec_file_hash_excluded_from_reproducibility_claim"
    ] is True
    assert receipt["coreml_conversion"]["stable_payload_files"] == [
        {
            "normalized_bytes": 122438,
            "path": "Data/com.apple.CoreML/model.mlmodel",
            "representation": (
                "parsed-protobuf-deterministic-serialization"
            ),
            "sha256": (
                "eef52c964ccd0c7cea6560bdc03acf98f720f7ae9c538a23e60eee59ccd5bcfc"
            ),
            "source_file_bytes": 122438,
        },
        {
            "bytes": 20091712,
            "path": "Data/com.apple.CoreML/weights/weight.bin",
            "representation": "raw-bytes",
            "sha256": (
                "67acc9c9352f3e11d148d3888ca22268aaaf1ccff13625c1340e59891bedb27c"
            ),
        },
    ]
    assert receipt["result"]["coreml_feasibility"] == (
        "supported-for-tested-random-init-raw-graph-boundary"
    )
    assert receipt["result"]["retained_coreml_artifact_emitted"] is False
    assert receipt["guards"]["materialized_scope"] == (
        "complete-yolox-and-exps-trees-plus-audited-external-files"
    )
    assert receipt["guards"]["materialized_regular_file_count"] == 70
    assert receipt["model_quality_measured"] is False
    assert receipt["production_preprocessing_parity_measured"] is False
    assert receipt["film_room_application_packaging_performed"] is False
    assert receipt["candidate_selected"] is False
    assert receipt["production_cutover_eligible"] is False

    print("Film Room YOLOX Core ML probe tests: PASS")


if __name__ == "__main__":
    main()
