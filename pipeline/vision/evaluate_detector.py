#!/usr/bin/env python3
"""Common locked-split evaluator for Film Room detector candidates."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from annotation_server import DatasetStore, validate_bbox


LABEL_TO_FIELD = {"person": "persons", "volleyball": "volleyballs"}
SIZE_BANDS = ("small", "medium", "large")


def area(box: dict) -> float:
    return float(box["width"]) * float(box["height"])


def size_band(box: dict) -> str:
    normalized_area = area(box)
    if normalized_area < 0.01:
        return "small"
    if normalized_area < 0.05:
        return "medium"
    return "large"


def intersection_over_union(left: dict, right: dict) -> float:
    left_x2 = left["x"] + left["width"]
    left_y2 = left["y"] + left["height"]
    right_x2 = right["x"] + right["width"]
    right_y2 = right["y"] + right["height"]
    intersection_width = max(0.0, min(left_x2, right_x2) - max(left["x"], right["x"]))
    intersection_height = max(0.0, min(left_y2, right_y2) - max(left["y"], right["y"]))
    intersection = intersection_width * intersection_height
    union = area(left) + area(right) - intersection
    return intersection / union if union > 0 else 0.0


def match(
    ground_truth: list[dict],
    predictions: list[dict],
    iou_threshold: float,
) -> tuple[int, int, int, Counter, Counter]:
    matched_ground_truth: set[int] = set()
    true_positives = 0
    false_positives = 0
    ground_truth_by_size = Counter(size_band(box) for box in ground_truth)
    matched_by_size = Counter()
    ordered = sorted(
        predictions,
        key=lambda item: (-float(item["confidence"]), json.dumps(item["bbox"], sort_keys=True)),
    )
    for prediction in ordered:
        best_index = None
        best_iou = 0.0
        for index, truth in enumerate(ground_truth):
            if index in matched_ground_truth:
                continue
            overlap = intersection_over_union(truth, prediction["bbox"])
            if overlap > best_iou:
                best_index = index
                best_iou = overlap
        if best_index is not None and best_iou >= iou_threshold:
            matched_ground_truth.add(best_index)
            true_positives += 1
            matched_by_size[size_band(ground_truth[best_index])] += 1
        else:
            false_positives += 1
    false_negatives = len(ground_truth) - len(matched_ground_truth)
    return (
        true_positives,
        false_positives,
        false_negatives,
        ground_truth_by_size,
        matched_by_size,
    )


def validate_prediction_frame(frame: dict) -> None:
    if not isinstance(frame.get("frame_id"), str):
        raise ValueError("prediction frame_id is required")
    for field in LABEL_TO_FIELD.values():
        detections = frame.get(field)
        if not isinstance(detections, list):
            raise ValueError(f"prediction field {field} must be an array")
        for detection in detections:
            if not isinstance(detection, dict):
                raise ValueError(f"{field} detection must be an object")
            validate_bbox(detection.get("bbox"))
            confidence = detection.get("confidence")
            if (
                isinstance(confidence, bool)
                or not isinstance(confidence, (int, float))
                or not 0 <= confidence <= 1
            ):
                raise ValueError(f"{field} confidence must be normalized")


def evaluate(
    dataset_root: Path,
    predictions_path: Path,
    split: str = "validation",
    iou_threshold: float = 0.5,
) -> dict:
    store = DatasetStore(dataset_root, "verify", "detector-evaluator")
    predictions_document = json.loads(predictions_path.read_text(encoding="utf-8"))
    if predictions_document.get("schema_version") != 1:
        raise ValueError("prediction schema_version must be 1")
    engine = predictions_document.get("engine")
    if not isinstance(engine, dict) or not engine.get("id") or not engine.get("version"):
        raise ValueError("prediction engine id and version are required")
    predictions_by_frame = {}
    for frame in predictions_document.get("frames", []):
        validate_prediction_frame(frame)
        frame_id = frame["frame_id"]
        if frame_id in predictions_by_frame:
            raise ValueError(f"duplicate prediction frame: {frame_id}")
        predictions_by_frame[frame_id] = frame

    expected_frame_ids = {
        frame["frame_id"]
        for frame in store.manifest["frames"]
        if frame["split"] == split
    }
    missing_prediction_frames = sorted(expected_frame_ids - set(predictions_by_frame))
    unknown_frames = sorted(set(predictions_by_frame) - expected_frame_ids)
    if missing_prediction_frames or unknown_frames:
        raise ValueError(
            "prediction frame set must exactly match the requested split; "
            f"missing={missing_prediction_frames}, unknown={unknown_frames}"
        )

    metric_counts = {
        label: Counter(tp=0, fp=0, fn=0) for label in LABEL_TO_FIELD
    }
    truth_size_counts = {label: Counter() for label in LABEL_TO_FIELD}
    matched_size_counts = {label: Counter() for label in LABEL_TO_FIELD}
    no_ball_frames = 0
    no_ball_false_positives = 0
    frame_count = 0
    for manifest_frame in store.manifest["frames"]:
        if manifest_frame["split"] != split:
            continue
        frame_count += 1
        annotation = store.annotation(manifest_frame["frame_id"])
        if annotation["review"]["status"] != "verified":
            raise ValueError(
                f"{manifest_frame['frame_id']} is not independently verified"
            )
        predicted = predictions_by_frame[manifest_frame["frame_id"]]

        for label, field in LABEL_TO_FIELD.items():
            truth = [
                item["bbox"]
                for item in annotation["objects"]
                if item["label"] == label
            ]
            result = match(truth, predicted[field], iou_threshold)
            tp, fp, fn, truth_sizes, matched_sizes = result
            metric_counts[label]["tp"] += tp
            metric_counts[label]["fp"] += fp
            metric_counts[label]["fn"] += fn
            truth_size_counts[label].update(truth_sizes)
            matched_size_counts[label].update(matched_sizes)

        if annotation["no_volleyball_visible"]:
            no_ball_frames += 1
            no_ball_false_positives += len(predicted["volleyballs"])

    metrics = {}
    for label, counts in metric_counts.items():
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        metrics[label] = {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "f1": round(f1, 6),
            "recall_by_size": {
                band: round(
                    matched_size_counts[label][band] / truth_size_counts[label][band],
                    6,
                )
                if truth_size_counts[label][band]
                else None
                for band in SIZE_BANDS
            },
            "truth_by_size": {
                band: truth_size_counts[label][band] for band in SIZE_BANDS
            },
        }

    return {
        "evidence_kind": "synthetic-model-evaluation-on-human-verified-labels",
        "dataset_id": store.manifest["dataset_id"],
        "split": split,
        "locked_test": split == "test",
        "engine": engine,
        "iou_threshold": iou_threshold,
        "frames_evaluated": frame_count,
        "missing_prediction_frames": missing_prediction_frames,
        "unknown_prediction_frames": unknown_frames,
        "metrics": metrics,
        "no_volleyball_frames": no_ball_frames,
        "volleyball_false_positives_on_no_ball_frames": no_ball_false_positives,
        "threshold_status": "open until ground truth and historical comparator are measured",
        "model_selected": False,
        "production_cutover_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument("--iou", type=float, default=0.5)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not 0 < args.iou <= 1:
        raise SystemExit("--iou must be greater than 0 and at most 1")
    report = evaluate(args.dataset_root, args.predictions, args.split, args.iou)
    rendered = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
