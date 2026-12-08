#!/usr/bin/env python3
"""Boundary tests for the hash-pinned YOLOX MPS model/loss port."""

from __future__ import annotations

import json
import sys
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import probe_yolox_tiny_mps_model_port_v2 as probe  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def main() -> None:
    assert probe.REPOSITORY_BASE_REVISION == (
        "f1e098a821209b1cc6fcf02e4b6c6c884575ba35"
    )
    assert probe.PORT_TARGET == "yolox/models/yolo_head.py"
    assert len(probe.ORIGINAL_SOURCE_SHA256) == 64
    assert len(probe.PATCHED_SOURCE_SHA256) == 64
    assert len(probe.PATCH_SHA256) == 64
    assert len(probe.BASELINE_RECEIPT_SHA256) == 64
    assert probe.ORIGINAL_SOURCE_SHA256 != probe.PATCHED_SOURCE_SHA256
    with mock.patch.dict(sys.modules, {"torch": SimpleNamespace()}):
        expect_error(
            probe.require_fresh_runtime_modules,
            "requires a fresh process",
        )
    with mock.patch.dict(sys.modules, {"yolox.cached": SimpleNamespace()}):
        expect_error(
            probe.require_fresh_runtime_modules,
            "requires a fresh process",
        )
    probe.require_fresh_runtime_modules()

    with tempfile.TemporaryDirectory() as temporary:
        container = Path(temporary)
        root = container / "source"
        module_file = root / "yolox" / "models" / "yolo_head.py"
        module_file.parent.mkdir(parents=True)
        module_file.write_text("# fixture\n", encoding="utf-8")
        with mock.patch.dict(
            sys.modules,
            {
                "fixture_yolo_head": SimpleNamespace(
                    __file__=str(module_file)
                )
            },
        ):
            assert probe.require_imported_module_under_source(
                "fixture_yolo_head",
                root,
            ) == "yolox/models/yolo_head.py"
        outside = container / "outside-yolox-module.py"
        outside.write_text("# outside fixture\n", encoding="utf-8")
        with mock.patch.dict(
            sys.modules,
            {
                "outside_yolo_head": SimpleNamespace(
                    __file__=str(outside)
                )
            },
        ):
            expect_error(
                lambda: probe.require_imported_module_under_source(
                    "outside_yolo_head",
                    root,
                ),
                "outside exact source",
            )

    fixture_source = b"prefix\n" + probe.ORIGINAL_FRAGMENT + b"\nsuffix\n"
    replaced = probe.replace_exact_fragment(fixture_source)
    assert probe.ORIGINAL_FRAGMENT not in replaced
    assert replaced.count(probe.PATCHED_FRAGMENT) == 1
    expect_error(
        lambda: probe.replace_exact_fragment(b"no target"),
        "exactly one original grid conversion",
    )
    expect_error(
        lambda: probe.replace_exact_fragment(
            probe.ORIGINAL_FRAGMENT + b"\n" + probe.ORIGINAL_FRAGMENT
        ),
        "exactly one original grid conversion",
    )
    expect_error(
        lambda: probe.replace_exact_fragment(
            probe.ORIGINAL_FRAGMENT + b"\n" + probe.PATCHED_FRAGMENT
        ),
        "already patched",
    )

    stable = {
        field: field for field in probe.CPU_PARITY_FIELDS
    }
    assert probe.stable_cpu_result(stable) == stable

    source = (
        fixture.ROOT
        / "pipeline"
        / "vision"
        / "probe_yolox_tiny_mps_model_port_v2.py"
    ).read_text(encoding="utf-8")
    decision = (
        fixture.ROOT
        / "docs"
        / "provenance"
        / "archive"
        / "vision-program-2026-07-25"
        / "decisions"
        / "0053-yolox-tiny-mps-model-loss-port.md"
    ).read_text(encoding="utf-8")
    receipt = json.loads(
        (
            fixture.ROOT
            / "research"
            / "vision-models"
            / "yolox-mps-model-port-v2.json"
        ).read_text(encoding="utf-8")
    )
    patch = probe.PATCH_PATH.read_text(encoding="utf-8")
    assert ".type(dtype)" in patch
    assert ".type_as(output)" in patch
    with tempfile.TemporaryDirectory() as temporary:
        target = (
            Path(temporary) / "yolox" / "models" / "yolo_head.py"
        )
        target.parent.mkdir(parents=True)
        target.write_text(
            ("# fixture filler\n" * 219)
            + "        hsize, wsize = output.shape[-2:]\n"
            "        if grid.shape[2:4] != output.shape[2:4]:\n"
            "            yv, xv = meshgrid([torch.arange(hsize), "
            "torch.arange(wsize)])\n"
            "            grid = torch.stack((xv, yv), 2).view(1, 1, "
            "hsize, wsize, 2).type(dtype)\n"
            "            self.grids[k] = grid\n"
            "\n"
            "        output = output.view(batch_size, 1, n_ch, hsize, "
            "wsize)\n",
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
        applied = target.read_text(encoding="utf-8")
        assert ".type(dtype)" not in applied
        assert ".type_as(output)" in applied
    for boundary in (
        "boundary.extract_exact_source(",
        "boundary.verify_audited_source(",
        "apply_exact_port(source_root)",
        "require_fresh_runtime_modules()",
        "require_imported_module_under_source(",
        "backward.require_mps_fallback_disabled()",
        "backward.run_device_step(",
        "stable_cpu_result(cpu_result)",
        "backward.capture_mps_result(",
        '"full_upstream_trainer_port": "not-attempted"',
        '"decoded_mps_inference_port": "not-attempted"',
        '"real_footage_accessed": False',
        '"trained_weights_retained": False',
        '"model_quality_measured": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"MPS model/loss port boundary lost: {boundary}"
    for boundary in (
        "one-line temporary source port",
        "does not port the upstream Trainer",
        "Decoded MPS inference remains untested",
        "no private footage",
        "no retained weights",
        "CPU oracle",
    ):
        assert boundary in decision, f"Decision 0053 boundary lost: {boundary}"

    assert receipt["harness_revision"] == (
        "700f3dae8a73aef2fabdab1c663c047f88fb61fa"
    )
    assert receipt["port"] == {
        "original_sha256": probe.ORIGINAL_SOURCE_SHA256,
        "patch_sha256": probe.PATCH_SHA256,
        "patched_sha256": probe.PATCHED_SOURCE_SHA256,
        "replacement_count": 1,
        "target": probe.PORT_TARGET,
        "temporary_extracted_source_only": True,
    }
    assert receipt["executed_source_modules"] == {
        "yolox": "yolox/__init__.py",
        "yolox.models.yolo_head": "yolox/models/yolo_head.py",
        "yolox_tiny": "exps/default/yolox_tiny.py",
    }
    assert receipt["result"][
        "cpu_oracle_byte_identical_to_unpatched_receipt"
    ] is True
    assert receipt["result"]["cpu"]["status"] == "supported"
    assert receipt["result"]["mps"] == {
        "error": "invalid type: 'torch.mps.FloatTensor'",
        "error_type": "ValueError",
        "status": "contradicted",
    }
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

    print("Film Room YOLOX-Tiny MPS model/loss port boundary: PASS")


if __name__ == "__main__":
    main()
