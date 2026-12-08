#!/usr/bin/env python3
"""Validation-first evaluator for resolved Film Room Vision v2 evidence."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import math
import os
import random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from annotation_server import atomic_json, validate_bbox
from annotation_server_v2 import (
    DatasetStoreV2,
    center_distance_px,
    dataset_definition_sha256,
    intersection_over_union,
    require_timestamp,
    sha256_file,
)
from export_training_dataset_v2 import (
    RESOLVED_STATES,
    canonical_attempt,
    require_blind_iaa_boundary,
)
from prepare_annotation_pilot import require_ignored_output
from append_uniform_controls_v2 import DEFAULT_FRAMES_PER_EVENT


LABEL_FIELDS = {"person": "persons", "volleyball": "volleyballs"}
ROOT = Path(__file__).resolve().parents[2]
SCORE_POLICY_PATH = ROOT / "research" / "vision-models" / "score-policy-v2.json"
SCORE_POLICY = json.loads(SCORE_POLICY_PATH.read_text(encoding="utf-8"))
DEFAULT_THRESHOLDS = tuple(SCORE_POLICY["sweep_thresholds"])
EVALUATION_REPORT_KEYS = {
    "evidence_kind",
    "dataset_id",
    "dataset_manifest_sha256",
    "dataset_definition_sha256",
    "annotation_snapshot_sha256",
    "annotation_sha256_by_frame",
    "predictions_sha256",
    "split",
    "locked_test",
    "locked_test_use_identity",
    "engine",
    "inference",
    "counts",
    "score_sweeps",
    "ap50",
    "ap50_by_sampling_source",
    "selected_operating_point",
    "selected_operating_point_by_sampling_source",
    "detail_by_threshold",
    "event_generalization_supported",
    "model_selected",
    "production_cutover_eligible",
}
LOCKED_TEST_LEDGER_KEYS = {"schema_version", "uses"}
LOCKED_TEST_USE_KEYS = {
    "reservation_id",
    "identity_sha256",
    "slot",
    "selection_receipt_sha256",
    "predictions_sha256",
    "prior_ledger_sha256",
    "report_path",
    "state",
    "recorded_at",
    "publication_intent_at",
    "completed_at",
    "recovered_at",
    "expected_report_sha256",
    "report_sha256",
    "failure",
    "dataset_id",
    "dataset_definition_sha256",
    "engine_id",
    "model_sha256",
    "config_sha256",
    "score_policy_id",
}
LOCKED_TEST_READINESS_KEYS = {
    "schema_version",
    "evidence_kind",
    "dataset_id",
    "dataset_definition_sha256",
    "split",
    "frame_count",
    "frame_ids",
    "annotation_snapshot_sha256",
    "annotation_sha256_by_frame",
    "all_frames_resolved",
    "human_evidence",
    "model_evaluation_eligible",
    "production_cutover_eligible",
}
SCORE_POLICY_SHA256 = sha256_file(SCORE_POLICY_PATH)


def require_hash(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be a lowercase SHA-256")
    return value


def validate_predictions(document: object) -> dict:
    expected = {
        "schema_version",
        "dataset_id",
        "dataset_definition_sha256",
        "split",
        "engine",
        "inference",
        "frames",
    }
    if not isinstance(document, dict) or set(document) != expected:
        raise ValueError("prediction document fields are invalid")
    if document["schema_version"] != 2:
        raise ValueError("prediction schema_version must be 2")
    require_hash(
        document["dataset_definition_sha256"],
        "dataset_definition_sha256",
    )
    if document["split"] not in {"validation", "test"}:
        raise ValueError("prediction split is invalid")
    engine = document["engine"]
    if not isinstance(engine, dict) or set(engine) != {
        "id",
        "version",
        "model_sha256",
        "checkpoint_license",
    }:
        raise ValueError("prediction engine fields are invalid")
    for name in ("id", "version", "checkpoint_license"):
        if not isinstance(engine[name], str) or not engine[name].strip():
            raise ValueError(f"engine.{name} is required")
    require_hash(engine["model_sha256"], "engine.model_sha256")
    inference = document["inference"]
    if not isinstance(inference, dict) or set(inference) != {
        "config_sha256",
        "score_policy_id",
        "score_policy_sha256",
        "minimum_emitted_score",
        "selected_operating_thresholds",
    }:
        raise ValueError("prediction inference fields are invalid")
    require_hash(inference["config_sha256"], "inference.config_sha256")
    if (
        inference["score_policy_id"] != SCORE_POLICY["score_policy_id"]
        or inference["score_policy_sha256"] != SCORE_POLICY_SHA256
    ):
        raise ValueError("prediction score policy does not match frozen v2 policy")
    minimum = inference["minimum_emitted_score"]
    if minimum != SCORE_POLICY["minimum_emitted_score"]:
        raise ValueError("prediction emitted-score floor does not match frozen policy")
    selected = inference["selected_operating_thresholds"]
    if not isinstance(selected, dict) or set(selected) != set(LABEL_FIELDS):
        raise ValueError("selected operating thresholds are required for both classes")
    for label, threshold in selected.items():
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not 0 <= threshold <= 1:
            raise ValueError(f"selected threshold for {label} is invalid")
    frames = document["frames"]
    if not isinstance(frames, list):
        raise ValueError("prediction frames must be an array")
    seen = set()
    for frame in frames:
        if not isinstance(frame, dict) or set(frame) != {
            "frame_id",
            "persons",
            "volleyballs",
        }:
            raise ValueError("prediction frame fields are invalid")
        frame_id = frame["frame_id"]
        if not isinstance(frame_id, str) or not frame_id:
            raise ValueError("prediction frame_id is required")
        if frame_id in seen:
            raise ValueError(f"duplicate prediction frame: {frame_id}")
        seen.add(frame_id)
        for field in LABEL_FIELDS.values():
            detections = frame[field]
            if not isinstance(detections, list):
                raise ValueError(f"prediction {field} must be an array")
            for detection in detections:
                if not isinstance(detection, dict) or set(detection) != {
                    "bbox",
                    "confidence",
                }:
                    raise ValueError(f"{field} detection fields are invalid")
                validate_bbox(detection["bbox"])
                confidence = detection["confidence"]
                if (
                    isinstance(confidence, bool)
                    or not isinstance(confidence, (int, float))
                    or not 0 <= confidence <= 1
                    or confidence < minimum
                ):
                    raise ValueError(
                        f"{field} confidence is below the declared emitted-score floor"
                    )
    return document


def overlap_fraction(box: dict, region: dict) -> float:
    x1 = max(box["x"], region["x"])
    y1 = max(box["y"], region["y"])
    x2 = min(box["x"] + box["width"], region["x"] + region["width"])
    y2 = min(box["y"] + box["height"], region["y"] + region["height"])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    prediction_area = box["width"] * box["height"]
    return intersection / prediction_area if prediction_area else 0.0


def size_band(box: dict, source: dict, label: str) -> str:
    width = box["width"] * source["width"]
    height = box["height"] * source["height"]
    if label == "volleyball":
        diameter = min(width, height)
        if diameter < 12:
            return "tiny"
        if diameter < 24:
            return "small"
        return "large"
    if height < 64 or width < 16:
        return "small"
    if height < 192:
        return "medium"
    return "large"


def match_frame(
    truth: list[dict],
    predictions: list[dict],
    source: dict,
    label: str,
    ignore_regions: list[dict],
    threshold: float,
) -> tuple[Counter, list[dict]]:
    eligible_predictions = [
        prediction
        for prediction in predictions
        if prediction["confidence"] >= threshold
    ]
    eligible_predictions.sort(key=lambda item: -item["confidence"])
    matched_truth = set()
    rows = []
    counts = Counter(tp=0, fp=0, fn=0, ignored=0)
    for prediction in eligible_predictions:
        best_index = None
        best_iou = -1.0
        best_distance = math.inf
        for index, item in enumerate(truth):
            if index in matched_truth:
                continue
            iou = intersection_over_union(item["bbox"], prediction["bbox"])
            distance = center_distance_px(item["bbox"], prediction["bbox"], source)
            truth_area = item["bbox"]["width"] * item["bbox"]["height"]
            prediction_area = (
                prediction["bbox"]["width"] * prediction["bbox"]["height"]
            )
            area_ratio = (
                min(truth_area, prediction_area)
                / max(truth_area, prediction_area)
                if truth_area and prediction_area
                else 0.0
            )
            truth_diameter = min(
                item["bbox"]["width"] * source["width"],
                item["bbox"]["height"] * source["height"],
            )
            prediction_diameter = min(
                prediction["bbox"]["width"] * source["width"],
                prediction["bbox"]["height"] * source["height"],
            )
            tiny_center_match = (
                label == "volleyball"
                and distance <= 8
                and max(truth_diameter, prediction_diameter) <= 24
                and area_ratio >= 0.5
            )
            eligible = iou >= 0.5 or tiny_center_match
            if eligible and (iou > best_iou or (iou == best_iou and distance < best_distance)):
                best_index = index
                best_iou = iou
                best_distance = distance
        if best_index is None:
            if any(
                overlap_fraction(prediction["bbox"], region["bbox"]) >= 0.5
                for region in ignore_regions
            ):
                counts["ignored"] += 1
                rows.append(
                    {
                        "result": "ignored",
                        "confidence": prediction["confidence"],
                        "bbox": prediction["bbox"],
                    }
                )
                continue
            counts["fp"] += 1
            rows.append(
                {
                    "result": "fp",
                    "confidence": prediction["confidence"],
                    "bbox": prediction["bbox"],
                }
            )
            continue
        matched_truth.add(best_index)
        counts["tp"] += 1
        truth_item = truth[best_index]
        rows.append(
            {
                "result": "tp",
                "confidence": prediction["confidence"],
                "iou": best_iou,
                "center_distance_px": best_distance,
                "size_band": size_band(truth_item["bbox"], source, label),
            }
        )
    counts["fn"] = len(truth) - len(matched_truth)
    for index, item in enumerate(truth):
        if index not in matched_truth:
            rows.append(
                {
                    "result": "fn",
                    "confidence": None,
                    "size_band": size_band(item["bbox"], source, label),
                }
            )
    return counts, rows


def metrics(counts: Counter) -> dict:
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "ignored_predictions": counts["ignored"],
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
    }


def interpolated_ap(points: list[tuple[float, float]]) -> float:
    """COCO-style 101-point interpolated PR area for one IoU threshold."""
    if not points:
        return 0.0
    values = []
    for index in range(101):
        recall_threshold = index / 100
        values.append(
            max(
                (
                    precision
                    for recall, precision in points
                    if recall >= recall_threshold
                ),
                default=0.0,
            )
        )
    return round(sum(values) / len(values), 6)


def exact_ap50(
    expected_frames: list[dict],
    canonical: dict[str, dict],
    predictions_by_frame: dict[str, dict],
    label: str,
    sampling_source: str | None = None,
) -> dict:
    field = LABEL_FIELDS[label]
    ground_truth = {}
    ignore = {}
    detections = []
    total_truth = 0
    for frame in expected_frames:
        if (
            sampling_source is not None
            and frame.get("sampling_source") != sampling_source
        ):
            continue
        attempt = canonical[frame["frame_id"]]
        if label == "volleyball" and attempt["ball_state"] == "uncertain":
            continue
        truth = [
            item for item in attempt["objects"] if item["label"] == label
        ]
        ground_truth[frame["frame_id"]] = truth
        total_truth += len(truth)
        ignore[frame["frame_id"]] = [
            item
            for item in attempt["ignore_regions"]
            if label in item["applies_to"]
        ]
        for detection in predictions_by_frame[frame["frame_id"]][field]:
            detections.append((detection["confidence"], frame["frame_id"], detection))
    detections.sort(
        key=lambda item: (
            -item[0],
            item[1],
            json.dumps(item[2]["bbox"], sort_keys=True, separators=(",", ":")),
        )
    )
    matched = defaultdict(set)
    true_positives = 0
    false_positives = 0
    ignored_predictions = 0
    points = []
    for _, frame_id, detection in detections:
        best_index = None
        best_iou = -1.0
        for index, truth in enumerate(ground_truth[frame_id]):
            if index in matched[frame_id]:
                continue
            iou = intersection_over_union(truth["bbox"], detection["bbox"])
            if iou >= 0.5 and iou > best_iou:
                best_index = index
                best_iou = iou
        if best_index is not None:
            matched[frame_id].add(best_index)
            true_positives += 1
        elif any(
            overlap_fraction(detection["bbox"], region["bbox"]) >= 0.5
            for region in ignore[frame_id]
        ):
            ignored_predictions += 1
            continue
        else:
            false_positives += 1
        precision = true_positives / (true_positives + false_positives)
        recall = true_positives / total_truth if total_truth else 0.0
        points.append((recall, precision))
    return {
        "iou_threshold": 0.5,
        "matching": "IoU only; ball center-distance exception is excluded",
        "value": interpolated_ap(points) if total_truth else None,
        "truth_instances": total_truth,
        "scored_predictions": true_positives + false_positives,
        "ignored_predictions": ignored_predictions,
    }


def percentile(values: list[float], proportion: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = round((len(ordered) - 1) * proportion)
    return ordered[index]


def cluster_bootstrap(
    clip_counts: dict[str, Counter],
    seed: int = 4402,
    repetitions: int = 2000,
) -> dict:
    clips = sorted(clip_counts)
    if not clips:
        return {
            "unit": "clip-with-event-qualified-id",
            "clusters": 0,
            "repetitions": repetitions,
            "valid_repetitions": 0,
            "dropped_zero_truth_repetitions": repetitions,
            "positive_truth_clusters": 0,
            "precision_95": None,
            "recall_95": None,
            "f1_95": None,
            "interval_informative": False,
        }
    generator = random.Random(seed)
    samples = {"precision": [], "recall": [], "f1": []}
    dropped_zero_truth = 0
    for _ in range(repetitions):
        total = Counter()
        for _ in clips:
            total.update(clip_counts[generator.choice(clips)])
        if total["tp"] + total["fn"] == 0:
            dropped_zero_truth += 1
            continue
        result = metrics(total)
        for name in samples:
            samples[name].append(result[name])
    positive_truth_clusters = sum(
        counts["tp"] + counts["fn"] > 0 for counts in clip_counts.values()
    )
    interval = lambda name: (
        [
            round(percentile(samples[name], 0.025), 6),
            round(percentile(samples[name], 0.975), 6),
        ]
        if samples[name]
        else None
    )
    return {
        "unit": "clip-with-event-qualified-id",
        "clusters": len(clips),
        "seed": seed,
        "repetitions": repetitions,
        "valid_repetitions": len(samples["recall"]),
        "dropped_zero_truth_repetitions": dropped_zero_truth,
        "positive_truth_clusters": positive_truth_clusters,
        "precision_95": interval("precision"),
        "recall_95": interval("recall"),
        "f1_95": interval("f1"),
        "event_generalization_supported": False,
        "interval_informative": (
            positive_truth_clusters >= 2 and bool(samples["recall"])
        ),
    }


def validate_selection_receipt(
    store: DatasetStoreV2,
    receipt: object,
    predictions: dict,
    slot: str,
    ledger_value: str,
) -> dict:
    expected = {
        "schema_version",
        "receipt_id",
        "dataset_id",
        "dataset_definition_sha256",
        "slot",
        "engine",
        "inference",
        "validation_report_path",
        "validation_report_sha256",
        "validation_predictions_path",
        "validation_annotation_snapshot_sha256",
        "validation_predictions_sha256",
        "score_policy_sha256",
        "selected_metric",
        "locked_test_use_ledger_path",
        "locked_test_use_ledger_initial_sha256",
        "locked_test_readiness_receipt_path",
        "locked_test_readiness_receipt_sha256",
        "test_annotation_snapshot_sha256",
        "selected_by",
        "selected_at",
        "authorized_for_locked_test",
        "note",
    }
    if not isinstance(receipt, dict) or set(receipt) != expected:
        raise ValueError("locked-test selection receipt fields are invalid")
    if receipt["schema_version"] != 1:
        raise ValueError("locked-test selection receipt schema_version must be 1")
    if slot not in {"selected-candidate", "incumbent-comparator"}:
        raise ValueError("locked-test selection slot is invalid")
    if (
        receipt["dataset_id"] != predictions["dataset_id"]
        or receipt["dataset_definition_sha256"]
        != predictions["dataset_definition_sha256"]
        or receipt["slot"] != slot
        or receipt["engine"] != predictions["engine"]
        or receipt["inference"] != predictions["inference"]
        or receipt["score_policy_sha256"] != SCORE_POLICY_SHA256
        or receipt["selected_metric"] != "selected_operating_point"
        or receipt["locked_test_use_ledger_path"] != ledger_value
        or receipt["locked_test_readiness_receipt_path"]
        != store.manifest.get("locked_test_readiness_receipt_path")
        or receipt["locked_test_readiness_receipt_sha256"]
        != store.manifest.get("locked_test_readiness_receipt_sha256")
        or receipt["authorized_for_locked_test"] is not True
    ):
        raise ValueError("locked-test selection receipt does not bind predictions")
    for field in ("receipt_id", "selected_by", "selected_at", "note"):
        if not isinstance(receipt[field], str) or not receipt[field].strip():
            raise ValueError(f"locked-test selection receipt {field} is required")
    require_timestamp(receipt["selected_at"], "locked-test selection selected_at")
    require_hash(
        receipt["validation_report_sha256"],
        "selection.validation_report_sha256",
    )
    require_hash(
        receipt["validation_annotation_snapshot_sha256"],
        "selection.validation_annotation_snapshot_sha256",
    )
    require_hash(
        receipt["validation_predictions_sha256"],
        "selection.validation_predictions_sha256",
    )
    require_hash(
        receipt["locked_test_use_ledger_initial_sha256"],
        "selection.locked_test_use_ledger_initial_sha256",
    )
    if (
        receipt["locked_test_use_ledger_initial_sha256"]
        != LOCKED_TEST_LEDGER_GENESIS_SHA256
    ):
        raise ValueError(
            "selection must bind the canonical pristine locked-test ledger"
        )
    require_hash(
        receipt["locked_test_readiness_receipt_sha256"],
        "selection.locked_test_readiness_receipt_sha256",
    )
    require_hash(
        receipt["test_annotation_snapshot_sha256"],
        "selection.test_annotation_snapshot_sha256",
    )
    report_path = store.root / receipt["validation_report_path"]
    if not report_path.is_file() or not report_path.resolve().is_relative_to(
        store.root
    ):
        raise ValueError("locked-test validation report escapes the dataset")
    report_bytes = report_path.read_bytes()
    if (
        hashlib.sha256(report_bytes).hexdigest()
        != receipt["validation_report_sha256"]
    ):
        raise ValueError("locked-test validation report hash mismatch")
    validation_predictions_path = (
        store.root / receipt["validation_predictions_path"]
    )
    if (
        not validation_predictions_path.is_file()
        or not validation_predictions_path.resolve().is_relative_to(store.root)
    ):
        raise ValueError(
            "locked-test validation predictions escape the dataset"
        )
    validation_prediction_bytes = validation_predictions_path.read_bytes()
    if (
        hashlib.sha256(validation_prediction_bytes).hexdigest()
        != receipt["validation_predictions_sha256"]
    ):
        raise ValueError("locked-test validation predictions hash mismatch")
    try:
        retained_predictions = validate_predictions(
            json.loads(validation_prediction_bytes)
        )
        report = json.loads(report_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(
            "locked-test retained validation evidence is not valid JSON"
        ) from error
    if (
        retained_predictions["split"] != "validation"
        or retained_predictions["dataset_id"] != predictions["dataset_id"]
        or retained_predictions["dataset_definition_sha256"]
        != predictions["dataset_definition_sha256"]
        or retained_predictions["engine"] != predictions["engine"]
        or retained_predictions["inference"] != predictions["inference"]
        or
        not isinstance(report, dict)
        or set(report) != EVALUATION_REPORT_KEYS
        or report.get("evidence_kind")
        != "model-evaluation-on-receipt-gated-v2-labels"
        or report.get("split") != "validation"
        or report.get("locked_test") is not False
        or report.get("dataset_id") != predictions["dataset_id"]
        or report.get("dataset_definition_sha256")
        != predictions["dataset_definition_sha256"]
        or report.get("annotation_snapshot_sha256")
        != receipt["validation_annotation_snapshot_sha256"]
        or report.get("predictions_sha256")
        != receipt["validation_predictions_sha256"]
        or report.get("engine") != predictions["engine"]
        or report.get("inference") != predictions["inference"]
        or receipt["selected_metric"] not in report
        or not isinstance(report.get(receipt["selected_metric"]), dict)
        or report.get("production_cutover_eligible") is not False
    ):
        raise ValueError(
            "locked-test selection does not bind a valid validation report"
        )
    require_hash(
        report["dataset_manifest_sha256"],
        "retained validation report dataset_manifest_sha256",
    )
    validation_hashes = {
        frame["frame_id"]: sha256_file(store.annotation_path(frame["frame_id"]))
        for frame in store.manifest["frames"]
        if frame["split"] == "validation"
    }
    current_validation_snapshot = hashlib.sha256(
        json.dumps(
            validation_hashes,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    if (
        current_validation_snapshot
        != receipt["validation_annotation_snapshot_sha256"]
    ):
        raise ValueError(
            "validation annotations changed after locked-test selection"
        )
    readiness_path = store.root / receipt["locked_test_readiness_receipt_path"]
    if (
        not readiness_path.is_file()
        or not readiness_path.resolve().is_relative_to(store.root)
    ):
        raise ValueError("locked-test readiness receipt escapes the dataset")
    readiness_bytes = readiness_path.read_bytes()
    if (
        hashlib.sha256(readiness_bytes).hexdigest()
        != receipt["locked_test_readiness_receipt_sha256"]
    ):
        raise ValueError("locked-test readiness receipt hash mismatch")
    try:
        readiness = json.loads(readiness_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("locked-test readiness receipt is not valid JSON") from error
    expected_test_frames = [
        frame for frame in store.manifest["frames"] if frame["split"] == "test"
    ]
    expected_test_ids = sorted(frame["frame_id"] for frame in expected_test_frames)
    current_test_hashes = {
        frame["frame_id"]: sha256_file(store.annotation_path(frame["frame_id"]))
        for frame in expected_test_frames
    }
    current_test_snapshot = hashlib.sha256(
        json.dumps(
            current_test_hashes,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    if (
        not isinstance(readiness, dict)
        or set(readiness) != LOCKED_TEST_READINESS_KEYS
        or readiness["schema_version"] != 1
        or readiness["evidence_kind"]
        != "annotation-campaign-locked-test-readiness-no-label-semantics"
        or readiness["dataset_id"] != predictions["dataset_id"]
        or readiness["dataset_definition_sha256"]
        != predictions["dataset_definition_sha256"]
        or readiness["split"] != "test"
        or readiness["frame_count"] != len(expected_test_frames)
        or readiness["frame_ids"] != expected_test_ids
        or readiness["annotation_sha256_by_frame"]
        != dict(sorted(current_test_hashes.items()))
        or readiness["annotation_snapshot_sha256"] != current_test_snapshot
        or receipt["test_annotation_snapshot_sha256"] != current_test_snapshot
        or readiness["all_frames_resolved"] is not True
        or readiness["human_evidence"] is not False
        or readiness["model_evaluation_eligible"] is not False
        or readiness["production_cutover_eligible"] is not False
    ):
        raise ValueError(
            "locked-test readiness receipt is stale or structurally invalid"
        )
    recomputed = _evaluate_locked(
        store,
        validation_predictions_path,
        "validation",
        DEFAULT_THRESHOLDS,
        None,
        None,
    )
    recomputed["dataset_manifest_sha256"] = report["dataset_manifest_sha256"]
    if recomputed != report:
        raise ValueError(
            "locked-test validation report does not reproduce from retained evidence"
        )
    return receipt


def test_use_identity(predictions: dict, slot: str) -> str:
    identity = {
        "dataset_id": predictions["dataset_id"],
        "dataset_definition_sha256": predictions["dataset_definition_sha256"],
        "split": predictions["split"],
        "slot": slot,
    }
    encoded = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def json_document_bytes(document: object) -> bytes:
    return (json.dumps(document, indent=2) + "\n").encode()


EMPTY_LOCKED_TEST_LEDGER = {"schema_version": 1, "uses": []}
EMPTY_LOCKED_TEST_LEDGER_BYTES = json_document_bytes(
    EMPTY_LOCKED_TEST_LEDGER
)
LOCKED_TEST_LEDGER_GENESIS_SHA256 = hashlib.sha256(
    EMPTY_LOCKED_TEST_LEDGER_BYTES
).hexdigest()


def load_locked_test_ledger(path: Path, initial_sha256: str) -> dict:
    ledger_bytes = path.read_bytes()
    try:
        ledger = json.loads(ledger_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("locked-test use ledger is not valid JSON") from error
    if ledger_bytes != json_document_bytes(ledger):
        raise ValueError("locked-test use ledger bytes are not canonical")
    return validate_locked_test_ledger(
        ledger,
        initial_sha256,
        hashlib.sha256(ledger_bytes).hexdigest(),
    )


def validate_locked_test_ledger(
    ledger: object,
    initial_sha256: str,
    current_file_sha256: str,
) -> dict:
    if (
        not isinstance(ledger, dict)
        or set(ledger) != LOCKED_TEST_LEDGER_KEYS
        or ledger.get("schema_version") != 1
        or not isinstance(ledger.get("uses"), list)
    ):
        raise ValueError("locked-test use ledger is invalid")
    require_hash(initial_sha256, "locked-test initial ledger sha256")
    if initial_sha256 != LOCKED_TEST_LEDGER_GENESIS_SHA256:
        raise ValueError(
            "locked-test selection does not bind the canonical pristine ledger"
        )
    prefix = {"schema_version": 1, "uses": []}
    seen_slots = set()
    seen_reports = set()
    for item in ledger["uses"]:
        if not isinstance(item, dict) or set(item) != LOCKED_TEST_USE_KEYS:
            raise ValueError("locked-test use ledger entry is invalid")
        if item["slot"] in seen_slots:
            raise ValueError("locked-test use ledger repeats a slot")
        if item["report_path"] in seen_reports:
            raise ValueError("locked-test use ledger repeats a report path")
        seen_slots.add(item["slot"])
        seen_reports.add(item["report_path"])
        expected_prior = hashlib.sha256(json_document_bytes(prefix)).hexdigest()
        if item["prior_ledger_sha256"] != expected_prior:
            raise ValueError("locked-test use ledger hash chain is invalid")
        require_hash(item["identity_sha256"], "locked-test identity sha256")
        if (
            not isinstance(item["reservation_id"], str)
            or not item["reservation_id"].strip()
        ):
            raise ValueError("locked-test reservation id is required")
        require_hash(
            item["selection_receipt_sha256"],
            "locked-test selection receipt sha256",
        )
        require_hash(item["predictions_sha256"], "locked-test predictions sha256")
        require_hash(item["model_sha256"], "locked-test model sha256")
        require_hash(item["config_sha256"], "locked-test config sha256")
        require_timestamp(item["recorded_at"], "locked-test recorded_at")
        if item["state"] == "reserved":
            if (
                item["publication_intent_at"] is not None
                or item["completed_at"] is not None
                or item["recovered_at"] is not None
                or item["expected_report_sha256"] is not None
                or item["report_sha256"] is not None
                or item["failure"] is not None
            ):
                raise ValueError("reserved locked-test use has completion evidence")
        elif item["state"] == "publishing":
            if (
                not isinstance(item["publication_intent_at"], str)
                or item["completed_at"] is not None
                or item["recovered_at"] is not None
                or item["report_sha256"] is not None
                or item["failure"] is not None
            ):
                raise ValueError("publishing locked-test use is incomplete")
            require_timestamp(
                item["publication_intent_at"],
                "locked-test publication_intent_at",
            )
            require_hash(
                item["expected_report_sha256"],
                "locked-test expected report sha256",
            )
        elif item["state"] == "completed":
            if (
                not isinstance(item["publication_intent_at"], str)
                or not isinstance(item["completed_at"], str)
                or not item["completed_at"].strip()
            ):
                raise ValueError("completed locked-test use lacks completed_at")
            require_timestamp(
                item["publication_intent_at"],
                "locked-test publication_intent_at",
            )
            require_timestamp(item["completed_at"], "locked-test completed_at")
            if item["recovered_at"] is not None:
                require_timestamp(
                    item["recovered_at"],
                    "locked-test recovered_at",
                )
            require_hash(
                item["expected_report_sha256"],
                "locked-test expected report sha256",
            )
            require_hash(item["report_sha256"], "locked-test report sha256")
            if (
                item["report_sha256"] != item["expected_report_sha256"]
                or item["failure"] is not None
            ):
                raise ValueError("completed locked-test use has a failure")
        elif item["state"] == "failed-after-open":
            if (
                item["publication_intent_at"] is not None
                or not isinstance(item["completed_at"], str)
                or not item["completed_at"].strip()
                or item["recovered_at"] is not None
                or item["expected_report_sha256"] is not None
                or not isinstance(item["failure"], str)
                or not item["failure"].strip()
                or item["report_sha256"] is not None
            ):
                raise ValueError("failed locked-test use is incomplete")
            require_timestamp(item["completed_at"], "locked-test completed_at")
        else:
            raise ValueError("locked-test use state is invalid")
        prefix["uses"].append(item)
    if ledger["uses"]:
        if ledger["uses"][0]["prior_ledger_sha256"] != initial_sha256:
            raise ValueError(
                "locked-test ledger does not descend from the selected initial state"
            )
    elif current_file_sha256 != initial_sha256:
        raise ValueError(
            "canonical locked-test ledger does not match its selected initial state"
        )
    return ledger


def record_locked_test_use(
    path: Path,
    predictions: dict,
    slot: str,
    selection_receipt_sha256: str,
    predictions_sha256: str,
    initial_ledger_sha256: str,
    report_path: Path,
) -> dict:
    path = path.resolve()
    require_ignored_output(path)
    if not path.is_file():
        raise ValueError(
            "canonical locked-test ledger must be created before selection"
        )
    lock_path = path.with_suffix(path.suffix + ".lock")
    identity = test_use_identity(predictions, slot)
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            ledger = load_locked_test_ledger(path, initial_ledger_sha256)
            if any(item.get("slot") == slot for item in ledger["uses"]):
                raise ValueError(
                    f"locked test already opened for slot {slot}"
                )
            if any(
                item.get("state") in {"reserved", "publishing"}
                for item in ledger["uses"]
            ):
                raise ValueError(
                    "another locked-test slot is still in progress"
                )
            canonical_report_path = str(report_path.resolve())
            if any(
                item.get("report_path") == canonical_report_path
                for item in ledger["uses"]
            ):
                raise ValueError(
                    "locked-test report path is already bound to another slot"
                )
            reservation = {
                    "reservation_id": uuid4().hex,
                    "identity_sha256": identity,
                    "slot": slot,
                    "selection_receipt_sha256": selection_receipt_sha256,
                    "predictions_sha256": predictions_sha256,
                    "prior_ledger_sha256": sha256_file(path),
                    "report_path": canonical_report_path,
                    "state": "reserved",
                    "recorded_at": datetime.now(timezone.utc).isoformat(),
                    "publication_intent_at": None,
                    "completed_at": None,
                    "recovered_at": None,
                    "expected_report_sha256": None,
                    "report_sha256": None,
                    "failure": None,
                    "dataset_id": predictions["dataset_id"],
                    "dataset_definition_sha256": predictions[
                        "dataset_definition_sha256"
                    ],
                    "engine_id": predictions["engine"]["id"],
                    "model_sha256": predictions["engine"]["model_sha256"],
                    "config_sha256": predictions["inference"]["config_sha256"],
                    "score_policy_id": predictions["inference"]["score_policy_id"],
                }
            ledger["uses"].append(reservation)
            atomic_json(path, ledger)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    return {
        "reservation_id": reservation["reservation_id"],
        "identity_sha256": identity,
        "slot": slot,
        "selection_receipt_sha256": selection_receipt_sha256,
        "predictions_sha256": predictions_sha256,
        "report_path": reservation["report_path"],
        "state": "reserved",
        "expected_report_sha256": None,
        "resumed": False,
    }


def resume_locked_test_use(
    path: Path,
    predictions: dict,
    slot: str,
    selection_receipt_sha256: str,
    predictions_sha256: str,
    initial_ledger_sha256: str,
    report_path: Path,
) -> dict | None:
    """Resume only the exact tail reservation opened by this invocation.

    A locked-test read has already happened once a reservation exists. An
    abrupt process exit must therefore continue that same use rather than
    either consuming a second slot or permanently stranding both slots.
    """

    identity = test_use_identity(predictions, slot)
    canonical_report_path = str(report_path.resolve())
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            ledger = load_locked_test_ledger(path, initial_ledger_sha256)
            matches = [
                item
                for item in ledger["uses"]
                if item.get("identity_sha256") == identity
                and item.get("slot") == slot
                and item.get("selection_receipt_sha256")
                == selection_receipt_sha256
                and item.get("predictions_sha256") == predictions_sha256
                and item.get("report_path") == canonical_report_path
                and item.get("state") in {"reserved", "publishing"}
            ]
            if not matches:
                return None
            if len(matches) != 1 or ledger["uses"][-1] is not matches[0]:
                raise ValueError(
                    "locked-test in-flight reservation is ambiguous"
                )
            item = matches[0]
            return {
                "reservation_id": item["reservation_id"],
                "identity_sha256": item["identity_sha256"],
                "slot": item["slot"],
                "selection_receipt_sha256": item[
                    "selection_receipt_sha256"
                ],
                "predictions_sha256": item["predictions_sha256"],
                "report_path": item["report_path"],
                "state": item["state"],
                "expected_report_sha256": item[
                    "expected_report_sha256"
                ],
                "resumed": True,
            }
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def render_report(report: dict) -> bytes:
    return json_document_bytes(report)


def atomic_bytes(path: Path, value: bytes, *, overwrite: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        with temporary.open("xb") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        if overwrite:
            temporary.replace(path)
        else:
            os.link(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        temporary.unlink(missing_ok=True)


def record_locked_test_publication_intent(
    path: Path,
    reservation: dict,
    report_bytes: bytes,
) -> str:
    expected_report_sha256 = hashlib.sha256(report_bytes).hexdigest()
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            ledger = load_locked_test_ledger(
                path,
                LOCKED_TEST_LEDGER_GENESIS_SHA256,
            )
            matches = [
                item
                for item in ledger.get("uses", [])
                if item.get("reservation_id") == reservation["reservation_id"]
                and item.get("identity_sha256")
                == reservation["identity_sha256"]
                and item.get("selection_receipt_sha256")
                == reservation["selection_receipt_sha256"]
                and item.get("predictions_sha256")
                == reservation["predictions_sha256"]
                and item.get("report_path") == reservation["report_path"]
            ]
            if len(matches) != 1 or matches[0].get("state") != "reserved":
                raise ValueError(
                    "locked-test reservation cannot publish"
                )
            if ledger["uses"][-1] is not matches[0]:
                raise ValueError("locked-test reservations must publish in order")
            matches[0]["state"] = "publishing"
            matches[0]["publication_intent_at"] = datetime.now(
                timezone.utc
            ).isoformat()
            matches[0]["expected_report_sha256"] = expected_report_sha256
            atomic_json(path, ledger)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    return expected_report_sha256


def complete_locked_test_use(
    path: Path,
    reservation: dict,
    report_bytes: bytes,
    *,
    recovered: bool = False,
) -> str:
    report_sha256 = hashlib.sha256(report_bytes).hexdigest()
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            ledger = load_locked_test_ledger(
                path,
                LOCKED_TEST_LEDGER_GENESIS_SHA256,
            )
            matches = [
                item
                for item in ledger["uses"]
                if item.get("reservation_id") == reservation["reservation_id"]
                and item.get("identity_sha256")
                == reservation["identity_sha256"]
                and item.get("selection_receipt_sha256")
                == reservation["selection_receipt_sha256"]
                and item.get("predictions_sha256")
                == reservation["predictions_sha256"]
                and item.get("report_path") == reservation["report_path"]
            ]
            if (
                len(matches) != 1
                or matches[0].get("state") != "publishing"
                or ledger["uses"][-1] is not matches[0]
                or matches[0].get("expected_report_sha256")
                != report_sha256
            ):
                raise ValueError("locked-test publication cannot be completed")
            matches[0]["state"] = "completed"
            matches[0]["completed_at"] = datetime.now(timezone.utc).isoformat()
            matches[0]["recovered_at"] = (
                matches[0]["completed_at"] if recovered else None
            )
            matches[0]["report_sha256"] = report_sha256
            matches[0]["failure"] = None
            atomic_json(path, ledger)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    return report_sha256


def fail_reserved_locked_test_use(
    path: Path,
    reservation: dict,
    error: BaseException,
) -> None:
    if not path.is_file():
        return
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            ledger = load_locked_test_ledger(
                path,
                LOCKED_TEST_LEDGER_GENESIS_SHA256,
            )
            matches = [
                item
                for item in ledger["uses"]
                if item.get("reservation_id") == reservation["reservation_id"]
                and item.get("identity_sha256")
                == reservation["identity_sha256"]
                and item.get("selection_receipt_sha256")
                == reservation["selection_receipt_sha256"]
                and item.get("predictions_sha256")
                == reservation["predictions_sha256"]
                and item.get("report_path") == reservation["report_path"]
                and item.get("state") == "reserved"
            ]
            if len(matches) != 1 or ledger["uses"][-1] is not matches[0]:
                return
            matches[0]["state"] = "failed-after-open"
            matches[0]["completed_at"] = datetime.now(timezone.utc).isoformat()
            matches[0]["failure"] = (
                f"{type(error).__name__}: {str(error)[:240]}"
            )
            atomic_json(path, ledger)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def recover_published_locked_test_use(
    path: Path,
    predictions: dict,
    slot: str,
    initial_ledger_sha256: str,
    predictions_sha256: str,
    report_path: Path,
) -> dict | None:
    if (
        report_path.is_symlink()
        or not report_path.is_file()
        or not path.is_file()
    ):
        return None
    report_bytes = report_path.read_bytes()
    report_sha256 = hashlib.sha256(report_bytes).hexdigest()
    try:
        report = json.loads(report_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    identity = test_use_identity(predictions, slot)
    if (
        not isinstance(report, dict)
        or set(report) != EVALUATION_REPORT_KEYS
        or report.get("split") != "test"
        or report.get("locked_test") is not True
        or report.get("locked_test_use_identity") != identity
        or report.get("dataset_id") != predictions["dataset_id"]
        or report.get("dataset_definition_sha256")
        != predictions["dataset_definition_sha256"]
        or report.get("predictions_sha256") != predictions_sha256
        or report.get("engine") != predictions["engine"]
        or report.get("inference") != predictions["inference"]
        or report.get("production_cutover_eligible") is not False
    ):
        return None
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            ledger = load_locked_test_ledger(path, initial_ledger_sha256)
            matches = [
                item
                for item in ledger["uses"]
                if item.get("identity_sha256") == identity
                and item.get("slot") == slot
                and item.get("report_path") == str(report_path.resolve())
                and item.get("predictions_sha256") == predictions_sha256
                and item.get("state") == "publishing"
                and item.get("expected_report_sha256") == report_sha256
            ]
            if len(matches) != 1 or ledger["uses"][-1] is not matches[0]:
                return None
            matches[0]["state"] = "completed"
            matches[0]["completed_at"] = datetime.now(timezone.utc).isoformat()
            matches[0]["recovered_at"] = matches[0]["completed_at"]
            matches[0]["report_sha256"] = report_sha256
            matches[0]["failure"] = None
            atomic_json(path, ledger)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    return report


def evaluate(
    dataset_root: Path,
    predictions_path: Path,
    split: str = "validation",
    thresholds: tuple[float, ...] = DEFAULT_THRESHOLDS,
    selection_slot: str | None = None,
    report_output: Path | None = None,
) -> dict:
    store = DatasetStoreV2(dataset_root, "verify", "detector-evaluator-v2")
    reservation_context = {}
    try:
        with store.read_transaction():
            return _evaluate_locked(
                store,
                predictions_path,
                split,
                thresholds,
                selection_slot,
                report_output,
                reservation_context,
            )
    except BaseException as error:
        if reservation_context:
            fail_reserved_locked_test_use(
                reservation_context["ledger_path"],
                reservation_context["reservation"],
                error,
            )
        raise


def _evaluate_locked(
    store: DatasetStoreV2,
    predictions_path: Path,
    split: str,
    thresholds: tuple[float, ...],
    selection_slot: str | None,
    report_output: Path | None,
    reservation_context: dict | None = None,
) -> dict:
    if store.authorization["scopes"]["validation_test_evaluation"] != "allowed":
        raise ValueError(
            "authorization scope validation_test_evaluation is not allowed"
        )
    if store.manifest.get("uniform_control_complete") is not True:
        raise ValueError("private manifest uniform_control_complete must be true")
    uniform_path_value = store.manifest.get("uniform_control_receipt_path")
    uniform_hash = store.manifest.get("uniform_control_receipt_sha256")
    if not isinstance(uniform_path_value, str) or not uniform_path_value:
        raise ValueError("private manifest uniform_control_receipt_path is required")
    uniform_path = store.root / uniform_path_value
    if not uniform_path.is_file() or not uniform_path.resolve().is_relative_to(
        store.root
    ):
        raise ValueError("uniform-control receipt must remain inside the dataset")
    if sha256_file(uniform_path) != uniform_hash:
        raise ValueError("uniform-control receipt hash mismatch")
    uniform_receipt = json.loads(uniform_path.read_text(encoding="utf-8"))
    expected_uniform_keys = {
        "schema_version",
        "evidence_kind",
        "dataset_id",
        "frames_per_evaluation_event",
        "events",
        "frame_ids",
        "comparator_outputs_consulted",
        "production_cutover_eligible",
    }
    if not isinstance(uniform_receipt, dict) or set(uniform_receipt) != expected_uniform_keys:
        raise ValueError("uniform-control receipt fields are invalid")
    uniform_frame_ids = {
        frame["frame_id"]
        for frame in store.manifest["frames"]
        if frame.get("sampling_source") == "uniform-control"
    }
    if (
        uniform_receipt.get("dataset_id") != store.manifest["dataset_id"]
        or uniform_receipt.get("schema_version") != 1
        or uniform_receipt.get("evidence_kind")
        != "incumbent-independent-clip-balanced-central-control-sample"
        or uniform_receipt.get("frames_per_evaluation_event")
        != DEFAULT_FRAMES_PER_EVENT
        or uniform_receipt.get("comparator_outputs_consulted") is not False
        or uniform_receipt.get("production_cutover_eligible") is not False
        or set(uniform_receipt.get("frame_ids", [])) != uniform_frame_ids
    ):
        raise ValueError("uniform-control receipt does not bind the manifest")
    if len(uniform_receipt["frame_ids"]) != len(set(uniform_receipt["frame_ids"])):
        raise ValueError("uniform-control receipt frame_ids must be unique")
    source_events = {
        event["split"]: event["event_alias"]
        for event in store.manifest.get("source_pool", {}).get("events", [])
        if isinstance(event, dict) and event.get("split") in {"validation", "test"}
    }
    expected_uniform_events = []
    for control_split in ("validation", "test"):
        split_frames = [
            frame
            for frame in store.manifest["frames"]
            if frame.get("sampling_source") == "uniform-control"
            and frame["split"] == control_split
        ]
        event_aliases = {frame["event_alias"] for frame in split_frames}
        if (
            len(split_frames) != DEFAULT_FRAMES_PER_EVENT
            or len(event_aliases) != 1
            or event_aliases != {source_events.get(control_split)}
            or any(
                frame["phase"] != "uniform"
                or frame["blind_iaa_required"] is not False
                or frame["comparator_labels_imported"] is not False
                for frame in split_frames
            )
        ):
            raise ValueError(
                f"{control_split} must contain exactly {DEFAULT_FRAMES_PER_EVENT} "
                "clip-balanced controls from its frozen event"
            )
        expected_uniform_events.append(
            {
                "split": control_split,
                "event_alias": next(iter(event_aliases)),
                "frames": DEFAULT_FRAMES_PER_EVENT,
            }
        )
    if uniform_receipt["events"] != expected_uniform_events:
        raise ValueError("uniform-control event composition is invalid")
    require_blind_iaa_boundary(store)
    prediction_bytes = predictions_path.read_bytes()
    predictions = validate_predictions(json.loads(prediction_bytes))
    predictions_sha256 = hashlib.sha256(prediction_bytes).hexdigest()
    manifest_sha256 = sha256_file(store.manifest_path)
    definition_sha256 = dataset_definition_sha256(store.manifest)
    if predictions["dataset_id"] != store.manifest["dataset_id"]:
        raise ValueError("prediction dataset_id does not match the private manifest")
    if predictions["dataset_definition_sha256"] != definition_sha256:
        raise ValueError(
            "prediction definition hash does not match the private dataset"
        )
    if predictions["split"] != split:
        raise ValueError("prediction split does not match the requested split")
    if tuple(thresholds) != DEFAULT_THRESHOLDS:
        raise ValueError("evaluation thresholds must match the frozen score policy")
    sweep_thresholds = sorted(set(thresholds))
    for label, threshold in predictions["inference"][
        "selected_operating_thresholds"
    ].items():
        if float(threshold) not in sweep_thresholds:
            raise ValueError(
                f"selected {label} threshold {threshold} is absent from the score sweep"
            )

    expected_frames = [
        frame for frame in store.manifest["frames"] if frame["split"] == split
    ]
    expected_ids = {frame["frame_id"] for frame in expected_frames}
    predictions_by_frame = {frame["frame_id"]: frame for frame in predictions["frames"]}
    missing = sorted(expected_ids - set(predictions_by_frame))
    unknown = sorted(set(predictions_by_frame) - expected_ids)
    if missing or unknown:
        raise ValueError(
            "prediction frame set must exactly match the requested split; "
            f"missing={missing}, unknown={unknown}"
        )

    locked_test_identity = None
    locked_test_reservation = None
    locked_test_ledger_path = None
    if split == "test":
        if report_output is None:
            raise ValueError("locked test requires an exact report output path")
        if report_output.is_symlink():
            raise ValueError("locked-test report output may not be a symlink")
        report_output = report_output.resolve()
        if report_output.is_relative_to(store.root):
            raise ValueError(
                "locked-test report output must be outside the private dataset"
            )
        require_ignored_output(report_output)
        if selection_slot is None:
            raise ValueError("locked test requires --selection-slot")
        receipts = store.manifest.get("locked_test_selection_receipts")
        if not isinstance(receipts, dict) or selection_slot not in receipts:
            raise ValueError("private manifest lacks the selected locked-test receipt")
        receipt_ref = receipts[selection_slot]
        if not isinstance(receipt_ref, dict) or set(receipt_ref) != {"path", "sha256"}:
            raise ValueError("locked-test selection receipt reference is invalid")
        receipt_path = store.root / receipt_ref["path"]
        if not receipt_path.is_file() or not receipt_path.resolve().is_relative_to(
            store.root
        ):
            raise ValueError("locked-test selection receipt escapes the dataset")
        receipt_sha256 = sha256_file(receipt_path)
        if receipt_sha256 != receipt_ref["sha256"]:
            raise ValueError("locked-test selection receipt hash mismatch")
        ledger_value = store.manifest.get("locked_test_use_ledger_path")
        if not isinstance(ledger_value, str) or not ledger_value:
            raise ValueError("private manifest lacks canonical locked-test ledger path")
        selection = validate_selection_receipt(
            store,
            json.loads(receipt_path.read_text(encoding="utf-8")),
            predictions,
            selection_slot,
            ledger_value,
        )
        ledger_path = store.root / ledger_value
        if not ledger_path.resolve().is_relative_to(store.root):
            raise ValueError("canonical locked-test ledger escapes the dataset")
        if not ledger_path.is_file():
            raise ValueError("canonical locked-test ledger is missing")
        recovered = recover_published_locked_test_use(
            ledger_path,
            predictions,
            selection["slot"],
            selection["locked_test_use_ledger_initial_sha256"],
            predictions_sha256,
            report_output,
        )
        if recovered is not None:
            return recovered
        if report_output.exists():
            raise ValueError(
                "locked-test report output already exists and is not recoverable"
            )
        locked_test_reservation = resume_locked_test_use(
            ledger_path,
            predictions,
            selection["slot"],
            receipt_sha256,
            predictions_sha256,
            selection["locked_test_use_ledger_initial_sha256"],
            report_output,
        )
        if locked_test_reservation is None:
            locked_test_reservation = record_locked_test_use(
                ledger_path,
                predictions,
                selection["slot"],
                receipt_sha256,
                predictions_sha256,
                selection["locked_test_use_ledger_initial_sha256"],
                report_output,
            )
        locked_test_identity = locked_test_reservation["identity_sha256"]
        locked_test_ledger_path = ledger_path
        if reservation_context is not None:
            reservation_context.update(
                {
                    "ledger_path": ledger_path,
                    "reservation": locked_test_reservation,
                }
            )

    canonical = {}
    annotation_hashes = {}
    for frame in expected_frames:
        document = store.annotation(frame["frame_id"])
        if document["workflow"]["state"] not in RESOLVED_STATES:
            raise ValueError(f"{frame['frame_id']} is not independently resolved")
        canonical[frame["frame_id"]] = canonical_attempt(document)
        annotation_hashes[frame["frame_id"]] = sha256_file(
            store.annotation_path(frame["frame_id"])
        )
    annotation_snapshot_sha256 = hashlib.sha256(
        json.dumps(annotation_hashes, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()

    score_sweeps = {label: [] for label in LABEL_FIELDS}
    detailed_by_threshold = {}
    uncertain_ball_frames = 0
    for threshold in sweep_thresholds:
        totals = {label: Counter() for label in LABEL_FIELDS}
        by_phase = {
            label: defaultdict(Counter) for label in LABEL_FIELDS
        }
        by_size = {
            label: defaultdict(Counter) for label in LABEL_FIELDS
        }
        by_clip = {
            label: defaultdict(Counter) for label in LABEL_FIELDS
        }
        by_sampling_source = {
            label: defaultdict(Counter) for label in LABEL_FIELDS
        }
        lookalike_false_positives = Counter()
        no_ball_false_positives = 0
        for frame in expected_frames:
            attempt = canonical[frame["frame_id"]]
            predicted = predictions_by_frame[frame["frame_id"]]
            for label, field in LABEL_FIELDS.items():
                if label == "volleyball" and attempt["ball_state"] == "uncertain":
                    if threshold == min(thresholds):
                        uncertain_ball_frames += 1
                    continue
                truth = [
                    item for item in attempt["objects"] if item["label"] == label
                ]
                ignore = [
                    item for item in attempt["ignore_regions"] if label in item["applies_to"]
                ]
                counts, rows = match_frame(
                    truth,
                    predicted[field],
                    {
                        "width": frame["width"],
                        "height": frame["height"],
                    },
                    label,
                    ignore,
                    threshold,
                )
                totals[label].update(counts)
                by_phase[label][frame["phase"]].update(counts)
                cluster_id = f"{frame['event_alias']}\0{frame['clip_id']}"
                by_clip[label][cluster_id].update(counts)
                by_sampling_source[label][frame["sampling_source"]].update(counts)
                for row in rows:
                    if "size_band" in row:
                        by_size[label][row["size_band"]][row["result"]] += 1
                if label == "volleyball":
                    if attempt["ball_state"] == "absent":
                        no_ball_false_positives += counts["fp"]
                    for false_positive in (
                        item for item in rows if item["result"] == "fp"
                    ):
                        if any(
                            overlap_fraction(
                                false_positive["bbox"],
                                item["bbox"],
                            )
                            >= 0.5
                            for item in attempt["non_targets"]
                        ):
                            lookalike_false_positives[frame["frame_id"]] += 1
        threshold_report = {}
        for label in LABEL_FIELDS:
            metric = metrics(totals[label])
            score_sweeps[label].append({"threshold": threshold, **metric})
            threshold_report[label] = {
                **metric,
                "by_phase": {
                    phase: metrics(counts)
                    for phase, counts in sorted(by_phase[label].items())
                },
                "recall_by_pixel_size": {
                    band: {
                        "truth": counts["tp"] + counts["fn"],
                        "matched": counts["tp"],
                        "recall": round(
                            counts["tp"] / (counts["tp"] + counts["fn"]),
                            6,
                        )
                        if counts["tp"] + counts["fn"]
                        else None,
                    }
                    for band, counts in sorted(by_size[label].items())
                },
                "cluster_bootstrap": cluster_bootstrap(by_clip[label]),
                "by_sampling_source": {
                    source: metrics(counts)
                    for source, counts in sorted(
                        by_sampling_source[label].items()
                    )
                },
            }
        threshold_report["volleyball_context"] = {
            "false_positives_on_absent_frames": no_ball_false_positives,
            "predictions_overlapping_localized_lookalikes": sum(
                lookalike_false_positives.values()
            ),
        }
        detailed_by_threshold[str(float(threshold))] = threshold_report

    selected = {}
    for label, threshold in predictions["inference"]["selected_operating_thresholds"].items():
        key = str(float(threshold))
        selected[label] = detailed_by_threshold[key][label]
    sampling_sources = sorted(
        {frame["sampling_source"] for frame in expected_frames}
    )
    selected_by_sampling_source = {
        source: {
            label: detailed_by_threshold[
                str(float(threshold))
            ][label]["by_sampling_source"].get(
                source,
                metrics(Counter()),
            )
            for label, threshold in predictions["inference"][
                "selected_operating_thresholds"
            ].items()
        }
        for source in sampling_sources
    }

    report = {
        "evidence_kind": "model-evaluation-on-receipt-gated-v2-labels",
        "dataset_id": store.manifest["dataset_id"],
        "dataset_manifest_sha256": manifest_sha256,
        "dataset_definition_sha256": definition_sha256,
        "annotation_snapshot_sha256": annotation_snapshot_sha256,
        "annotation_sha256_by_frame": dict(sorted(annotation_hashes.items())),
        "predictions_sha256": predictions_sha256,
        "split": split,
        "locked_test": split == "test",
        "locked_test_use_identity": locked_test_identity,
        "engine": predictions["engine"],
        "inference": predictions["inference"],
        "counts": {
            "events": len({frame["event_alias"] for frame in expected_frames}),
            "clips": len({frame["clip_id"] for frame in expected_frames}),
            "frames": len(expected_frames),
            "uncertain_ball_frames_excluded_from_ball_metrics": uncertain_ball_frames,
        },
        "score_sweeps": score_sweeps,
        "ap50": {
            label: exact_ap50(
                expected_frames,
                canonical,
                predictions_by_frame,
                label,
            )
            for label in LABEL_FIELDS
        },
        "ap50_by_sampling_source": {
            source: {
                label: exact_ap50(
                    expected_frames,
                    canonical,
                    predictions_by_frame,
                    label,
                    source,
                )
                for label in LABEL_FIELDS
            }
            for source in sampling_sources
        },
        "selected_operating_point": selected,
        "selected_operating_point_by_sampling_source": (
            selected_by_sampling_source
        ),
        "detail_by_threshold": detailed_by_threshold,
        "event_generalization_supported": False,
        "model_selected": False,
        "production_cutover_eligible": False,
    }
    if locked_test_reservation and locked_test_ledger_path:
        rendered_report = render_report(report)
        rendered_report_sha256 = hashlib.sha256(rendered_report).hexdigest()
        if locked_test_reservation["state"] == "reserved":
            expected_report_sha256 = record_locked_test_publication_intent(
                locked_test_ledger_path,
                locked_test_reservation,
                rendered_report,
            )
        else:
            expected_report_sha256 = locked_test_reservation[
                "expected_report_sha256"
            ]
            if expected_report_sha256 != rendered_report_sha256:
                raise ValueError(
                    "resumed locked-test report does not match durable intent"
                )
        atomic_bytes(report_output, rendered_report, overwrite=False)
        published_report = report_output.read_bytes()
        if (
            hashlib.sha256(published_report).hexdigest()
            != expected_report_sha256
        ):
            raise ValueError(
                "published locked-test report does not match its durable intent"
            )
        complete_locked_test_use(
            locked_test_ledger_path,
            locked_test_reservation,
            published_report,
            recovered=locked_test_reservation["resumed"],
        )
    return report


def parse_thresholds(value: str) -> tuple[float, ...]:
    thresholds = tuple(float(item) for item in value.split(",") if item.strip())
    if not thresholds or any(not 0 <= item <= 1 for item in thresholds):
        raise argparse.ArgumentTypeError("thresholds must be comma-separated values from 0 to 1")
    return thresholds


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument(
        "--thresholds",
        type=parse_thresholds,
        default=DEFAULT_THRESHOLDS,
    )
    parser.add_argument(
        "--selection-slot",
        choices=("selected-candidate", "incumbent-comparator"),
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = evaluate(
        args.dataset_root,
        args.predictions,
        args.split,
        args.thresholds,
        args.selection_slot,
        args.out,
    )
    rendered = render_report(report)
    if args.out and args.split != "test":
        require_ignored_output(args.out)
        atomic_bytes(args.out, rendered)
    print(rendered.decode(), end="")


if __name__ == "__main__":
    main()
