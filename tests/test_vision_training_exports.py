#!/usr/bin/env python3
"""Contract tests for trainer-neutral Film Room annotation exports."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION_DIR = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION_DIR))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


server = load_module("annotation_server", VISION_DIR / "annotation_server.py")
exporter = load_module(
    "export_training_dataset",
    VISION_DIR / "export_training_dataset.py",
)


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def make_dataset(root: Path) -> server.DatasetStore:
    frames = []
    for index, split in enumerate(("train", "validation", "test"), start=1):
        frame_id = f"frv-{index:020x}"
        frame = {
            "frame_id": frame_id,
            "split": split,
            "event_alias": f"event-{split}-01",
            "clip_id": f"CLIP-{index}",
            "phase": "apex",
            "time_s": 1.0,
            "image_path": f"images/{split}/{frame_id}.jpg",
            "annotation_path": f"annotations/{split}/{frame_id}.json",
            "frame_sha256": f"{index:064x}",
            "width": 100,
            "height": 200,
        }
        frames.append(frame)
        image = root / frame["image_path"]
        image.parent.mkdir(parents=True, exist_ok=True)
        image.write_bytes(f"image-{split}".encode())
        write_json(
            root / frame["annotation_path"],
            {
                "schema_version": 1,
                "dataset_id": "film-room-owned-court-pilot-v1",
                "frame_id": frame_id,
                "revision": 2,
                "split": split,
                "event_alias": frame["event_alias"],
                "source": {
                    "clip_id": frame["clip_id"],
                    "phase": "apex",
                    "time_s": 1.0,
                    "frame_sha256": frame["frame_sha256"],
                    "width": 100,
                    "height": 200,
                },
                "objects": [
                    {
                        "id": f"person-{index}",
                        "label": "person",
                        "bbox": {
                            "x": 0.1,
                            "y": 0.2,
                            "width": 0.3,
                            "height": 0.4,
                        },
                        "provenance": "human",
                    },
                    {
                        "id": f"ball-{index}",
                        "label": "volleyball",
                        "bbox": {
                            "x": 0.7,
                            "y": 0.1,
                            "width": 0.05,
                            "height": 0.05,
                        },
                        "provenance": "human",
                    },
                ],
                "no_volleyball_visible": False,
                "review": {
                    "status": "verified",
                    "source_use_authorized": True,
                    "small_background_people_checked": True,
                    "ball_lookalikes_checked": True,
                    "annotator": "human-a",
                    "annotated_at": "2026-07-25T00:00:00+00:00",
                    "verifier": "human-b",
                    "verified_at": "2026-07-25T00:01:00+00:00",
                },
            },
        )
    write_json(
        root / "manifest.json",
        {
            "dataset_id": "film-room-owned-court-pilot-v1",
            "production_cutover_eligible": False,
            "labels_from_comparator": False,
            "frames": frames,
        },
    )
    return server.DatasetStore(root, "annotate", "export-test")


def main() -> None:
    try:
        exporter.clean_output(ROOT / "tracked-private-training-export")
    except ValueError as error:
        assert "not gitignored" in str(error)
    else:
        raise AssertionError("private frames could be exported into a tracked path")

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        store = make_dataset(root / "dataset")
        exporter.require_verified(store)

        coco_root = root / "coco"
        coco_summary = exporter.export_coco(store, coco_root)
        assert coco_summary == {
            "train": {"images": 1, "annotations": 2},
            "validation": {"images": 1, "annotations": 2},
        }
        assert not (coco_root / "images" / "test").exists()
        coco_train = json.loads(
            (coco_root / "annotations" / "instances_train.json").read_text()
        )
        assert coco_train["annotations"][0]["bbox"] == [10.0, 40.0, 30.0, 80.0]
        assert coco_train["info"]["test_split_included"] is False

        create_root = root / "create-ml"
        create_summary = exporter.export_create_ml(store, create_root)
        assert create_summary == coco_summary
        assert not (create_root / "test").exists()
        create_train = json.loads(
            (create_root / "train" / "annotations.json").read_text()
        )
        coordinates = create_train[0]["annotations"][0]["coordinates"]
        assert coordinates == {
            "x": 25.0,
            "y": 80.0,
            "width": 30.0,
            "height": 80.0,
        }
        boundary = json.loads((create_root / "EXPORT-BOUNDARY.json").read_text())
        assert boundary["test_split_included"] is False
        assert boundary["ultralytics_labels_included"] is False

        first_train = next(
            frame for frame in store.manifest["frames"] if frame["split"] == "train"
        )
        annotation_path = store.annotation_path(first_train["frame_id"])
        annotation = json.loads(annotation_path.read_text())
        annotation["review"]["status"] = "annotated"
        write_json(annotation_path, annotation)
        try:
            exporter.require_verified(store)
        except ValueError as error:
            assert "not independently verified" in str(error)
        else:
            raise AssertionError("training export accepted an unverified label")

    print("Film Room Vision training exports: PASS")


if __name__ == "__main__":
    main()
