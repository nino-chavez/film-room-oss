#!/usr/bin/env python3
"""Boundary tests for the YOLOX safe checkpoint recovery probe."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_safe_checkpoint_recovery_v2 as probe  # noqa: E402


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "55c0a9ec89b29672979d00a5f1fcef9edd11e81f"
    )
    assert probe.BASELINE_RECEIPT_SHA256 == (
        "93e6aa01bf5d48be3d5e3923cd9baa7a7d0e8fe09e5d87ebe7282fa4f41dfa8a"
    )
    assert probe.CHECKPOINT_AFTER_STEPS == 4
    assert probe.CHECKPOINT_START_EPOCH == 1
    assert probe.CHECKPOINT_SAMPLER_CURSOR == 5
    assert hashlib.sha256(probe.SCORE_POLICY.read_bytes()).hexdigest() == (
        probe.SCORE_POLICY_SHA256
    )
    assert hashlib.sha256(probe.PATCH_PATH.read_bytes()).hexdigest() == (
        probe.PATCH_SHA256
    )
    identity = probe.checkpoint_identity(
        "f" * 40,
        {"content_map_sha256": "e" * 64},
        "cpu",
    )
    assert identity["score_policy_sha256"] == probe.SCORE_POLICY_SHA256
    assert identity["fixture_content_map_sha256"] == "e" * 64
    assert identity["progress"] == {
        "completed_steps": 4,
        "start_epoch": 1,
        "next_iteration": 0,
        "sampler_cursor_after_prefetch": 5,
    }

    patch = probe.PATCH_PATH.read_text(encoding="utf-8")
    for boundary in (
        "synthetic_checkpoint_probe",
        "synthetic_epoch_observer",
        "synthetic_safe_restore",
        "synthetic_resume_finalize",
        "prefetched_batch",
        "synthetic_sampler_start",
        "start_index",
    ):
        assert boundary in patch, f"checkpoint recovery patch lost: {boundary}"

    source = (
        fixture.VISION_DIR
        / "probe_yolox_tiny_safe_checkpoint_recovery_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "decisions"
        / "0051-yolox-tiny-safe-checkpoint-recovery.md"
    ).read_text(encoding="utf-8")
    for boundary in (
        "random.setstate",
        "np.random.set_state",
        "torch.set_rng_state",
        "torch.mps.set_rng_state",
        "sampler_cursor",
        "prefetched_batch",
        "expected_learning_rate",
        "score_policy_sha256",
        "resize_state",
        "augmentation_state",
        'trainer.exp.random_size = list(state["resize"]["random_size"])',
        "require_worker_save_rejection",
        "atomic_no_overwrite_publication",
        "write_receipt_output",
        "concatenated_trace_matches_uninterrupted_exactly",
        "checkpoint_full_state_matches_loaded_exactly",
        "final_model_state_matches_uninterrupted_exactly",
        "final_optimizer_state_matches_uninterrupted_exactly",
        "final_rng_state_matches_uninterrupted_exactly",
        "final_training_state_matches_uninterrupted_exactly",
        "all_phases_used_distinct_processes",
        "module_origins_under_locked_prefix",
        'if key not in {"PYTHONHOME", "PYTHONPATH"}',
        '"upstream_checkpoint_loaded": False',
        '"upstream_checkpoint_saved": False',
        '"checkpoint_retained": False',
        '"real_training_run_performed": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"checkpoint recovery probe lost: {boundary}"
    assert "torch.load(" not in source
    assert "torch.save(" not in source
    for boundary in (
        "fresh subprocess",
        "canonical",
        "numeric `.npy`",
        "allow_pickle=False",
        "sampler cursor",
        "prefetched batch",
        "frozen score policy",
        "no-augmentation",
        "publication-race",
        "Arbitrary mid-epoch",
        "Locked-test data remains closed",
        "Windows-safe publication",
    ):
        assert boundary in decision, f"Decision 0051 lost: {boundary}"

    with tempfile.TemporaryDirectory(
        prefix="film-room-checkpoint-receipt-test-"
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

    receipt_path = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "yolox-safe-checkpoint-recovery-v2.json"
    )
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        assert receipt["repository_base_revision"] == (
            probe.REPOSITORY_BASE_REVISION
        )
        assert receipt["baseline_trainer_receipt_sha256"] == (
            probe.BASELINE_RECEIPT_SHA256
        )
        assert receipt["score_policy"]["sha256"] == (
            probe.SCORE_POLICY_SHA256
        )
        assert receipt["configuration"]["random_resize_executed"] is False
        assert receipt["configuration"][
            "no_augmentation_transition_executed"
        ] is False
        assert receipt["safe_checkpoint_format"][
            "atomic_directory_commit"
        ] is True
        assert receipt["safe_checkpoint_format"][
            "no_overwrite_publication"
        ] is True
        assert receipt["result"][
            "cpu_safe_epoch_boundary_resume"
        ] == "supported"
        assert receipt["result"][
            "fresh_process_uninterrupted_split_equivalence"
        ] == "supported"
        cpu = receipt["result"]["cpu"]
        assert cpu["split_save"]["identity"][
            "score_policy_sha256"
        ] == probe.SCORE_POLICY_SHA256
        assert cpu["split_save"]["checkpoint_save"][
            "no_overwrite_publication"
        ] is True
        comparison = cpu["comparison"]
        assert comparison["status"] == "supported"
        assert comparison["all_phases_used_distinct_processes"] is True
        assert comparison[
            "concatenated_trace_matches_uninterrupted_exactly"
        ] is True
        assert comparison[
            "checkpoint_model_state_matches_loaded_exactly"
        ] is True
        assert comparison[
            "checkpoint_optimizer_state_matches_loaded_exactly"
        ] is True
        assert comparison[
            "checkpoint_rng_state_matches_loaded_exactly"
        ] is True
        assert comparison[
            "checkpoint_full_state_matches_loaded_exactly"
        ] is True
        assert comparison[
            "final_model_state_matches_uninterrupted_exactly"
        ] is True
        assert comparison[
            "final_optimizer_state_matches_uninterrupted_exactly"
        ] is True
        assert comparison[
            "final_rng_state_matches_uninterrupted_exactly"
        ] is True
        assert comparison[
            "final_training_state_matches_uninterrupted_exactly"
        ] is True
        assert all(
            guard["rejected"]
            and guard["safe_checkpoint_error_observed"]
            for guard in receipt["result"]["corruption_guards"]
        )
        assert receipt["result"][
            "atomic_no_overwrite_publication"
        ] == "supported"
        assert all(
            guard["rejected"]
            and guard["safe_checkpoint_error_observed"]
            and guard["original_bundle_load_receipt_unchanged"]
            and guard["original_bundle_trace_unchanged"]
            and guard["original_bundle_final_state_unchanged"]
            for guard in receipt["result"]["publication_guards"]
        )
        assert receipt["synthetic_checkpoint_saved"] is True
        assert receipt["synthetic_checkpoint_loaded"] is True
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

    print("Film Room YOLOX safe checkpoint recovery v2 tests: PASS")


if __name__ == "__main__":
    main()
