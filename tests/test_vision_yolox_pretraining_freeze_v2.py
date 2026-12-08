#!/usr/bin/env python3
"""Generated-only tests for the fail-closed YOLOX pre-training freeze."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION))

import freeze_yolox_training_run_v2 as freeze  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except (OSError, ValueError) as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected an error containing {message!r}")


def build_arm(root: Path) -> Path:
    train_frame = "frv-generated-train"
    validation_frame = "frv-generated-validation"
    categories = [
        {"id": 1, "name": "person", "supercategory": "court"},
        {"id": 2, "name": "volleyball", "supercategory": "court"},
    ]

    def coco_document(
        split: str,
        frame_id: str,
        category_id: int,
    ) -> bytes:
        coco_split = "train" if split == "train" else "val"
        document = {
            "info": {
                "description": "Generated Film Room freeze fixture",
                "dataset_id": "generated-yolox-freeze-mechanism-fixture",
                "split": split,
                "test_split_included": False,
                "ignore_regions_encoded": False,
                "film_room_detector_arm": "yolox-tiny",
                "ambiguous_images_excluded": True,
                "source_ignore_regions_encoded": True,
            },
            "images": [
                {
                    "id": 1,
                    "file_name": f"{frame_id}.jpg",
                    "width": 32,
                    "height": 24,
                    "film_room_frame_id": frame_id,
                    "film_room_phase": "action",
                    "film_room_clip_id": f"generated-{coco_split}-clip",
                }
            ],
            "annotations": [
                {
                    "id": 1,
                    "image_id": 1,
                    "category_id": category_id,
                    "bbox": [4.0, 3.0, 8.0, 6.0],
                    "area": 48.0,
                    "iscrowd": 0,
                    "film_room_visibility": "visible",
                    "film_room_truncated": False,
                }
            ],
            "categories": categories,
        }
        return (json.dumps(document, indent=2) + "\n").encode("utf-8")

    artifacts = {
        "annotations/instances_train.json": coco_document(
            "train",
            train_frame,
            1,
        ),
        "annotations/instances_val.json": coco_document(
            "validation",
            validation_frame,
            2,
        ),
        f"images/train/{train_frame}.jpg": (
            b"\xff\xd8\xff\xe0generated non-photographic train bytes\xff\xd9"
        ),
        f"images/val/{validation_frame}.jpg": (
            b"\xff\xd8\xff\xe0generated non-photographic validation bytes\xff\xd9"
        ),
    }
    for relative, data in artifacts.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    output_hashes = {
        relative: sha256(root / relative)
        for relative in sorted(artifacts)
    }
    source_hashes = {
        **output_hashes,
        "RESOLUTION-LEDGER.json": hashlib.sha256(
            b"generated resolution ledger"
        ).hexdigest(),
    }
    receipt = {
        "schema_version": 1,
        "evidence_kind": "ambiguity-safe-detector-training-arm",
        "candidate_id": "yolox-tiny",
        "candidate_source_revision": (
            "6ddff4824372906469a7fae2dc3206c7aa4bbaee"
        ),
        "candidate_source_license": "Apache-2.0",
        "candidate_source_license_sha256": "0" * 64,
        "candidate_source_registry_sha256": (
            "c581d36b21d4c935c2fc72245d8d0bacacd164907b476d0e3ce048bc24721af0"
        ),
        "dataset_id": "generated-yolox-freeze-mechanism-fixture",
        "dataset_manifest_sha256": "1" * 64,
        "authorization_id": "auth-generated-mechanism-only",
        "authorization_sha256": "2" * 64,
        "ontology_sha256": "3" * 64,
        "iaa_policy_sha256": "4" * 64,
        "resolution_ledger_sha256": source_hashes[
            "RESOLUTION-LEDGER.json"
        ],
        "source_export_boundary_sha256": "5" * 64,
        "expected_export_boundary_sha256": "5" * 64,
        "source_export_artifact_sha256_by_path": source_hashes,
        "ambiguity_policy": (
            "exclude-any-image-containing-crowd-or-ignore-annotation"
        ),
        "trainer_category_id_mapping": {"1": 1, "2": 2},
        "summary": {
            "train": {
                "source_images": 1,
                "included_images": 1,
                "excluded_ambiguous_images": 0,
                "included_annotations": 1,
            },
            "validation": {
                "source_images": 1,
                "included_images": 1,
                "excluded_ambiguous_images": 0,
                "included_annotations": 1,
            },
        },
        "excluded_images": [],
        "output_sha256_by_path": output_hashes,
        "included_splits": ["train", "validation"],
        "test_split_included": False,
        "checkpoint_accepted": False,
        "trainer_configuration_emitted": False,
        "model_training_performed": False,
        "production_cutover_eligible": False,
    }
    write_json(root / "DETECTOR-ARM-BOUNDARY.json", receipt)
    return root


def budget_contract() -> dict:
    return {
        "schema_version": 1,
        "contract_id": "generated-yolox-freeze-budget-v1",
        "evidence_kind": (
            "synthetic-yolox-pretraining-freeze-mechanism-test"
        ),
        "candidate_id": "yolox-tiny",
        "starting_point": {
            "mode": "random-initialization",
            "checkpoint_path": None,
            "checkpoint_sha256": None,
            "accepted": False,
        },
        "training_configuration": {
            "depth": 0.33,
            "width": 0.375,
            "input_size": [416, 416],
            "test_size": [416, 416],
            "class_count": 2,
            "coco_category_ids": {"person": 1, "volleyball": 2},
            "loader_internal_labels": {"person": 0, "volleyball": 1},
            "device": "mps",
            "batch_size": 2,
            "max_epochs": 10,
            "warmup_epochs": 1,
            "no_augmentation_epochs": 1,
            "data_workers": 0,
            "optimizer": {
                "name": "sgd",
                "momentum": 0.9,
                "weight_decay": 0.0005,
                "basic_learning_rate_per_image": 0.00015625,
            },
            "scheduler": {
                "name": "yolox-warm-cosine",
                "minimum_learning_rate_ratio": 0.05,
            },
            "ema": {"enabled": True, "decay": 0.9998},
            "amp": False,
            "cache": False,
            "distributed": False,
            "mosaic": {
                "enabled": True,
                "probability": 1.0,
                "scale": [0.5, 1.5],
            },
            "mixup": False,
            "random_resize": {
                "enabled": True,
                "range": [10, 20],
                "interval_steps": 10,
            },
            "checkpoint_cadence": {
                "kind": "epoch-boundary",
                "every_epochs": 1,
                "format": "film-room-safe-trainer-checkpoint-v1",
                "no_overwrite": True,
            },
            "validation_during_training": False,
            "network_access": False,
            "third_party_logging": False,
        },
        "search_budget": {
            "fixed_run_seeds": [1103, 2203, 3301, 4409, 5501],
            "trial_count": 5,
            "hyperparameter_search_allowed": False,
            "retry_count_per_seed": 0,
            "maximum_wall_clock_seconds_per_run": 3600,
            "maximum_total_wall_clock_seconds": 18000,
            "maximum_checkpoint_bytes_per_run": 1073741824,
            "maximum_output_bytes_total": 53687091200,
            "on_exceed": "abort-no-retry",
        },
        "product_runtime_budget": {
            "representative_event_alias": "generated-event-budget-fixture",
            "maximum_packaged_wall_clock_seconds": 5400,
            "maximum_peak_memory_bytes": 8589934592,
            "maximum_native_model_bytes": 67108864,
            "maximum_package_increase_bytes": 134217728,
            "source_label": "synthetic-mechanism-test",
            "source_recorded_at": "2026-07-29T00:00:00Z",
        },
        "scope_boundary": {
            "validation_evaluation_allowed": False,
            "locked_test_allowed": False,
            "onnx_export_allowed": False,
            "coreml_export_allowed": False,
            "windows_runtime_export_allowed": False,
            "public_weight_export_allowed": False,
            "third_party_transfer_allowed": False,
            "derived_weight_distribution_allowed": False,
            "production_package_integration_allowed": False,
        },
    }


def cli_invocation(
    arm: Path,
    arm_hash: str,
    budget_path: Path,
    budget_hash: str,
    output: Path,
) -> tuple[list[str], dict[str, str]]:
    environment = dict(os.environ)
    environment.pop("PYTHONHOME", None)
    environment.pop("PYTHONPATH", None)
    return (
        [
            sys.executable,
            "-B",
            str(VISION / "freeze_yolox_training_run_v2.py"),
            "--detector-arm-root",
            str(arm),
            "--expected-detector-arm-sha256",
            arm_hash,
            "--budget-contract",
            str(budget_path),
            "--expected-budget-contract-sha256",
            budget_hash,
            "--output-root",
            str(output),
        ],
        environment,
    )


def run_cli(
    arm: Path,
    arm_hash: str,
    budget_path: Path,
    budget_hash: str,
    output: Path,
) -> subprocess.CompletedProcess[str]:
    command, environment = cli_invocation(
        arm,
        arm_hash,
        budget_path,
        budget_hash,
        output,
    )
    return subprocess.run(
        command,
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def main() -> None:
    policy, policy_hash = freeze.load_and_verify_policy()
    assert policy_hash == freeze.DEFAULT_POLICY_SHA256
    assert (
        policy["gate_ledger"]["real_training_authorized_by_this_policy"]
        is False
    )
    assert (
        policy["gate_ledger"]["pretraining_freeze_receipt_emitted"] is False
    )
    assert policy["authority"]["decision"]["id"] == "0056"
    assert sha256(ROOT / policy["authority"]["decision"]["path"]) == (
        policy["authority"]["decision"]["sha256"]
    )
    assert policy["candidate_provenance"]["candidate_eligible"] is False
    assert policy["starting_checkpoint"]["accepted"] is False
    assert policy["environment"]["input"]["path"].endswith(
        "yolox-training.in"
    )
    assert policy["environment"]["lock"]["path"].endswith(
        "yolox-training.lock"
    )
    assert policy["configuration_boundary"]["architecture"][
        "mosaic_scale"
    ] == [0.5, 1.5]

    invalid_policy = json.loads(json.dumps(policy))
    invalid_policy["unexpected"] = True
    expect_error(
        lambda: freeze.validate_policy_document(invalid_policy),
        "fields are invalid",
    )

    source = (VISION / "freeze_yolox_training_run_v2.py").read_text(
        encoding="utf-8"
    )
    assert "import torch" not in source
    assert "import yolox" not in source
    assert "subprocess" not in source
    assert "publish_atomic_json_no_overwrite" in source
    assert "os.link(" in source
    assert "dst_dir_fd=directory" in source

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        arm = build_arm(root / "arm")
        arm_receipt = arm / "DETECTOR-ARM-BOUNDARY.json"
        arm_hash = sha256(arm_receipt)
        budget_path = root / "budget.json"
        write_json(budget_path, budget_contract())
        budget_hash = sha256(budget_path)

        first_output = root / "first"
        receipt = freeze.freeze_training_run(
            arm,
            arm_hash,
            budget_path,
            budget_hash,
            first_output,
        )
        assert receipt["evidence_kind"] == (
            "generated-fixture-yolox-pretraining-freeze-mechanism"
        )
        assert receipt["training_input"]["included_splits"] == [
            "train",
            "validation",
        ]
        assert receipt["training_input"]["test_split_included"] is False
        assert receipt["starting_point"]["mode"] == "random-initialization"
        assert (
            receipt["gate_ledger"]["pretraining_freeze_receipt_emitted"]
            is True
        )
        assert receipt["gate_ledger"]["budget_contract_hash_bound"] is True
        assert (
            receipt["gate_ledger"]["human_product_budget_authenticated"]
            is False
        )
        assert receipt["freeze_implementation"]["sha256"] == sha256(
            VISION / "freeze_yolox_training_run_v2.py"
        )
        assert (
            receipt["gate_ledger"]["real_training_authorized_by_this_receipt"]
            is False
        )
        assert receipt["gate_ledger"]["trainer_imported"] is False
        assert receipt["gate_ledger"]["trainer_invocation_emitted"] is False
        assert receipt["gate_ledger"]["real_training_performed"] is False
        assert receipt["gate_ledger"]["weights_retained"] is False
        assert receipt["gate_ledger"]["candidate_eligible"] is False
        assert receipt["gate_ledger"]["production_cutover_eligible"] is False
        assert {path.name for path in first_output.iterdir()} == {
            freeze.OUTPUT_NAME
        }

        second_output = root / "second"
        third_output = root / "third"
        second = run_cli(
            arm,
            arm_hash,
            budget_path,
            budget_hash,
            second_output,
        )
        third = run_cli(
            arm,
            arm_hash,
            budget_path,
            budget_hash,
            third_output,
        )
        assert second.returncode == 0, second.stderr
        assert third.returncode == 0, third.stderr
        publication_summary = json.loads(second.stdout)
        assert set(publication_summary) == {"receipt", "sha256"}
        assert publication_summary["receipt"] == freeze.OUTPUT_NAME
        assert "authorization_id" not in second.stdout
        assert "dataset_id" not in second.stdout
        assert (
            second_output / freeze.OUTPUT_NAME
        ).read_bytes() == (
            third_output / freeze.OUTPUT_NAME
        ).read_bytes()

        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                arm_hash,
                budget_path,
                budget_hash,
                first_output,
            ),
            "not empty",
        )
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                "f" * 64,
                budget_path,
                budget_hash,
                root / "wrong-arm-hash",
            ),
            "does not match expected digest",
        )
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                arm_hash,
                budget_path,
                "e" * 64,
                root / "wrong-budget-hash",
            ),
            "does not match expected digest",
        )

        invalid_budget = budget_contract()
        invalid_budget["evidence_kind"] = (
            "externally-supplied-yolox-pretraining-budget"
        )
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "identity is invalid",
        )
        invalid_budget = budget_contract()
        invalid_budget["starting_point"]["checkpoint_path"] = "public.pt"
        invalid_budget["starting_point"]["checkpoint_sha256"] = "6" * 64
        invalid_budget["starting_point"]["accepted"] = True
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "random initialization",
        )
        invalid_budget = budget_contract()
        invalid_budget["search_budget"]["fixed_run_seeds"] = [1103]
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "five-run",
        )
        invalid_budget = budget_contract()
        invalid_budget["search_budget"][
            "maximum_wall_clock_seconds_per_run"
        ] = 0
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "positive integer",
        )
        invalid_budget = budget_contract()
        invalid_budget["scope_boundary"]["locked_test_allowed"] = True
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "may not authorize",
        )
        invalid_budget = budget_contract()
        invalid_budget["training_configuration"]["mosaic"]["scale"] = [
            0.1,
            2.0,
        ]
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "Mosaic boundary",
        )
        invalid_budget = budget_contract()
        invalid_budget["training_configuration"]["optimizer"][
            "momentum"
        ] = float("nan")
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "must be finite",
        )
        invalid_budget = budget_contract()
        invalid_budget["training_configuration"]["checkpoint_cadence"][
            "every_epochs"
        ] = 11
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "exceeds the complete run",
        )
        invalid_budget = budget_contract()
        invalid_budget["search_budget"]["maximum_output_bytes_total"] = (
            5368709120
        )
        expect_error(
            lambda: freeze.validate_budget_contract(invalid_budget),
            "frozen checkpoint cadence",
        )
        expect_error(
            lambda: freeze.canonical_relative_path(
                "images/train/CON.jpg",
                "generated test path",
            ),
            "not portable",
        )

        original_receipt = arm_receipt.read_bytes()
        train_annotations = arm / "annotations/instances_train.json"
        original_train_annotations = train_annotations.read_bytes()
        malformed_coco = json.loads(original_train_annotations)
        malformed_coco["annotations"][0]["category_id"] = 3
        write_json(train_annotations, malformed_coco)
        malformed_receipt = json.loads(original_receipt)
        malformed_receipt["output_sha256_by_path"][
            "annotations/instances_train.json"
        ] = sha256(train_annotations)
        write_json(arm_receipt, malformed_receipt)
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                sha256(arm_receipt),
                budget_path,
                budget_hash,
                root / "malformed-coco",
            ),
            "annotation semantics are invalid",
        )
        train_annotations.write_bytes(original_train_annotations)
        arm_receipt.write_bytes(original_receipt)

        nonfixture_receipt = json.loads(original_receipt)
        nonfixture_receipt["authorization_id"] = "auth-private-looking-input"
        write_json(arm_receipt, nonfixture_receipt)
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                sha256(arm_receipt),
                budget_path,
                budget_hash,
                root / "nonfixture-arm",
            ),
            "not the canonical generated mechanism fixture",
        )
        arm_receipt.write_bytes(original_receipt)

        train_image = arm / "images/train/frv-generated-train.jpg"
        original_image = train_image.read_bytes()
        train_image.write_bytes(original_image + b"tampered")
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                arm_hash,
                budget_path,
                budget_hash,
                root / "tampered-arm",
            ),
            "artifact has drifted",
        )
        train_image.write_bytes(original_image)

        poisoned = json.loads(original_receipt)
        poisoned["candidate_id"] = "d-fine-n"
        write_json(arm_receipt, poisoned)
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                sha256(arm_receipt),
                budget_path,
                budget_hash,
                root / "wrong-candidate",
            ),
            "crossed the pre-training boundary",
        )
        arm_receipt.write_bytes(original_receipt)

        symlink_target = arm / "images/train/frv-generated-train.jpg"
        symlink_path = arm / "images/train/frv-generated-alias.jpg"
        os.symlink(symlink_target, symlink_path)
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                arm_hash,
                budget_path,
                budget_hash,
                root / "symlinked-arm",
            ),
            "may not contain symlinks",
        )
        symlink_path.unlink()

        train_directory = arm / "images/train"
        moved_train_directory = root / "moved-generated-train"
        train_directory.rename(moved_train_directory)
        os.symlink(moved_train_directory, train_directory)
        arm_descriptor = os.open(arm, freeze.directory_open_flags())
        try:
            expect_error(
                lambda: freeze.read_regular_bytes_at(
                    arm_descriptor,
                    "images/train/frv-generated-train.jpg",
                    "intermediate symlink fixture",
                ),
                "may not traverse a symlink",
            )
        finally:
            os.close(arm_descriptor)
        train_directory.unlink()
        moved_train_directory.rename(train_directory)

        unexpected_directory = arm / "unexpected"
        unexpected_directory.mkdir()
        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                arm_hash,
                budget_path,
                budget_hash,
                root / "unexpected-directory",
            ),
            "directory set has drifted",
        )
        unexpected_directory.rmdir()

        if hasattr(os, "mkfifo"):
            fifo = arm / "unexpected.pipe"
            os.mkfifo(fifo)
            expect_error(
                lambda: freeze.freeze_training_run(
                    arm,
                    arm_hash,
                    budget_path,
                    budget_hash,
                    root / "unexpected-fifo",
                ),
                "regular directories and files",
            )
            fifo.unlink()

        race_output = root / "race"
        race_output.mkdir()
        race_invocations = [
            cli_invocation(
                arm,
                arm_hash,
                budget_path,
                budget_hash,
                race_output,
            )
            for _ in range(2)
        ]
        racers = [
            subprocess.Popen(
                command,
                cwd=ROOT,
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for command, environment in race_invocations
        ]
        race_results = [process.communicate() for process in racers]
        assert sorted(process.returncode for process in racers) == [0, 1], (
            race_results
        )
        frozen_bytes = (race_output / freeze.OUTPUT_NAME).read_bytes()
        assert frozen_bytes == (
            second_output / freeze.OUTPUT_NAME
        ).read_bytes()
        assert {path.name for path in race_output.iterdir()} == {
            freeze.OUTPUT_NAME
        }

        expect_error(
            lambda: freeze.freeze_training_run(
                arm,
                arm_hash,
                budget_path,
                budget_hash,
                ROOT / "tracked-yolox-training-freeze-test",
            ),
            "not gitignored",
        )

    print("Film Room YOLOX pre-training freeze v2: PASS")


if __name__ == "__main__":
    main()
