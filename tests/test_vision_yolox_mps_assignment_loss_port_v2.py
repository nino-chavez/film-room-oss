#!/usr/bin/env python3
"""Boundary tests for YOLOX MPS assignment/loss type ports."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_mps_assignment_loss_port_v2 as probe  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "1a144de9253b4b3e73242142b59ef235dc4637d2"
    )
    assert len(probe.PATCH_SHA256) == 64
    assert len(probe.BASELINE_RECEIPT_SHA256) == 64
    assert len(probe.PORT_TARGETS) == 2

    for target in probe.PORT_TARGETS:
        source = b"prefix " + target["original"] + b" suffix"
        patched = probe.replace_exact_target(source, target)
        assert target["original"] not in patched
        assert patched.count(target["patched"]) == 1
        expect_error(
            lambda target=target: probe.replace_exact_target(
                b"missing",
                target,
            ),
            "requires one exact site",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        boxes = root / "yolox" / "utils" / "boxes.py"
        losses = root / "yolox" / "models" / "losses.py"
        boxes.parent.mkdir(parents=True)
        losses.parent.mkdir(parents=True)
        boxes.write_text(
            ("# filler\n" * 98)
            + "        area_b = torch.prod(bboxes_b[:, 2:], 1)\n"
            "    en = (tl < br).type(tl.type()).prod(dim=2)\n"
            "    area_i = torch.prod(br - tl, 2) * en  # * ((tl < "
            "br).all())\n",
            encoding="utf-8",
        )
        losses.write_text(
            ("# filler\n" * 29)
            + "        en = (tl < br).type(tl.type()).prod(dim=1)\n"
            "        area_i = torch.prod(br - tl, 1) * en\n",
            encoding="utf-8",
        )
        subprocess.run(
            ["git", "apply", "--check", str(probe.PATCH_PATH)],
            cwd=temporary,
            check=True,
        )
        subprocess.run(
            ["git", "apply", str(probe.PATCH_PATH)],
            cwd=temporary,
            check=True,
        )
        assert ".type(tl.type())" not in boxes.read_text(encoding="utf-8")
        assert ".type(tl.type())" not in losses.read_text(encoding="utf-8")

    source = (
        fixture.ROOT
        / "pipeline"
        / "vision"
        / "probe_yolox_tiny_mps_assignment_loss_port_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "docs"
        / "provenance"
        / "archive"
        / "vision-program-2026-07-25"
        / "decisions"
        / "0054-yolox-tiny-mps-assignment-loss-port.md"
    ).read_text(encoding="utf-8")
    receipt = json.loads(
        (
            fixture.ROOT
            / "research"
            / "vision-models"
            / "yolox-mps-assignment-loss-port-v2.json"
        ).read_text(encoding="utf-8")
    )
    for boundary in (
        "grid_port.require_fresh_runtime_modules()",
        "grid_port.apply_exact_port(source_root)",
        "apply_exact_assignment_loss_port(",
        "boundary.verify_audited_source(",
        "grid_port.require_imported_module_under_source(",
        "backward.require_mps_fallback_disabled()",
        "grid_port.stable_cpu_result(cpu_result)",
        "backward.capture_mps_result(",
        '"full_upstream_trainer_port": "not-attempted"',
        '"decoded_mps_inference_port": "not-attempted"',
        '"real_footage_accessed": False',
        '"trained_weights_retained": False',
        '"model_quality_measured": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"assignment/loss boundary lost: {boundary}"
    for boundary in (
        "assignment and IOU-loss type conversions",
        "does not port the upstream Trainer",
        "stable CPU oracle",
        "no private footage",
        "retain no weights",
        "Decoded MPS inference remains untested",
    ):
        assert boundary in decision, f"Decision 0054 boundary lost: {boundary}"

    assert receipt["harness_revision"] == (
        "e14317209c5d512b2a3149b7a7e5de002ff8b323"
    )
    assert receipt["ports"]["assignment_loss_patch_sha256"] == (
        probe.PATCH_SHA256
    )
    assert receipt["one_line_port_receipt_sha256"] == (
        probe.BASELINE_RECEIPT_SHA256
    )
    assert receipt["result"][
        "stable_cpu_oracle_fields_match_one_line_port"
    ] is True
    assert receipt["result"]["cpu"]["status"] == "supported"
    assert receipt["result"]["mps_assignment_loss_port_boundary"] == (
        "supported"
    )
    mps = receipt["result"]["mps"]
    assert mps["status"] == "supported"
    assert mps["device"] == "mps"
    assert mps["finite_losses_and_gradients"] is True
    assert mps["gradient_parameter_count"] == 240
    assert mps["nonzero_gradient_parameter_count"] == 220
    assert mps["parameter_update_observed"] is True
    assert (
        mps["pre_step_parameter_sha256"]
        != mps["post_step_parameter_sha256"]
    )
    assert receipt["environment"][
        "pytorch_mps_cpu_fallback_disabled_before_torch_import"
    ] is True
    assert receipt["result"]["full_upstream_trainer_port"] == "not-attempted"
    assert receipt["result"]["decoded_mps_inference_port"] == "not-attempted"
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

    print("Film Room YOLOX MPS assignment/loss port boundary: PASS")


if __name__ == "__main__":
    main()
