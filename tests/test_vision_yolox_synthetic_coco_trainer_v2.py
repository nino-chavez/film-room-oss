#!/usr/bin/env python3
"""Boundary tests for the production-like synthetic COCO Trainer smoke."""

from __future__ import annotations

import hashlib
import json
import sys

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_synthetic_coco_trainer_v2 as probe  # noqa: E402


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "f2c057f941ba325cac8a829f48076fec14397fdd"
    )
    assert probe.BASELINE_RECEIPT_SHA256 == (
        "540812cbef48d00525b75b2ac277bcfe4c652c63a4b7fd28581147fc467a255e"
    )
    assert probe.IMAGE_COUNT == 4
    assert probe.EPOCH_COUNT == 2
    assert probe.EXPECTED_ITERATIONS_PER_EPOCH == 4
    assert probe.EXPECTED_TRAINED_STEPS == 8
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
        "self.synthetic_coco_probe = getattr(",
        '"synthetic_coco_probe"',
        "self.probe_mode = self.synthetic_probe or self.synthetic_coco_probe",
        "probe mode forbids checkpoints, cache, occupy",
        "synthetic_batch_observer",
        "synthetic_post_step_observer",
        'self.train_name = "train2017"',
        "name=self.train_name",
        "self.data_loader_pin_memory",
        '"YOLOX_SYNTHETIC_COCO_TRAINER_PROBE"',
        "Trainer probe forbids CPU assignment fallback",
    ):
        assert boundary in patch, f"COCO Trainer patch lost: {boundary}"

    source = (
        fixture.ROOT
        / "pipeline"
        / "vision"
        / "probe_yolox_tiny_synthetic_coco_trainer_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "docs"
        / "provenance"
        / "archive"
        / "vision-program-2026-07-25"
        / "decisions"
        / "0056-yolox-tiny-synthetic-coco-trainer-smoke.md"
    ).read_text(encoding="utf-8")
    for boundary in (
        'experiment.train_name = "images/train"',
        'experiment.train_ann = "instances_train.json"',
        "experiment.data_num_workers = 0",
        "experiment.data_loader_pin_memory = False",
        "synthetic_coco_probe=True",
        "synthetic_probe=False",
        "trainer = experiment.get_trainer(arguments)",
        "trainer.train()",
        "write_guards.install()",
        "runtime_guards.install()",
        "random.seed(MODEL_SEED)",
        "np.random.seed(MODEL_SEED)",
        "torch.manual_seed(MODEL_SEED)",
        "cpu_stable_trace_and_final_digest_match",
        '"synthetic_coco_fixture_created": True',
        '"real_dataset_created": False',
        '"synthetic_training_smoke_performed": True',
        '"real_training_run_performed": False',
        '"trained_weights_retained": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"COCO Trainer probe lost: {boundary}"
    assert "get_data_loader =" not in source
    assert "SyntheticLoader" not in source
    for boundary in (
        "exactly four generated, non-photographic PNGs",
        "Do not monkeypatch, replace, or wrap `get_data_loader`",
        "Checkpoint save/resume is Decision 0057",
        "`jpo` remains the",
        "`event-05` remains only a",
        "one more genuinely independent training event",
    ):
        assert boundary in decision, f"Decision 0056 lost: {boundary}"

    receipt_path = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "yolox-synthetic-coco-trainer-v2.json"
    )
    assert receipt_path.is_file(), "exact COCO Trainer receipt is required"
    assert hashlib.sha256(receipt_path.read_bytes()).hexdigest() == (
        "93e6aa01bf5d48be3d5e3923cd9baa7a7d0e8fe09e5d87ebe7282fa4f41dfa8a"
    )
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        assert receipt["repository_base_revision"] == (
            probe.REPOSITORY_BASE_REVISION
        )
        assert receipt["baseline_trainer_receipt_sha256"] == (
            probe.BASELINE_RECEIPT_SHA256
        )
        assert receipt["fixture"]["image_count"] == probe.IMAGE_COUNT
        assert receipt["fixture"]["coco_category_ids"] == [1, 2]
        assert receipt["result"][
            "cpu_stable_trace_and_final_digest_match"
        ] is True
        assert receipt["result"][
            "synthetic_coco_loader_boundary"
        ] == "supported"
        assert receipt["result"][
            "multi_iteration_two_epoch_trainer_boundary"
        ] == "supported"
        for result in [
            *receipt["result"]["cpu_repetitions"],
            receipt["result"]["mps"],
        ]:
            assert result["status"] == "supported"
            assert result["epoch_count"] == probe.EPOCH_COUNT
            assert result["iterations_per_epoch"] == (
                probe.EXPECTED_ITERATIONS_PER_EPOCH
            )
            assert result["trained_step_count"] == (
                probe.EXPECTED_TRAINED_STEPS
            )
            assert result["observed_internal_class_ids"] == [0, 1]
            assert result["all_steps_updated_parameters"] is True
            assert result["all_losses_and_gradients_finite"] is True
            assert len(result["trace"]) == probe.EXPECTED_TRAINED_STEPS
            assert result["output_attempt_count"] == 0
            assert result[
                "source_cpu_assignment_fallback_attempt_count"
            ] == 0
        assert receipt["guards"]["network_attempt_count"] == 0
        assert receipt["guards"]["checkpoint_load_attempt_count"] == 0
        assert receipt["guards"]["trainer_output_attempt_count"] == 0
        assert receipt["guards"][
            "source_cpu_assignment_fallback_attempt_count"
        ] == 0
        assert receipt["synthetic_coco_fixture_created"] is True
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

    print("YOLOX synthetic COCO Trainer v2 tests: PASS")


if __name__ == "__main__":
    main()
