#!/usr/bin/env python3
"""Boundary tests for the YOLOX-Tiny local-backward probe."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_local_backward_v2 as probe  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


class FakeTensor:
    def __init__(self, value: float) -> None:
        self.value = value

    def detach(self):
        return self

    def cpu(self):
        return self

    def item(self) -> float:
        return self.value


def main() -> None:
    assert probe.SOURCE_REVISION == (
        "6ddff4824372906469a7fae2dc3206c7aa4bbaee"
    )
    assert probe.REPOSITORY_BASE_REVISION == (
        "46943a5027f9df6576cf2b4c8eb2dbce845b0345"
    )
    assert probe.MODEL_SEED == 1103
    assert probe.PIXEL_SEED == 8201
    assert probe.INPUT_SIZE == 416
    assert probe.NUM_CLASSES == 2
    assert probe.BATCH_SIZE == 1
    assert probe.LEARNING_RATE == 0.01 / 64.0
    assert probe.EXPECTED_OPTIMIZER_GROUPS == 3
    assert probe.CPU_REPETITIONS == 2
    assert len(probe.SYNTHETIC_TARGETS) == 2
    assert {target[0] for target in probe.SYNTHETIC_TARGETS} == {0.0, 1.0}

    assert probe.require_finite_scalar(FakeTensor(1.25), "loss") == 1.25
    assert probe.require_finite_scalar(0.5, "num_fg") == 0.5
    expect_error(
        lambda: probe.require_finite_scalar(FakeTensor(float("nan")), "loss"),
        "is not finite",
    )
    assert probe.normalized_error(RuntimeError("one\n two")) == "one two"
    with mock.patch.dict(
        os.environ,
        {"PYTORCH_ENABLE_MPS_FALLBACK": "1"},
        clear=False,
    ):
        expect_error(
            probe.require_mps_fallback_disabled,
            "forbids MPS CPU fallback",
        )
    with mock.patch.dict(os.environ, {}, clear=True):
        probe.require_mps_fallback_disabled()
        assert os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] == "0"

    stable = {
        "losses": {"total_loss": 1.0},
        "gradient_parameter_count": 2,
        "nonzero_gradient_parameter_count": 2,
        "gradient_l2_norm": 3.0,
        "initial_parameter_sha256": "a" * 64,
        "pre_step_parameter_sha256": "b" * 64,
        "post_step_parameter_sha256": "c" * 64,
        "parameter_update_observed": True,
    }
    probe.require_cpu_reproducibility([stable, dict(stable)])
    changed = dict(stable)
    changed["post_step_parameter_sha256"] = "d" * 64
    expect_error(
        lambda: probe.require_cpu_reproducibility([stable, changed]),
        "not byte reproducible",
    )
    contradiction = probe.capture_mps_result(
        lambda: (_ for _ in ()).throw(
            ValueError("non-finite MPS gradient")
        )
    )
    assert contradiction == {
        "status": "contradicted",
        "error_type": "ValueError",
        "error": "non-finite MPS gradient",
    }

    fake_model = SimpleNamespace(
        named_parameters=lambda: [
            (
                "weight",
                SimpleNamespace(
                    detach=lambda: SimpleNamespace(
                        cpu=lambda: SimpleNamespace(
                            contiguous=lambda: SimpleNamespace(
                                dtype="torch.float32",
                                shape=(1,),
                                numpy=lambda: SimpleNamespace(
                                    tobytes=lambda: b"\x00\x00\x80?"
                                ),
                            )
                        )
                    )
                ),
            )
        ]
    )
    first = probe.parameter_digest(fake_model)
    second = probe.parameter_digest(fake_model)
    assert first == second
    assert len(first) == 64
    assert first == hashlib.sha256(
        (
            len(
                b'{"dtype":"torch.float32","name":"weight","shape":[1]}'
            ).to_bytes(8, "big")
            + b'{"dtype":"torch.float32","name":"weight","shape":[1]}'
            + (4).to_bytes(8, "big")
            + b"\x00\x00\x80?"
        )
    ).hexdigest()

    source = (
        fixture.ROOT
        / "pipeline"
        / "vision"
        / "probe_yolox_tiny_local_backward_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "docs"
        / "provenance"
        / "archive"
        / "vision-program-2026-07-25"
        / "decisions"
        / "0052-yolox-tiny-local-backward-feasibility.md"
    ).read_text(encoding="utf-8")
    receipt = json.loads(
        (
            fixture.ROOT
            / "research"
            / "vision-models"
            / "yolox-local-backward-feasibility-v2.json"
        ).read_text(encoding="utf-8")
    )
    for boundary in (
        "boundary.require_exact_locked_environment()",
        "boundary.require_tracked_boundaries()",
        "boundary.extract_exact_source(",
        "boundary.verify_audited_source(",
        "guards.install()",
        "require_mps_fallback_disabled()",
        "forbids MPS CPU fallback",
        "torch.use_deterministic_algorithms(True)",
        "torch.use_deterministic_algorithms(False)",
        "experiment.num_classes = NUM_CLASSES",
        "experiment.warmup_epochs = 0",
        "experiment.get_optimizer(BATCH_SIZE)",
        "total_loss.backward()",
        "optimizer.step()",
        "require_cpu_reproducibility(cpu_results)",
        "capture_mps_result(",
        '"upstream_trainer_invoked": False',
        '"real_footage_accessed": False',
        '"trained_weights_retained": False',
        '"model_quality_measured": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"local-backward boundary lost: {boundary}"
    for boundary in (
        "synthetic optimizer step",
        "does not port the upstream Trainer",
        "does not authorize private footage",
        "measure detector quality,",
        "CPU and MPS",
        "CPU fallback",
        "no retained weights",
    ):
        assert boundary in decision, f"decision boundary lost: {boundary}"

    assert receipt["harness_revision"] == (
        "295cc2360b4f93512cf953d5e1d972b4185da627"
    )
    assert receipt["source_revision"] == probe.SOURCE_REVISION
    assert receipt["environment"]["locked_distribution_count"] == 25
    assert receipt["environment"][
        "pytorch_mps_cpu_fallback_disabled_before_torch_import"
    ] is True
    assert receipt["result"]["cpu_local_backward_boundary"] == "supported"
    assert receipt["result"]["cpu"][
        "byte_reproducible_across_repetitions"
    ] is True
    cpu = receipt["result"]["cpu"]["repetitions"]
    assert len(cpu) == 2
    for field in (
        "losses",
        "gradient_l2_norm",
        "gradient_parameter_count",
        "nonzero_gradient_parameter_count",
        "initial_parameter_sha256",
        "pre_step_parameter_sha256",
        "post_step_parameter_sha256",
    ):
        assert cpu[0][field] == cpu[1][field]
    assert cpu[0]["parameter_update_observed"] is True
    assert (
        cpu[0]["pre_step_parameter_sha256"]
        != cpu[0]["post_step_parameter_sha256"]
    )
    assert receipt["result"]["mps"] == {
        "error": "invalid type: 'torch.mps.FloatTensor'",
        "error_type": "ValueError",
        "status": "contradicted",
    }
    assert receipt["result"]["full_upstream_trainer_port"] == "not-attempted"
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

    with (
        mock.patch.object(probe.subprocess, "run") as run,
    ):
        run.side_effect = [
            SimpleNamespace(stdout="a" * 40 + "\n"),
            SimpleNamespace(stdout=" M tracked-file\n"),
        ]
        expect_error(
            probe.require_clean_harness_revision,
            "requires a clean exact revision",
        )

    print("Film Room YOLOX-Tiny local-backward boundary test: PASS")


if __name__ == "__main__":
    main()
