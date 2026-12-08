#!/usr/bin/env python3
"""Boundary tests for exact YOLOX EMA execution and recovery."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_ema_recovery_v2 as probe  # noqa: E402


class FakeDType:
    is_floating_point = False

    def __eq__(self, other) -> bool:
        return isinstance(other, FakeDType)


class FakeTensor:
    def __init__(self, shape=(1,)) -> None:
        self.shape = shape
        self.dtype = FakeDType()


class FakeFinite:
    def all(self) -> bool:
        return True


class FakeTorch:
    Tensor = FakeTensor

    @staticmethod
    def isfinite(_value) -> FakeFinite:
        return FakeFinite()


class FakeShadow:
    def __init__(self) -> None:
        self.loaded = None

    def load_state_dict(self, state, strict):
        assert strict is True
        self.loaded = state
        return SimpleNamespace(missing_keys=[], unexpected_keys=[])


def expect_value_error(callable_) -> None:
    try:
        callable_()
    except ValueError:
        return
    raise AssertionError("invalid EMA record was accepted")


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "b57cb43028da4de21a92985e907d87d8a80d2e91"
    )
    assert probe.BASELINE_RECEIPT_SHA256 == (
        "ca97b36a5eeb20d5e49171ba7711db1b58b97c4ebe8561a49bdeaf84dc899fed"
    )
    assert probe.BASELINE_HARNESS_REVISION == (
        "db689b28a497491d1761c856405566763dbf7759"
    )
    assert probe.SAFE_RECOVERY_RECEIPT_SHA256 == (
        "53c30f5a85dc8fc76066fa83e8a722603941c8d7da4d7fc94ca8a0f85501db26"
    )
    assert probe.SAFE_RECOVERY_HARNESS_REVISION == (
        "131adf5789a666eb0eb530663b427d7a13f43c9f"
    )
    assert probe.CHECKPOINT_AFTER_STEPS == 4
    assert probe.CHECKPOINT_START_EPOCH == 1
    assert probe.CHECKPOINT_SAMPLER_CURSOR == 5
    assert probe.EMA_DECAY == 0.9998
    assert probe.EMA_CHECKPOINT_UPDATES == 4
    assert probe.EMA_FINAL_UPDATES == 8
    assert probe.TRAINER_STATE_FORMAT == (
        "film-room-yolox-ema-recovery-state-v1"
    )
    assert probe.EMA_STATE_FORMAT == (
        "film-room-yolox-model-ema-state-v1"
    )
    assert hashlib.sha256(probe.PATCH_PATH.read_bytes()).hexdigest() == (
        probe.PATCH_SHA256
    )
    assert hashlib.sha256(
        probe.EMA_PATCH_PATH.read_bytes()
    ).hexdigest() == probe.EMA_PATCH_SHA256

    ema_patch = probe.EMA_PATCH_PATH.read_text(encoding="utf-8")
    for boundary in (
        "synthetic_ema_checkpoint_probe",
        "EMA checkpoint probe requires EMA observers",
        "EMA checkpoint probe must be isolated",
        "synthetic_pre_ema_observer",
        "self.ema_model.update(self.model)",
        "synthetic_post_ema_observer",
        "synthetic_safe_restore",
        "synthetic_epoch_observer",
    ):
        assert boundary in ema_patch, f"EMA patch lost: {boundary}"
    for excluded in (
        "yolox/utils/ema.py",
        "COCOEvaluator",
        "evaluate_and_save_model(",
    ):
        assert excluded not in ema_patch, f"EMA scope expanded: {excluded}"

    source = (
        fixture.VISION_DIR
        / "probe_yolox_tiny_ema_recovery_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "decisions"
        / "0053-yolox-tiny-ema-recovery.md"
    ).read_text(encoding="utf-8")
    for boundary in (
        "validate_ema_record",
        "restore_ema_record",
        "EMA_SOURCE_SHA256",
        "live_experiment_configuration",
        "LIVE_YOLOX_TINY_MOSAIC_SCALE",
        "ema_updates_before_step",
        "parameter_equation_exact",
        "floating_buffer_equation_exact",
        "integer_buffer_unchanged",
        "integer_buffer_differs_from_live",
        "selected_storage_not_aliased",
        "checkpoint_ema_state_matches_loaded_exactly",
        "final_ema_state_matches_uninterrupted_exactly",
        '"synthetic_ema_state_saved": True',
        '"synthetic_ema_state_loaded": True',
        '"evaluation_port": "not-attempted"',
        '"real_training_run_performed": False',
        '"trained_weights_retained": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"EMA recovery probe lost: {boundary}"
    assert "torch.load(" not in source
    assert "torch.save(" not in source
    for boundary in (
        "one attributable variable",
        "`mosaic_scale=(0.5,1.5)`",
        "complete EMA model",
        "including buffers",
        "update count",
        "Restore the working model and optimizer",
        "restore RNG last",
        "Decision 0054 should separately port evaluator",
        "`jpo` remains locked test data",
        "`event-05` remains only a",
        "No real footage or real label has been accessed.",
    ):
        assert boundary in decision, f"Decision 0053 lost: {boundary}"

    with tempfile.TemporaryDirectory(
        prefix="film-room-ema-receipt-test-"
    ) as temporary:
        output_path = Path(temporary) / "receipt.json"
        output = probe.write_receipt_output(
            output_path,
            {"synthetic": True},
        )
        assert output["exclusive_create"] is True
        assert output["sha256"] == hashlib.sha256(
            probe.safe.canonical_json({"synthetic": True})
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

    reference = {"weight": FakeTensor()}
    valid = {
        "format": probe.EMA_STATE_FORMAT,
        "model": {"weight": FakeTensor()},
        "updates": 37,
    }
    probe.validate_ema_record(FakeTorch, valid, reference, 37)
    for invalid in (
        {**valid, "updates": True},
        {**valid, "updates": -1},
        {**valid, "updates": 36},
        {**valid, "format": "wrong"},
        {**valid, "extra": None},
        {**valid, "model": {}},
    ):
        expect_value_error(
            lambda invalid=invalid: probe.validate_ema_record(
                FakeTorch,
                invalid,
                reference,
                37,
            )
        )
    placeholder = SimpleNamespace(ema=FakeShadow(), updates=999)
    probe.restore_ema_record(placeholder, valid)
    assert placeholder.updates == 37
    assert placeholder.ema.loaded == valid["model"]
    for invalid in (
        {**valid, "updates": True},
        {**valid, "updates": -1},
        {**valid, "format": "wrong"},
        {**valid, "extra": None},
    ):
        expect_value_error(
            lambda invalid=invalid: probe.restore_ema_record(
                placeholder,
                invalid,
            )
        )

    for path, expected in (
        (
            probe.BASELINE_RECEIPT,
            probe.BASELINE_RECEIPT_SHA256,
        ),
        (
            probe.SAFE_RECOVERY_RECEIPT,
            probe.SAFE_RECOVERY_RECEIPT_SHA256,
        ),
    ):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected

    receipt_path = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "yolox-ema-recovery-v2.json"
    )
    assert receipt_path.is_file(), "exact EMA recovery receipt is required"
    assert hashlib.sha256(receipt_path.read_bytes()).hexdigest() == (
        "058b4b4762712db3cbf522e98977eeb78c7546e832c363efd60bad167fa823f4"
    )
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        assert receipt["repository_base_revision"] == (
            probe.REPOSITORY_BASE_REVISION
        )
        assert receipt["baseline_lifecycle_receipt_sha256"] == (
            probe.BASELINE_RECEIPT_SHA256
        )
        assert receipt["safe_recovery_receipt_sha256"] == (
            probe.SAFE_RECOVERY_RECEIPT_SHA256
        )
        assert receipt["configuration"]["mosaic_scale"] == [0.5, 1.5]
        assert receipt["configuration"]["ema"] is True
        assert receipt["result"][
            "cpu_safe_ema_epoch_boundary_resume"
        ] == "supported"
        assert receipt["result"][
            "mps_safe_ema_epoch_boundary_resume"
        ] == "supported"
        for trial in (
            receipt["result"]["cpu"],
            receipt["result"]["mps"],
        ):
            comparison = trial["comparison"]
            assert comparison["status"] == "supported"
            assert comparison[
                "all_phases_used_distinct_processes"
            ] is True
            assert comparison[
                "concatenated_trace_matches_uninterrupted_exactly"
            ] is True
            assert comparison[
                "concatenated_ema_events_match_uninterrupted_exactly"
            ] is True
            assert comparison[
                "checkpoint_ema_state_matches_loaded_exactly"
            ] is True
            assert comparison[
                "final_ema_state_matches_uninterrupted_exactly"
            ] is True
            for worker_name in (
                "uninterrupted",
                "split_save",
                "split_resume",
            ):
                result = trial[worker_name]["result"]
                assert result["ema_update_equations_exact"] is True
                assert result[
                    "ema_evaluation_mode_and_frozen"
                ] is True
                assert result[
                    "ema_selected_storage_not_aliased"
                ] is True
                assert result[
                    "ema_all_floating_state_finite"
                ] is True
                assert result["ema_buffer_tensor_count"] > 0
                assert result["output_attempt_count"] == 0
        assert all(
            guard["rejected"]
            and guard["safe_checkpoint_error_observed"]
            for guard in receipt["result"]["corruption_guards"]
        )
        assert receipt["synthetic_ema_state_saved"] is True
        assert receipt["synthetic_ema_state_loaded"] is True
        for false_claim in (
            "candidate_selected",
            "checkpoint_retained",
            "human_annotation_used",
            "model_quality_measured",
            "production_cutover_eligible",
            "real_dataset_created",
            "real_footage_accessed",
            "real_training_run_performed",
            "trained_weights_retained",
            "upstream_checkpoint_loaded",
            "upstream_checkpoint_saved",
        ):
            assert receipt[false_claim] is False, false_claim

    print("Film Room YOLOX EMA recovery v2 tests: PASS")


if __name__ == "__main__":
    main()
