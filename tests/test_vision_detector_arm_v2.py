#!/usr/bin/env python3
"""Artifact binding and ambiguity semantics for detector trainer arms."""

from __future__ import annotations

import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import annotation_server_v2 as server  # noqa: E402
import export_training_dataset_v2 as exporter  # noqa: E402
import prepare_detector_arm_v2 as arm  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def annotation_semantics(
    document: dict,
    category_mapping: dict[str, int],
    included_frame_ids: set[str],
) -> Counter:
    frame_by_image_id = {
        image["id"]: image["film_room_frame_id"]
        for image in document["images"]
    }
    return Counter(
        (
            frame_by_image_id[annotation["image_id"]],
            json.dumps(
                {
                    key: value
                    for key, value in annotation.items()
                    if key not in {"id", "image_id", "category_id"}
                },
                sort_keys=True,
                separators=(",", ":"),
            ),
            category_mapping[str(annotation["category_id"])],
        )
        for annotation in document["annotations"]
        if frame_by_image_id[annotation["image_id"]] in included_frame_ids
        and annotation["iscrowd"] == 0
        and annotation.get("ignore", 0) == 0
    )


def main() -> None:
    expect_error(
        lambda: arm.prepare_arm(
            fixture.ROOT,
            fixture.ROOT / "tracked-detector-arm-v2",
            "d-fine-n",
            "0" * 64,
        ),
        "not gitignored",
    )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        dataset_root = root / "dataset"
        campaign = fixture.build_campaign(
            dataset_root,
            uncertain_splits=("train", "validation"),
        )
        source_export = root / "coco"
        exporter.export_coco(
            server.DatasetStoreV2(
                dataset_root,
                "annotate",
                "detector-arm-export-test",
            ),
            source_export,
        )
        boundary_path = source_export / "EXPORT-BOUNDARY.json"
        expected_boundary_sha256 = fixture.sha256(boundary_path)
        source_boundary = json.loads(boundary_path.read_text(encoding="utf-8"))
        excluded_train = campaign["by_split"]["train"][0]
        excluded_validation = campaign["by_split"]["validation"][0]

        expect_error(
            lambda: arm.prepare_arm(
                source_export,
                source_export / "overlapping-arm",
                "d-fine-n",
                expected_boundary_sha256,
            ),
            "may not overlap",
        )

        for candidate_id, source_revision, category_mapping in (
            (
                "d-fine-n",
                "7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6",
                {"1": 0, "2": 1},
            ),
            (
                "d-fine-s",
                "7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6",
                {"1": 0, "2": 1},
            ),
            (
                "yolox-tiny",
                "6ddff4824372906469a7fae2dc3206c7aa4bbaee",
                {"1": 1, "2": 2},
            ),
        ):
            output = root / candidate_id
            receipt = arm.prepare_arm(
                source_export,
                output,
                candidate_id,
                expected_boundary_sha256,
            )
            assert receipt["candidate_source_revision"] == source_revision
            assert receipt["trainer_category_id_mapping"] == category_mapping
            assert receipt["expected_export_boundary_sha256"] == (
                expected_boundary_sha256
            )
            for field in (
                "dataset_manifest_sha256",
                "authorization_id",
                "authorization_sha256",
                "ontology_sha256",
                "iaa_policy_sha256",
                "resolution_ledger_sha256",
            ):
                assert receipt[field] == source_boundary[field]
            assert receipt["included_splits"] == ["train", "validation"]
            assert receipt["checkpoint_accepted"] is False
            assert receipt["trainer_configuration_emitted"] is False
            assert receipt["model_training_performed"] is False
            assert receipt["production_cutover_eligible"] is False
            assert receipt["summary"]["train"][
                "excluded_ambiguous_images"
            ] == 1
            assert receipt["summary"]["validation"][
                "excluded_ambiguous_images"
            ] == 1
            assert {
                item["frame_id"] for item in receipt["excluded_images"]
            } == {excluded_train, excluded_validation}
            assert not (output / "images" / "test").exists()
            assert not (output / "annotations" / "instances_test.json").exists()
            for coco_split, excluded_frame in (
                ("train", excluded_train),
                ("val", excluded_validation),
            ):
                document = json.loads(
                    (
                        output
                        / "annotations"
                        / f"instances_{coco_split}.json"
                    ).read_text(encoding="utf-8")
                )
                assert excluded_frame not in {
                    image["film_room_frame_id"]
                    for image in document["images"]
                }
                included_frame_ids = {
                    image["film_room_frame_id"]
                    for image in document["images"]
                }
                source_document = json.loads(
                    (
                        source_export
                        / "annotations"
                        / f"instances_{coco_split}.json"
                    ).read_text(encoding="utf-8")
                )
                assert annotation_semantics(
                    source_document,
                    category_mapping,
                    included_frame_ids,
                ) == annotation_semantics(
                    document,
                    {str(value): value for value in category_mapping.values()},
                    included_frame_ids,
                )
                assert {
                    category["id"]: category["name"]
                    for category in document["categories"]
                } == {
                    category_mapping["1"]: "person",
                    category_mapping["2"]: "volleyball",
                }
                assert all(
                    annotation["iscrowd"] == 0
                    and annotation.get("ignore", 0) == 0
                    for annotation in document["annotations"]
                )
                assert document["info"]["source_ignore_regions_encoded"] is True
                assert document["info"]["ignore_regions_encoded"] is False
                assert {
                    annotation["category_id"]
                    for annotation in document["annotations"]
                }.issubset(set(category_mapping.values()))
            assert all(
                fixture.sha256(output / relative_path) == digest
                for relative_path, digest in receipt[
                    "output_sha256_by_path"
                ].items()
            )

        source_image = next(
            (source_export / "images" / "train").glob("*.jpg")
        )
        original_image = source_image.read_bytes()
        source_image.write_bytes(original_image + b"tampered")
        expect_error(
            lambda: arm.prepare_arm(
                source_export,
                root / "tampered-arm",
                "d-fine-n",
                expected_boundary_sha256,
            ),
            "artifact has drifted",
        )
        source_image.write_bytes(original_image)

        train_annotations_path = (
            source_export / "annotations" / "instances_train.json"
        )
        original_train_annotations = train_annotations_path.read_bytes()
        original_boundary = boundary_path.read_bytes()
        poisoned = json.loads(original_train_annotations)
        poisoned["info"]["dataset_id"] = "poisoned-dataset"
        ambiguity = next(
            annotation
            for annotation in poisoned["annotations"]
            if annotation.get("ignore") == 1
        )
        ambiguity["iscrowd"] = 0
        ambiguity["ignore"] = 0
        fixture.write_json(train_annotations_path, poisoned)
        poisoned_boundary = json.loads(original_boundary)
        poisoned_boundary["artifact_sha256_by_path"][
            "annotations/instances_train.json"
        ] = fixture.sha256(train_annotations_path)
        fixture.write_json(boundary_path, poisoned_boundary)
        expect_error(
            lambda: arm.prepare_arm(
                source_export,
                root / "poisoned-arm",
                "d-fine-n",
                expected_boundary_sha256,
            ),
            "does not match expected hash",
        )
        train_annotations_path.write_bytes(original_train_annotations)
        boundary_path.write_bytes(original_boundary)

        test_artifact = source_export / "annotations" / "instances_test.json"
        test_artifact.write_bytes(original_train_annotations)
        contaminated_boundary = json.loads(original_boundary)
        contaminated_boundary["artifact_sha256_by_path"][
            "annotations/instances_test.json"
        ] = fixture.sha256(test_artifact)
        fixture.write_json(boundary_path, contaminated_boundary)
        contaminated_boundary_sha256 = fixture.sha256(boundary_path)
        expect_error(
            lambda: arm.prepare_arm(
                source_export,
                root / "contaminated-arm",
                "d-fine-n",
                contaminated_boundary_sha256,
            ),
            "artifact path is not allowed",
        )
        test_artifact.unlink()
        boundary_path.write_bytes(original_boundary)

        expect_error(
            lambda: arm.prepare_arm(
                source_export,
                root / "unsupported-arm",
                "unknown",
                expected_boundary_sha256,
            ),
            "unsupported detector candidate",
        )

    print("Film Room Vision detector arm v2: PASS")


if __name__ == "__main__":
    main()
