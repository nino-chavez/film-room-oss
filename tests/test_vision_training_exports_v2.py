#!/usr/bin/env python3
"""Rights, receipt, resolution, and test-exclusion checks for v2 COCO export."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import annotation_server_v2 as server  # noqa: E402
import export_training_dataset_v2 as exporter  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def uncertain_attempt() -> dict:
    evidence = fixture.attempt("apex", with_ball=False)
    evidence["ball_state"] = "uncertain"
    evidence["non_targets"] = [
        {
            "id": "lookalike-1",
            "kind": "volleyball-lookalike",
            "subtype": "round-background-object",
            "bbox": {"x": 0.7, "y": 0.2, "width": 0.1, "height": 0.1},
        }
    ]
    return evidence


def main() -> None:
    try:
        exporter.clean_output(fixture.ROOT / "tracked-v2-private-export")
    except ValueError as error:
        assert "not gitignored" in str(error)
    else:
        raise AssertionError("v2 private frames could enter a tracked path")

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        dataset_root = root / "dataset"
        built = fixture.build_campaign(dataset_root)
        manifest = json.loads((dataset_root / "manifest.json").read_text())
        test_frame = next(
            frame for frame in manifest["frames"] if frame["split"] == "test"
        )
        test_annotation_path = dataset_root / test_frame["annotation_path"]
        test_annotation_bytes = test_annotation_path.read_bytes()
        test_annotation_path.write_text("{not test label JSON", encoding="utf-8")
        density_without_test = fixture.ball_density.summarize(dataset_root)
        assert density_without_test["split"] == "validation"
        assert not set(density_without_test["frame_ids"]) & {
            test_frame["frame_id"]
        }
        store = server.DatasetStoreV2(dataset_root, "annotate", "export-test")
        output = root / "coco"
        summary = exporter.export_coco(store, output)
        test_annotation_path.write_bytes(test_annotation_bytes)
        assert summary["train"]["images"] == 90
        assert summary["validation"]["images"] == 90
        assert not (output / "images" / "test").exists()
        boundary = json.loads((output / "EXPORT-BOUNDARY.json").read_text())
        assert boundary["test_split_included"] is False
        assert boundary["comparator_labels_included"] is False
        assert boundary["production_cutover_eligible"] is False
        assert len(boundary["resolution_ledger_sha256"]) == 64
        artifact_hashes = boundary["artifact_sha256_by_path"]
        assert artifact_hashes["RESOLUTION-LEDGER.json"] == fixture.sha256(
            output / "RESOLUTION-LEDGER.json"
        )
        assert artifact_hashes["annotations/instances_train.json"] == (
            fixture.sha256(output / "annotations" / "instances_train.json")
        )
        assert artifact_hashes["annotations/instances_val.json"] == (
            fixture.sha256(output / "annotations" / "instances_val.json")
        )
        assert all(
            fixture.sha256(output / relative_path) == digest
            for relative_path, digest in artifact_hashes.items()
        )
        assert len(artifact_hashes) == 183

        density_path = (
            dataset_root / "evidence" / "validation-ball-density.json"
        )
        manifest_path = dataset_root / "manifest.json"
        density_bytes = density_path.read_bytes()
        manifest_bytes = manifest_path.read_bytes()
        fabricated_density = json.loads(density_bytes)
        fabricated_density["ball_state_counts"] = {"present": 999}
        fabricated_density["volleyball_boxes"] = 999
        fabricated_density["certain_positive_frame_rate"] = 1.0
        fabricated_density["by_phase"] = {"apex": {"present": 999}}
        fixture.write_json(density_path, fabricated_density)
        fabricated_manifest = json.loads(manifest_bytes)
        fabricated_manifest["ball_density_receipt_sha256"] = fixture.sha256(
            density_path
        )
        fixture.write_json(manifest_path, fabricated_manifest)
        expect_error(
            lambda: exporter.export_coco(
                server.DatasetStoreV2(
                    dataset_root,
                    "annotate",
                    "fabricated-density-test",
                ),
                root / "fabricated-density-coco",
            ),
            "validation ball-density receipt is stale",
        )
        density_path.write_bytes(density_bytes)
        manifest_path.write_bytes(manifest_bytes)

        frame_id = built["by_split"]["validation"][0]
        adjudicator = server.DatasetStoreV2(
            dataset_root,
            "adjudicate",
            "synthetic-human-c",
        )
        current = adjudicator.annotation(frame_id)
        adjudicator.reopen(
            frame_id,
            {"revision": current["revision"], "reason": "uncertain export test"},
        )
        primary = server.DatasetStoreV2(
            dataset_root,
            "annotate",
            "synthetic-human-d",
        )
        after_primary = primary.submit_attempt(
            frame_id,
            {"revision": current["revision"] + 1, "attempt": uncertain_attempt()},
        )
        verifier = server.DatasetStoreV2(
            dataset_root,
            "blind-verify",
            "synthetic-human-e",
        )
        disagreement = verifier.submit_attempt(
            frame_id,
            {
                "revision": after_primary["document_revision"],
                "attempt": uncertain_attempt(),
            },
        )
        resolver = server.DatasetStoreV2(
            dataset_root,
            "adjudicate",
            "synthetic-human-f",
        )
        resolver.submit_attempt(
            frame_id,
            {
                "revision": disagreement["document_revision"],
                "attempt": uncertain_attempt(),
            },
        )
        expect_error(
            lambda: exporter.export_coco(
                server.DatasetStoreV2(
                    dataset_root,
                    "annotate",
                    "stale-receipt-test",
                ),
                root / "stale-coco",
            ),
            "validation ball-density receipt is stale",
        )
        fixture._install_human_gate_fixtures(dataset_root)
        uncertain_output = root / "uncertain-coco"
        uncertain_summary = exporter.export_coco(
            server.DatasetStoreV2(dataset_root, "annotate", "export-test-2"),
            uncertain_output,
        )
        assert (
            uncertain_summary["validation"][
                "uncertain_frames_with_ball_supervision_ignored"
            ]
            == 1
        )
        validation = json.loads(
            (
                uncertain_output
                / "annotations"
                / "instances_val.json"
            ).read_text()
        )
        image_id = next(
            item["id"]
            for item in validation["images"]
            if item["film_room_frame_id"] == frame_id
        )
        annotations = [
            item
            for item in validation["annotations"]
            if item["image_id"] == image_id
        ]
        assert any(item["category_id"] == 1 and item["iscrowd"] == 0 for item in annotations)
        assert any(
            item["category_id"] == 2
            and item["iscrowd"] == 1
            and item["bbox"] == [0, 0, 100, 200]
            for item in annotations
        )

        calibration_path = dataset_root / "evidence" / "calibration-receipt.json"
        calibration = json.loads(calibration_path.read_text())
        calibration["unexpected"] = True
        fixture.write_json(calibration_path, calibration)
        manifest = json.loads(manifest_path.read_text())
        manifest["calibration_receipt_sha256"] = fixture.sha256(calibration_path)
        fixture.write_json(manifest_path, manifest)
        expect_error(
            lambda: exporter.export_coco(
                server.DatasetStoreV2(
                    dataset_root,
                    "annotate",
                    "malformed-calibration-test",
                ),
                root / "malformed-calibration-coco",
            ),
            "calibration approval fields are invalid",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        dataset_root = root / "dataset"
        fixture.build_campaign(dataset_root, training_scope="denied")
        denied = server.DatasetStoreV2(dataset_root, "annotate", "export-test")
        expect_error(
            lambda: exporter.export_coco(denied, root / "output"),
            "model_training is not allowed",
        )

    print("Film Room Vision training exports v2: PASS")


if __name__ == "__main__":
    main()
