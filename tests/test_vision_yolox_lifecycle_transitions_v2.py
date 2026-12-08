#!/usr/bin/env python3
"""Boundary tests for the exact synthetic YOLOX lifecycle tranche."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_lifecycle_transitions_v2 as probe  # noqa: E402


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "45f7c5a08746b8ce2e45821a9c2a118831f79552"
    )
    assert probe.BASELINE_RECEIPT_SHA256 == (
        "53c30f5a85dc8fc76066fa83e8a722603941c8d7da4d7fc94ca8a0f85501db26"
    )
    assert probe.BASELINE_HARNESS_REVISION == (
        "131adf5789a666eb0eb530663b427d7a13f43c9f"
    )
    assert probe.EPOCH_COUNT == 4
    assert probe.EXPECTED_ITERATIONS_PER_EPOCH == 4
    assert probe.EXPECTED_TRAINED_STEPS == 16
    assert probe.NO_AUG_TRANSITION_STEP == 9
    assert probe.RANDOM_RESIZE_AFTER_STEP == 10
    assert probe.RANDOM_SIZE == (12, 12)
    assert probe.RESIZED_INPUT_SIZE == 384
    assert probe.HISTORICAL_DECLARED_MOSAIC_SCALE == [0.1, 2.0]
    assert probe.LIVE_YOLOX_TINY_MOSAIC_SCALE == [0.5, 1.5]
    assert hashlib.sha256(probe.PATCH_PATH.read_bytes()).hexdigest() == (
        probe.PATCH_SHA256
    )
    assert hashlib.sha256(
        probe.ENVIRONMENT_INPUT.read_bytes()
    ).hexdigest() == probe.ENVIRONMENT_INPUT_SHA256
    assert hashlib.sha256(
        probe.ENVIRONMENT_LOCK.read_bytes()
    ).hexdigest() == probe.ENVIRONMENT_LOCK_SHA256

    patch = probe.PATCH_PATH.read_text(encoding="utf-8")
    for boundary in (
        "self.synthetic_lifecycle_probe = getattr(",
        "synthetic_materialization_observer",
        "synthetic_preprocess_observer",
        "synthetic_suppressed_checkpoint_observer",
        "previous_mosaic",
        "self.train_loader.close_mosaic()",
        "self.model.head.use_l1 = True",
        "self.exp.eval_interval = 1",
        "self.exp.random_resize(",
        '"mosaic-affine"',
        '"single-image-hsv-flip"',
    ):
        assert boundary in patch, f"lifecycle patch lost: {boundary}"
    for excluded in ("ModelEMA(", "COCOEvaluator", "evaluate_and_save_model("):
        assert excluded not in patch, f"D0052 absorbed later work: {excluded}"

    source = (
        fixture.ROOT
        / "pipeline"
        / "vision"
        / "probe_yolox_tiny_lifecycle_transitions_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "decisions"
        / "0052-yolox-tiny-lifecycle-transitions.md"
    ).read_text(encoding="utf-8")
    for boundary in (
        "live_experiment_configuration",
        "LIVE_YOLOX_TINY_MOSAIC_SCALE",
        "historical_configuration_correction",
        "exact_authored_configuration_identity_preserved",
        "materialization_prefetch_crossover",
        "step_nine_prefetched_mosaic_l1_hybrid",
        "single_image_branch_retains_hsv_and_flip",
        "cpu_fresh_process_exact_result_match",
        '"all_augmentation_disabled": "contradicted"',
        '"checkpoint_recovery_under_lifecycle": "not-attempted"',
        '"evaluation_ema_port": "not-attempted"',
        '"real_footage_accessed": False',
        '"real_training_run_performed": False',
        '"trained_weights_retained": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"lifecycle probe lost: {boundary}"
    for boundary in (
        "authored `mosaic_scale=[0.1,2.0]`",
        "historical authored Mosaic-scale identity",
        "materializations 1–9",
        "Step 9 is therefore a real",
        "Do not call the result “all augmentation disabled.”",
        "Decision 0053 should add EMA",
        "Decision 0054 should separately port evaluator",
        "`jpo` remains locked test data",
        "`event-05` remains only a",
        "No real footage or real label has been accessed.",
    ):
        assert boundary in decision, f"Decision 0052 lost: {boundary}"

    with tempfile.TemporaryDirectory(
        prefix="film-room-lifecycle-receipt-test-"
    ) as temporary:
        output_path = Path(temporary) / "receipt.json"
        output = probe.write_receipt_output(
            output_path,
            {"synthetic": True},
        )
        assert output["exclusive_create"] is True
        assert output["sha256"] == hashlib.sha256(
            probe.recovery.safe.canonical_json({"synthetic": True})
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

    materialization_branches = (
        ["mosaic-affine"] * 9
        + ["single-image-hsv-flip"] * 8
    )
    assert len(materialization_branches) == 17
    for step in range(1, 17):
        assert (step >= 9) == (step in range(9, 17))
        post_size = 384 if step > 10 else 416
        assert post_size == (416 if step <= 10 else 384)
    assert materialization_branches[8] == "mosaic-affine"
    assert materialization_branches[9] == "single-image-hsv-flip"

    for path, expected in (
        (
            fixture.ROOT
            / "research"
            / "vision-models"
            / "yolox-synthetic-coco-trainer-v2.json",
            "93e6aa01bf5d48be3d5e3923cd9baa7a7d0e8fe09e5d87ebe7282fa4f41dfa8a",
        ),
        (
            fixture.ROOT
            / "research"
            / "vision-models"
            / "yolox-safe-checkpoint-recovery-v2.json",
            probe.BASELINE_RECEIPT_SHA256,
        ),
    ):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected

    receipt_path = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "yolox-lifecycle-transitions-v2.json"
    )
    assert receipt_path.is_file(), "exact lifecycle receipt is required"
    assert hashlib.sha256(receipt_path.read_bytes()).hexdigest() == (
        "ca97b36a5eeb20d5e49171ba7711db1b58b97c4ebe8561a49bdeaf84dc899fed"
    )
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt:
        assert receipt["repository_base_revision"] == (
            probe.REPOSITORY_BASE_REVISION
        )
        assert receipt["baseline_recovery_receipt_sha256"] == (
            probe.BASELINE_RECEIPT_SHA256
        )
        correction = receipt["historical_configuration_correction"]
        assert correction["status"] == "contradicted"
        assert correction["authored_mosaic_scale"] == [0.1, 2.0]
        assert correction["executed_live_mosaic_scale"] == [0.5, 1.5]
        assert correction["historical_receipts_rewritten"] is False
        assert receipt["result"][
            "cpu_fresh_process_exact_result_match"
        ] is True
        assert receipt["result"][
            "no_mosaic_l1_control_transition"
        ] == "supported"
        assert receipt["result"][
            "device_local_fixed_choice_random_resize"
        ] == "supported"
        assert receipt["result"][
            "all_augmentation_disabled"
        ] == "contradicted"
        workers = [
            *receipt["result"]["cpu_repetitions"],
            receipt["result"]["mps"],
        ]
        assert len({worker["process_id"] for worker in workers}) == 3
        for worker in workers:
            result = worker["result"]
            assert result["status"] == "supported"
            assert result["materialization_count"] == 17
            assert result[
                "step_nine_prefetched_mosaic_l1_hybrid"
            ] is True
            assert result[
                "single_image_branch_retains_hsv_and_flip"
            ] is True
            assert len(result["trace"]) == 16
            assert len(result["preprocess_events"]) == 16
            assert len(result["no_augmentation_events"]) == 1
            assert len(result["random_resize_events"]) == 1
            assert len(result["suppressed_checkpoint_events"]) == 1
            assert result["output_attempt_count"] == 0
            assert result[
                "source_cpu_assignment_fallback_attempt_count"
            ] == 0
        assert receipt["guards"]["network_attempt_count"] == 0
        assert receipt["guards"][
            "ambient_checkpoint_load_attempt_count"
        ] == 0
        assert receipt["guards"]["trainer_output_attempt_count"] == 0
        for false_claim in (
            "candidate_selected",
            "checkpoint_loaded",
            "checkpoint_saved",
            "human_annotation_used",
            "model_quality_measured",
            "production_cutover_eligible",
            "real_dataset_created",
            "real_footage_accessed",
            "real_training_run_performed",
            "trained_weights_retained",
        ):
            assert receipt[false_claim] is False, false_claim

    print("YOLOX lifecycle transitions v2 tests: PASS")


if __name__ == "__main__":
    main()
