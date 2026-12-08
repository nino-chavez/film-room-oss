#!/usr/bin/env python3
"""Boundary tests for the YOLOX single-device Trainer loop probe."""

from __future__ import annotations

import json
import hashlib
import io
import os
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_mps_trainer_loop_v2 as probe  # noqa: E402


class FakeTorch:
    def __init__(self) -> None:
        self.save = lambda *args, **kwargs: None
        self.serialization = type(
            "FakeSerialization",
            (),
            {"save": staticmethod(lambda *args, **kwargs: None)},
        )()


def expect_guard_violation(callable_, message: str) -> None:
    try:
        callable_()
    except probe.ProbeGuardViolation as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(
            f"expected ProbeGuardViolation containing {message!r}"
        )


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "7af71e45cba64bd48598246d3b689723e637c5b7"
    )
    assert len(probe.PATCH_SHA256) == 64
    assert len(probe.BASELINE_RECEIPT_SHA256) == 64
    assert len(probe.PORT_TARGETS) == 5
    assert [target["path"] for target in probe.PORT_TARGETS] == [
        "yolox/core/trainer.py",
        "yolox/data/__init__.py",
        "yolox/data/data_prefetcher.py",
        "yolox/exp/yolox_base.py",
        "yolox/models/yolo_head.py",
    ]
    assert hashlib.sha256(probe.PATCH_PATH.read_bytes()).hexdigest() == (
        probe.PATCH_SHA256
    )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        original_open = open
        original_io_open = io.open
        torch = FakeTorch()
        original_torch_save = torch.save
        guards = probe.WriteGuards(torch)
        guards.install()
        try:
            assert original_open(__file__, "r").read(1)
            expect_guard_violation(
                lambda: open(root / "blocked.txt", "w"),
                "file output is forbidden",
            )
            expect_guard_violation(
                lambda: (root / "blocked-path.txt").write_text("blocked"),
                "file output is forbidden",
            )
            expect_guard_violation(
                lambda: io.open(root / "blocked-io.txt", "w"),
                "file output is forbidden",
            )
            expect_guard_violation(
                lambda: os.open(
                    root / "blocked-os.txt",
                    os.O_WRONLY | os.O_CREAT,
                ),
                "file output is forbidden",
            )
            expect_guard_violation(
                lambda: os.makedirs(root / "blocked-directory"),
                "file output is forbidden",
            )
            expect_guard_violation(
                lambda: torch.save({}, root / "blocked.pt"),
                "file output is forbidden",
            )
        finally:
            guards.restore()
        assert open is original_open
        assert io.open is original_io_open
        assert torch.save is original_torch_save
        assert len(guards.attempts) == 6

    patch = probe.PATCH_PATH.read_text(encoding="utf-8")
    for boundary in (
        'self.synthetic_probe = getattr(args, "synthetic_probe", False)',
        "synthetic_probe does not authorize AMP",
        "synthetic_probe requires a step observer",
        "synthetic_probe requires one local process",
        'if not self.synthetic_probe:\n+            logger.info("exp value:',
        'os.environ.get("YOLOX_SYNTHETIC_TRAINER_PROBE") == "1"',
        "DataPrefetcher(self.train_loader, self.device)",
        "from torch.utils.tensorboard import SummaryWriter",
        "torch.LongTensor(2).to(device)",
        'if outputs.device.type == "cuda":',
        "torch.amp.autocast(cls_preds_.device.type, enabled=False)",
        "synthetic Trainer probe forbids CPU assignment fallback",
    ):
        assert boundary in patch, f"Trainer patch boundary lost: {boundary}"

    source = (
        fixture.ROOT
        / "pipeline"
        / "vision"
        / "probe_yolox_tiny_mps_trainer_loop_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "docs"
        / "provenance"
        / "archive"
        / "vision-program-2026-07-25"
        / "decisions"
        / "0055-yolox-tiny-mps-single-device-trainer-loop.md"
    ).read_text(encoding="utf-8")
    for boundary in (
        "grid_port.require_fresh_runtime_modules()",
        "boundary.verify_audited_source(source_root, candidate)",
        "grid_port.apply_exact_port(source_root)",
        "assignment_port.apply_exact_assignment_loss_port(source_root)",
        "apply_exact_trainer_port(source_root)",
        "trainer = experiment.get_trainer(arguments)",
        "synthetic_step_observer=observe_step",
        "trainer.train()",
        "write_guards.install()",
        "raise ProbeGuardViolation(",
        "runtime_guards.install()",
        'os.environ["YOLOX_SYNTHETIC_TRAINER_PROBE"] = "1"',
        "grid_port.stable_cpu_result(cpu_result)",
        "backward.capture_mps_result(",
        '"production_trainer_port": "open"',
        '"amp_training_port": "not-attempted"',
        '"distributed_training_port": "not-attempted"',
        '"real_footage_accessed": False',
        '"trained_weights_retained": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"Trainer probe boundary lost: {boundary}"
    for boundary in (
        "real\nsingle-process `Trainer.train()`",
        "reject AMP, distributed execution",
        "Block and count file/directory/checkpoint writes",
        "no private footage",
        "does not validate a useful training run",
        "explicitly\nauthorize footage and label use",
    ):
        assert boundary in decision, f"Decision 0055 boundary lost: {boundary}"

    receipt_path = (
        fixture.ROOT
        / "research"
        / "vision-models"
        / "yolox-mps-trainer-loop-v2.json"
    )
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        assert receipt["ports"][
            "single_device_trainer_patch_sha256"
        ] == probe.PATCH_SHA256
        assert receipt["assignment_loss_receipt_sha256"] == (
            probe.BASELINE_RECEIPT_SHA256
        )
        assert receipt["result"][
            "stable_cpu_oracle_fields_match_assignment_loss_receipt"
        ] is True
        assert receipt["result"][
            "mps_single_device_trainer_loop_boundary"
        ] == "supported"
        for device in ("cpu", "mps"):
            result = receipt["result"][device]
            assert result["status"] == "supported"
            assert result["trainer_entry_point"] == (
                "yolox.core.Trainer.train"
            )
            assert result["epoch_count"] == 1
            assert result["iteration_count"] == 1
            assert result["finite_losses_and_gradients"] is True
            assert result["parameter_update_observed"] is True
            assert result["optimizer_step_call_count"] == 1
            assert result["optimizer_step_learning_rates"] == [
                probe.backward.LEARNING_RATE,
            ] * probe.backward.EXPECTED_OPTIMIZER_GROUPS
            assert result["output_attempt_count"] == 0
            assert result["output_path_created"] is False
            assert result[
                "source_cpu_assignment_fallback_attempt_count"
            ] == 0
        assert receipt["guards"]["network_attempt_count"] == 0
        assert receipt["guards"]["checkpoint_load_attempt_count"] == 0
        assert receipt["guards"]["trainer_output_attempt_count"] == 0
        assert receipt["guards"][
            "source_cpu_assignment_fallback_attempt_count"
        ] == 0
        for false_claim in (
            "candidate_selected",
            "checkpoint_loaded",
            "dataset_created",
            "human_annotation_used",
            "model_quality_measured",
            "production_cutover_eligible",
            "real_footage_accessed",
            "real_training_run_performed",
            "trained_weights_retained",
        ):
            assert receipt[false_claim] is False, false_claim

    print("Film Room YOLOX MPS Trainer loop boundary: PASS")


if __name__ == "__main__":
    main()
