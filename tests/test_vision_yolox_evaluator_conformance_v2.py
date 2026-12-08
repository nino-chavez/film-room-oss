#!/usr/bin/env python3
"""Boundary tests for generated YOLOX evaluator conformance."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_evaluator_conformance_v2 as probe  # noqa: E402


def expect_value_error(callable_) -> None:
    try:
        callable_()
    except ValueError:
        return
    raise AssertionError("unsupported evaluator mode was accepted")


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "05eb906831611b249bd57335a6794ba8f470d160"
    )
    assert probe.BASELINE_RECEIPT_SHA256 == (
        "058b4b4762712db3cbf522e98977eeb78c7546e832c363efd60bad167fa823f4"
    )
    assert probe.BASELINE_HARNESS_REVISION == (
        "e57f8e3347a0c268906bbc21c9e9e13d31032fae"
    )
    assert probe.BASELINE_DECISION_SHA256 == (
        "2d0ace16408c7dbb73d548b900b8254198a3e4d2ae14a872c976d6e8271f1bf7"
    )
    assert hashlib.sha256(probe.PATCH_PATH.read_bytes()).hexdigest() == (
        probe.PATCH_SHA256
    )
    patch = probe.PATCH_PATH.read_text(encoding="utf-8")
    assert patch.count("--- a/") == 1
    assert "--- a/yolox/evaluators/coco_evaluator.py" in patch
    for required in (
        "next(model.parameters()).device",
        "imgs.to(",
        "device=device",
        "os.fdopen",
        "os.unlink",
        "from pycocotools.cocoeval import COCOeval",
    ):
        assert required in patch, f"evaluator patch lost: {required}"
    for excluded in (
        "yolox/exp/yolox_base.py",
        "yolox/core/trainer.py",
        "yolox/utils/boxes.py",
        "torchvision",
    ):
        assert excluded not in patch, f"evaluator scope expanded: {excluded}"
    assert probe.PORT_TARGET["original_sha256"] == (
        "f04617b29ca44c2fddb8779a7a29ee91c402e9237134af16e4beb737d41c6102"
    )
    assert probe.PORT_TARGET["patched_sha256"] == (
        "27fe387d8b20a3748c289c8fc1a398983e07098540bb3a5f7ac921c0067e2ce8"
    )
    assert probe.IMAGE_SIZE == 208
    assert probe.TEST_SIZE == 416
    assert probe.IMAGE_COUNT == 2
    assert probe.BATCH_SIZE == 2
    assert probe.TEST_CONF == 0.01
    assert probe.NMS_THRESHOLD == 0.65
    assert len(probe.EXPECTED_COCO_RECORDS) == 4
    assert [record["score"] for record in probe.EXPECTED_COCO_RECORDS] == [
        0.5625,
        0.4375,
        0.5625,
        0.4375,
    ]

    valid = {
        "distributed": False,
        "half": False,
        "trt_file": None,
        "decoder": None,
        "testdev": False,
    }
    probe.require_supported_mode(**valid)
    for replacement in (
        {"distributed": True},
        {"half": True},
        {"trt_file": "forbidden.engine"},
        {"decoder": object()},
        {"testdev": True},
    ):
        expect_value_error(
            lambda replacement=replacement: probe.require_supported_mode(
                **{**valid, **replacement}
            )
        )

    decision = (
        fixture.ROOT
        / "decisions"
        / "0054-yolox-tiny-evaluator-conformance.md"
    ).read_text(encoding="utf-8")
    for required in (
        "It is synthetic evaluator",
        "not model quality",
        "two fresh processes on CPU and one fresh process on MPS",
        "`jpo`",
        "`event-05`",
        "No real footage or label is accessed here.",
    ):
        assert required in decision, f"Decision 0054 lost: {required}"

    with tempfile.TemporaryDirectory(
        prefix="film-room-evaluator-receipt-test-"
    ) as temporary:
        output_path = Path(temporary) / "receipt.json"
        output = probe.write_receipt_output(
            output_path,
            {"synthetic": True},
        )
        assert output["exclusive_create"] is True
        assert output["sha256"] == hashlib.sha256(
            probe.canonical_json({"synthetic": True})
        ).hexdigest()
        assert json.loads(output_path.read_text(encoding="utf-8")) == {
            "synthetic": True
        }
        try:
            probe.write_receipt_output(
                output_path,
                {"synthetic": False},
            )
        except FileExistsError:
            pass
        else:
            raise AssertionError("receipt output overwrote an existing file")

    source = (
        fixture.VISION_DIR
        / "probe_yolox_tiny_evaluator_conformance_v2.py"
    ).read_text(encoding="utf-8")
    for required in (
        "unpatched-control",
        "postprocess_input_devices",
        "temporary_descriptors_closed",
        "EXPECTED_COCO_RECORDS",
        "actual_yolox_tiny_prediction_quality",
        '"model_quality_measured": False',
        '"candidate_selected": False',
        '"production_cutover_eligible": False',
    ):
        assert required in source, f"evaluator probe lost: {required}"
    assert "torch.load(" not in source
    assert "torch.save(" not in source

    receipt_path = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "yolox-evaluator-conformance-v2.json"
    )
    assert receipt_path.is_file(), "exact evaluator receipt is required"
    if receipt_path.exists():
        receipt_bytes = receipt_path.read_bytes()
        assert hashlib.sha256(receipt_bytes).hexdigest() == (
            "ece9096441ea0ff289a23e90d9552c03f2c3a087b8bbe195c191fd64f8ec7b16"
        )
        receipt = json.loads(receipt_bytes)
        assert receipt["repository_base_revision"] == (
            probe.REPOSITORY_BASE_REVISION
        )
        assert receipt["result"][
            "synthetic_yolox_evaluator_conformance"
        ] == "supported"
        assert receipt["result"][
            "device_local_postprocess_and_nms"
        ] == "supported"
        assert receipt["result"]["cpu_repeat_semantic_exact"] is True
        assert receipt["result"]["cpu_mps_semantic_exact"] is True
        assert receipt["result"]["patched_fresh_process_count"] == 3
        for false_claim in (
            "candidate_selected",
            "checkpoint_loaded",
            "checkpoint_retained",
            "coreml_decoded_parity_measured",
            "ema_model_evaluated",
            "film_room_common_evaluator_integrated",
            "model_quality_measured",
            "packaging_performed",
            "production_cutover_eligible",
            "real_dataset_created",
            "real_footage_accessed",
            "real_labels_used",
            "real_training_run_performed",
            "trained_weights_retained",
            "useful_ap_claimed",
        ):
            assert receipt[false_claim] is False

    print("Film Room YOLOX evaluator conformance v2 tests: PASS")


if __name__ == "__main__":
    main()
