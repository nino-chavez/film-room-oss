#!/usr/bin/env python3
"""Metric tests for the common Film Room detector evaluator."""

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


evaluator = load_module("evaluate_detector", VISION_DIR / "evaluate_detector.py")


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def make_dataset(root: Path) -> list[str]:
    frames = []
    frame_ids = []
    for index, no_ball in enumerate((False, True), start=1):
        frame_id = f"frv-{index:020x}"
        frame_ids.append(frame_id)
        frame = {
            "frame_id": frame_id,
            "split": "test",
            "event_alias": "event-test-01",
            "clip_id": f"CLIP-{index}",
            "phase": "apex",
            "time_s": float(index),
            "image_path": f"images/test/{frame_id}.jpg",
            "annotation_path": f"annotations/test/{frame_id}.json",
            "frame_sha256": f"{index:064x}",
            "width": 100,
            "height": 100,
        }
        frames.append(frame)
        image = root / frame["image_path"]
        image.parent.mkdir(parents=True, exist_ok=True)
        image.write_bytes(b"image")
        objects = [
            {
                "id": f"person-{index}",
                "label": "person",
                "bbox": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.5},
                "provenance": "human",
            }
        ]
        if not no_ball:
            objects.append(
                {
                    "id": "ball-1",
                    "label": "volleyball",
                    "bbox": {
                        "x": 0.6,
                        "y": 0.2,
                        "width": 0.05,
                        "height": 0.05,
                    },
                    "provenance": "human",
                }
            )
        write_json(
            root / frame["annotation_path"],
            {
                "schema_version": 1,
                "dataset_id": "film-room-owned-court-pilot-v1",
                "frame_id": frame_id,
                "revision": 2,
                "split": "test",
                "event_alias": "event-test-01",
                "source": {
                    "clip_id": frame["clip_id"],
                    "phase": "apex",
                    "time_s": float(index),
                    "frame_sha256": frame["frame_sha256"],
                    "width": 100,
                    "height": 100,
                },
                "objects": objects,
                "no_volleyball_visible": no_ball,
                "review": {
                    "status": "verified",
                    "source_use_authorized": True,
                    "small_background_people_checked": True,
                    "ball_lookalikes_checked": True,
                    "annotator": "human-a",
                    "verifier": "human-b",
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
    return frame_ids


def main() -> None:
    assert evaluator.intersection_over_union(
        {"x": 0, "y": 0, "width": 1, "height": 1},
        {"x": 0.5, "y": 0.5, "width": 0.5, "height": 0.5},
    ) == 0.25
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        frame_ids = make_dataset(root / "dataset")
        predictions = {
            "schema_version": 1,
            "engine": {"id": "candidate-a", "version": "abc123"},
            "frames": [
                {
                    "frame_id": frame_ids[0],
                    "persons": [
                        {
                            "bbox": {
                                "x": 0.1,
                                "y": 0.1,
                                "width": 0.2,
                                "height": 0.5,
                            },
                            "confidence": 0.9,
                        }
                    ],
                    "volleyballs": [
                        {
                            "bbox": {
                                "x": 0.6,
                                "y": 0.2,
                                "width": 0.05,
                                "height": 0.05,
                            },
                            "confidence": 0.8,
                        }
                    ],
                },
                {
                    "frame_id": frame_ids[1],
                    "persons": [],
                    "volleyballs": [
                        {
                            "bbox": {
                                "x": 0.2,
                                "y": 0.2,
                                "width": 0.05,
                                "height": 0.05,
                            },
                            "confidence": 0.7,
                        }
                    ],
                },
            ],
        }
        prediction_path = root / "predictions.json"
        write_json(prediction_path, predictions)
        report = evaluator.evaluate(root / "dataset", prediction_path, split="test")
        assert report["metrics"]["person"]["true_positives"] == 1
        assert report["metrics"]["person"]["false_negatives"] == 1
        assert report["metrics"]["person"]["recall"] == 0.5
        assert report["metrics"]["volleyball"]["true_positives"] == 1
        assert report["metrics"]["volleyball"]["false_positives"] == 1
        assert report["metrics"]["volleyball"]["precision"] == 0.5
        assert report["volleyball_false_positives_on_no_ball_frames"] == 1
        assert report["locked_test"] is True
        assert report["model_selected"] is False
        assert report["production_cutover_eligible"] is False

        predictions["frames"].pop()
        write_json(prediction_path, predictions)
        try:
            evaluator.evaluate(root / "dataset", prediction_path, split="test")
        except ValueError as error:
            assert "exactly match" in str(error)
        else:
            raise AssertionError("missing predictions were silently scored as empty")

    print("Film Room Vision detector evaluator: PASS")


if __name__ == "__main__":
    main()
