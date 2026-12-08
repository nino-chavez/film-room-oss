#!/usr/bin/env python3
"""Contracts for the generated-only YOLOX training environment execution."""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION))

import probe_yolox_tiny_safe_checkpoint_recovery_v2 as recovery  # noqa: E402
import probe_yolox_tiny_synthetic_coco_trainer_v2 as coco  # noqa: E402
import verify_yolox_training_environment_v2 as verifier  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    decision = ROOT / "decisions/0060-yolox-training-environment-execution.md"
    materializer = ROOT / "scripts/vision-yolox-training-env.sh"
    receipt_path = (
        ROOT
        / "research"
        / "vision-models"
        / "yolox-training-environment-execution-v2.json"
    )

    assert sha256(decision) == recovery.TRAINING_ENVIRONMENT_DECISION_SHA256
    assert sha256(materializer) == (
        recovery.TRAINING_ENVIRONMENT_MATERIALIZER_SHA256
    )
    assert sha256(verifier.INPUT) == verifier.INPUT_SHA256
    assert sha256(verifier.LOCK) == verifier.LOCK_SHA256
    assert sha256(Path(verifier.__file__)) == (
        recovery.TRAINING_ENVIRONMENT_VERIFIER_SHA256
    )
    assert verifier.locked_distributions() == {
        "filelock": "3.32.0",
        "fsspec": "2026.7.0",
        "jinja2": "3.1.6",
        "loguru": "0.7.3",
        "markupsafe": "3.0.3",
        "mpmath": "1.3.0",
        "networkx": "3.6.1",
        "numpy": "2.2.6",
        "opencv-python": "4.12.0.88",
        "packaging": "25.0",
        "pillow": "12.3.0",
        "psutil": "7.0.0",
        "pycocotools": "2.0.11",
        "setuptools": "83.0.0",
        "sympy": "1.14.0",
        "tabulate": "0.9.0",
        "torch": "2.7.0",
        "torchvision": "0.22.0",
        "tqdm": "4.67.1",
        "typing-extensions": "4.16.0",
    }

    assert set(coco.ENVIRONMENT_PROFILES) == {"smoke", "training"}
    training = coco.environment_profile("training")
    assert training["input_sha256"] == verifier.INPUT_SHA256
    assert training["lock_sha256"] == verifier.LOCK_SHA256
    try:
        coco.environment_profile("ambient")
    except ValueError as error:
        assert "unknown YOLOX environment profile" in str(error)
    else:
        raise AssertionError("unknown environment profile was accepted")

    policy = recovery.require_training_environment_authority()
    assert policy["environment"]["status"] == (
        "purpose-specific-lock-frozen-not-installed-or-training-authorized"
    )
    smoke_identity = recovery.checkpoint_identity(
        "f" * 40,
        {"content_map_sha256": "e" * 64},
        "cpu",
    )
    assert "environment_profile" not in smoke_identity
    training_identity = recovery.checkpoint_identity(
        "f" * 40,
        {"content_map_sha256": "e" * 64},
        "cpu",
        "training",
    )
    assert training_identity["environment_profile"] == "training"
    assert training_identity["environment_input_sha256"] == (
        verifier.INPUT_SHA256
    )
    assert training_identity["environment_lock_sha256"] == (
        verifier.LOCK_SHA256
    )
    assert training_identity["pretraining_freeze_policy_sha256"] == (
        recovery.PRETRAINING_FREEZE_POLICY_SHA256
    )
    assert training_identity["training_environment_decision_sha256"] == (
        recovery.TRAINING_ENVIRONMENT_DECISION_SHA256
    )
    command = recovery.worker_command(
        Path("source.tar.gz"),
        "uninterrupted",
        "cpu",
        environment_profile_name="training",
    )
    assert command[-2:] == ["--environment-profile", "training"]

    materializer_source = materializer.read_text(encoding="utf-8")
    for boundary in (
        "uv 0.9.21 (Homebrew 2025-12-30)",
        "/private/tmp/film-room-yolox-training-venv.*",
        "/private/tmp/film-room-yolox-training-cache.*",
        "--python 3.12.11",
        "--managed-python",
        "--no-python-downloads",
        "--require-hashes",
        "--only-binary :all:",
        "--no-config",
        "PYTHONDONTWRITEBYTECODE=1",
        "PYTHONNOUSERSITE=1",
        "PYTORCH_ENABLE_MPS_FALLBACK=0",
        "verify_yolox_training_environment_v2.py",
    ):
        assert boundary in materializer_source, boundary
    recovery_source = Path(recovery.__file__).read_text(encoding="utf-8")
    for boundary in (
        '"--environment-profile"',
        "require_training_environment_authority",
        "environment_profile_name",
        "fresh_process_uninterrupted_split_equivalence",
        "atomic_no_overwrite_publication",
        "checkpoint receipt destination already exists",
        '"training_execution_authorized": False',
        '"actual_training_freeze_emitted": False',
    ):
        assert boundary in recovery_source, boundary

    exact_uv = Path("/opt/homebrew/bin/uv")
    if (
        platform.system() == "Darwin"
        and platform.machine() == "arm64"
        and exact_uv.exists()
    ):
        invalid = subprocess.run(
            [
                str(materializer),
                "/private/tmp/not-film-room-yolox-training",
                "/private/tmp/not-film-room-yolox-cache",
                str(exact_uv),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert invalid.returncode != 0
        assert "Environment path must be a unique" in invalid.stderr

        with tempfile.TemporaryDirectory(
            prefix="film-room-yolox-training-venv.",
            dir="/private/tmp",
        ) as environment_path, tempfile.TemporaryDirectory(
            prefix="film-room-yolox-training-cache.",
            dir="/private/tmp",
        ) as cache_path:
            existing = subprocess.run(
                [
                    str(materializer),
                    environment_path,
                    cache_path,
                    str(exact_uv),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            assert existing.returncode != 0
            assert "must not already exist" in existing.stderr

    decision_source = decision.read_text(encoding="utf-8")
    for boundary in (
        "generated-data-only",
        "named environment profile",
        "uninterrupted, split-save, and split-resume",
        "publication-race",
        "Retain no environment",
        "does not prove",
        "30-frame calibration encounter",
        "Windows-native execution and recovery",
    ):
        assert boundary in decision_source, boundary

    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        execution = receipt["environment_execution"]
        harness_revision = receipt["harness_revision"]
        assert len(harness_revision) == 40
        int(harness_revision, 16)
        assert subprocess.run(
            ["git", "cat-file", "-e", f"{harness_revision}^{{commit}}"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        ).returncode == 0
        assert execution["profile"] == "training"
        assert execution["input_sha256"] == verifier.INPUT_SHA256
        assert execution["lock_sha256"] == verifier.LOCK_SHA256
        assert execution["decision_sha256"] == (
            recovery.TRAINING_ENVIRONMENT_DECISION_SHA256
        )
        assert execution["materializer_sha256"] == (
            recovery.TRAINING_ENVIRONMENT_MATERIALIZER_SHA256
        )
        assert execution["verifier_sha256"] == (
            recovery.TRAINING_ENVIRONMENT_VERIFIER_SHA256
        )
        assert execution["exact_locked_environment_executed"] is True
        assert receipt["result"][
            "fresh_process_uninterrupted_split_equivalence"
        ] == "supported"
        assert receipt["result"]["atomic_no_overwrite_publication"] == (
            "supported"
        )
        assert receipt["result"]["cpu"]["comparison"]["status"] == (
            "supported"
        )
        assert receipt["result"]["mps"]["comparison"]["status"] == (
            "supported"
        )
        for phase in (
            receipt["result"]["cpu"]["uninterrupted"],
            receipt["result"]["cpu"]["split_save"],
            receipt["result"]["cpu"]["split_resume"],
            receipt["result"]["mps"]["uninterrupted"],
            receipt["result"]["mps"]["split_save"],
            receipt["result"]["mps"]["split_resume"],
        ):
            assert phase["environment"]["profile"] == "training"
            assert phase["environment"]["lock_sha256"] == (
                verifier.LOCK_SHA256
            )
            assert phase["guards"]["network_attempt_count"] == 0
        for false_claim in (
            "actual_training_freeze_emitted",
            "candidate_selected",
            "human_annotation_used",
            "model_quality_measured",
            "production_cutover_eligible",
            "real_dataset_created",
            "real_footage_accessed",
            "real_training_run_performed",
            "trained_weights_retained",
            "training_execution_authorized",
        ):
            assert receipt[false_claim] is False, false_claim

    print("Film Room YOLOX training environment v2 tests: PASS")


if __name__ == "__main__":
    main()
