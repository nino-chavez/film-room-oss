#!/usr/bin/env python3
"""Prepare ambiguity-safe COCO inputs for an exact detector candidate.

The audited D-FINE and YOLOX loaders discard COCO crowd annotations while
retaining the containing image. Film Room uses crowd annotations to represent
class-specific ignore regions and uncertain volleyball supervision, so that
default would silently turn ambiguity into negative training evidence. This
adapter excludes the whole affected image and records the loss explicitly.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path, PurePosixPath

from annotation_server import atomic_json, within
from annotation_server_v2 import sha256_file
from prepare_annotation_pilot import require_ignored_output


ROOT = Path(__file__).resolve().parents[2]
SOURCE_REGISTRY_PATH = (
    ROOT / "research" / "vision-models" / "candidate-sources-v2.json"
)
CANDIDATES = {"d-fine-n", "d-fine-s", "yolox-tiny"}
SPLITS = (("train", "train"), ("validation", "val"))
EXPECTED_CATEGORIES = [
    {"id": 1, "name": "person", "supercategory": "court"},
    {"id": 2, "name": "volleyball", "supercategory": "court"},
]
CATEGORY_ID_MAPPING = {
    "d-fine-n": {1: 0, 2: 1},
    "d-fine-s": {1: 0, 2: 1},
    "yolox-tiny": {1: 1, 2: 2},
}
EXPORT_BOUNDARY_KEYS = {
    "schema_version",
    "format",
    "dataset_id",
    "dataset_manifest_sha256",
    "authorization_id",
    "authorization_sha256",
    "ontology_sha256",
    "iaa_policy_sha256",
    "resolution_ledger_sha256",
    "artifact_sha256_by_path",
    "included_splits",
    "test_split_included",
    "comparator_labels_included",
    "production_cutover_eligible",
    "summary",
}
LEDGER_KEYS = {
    "frame_id",
    "split",
    "canonical_attempt_id",
    "annotation_sha256",
}
STATIC_EXPORT_ARTIFACTS = {
    "RESOLUTION-LEDGER.json",
    "annotations/instances_train.json",
    "annotations/instances_val.json",
}


def require_hash(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be a lowercase SHA-256")
    return value


def require_git_revision(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 40
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be a full lowercase Git revision")
    return value


def require_int(value: object, name: str) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def load_json(path: Path, name: str) -> object:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{name} must be a regular file")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"{name} is not valid UTF-8 JSON") from error


def validate_registry(candidate_id: str) -> tuple[dict, str]:
    registry = load_json(SOURCE_REGISTRY_PATH, "candidate source registry")
    if (
        not isinstance(registry, dict)
        or registry.get("schema_version") != 1
        or registry.get("candidate_eligibility_count") != 0
        or registry.get("production_cutover_eligible") is not False
        or not isinstance(registry.get("candidates"), list)
    ):
        raise ValueError("candidate source registry is invalid")
    matches = [
        item
        for item in registry["candidates"]
        if isinstance(item, dict) and item.get("id") == candidate_id
    ]
    if len(matches) != 1 or matches[0].get("eligible") is not False:
        raise ValueError("candidate must remain explicitly ineligible")
    candidate = matches[0]
    require_git_revision(
        candidate.get("source_revision"),
        "candidate source revision",
    )
    require_hash(
        candidate.get("source_license_sha256"),
        "candidate source license sha256",
    )
    if candidate.get("source_license") != "Apache-2.0":
        raise ValueError("candidate source license must be the reviewed Apache-2.0")
    return candidate, sha256_file(SOURCE_REGISTRY_PATH)


def allowed_export_artifact_path(relative_path: object) -> bool:
    if not isinstance(relative_path, str):
        return False
    if relative_path in STATIC_EXPORT_ARTIFACTS:
        return True
    path = PurePosixPath(relative_path)
    return (
        len(path.parts) == 3
        and path.parts[0] == "images"
        and path.parts[1] in {"train", "val"}
        and path.name == relative_path.rsplit("/", 1)[-1]
        and path.suffix == ".jpg"
        and path.stem.startswith("frv-")
    )


def validate_export_boundary(
    source_root: Path,
    expected_boundary_sha256: str,
) -> tuple[dict, list[dict]]:
    boundary_path = source_root / "EXPORT-BOUNDARY.json"
    expected_boundary_sha256 = require_hash(
        expected_boundary_sha256,
        "expected export boundary sha256",
    )
    if sha256_file(boundary_path) != expected_boundary_sha256:
        raise ValueError("Film Room export boundary does not match expected hash")
    boundary = load_json(boundary_path, "Film Room export boundary")
    if (
        not isinstance(boundary, dict)
        or set(boundary) != EXPORT_BOUNDARY_KEYS
        or boundary.get("schema_version") != 2
        or boundary.get("format") != "coco"
        or boundary.get("included_splits") != ["train", "validation"]
        or boundary.get("test_split_included") is not False
        or boundary.get("comparator_labels_included") is not False
        or boundary.get("production_cutover_eligible") is not False
        or not isinstance(boundary.get("dataset_id"), str)
        or not boundary["dataset_id"]
        or not isinstance(boundary.get("authorization_id"), str)
        or not boundary["authorization_id"]
        or not isinstance(boundary.get("summary"), dict)
        or set(boundary["summary"]) != {"train", "validation"}
    ):
        raise ValueError("Film Room export boundary is invalid")
    for field in (
        "dataset_manifest_sha256",
        "authorization_sha256",
        "ontology_sha256",
        "iaa_policy_sha256",
    ):
        require_hash(boundary.get(field), field.replace("_", " "))
    artifact_hashes = boundary.get("artifact_sha256_by_path")
    if not isinstance(artifact_hashes, dict) or not artifact_hashes:
        raise ValueError("Film Room export artifact hashes are required")
    if not all(
        allowed_export_artifact_path(relative_path)
        for relative_path in artifact_hashes
    ):
        raise ValueError("Film Room export artifact path is not allowed")
    actual_artifacts = {
        str(path.relative_to(source_root))
        for path in source_root.rglob("*")
        if path.is_file() and path != boundary_path
    }
    if set(artifact_hashes) != actual_artifacts:
        raise ValueError("Film Room export artifact set has drifted")
    for relative_path, expected_sha256 in artifact_hashes.items():
        require_hash(expected_sha256, f"artifact hash {relative_path}")
        candidate = source_root / relative_path
        if (
            candidate.is_symlink()
            or not candidate.is_file()
            or not within(source_root, candidate)
            or sha256_file(candidate) != expected_sha256
        ):
            raise ValueError(f"Film Room export artifact has drifted: {relative_path}")
    ledger_path = source_root / "RESOLUTION-LEDGER.json"
    if sha256_file(ledger_path) != require_hash(
        boundary.get("resolution_ledger_sha256"),
        "resolution ledger sha256",
    ):
        raise ValueError("resolution ledger hash mismatch")
    ledger = load_json(ledger_path, "resolution ledger")
    if not isinstance(ledger, list) or not ledger:
        raise ValueError("resolution ledger is empty or invalid")
    seen = set()
    for row in ledger:
        if not isinstance(row, dict) or set(row) != LEDGER_KEYS:
            raise ValueError("resolution ledger row fields are invalid")
        frame_id = row.get("frame_id")
        if (
            not isinstance(frame_id, str)
            or not frame_id
            or frame_id in seen
            or row.get("split") not in {"train", "validation"}
            or not isinstance(row.get("canonical_attempt_id"), str)
        ):
            raise ValueError("resolution ledger row identity is invalid")
        require_hash(row.get("annotation_sha256"), "annotation sha256")
        seen.add(frame_id)
    return boundary, ledger


def validate_coco_split(
    source_root: Path,
    split: str,
    coco_split: str,
    ledger_by_frame: dict[str, dict],
    boundary_dataset_id: str,
) -> tuple[dict, dict[int, dict], dict[int, list[dict]]]:
    path = source_root / "annotations" / f"instances_{coco_split}.json"
    document = load_json(path, f"{split} COCO annotations")
    if (
        not isinstance(document, dict)
        or set(document) != {"info", "images", "annotations", "categories"}
        or document.get("categories") != EXPECTED_CATEGORIES
        or not isinstance(document.get("info"), dict)
        or document["info"].get("dataset_id") != boundary_dataset_id
        or document["info"].get("split") != split
        or document["info"].get("test_split_included") is not False
        or document["info"].get("ignore_regions_encoded") is not True
        or not isinstance(document.get("images"), list)
        or not isinstance(document.get("annotations"), list)
    ):
        raise ValueError(f"{split} COCO annotations are invalid")
    images = {}
    frame_ids = set()
    for image in document["images"]:
        if not isinstance(image, dict):
            raise ValueError(f"{split} COCO image is invalid")
        image_id = require_int(image.get("id"), "image id")
        filename = image.get("file_name")
        frame_id = image.get("film_room_frame_id")
        if (
            image_id in images
            or not isinstance(filename, str)
            or not filename
            or Path(filename).name != filename
            or not isinstance(frame_id, str)
            or frame_id in frame_ids
            or frame_id not in ledger_by_frame
            or ledger_by_frame[frame_id]["split"] != split
        ):
            raise ValueError(f"{split} COCO image identity is invalid")
        require_int(image.get("width"), "image width")
        require_int(image.get("height"), "image height")
        image_path = source_root / "images" / coco_split / filename
        if (
            image_path.is_symlink()
            or not image_path.is_file()
            or not within(source_root, image_path)
        ):
            raise ValueError(f"{split} COCO image bytes are invalid")
        images[image_id] = image
        frame_ids.add(frame_id)
    annotations_by_image = {image_id: [] for image_id in images}
    annotation_ids = set()
    for annotation in document["annotations"]:
        if not isinstance(annotation, dict):
            raise ValueError(f"{split} COCO annotation is invalid")
        annotation_id = require_int(annotation.get("id"), "annotation id")
        image_id = require_int(annotation.get("image_id"), "annotation image id")
        category_id = require_int(
            annotation.get("category_id"),
            "annotation category id",
        )
        bbox = annotation.get("bbox")
        if (
            annotation_id in annotation_ids
            or image_id not in images
            or category_id not in {1, 2}
            or not isinstance(bbox, list)
            or len(bbox) != 4
            or any(
                isinstance(value, bool) or not isinstance(value, (int, float))
                for value in bbox
            )
            or bbox[0] < 0
            or bbox[1] < 0
            or bbox[2] <= 0
            or bbox[3] <= 0
            or bbox[0] + bbox[2] > images[image_id]["width"] + 1e-6
            or bbox[1] + bbox[3] > images[image_id]["height"] + 1e-6
            or annotation.get("iscrowd") not in {0, 1}
            or isinstance(annotation.get("iscrowd"), bool)
            or annotation.get("ignore", 0) not in {0, 1}
            or isinstance(annotation.get("ignore", 0), bool)
        ):
            raise ValueError(f"{split} COCO annotation semantics are invalid")
        annotation_ids.add(annotation_id)
        annotations_by_image[image_id].append(annotation)
    if frame_ids != {
        frame_id
        for frame_id, row in ledger_by_frame.items()
        if row["split"] == split
    }:
        raise ValueError(f"{split} COCO images do not match the resolution ledger")
    return document, images, annotations_by_image


def prepare_arm(
    source_root: Path,
    output_root: Path,
    candidate_id: str,
    expected_export_boundary_sha256: str,
) -> dict:
    if candidate_id not in CANDIDATES:
        raise ValueError(f"unsupported detector candidate: {candidate_id}")
    source_root = source_root.resolve()
    output_root = output_root.resolve()
    if not source_root.is_dir():
        raise ValueError("Film Room COCO export root is missing")
    require_ignored_output(output_root)
    if within(source_root, output_root) or within(output_root, source_root):
        raise ValueError("source export and detector arm output may not overlap")
    if output_root.exists() and any(output_root.iterdir()):
        raise ValueError(f"detector arm output is not empty: {output_root}")
    candidate, registry_sha256 = validate_registry(candidate_id)
    boundary, ledger = validate_export_boundary(
        source_root,
        expected_export_boundary_sha256,
    )
    ledger_by_frame = {row["frame_id"]: row for row in ledger}
    validated_splits = {
        split: validate_coco_split(
            source_root,
            split,
            coco_split,
            ledger_by_frame,
            boundary["dataset_id"],
        )
        for split, coco_split in SPLITS
    }
    expected_artifact_paths = set(STATIC_EXPORT_ARTIFACTS)
    expected_source_summary = {}
    for split, coco_split in SPLITS:
        document = validated_splits[split][0]
        expected_artifact_paths.update(
            f"images/{coco_split}/{image['file_name']}"
            for image in document["images"]
        )
        if not any(
            not any(
                annotation["iscrowd"] == 1
                or annotation.get("ignore", 0) == 1
                for annotation in annotations
            )
            for annotations in validated_splits[split][2].values()
        ):
            raise ValueError(
                f"{split} has no unambiguous images for a detector arm"
            )
        uncertain_image_ids = {
            annotation["image_id"]
            for annotation in document["annotations"]
            if annotation.get("film_room_ignore_reason")
            == "uncertain-ball-state-full-frame"
        }
        expected_source_summary[split] = {
            **(
                {
                    "uncertain_frames_with_ball_supervision_ignored": len(
                        uncertain_image_ids
                    )
                }
                if uncertain_image_ids
                else {}
            ),
            "images": len(document["images"]),
            "annotations_including_ignore": len(document["annotations"]),
        }
    if set(boundary["artifact_sha256_by_path"]) != expected_artifact_paths:
        raise ValueError(
            "Film Room export artifacts do not match canonical train/validation paths"
        )
    if boundary["summary"] != expected_source_summary:
        raise ValueError("Film Room export summary does not match COCO semantics")
    output_root.mkdir(parents=True, exist_ok=True)
    category_id_mapping = CATEGORY_ID_MAPPING[candidate_id]
    output_categories = [
        {
            **category,
            "id": category_id_mapping[category["id"]],
        }
        for category in EXPECTED_CATEGORIES
    ]
    summary = {}
    output_artifacts = []
    excluded = []
    for split, coco_split in SPLITS:
        document, images, annotations_by_image = validated_splits[split]
        output_images = []
        output_annotations = []
        next_image_id = 1
        next_annotation_id = 1
        for source_image_id in sorted(images):
            image = images[source_image_id]
            annotations = annotations_by_image[source_image_id]
            ambiguous = [
                annotation
                for annotation in annotations
                if annotation["iscrowd"] == 1 or annotation.get("ignore", 0) == 1
            ]
            if ambiguous:
                excluded.append(
                    {
                        "frame_id": image["film_room_frame_id"],
                        "split": split,
                        "reasons": sorted(
                            {
                                annotation.get(
                                    "film_room_ignore_reason",
                                    "crowd-or-ignore",
                                )
                                for annotation in ambiguous
                            }
                        ),
                    }
                )
                continue
            output_image = dict(image)
            output_image["id"] = next_image_id
            output_images.append(output_image)
            source_image = (
                source_root / "images" / coco_split / image["file_name"]
            )
            destination = (
                output_root / "images" / coco_split / image["file_name"]
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_image, destination)
            output_artifacts.append(destination)
            for annotation in annotations:
                output_annotation = dict(annotation)
                output_annotation["id"] = next_annotation_id
                output_annotation["image_id"] = next_image_id
                output_annotation["category_id"] = category_id_mapping[
                    annotation["category_id"]
                ]
                output_annotations.append(output_annotation)
                next_annotation_id += 1
            next_image_id += 1
        output_document = {
            "info": {
                **document["info"],
                "film_room_detector_arm": candidate_id,
                "ambiguous_images_excluded": True,
                "source_ignore_regions_encoded": document["info"][
                    "ignore_regions_encoded"
                ],
                "ignore_regions_encoded": False,
            },
            "images": output_images,
            "annotations": output_annotations,
            "categories": output_categories,
        }
        output_annotation_path = (
            output_root / "annotations" / f"instances_{coco_split}.json"
        )
        atomic_json(output_annotation_path, output_document, overwrite=False)
        output_artifacts.append(output_annotation_path)
        summary[split] = {
            "source_images": len(images),
            "included_images": len(output_images),
            "excluded_ambiguous_images": len(images) - len(output_images),
            "included_annotations": len(output_annotations),
        }
    excluded.sort(key=lambda item: (item["split"], item["frame_id"]))
    output_sha256_by_path = {
        path.relative_to(output_root).as_posix(): sha256_file(path)
        for path in sorted(
            output_artifacts,
            key=lambda candidate_path: str(candidate_path.relative_to(output_root)),
        )
    }
    receipt = {
        "schema_version": 1,
        "evidence_kind": "ambiguity-safe-detector-training-arm",
        "candidate_id": candidate_id,
        "candidate_source_revision": candidate["source_revision"],
        "candidate_source_license": candidate["source_license"],
        "candidate_source_license_sha256": candidate[
            "source_license_sha256"
        ],
        "candidate_source_registry_sha256": registry_sha256,
        "dataset_id": boundary["dataset_id"],
        "dataset_manifest_sha256": boundary["dataset_manifest_sha256"],
        "authorization_id": boundary["authorization_id"],
        "authorization_sha256": boundary["authorization_sha256"],
        "ontology_sha256": boundary["ontology_sha256"],
        "iaa_policy_sha256": boundary["iaa_policy_sha256"],
        "resolution_ledger_sha256": boundary["resolution_ledger_sha256"],
        "source_export_boundary_sha256": sha256_file(
            source_root / "EXPORT-BOUNDARY.json"
        ),
        "expected_export_boundary_sha256": expected_export_boundary_sha256,
        "source_export_artifact_sha256_by_path": boundary[
            "artifact_sha256_by_path"
        ],
        "ambiguity_policy": (
            "exclude-any-image-containing-crowd-or-ignore-annotation"
        ),
        "trainer_category_id_mapping": {
            str(source_id): trainer_id
            for source_id, trainer_id in category_id_mapping.items()
        },
        "summary": summary,
        "excluded_images": excluded,
        "output_sha256_by_path": output_sha256_by_path,
        "included_splits": ["train", "validation"],
        "test_split_included": False,
        "checkpoint_accepted": False,
        "trainer_configuration_emitted": False,
        "model_training_performed": False,
        "production_cutover_eligible": False,
    }
    atomic_json(
        output_root / "DETECTOR-ARM-BOUNDARY.json",
        receipt,
        overwrite=False,
    )
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-export", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--candidate", choices=sorted(CANDIDATES), required=True)
    parser.add_argument(
        "--expected-export-boundary-sha256",
        required=True,
    )
    args = parser.parse_args()
    receipt = prepare_arm(
        args.source_export,
        args.output_root,
        args.candidate,
        args.expected_export_boundary_sha256,
    )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
