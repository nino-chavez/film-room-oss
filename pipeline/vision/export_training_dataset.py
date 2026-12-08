#!/usr/bin/env python3
"""Export independently verified Film Room labels for candidate trainers.

The locked test split is deliberately not exportable from this training tool.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from annotation_server import DatasetStore
from prepare_annotation_pilot import require_ignored_output
from verify_annotation_dataset import verify


TRAINING_SPLITS = ("train", "validation")
CATEGORIES = {"person": 1, "volleyball": 2}


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def require_verified(store: DatasetStore) -> None:
    pending = []
    for frame in store.manifest["frames"]:
        if frame["split"] not in TRAINING_SPLITS:
            continue
        annotation = store.annotation(frame["frame_id"])
        if annotation["review"]["status"] != "verified":
            pending.append(frame["frame_id"])
    if pending:
        raise ValueError(
            f"{len(pending)} train/validation frames are not independently verified"
        )


def clean_output(output_root: Path) -> None:
    require_ignored_output(output_root)
    if output_root.exists() and any(output_root.iterdir()):
        raise ValueError(f"export output is not empty: {output_root}")
    output_root.mkdir(parents=True, exist_ok=True)


def copy_image(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def export_coco(store: DatasetStore, output_root: Path) -> dict:
    clean_output(output_root)
    summary = {}
    for split in TRAINING_SPLITS:
        coco_split = "val" if split == "validation" else split
        images = []
        annotations = []
        image_index = 1
        annotation_index = 1
        for frame in store.manifest["frames"]:
            if frame["split"] != split:
                continue
            source_annotation = store.annotation(frame["frame_id"])
            filename = f"{frame['frame_id']}.jpg"
            copy_image(
                store.image_path(frame["frame_id"]),
                output_root / "images" / coco_split / filename,
            )
            images.append(
                {
                    "id": image_index,
                    "file_name": filename,
                    "width": frame["width"],
                    "height": frame["height"],
                    "film_room_frame_id": frame["frame_id"],
                }
            )
            for item in source_annotation["objects"]:
                bbox = item["bbox"]
                x = bbox["x"] * frame["width"]
                y = bbox["y"] * frame["height"]
                width = bbox["width"] * frame["width"]
                height = bbox["height"] * frame["height"]
                annotations.append(
                    {
                        "id": annotation_index,
                        "image_id": image_index,
                        "category_id": CATEGORIES[item["label"]],
                        "bbox": [x, y, width, height],
                        "area": width * height,
                        "iscrowd": 0,
                    }
                )
                annotation_index += 1
            image_index += 1
        document = {
            "info": {
                "description": "Film Room-owned human-verified court detector data",
                "dataset_id": store.manifest["dataset_id"],
                "split": split,
                "test_split_included": False,
            },
            "images": images,
            "annotations": annotations,
            "categories": [
                {"id": 1, "name": "person", "supercategory": "court"},
                {"id": 2, "name": "volleyball", "supercategory": "court"},
            ],
        }
        write_json(
            output_root / "annotations" / f"instances_{coco_split}.json",
            document,
        )
        summary[split] = {
            "images": len(images),
            "annotations": len(annotations),
        }
    write_json(
        output_root / "EXPORT-BOUNDARY.json",
        {
            "format": "coco",
            "dataset_id": store.manifest["dataset_id"],
            "included_splits": list(TRAINING_SPLITS),
            "test_split_included": False,
            "ultralytics_labels_included": False,
            "summary": summary,
        },
    )
    return summary


def export_create_ml(store: DatasetStore, output_root: Path) -> dict:
    clean_output(output_root)
    summary = {}
    for split in TRAINING_SPLITS:
        destination = output_root / split
        annotations = []
        object_count = 0
        for frame in store.manifest["frames"]:
            if frame["split"] != split:
                continue
            source_annotation = store.annotation(frame["frame_id"])
            filename = f"{frame['frame_id']}.jpg"
            copy_image(store.image_path(frame["frame_id"]), destination / filename)
            objects = []
            for item in source_annotation["objects"]:
                bbox = item["bbox"]
                width = bbox["width"] * frame["width"]
                height = bbox["height"] * frame["height"]
                center_x = (bbox["x"] + bbox["width"] / 2) * frame["width"]
                center_y = (bbox["y"] + bbox["height"] / 2) * frame["height"]
                objects.append(
                    {
                        "label": item["label"],
                        "coordinates": {
                            "x": center_x,
                            "y": center_y,
                            "width": width,
                            "height": height,
                        },
                    }
                )
                object_count += 1
            annotations.append({"image": filename, "annotations": objects})
        write_json(destination / "annotations.json", annotations)
        summary[split] = {
            "images": len(annotations),
            "annotations": object_count,
        }
    write_json(
        output_root / "EXPORT-BOUNDARY.json",
        {
            "format": "create-ml",
            "coordinate_system": "pixel centers from top-left image origin",
            "dataset_id": store.manifest["dataset_id"],
            "included_splits": list(TRAINING_SPLITS),
            "test_split_included": False,
            "ultralytics_labels_included": False,
            "summary": summary,
        },
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--format", choices=("coco", "create-ml"), required=True)
    args = parser.parse_args()
    store = DatasetStore(args.dataset_root, "annotate", "training-export")
    integrity = verify(args.dataset_root, check_frame_hashes=True)
    if integrity["errors"]:
        raise SystemExit(json.dumps(integrity["errors"], indent=2))
    require_verified(store)
    summary = (
        export_coco(store, args.output_root)
        if args.format == "coco"
        else export_create_ml(store, args.output_root)
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
