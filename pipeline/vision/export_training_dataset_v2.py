#!/usr/bin/env python3
"""Export resolved v2 labels without leaking the locked test split.

The exporter requires an explicit private training-rights scope, a completed
human campaign gate, canonical append-only resolutions, and an ignored or
out-of-repository destination.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from annotation_server import require_string, within
from annotation_server_v2 import (
    DatasetStoreV2,
    dataset_definition_sha256,
    sha256_file,
    validate_exact_keys,
    require_timestamp,
)
from prepare_annotation_pilot import require_ignored_output
from prepare_annotation_pilot_v2 import IAA_PATH, ONTOLOGY_PATH
from prepare_calibration_v2 import (
    calibration_event_quotas,
    select_calibration_frames,
    selected_calibration_events,
)


TRAINING_SPLITS = ("train", "validation")
CATEGORIES = {"person": 1, "volleyball": 2}
RESOLVED_STATES = {"independently-verified", "adjudicated"}
CALIBRATION_APPROVAL_KEYS = {
    "schema_version",
    "receipt_id",
    "dataset_id",
    "ontology_sha256",
    "calibration_frames",
    "calibration_workspace_manifest_path",
    "calibration_workspace_manifest_sha256",
    "computed_calibration_receipt_path",
    "computed_calibration_receipt_sha256",
    "worked_examples_path",
    "worked_examples_sha256",
    "human_reviewed",
    "approved_by",
    "approved_at",
    "note",
}
CALIBRATION_RESULT_KEYS = {
    "schema_version",
    "evidence_kind",
    "dataset_id",
    "workspace_manifest_sha256",
    "ontology_sha256",
    "frame_count",
    "phase_counts",
    "split_counts",
    "split_phase_counts",
    "event_counts",
    "event_phase_counts",
    "annotation_snapshot_sha256",
    "frames",
    "human_reviewed",
    "production_cutover_eligible",
}
CALIBRATION_RESULT_FRAME_KEYS = {
    "frame_id",
    "split",
    "event_alias",
    "phase",
    "sampling_source",
    "frame_sha256",
    "annotation_sha256",
    "canonical_attempt_id",
}
IAA_APPROVAL_KEYS = {
    "schema_version",
    "receipt_id",
    "dataset_id",
    "policy_id",
    "computed_metrics_receipt_path",
    "computed_metrics_receipt_sha256",
    "human_independence_attested",
    "human_independence_attested_by",
    "attested_at",
    "training_gate_passed",
    "note",
}
BALL_DENSITY_RESULT_KEYS = {
    "schema_version",
    "evidence_kind",
    "dataset_id",
    "dataset_definition_sha256",
    "split",
    "frames",
    "frame_ids",
    "ball_state_counts",
    "volleyball_boxes",
    "certain_positive_frame_rate",
    "by_phase",
    "annotation_sha256_by_frame",
    "positive_instance_target_frozen",
    "human_review_required",
    "production_cutover_eligible",
}


def require_hash(value: object, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be a lowercase SHA-256")
    return value


def evidence_path(store: DatasetStoreV2, value: object, name: str) -> Path:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} path is required")
    path = store.root / value
    if not path.is_file() or not path.resolve().is_relative_to(store.root):
        raise ValueError(f"{name} must remain inside the private dataset")
    return path


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def clean_output(output_root: Path) -> None:
    require_ignored_output(output_root)
    if output_root.exists() and any(output_root.iterdir()):
        raise ValueError(f"export output is not empty: {output_root}")
    output_root.mkdir(parents=True, exist_ok=True)


def canonical_attempt(document: dict) -> dict:
    if document["workflow"]["state"] not in RESOLVED_STATES:
        raise ValueError(f"{document['frame_id']} is not independently resolved")
    attempt_id = document["workflow"]["canonical_attempt_id"]
    attempt = next(
        (item for item in document["attempts"] if item["attempt_id"] == attempt_id),
        None,
    )
    if not attempt or attempt["sealed"] is not True:
        raise ValueError(f"{document['frame_id']} has no sealed canonical attempt")
    return attempt


def validation_ball_density_summary(store: DatasetStoreV2) -> dict:
    """Recompute the full validation census from the current canonical labels."""

    frames = [
        frame
        for frame in store.manifest["frames"]
        if frame["split"] == "validation"
    ]
    states = Counter()
    instances = Counter()
    by_phase = defaultdict(Counter)
    annotation_hashes = {}
    pending = []
    for frame in frames:
        document = store.annotation(frame["frame_id"])
        if document["workflow"]["state"] not in RESOLVED_STATES:
            pending.append(frame["frame_id"])
            continue
        attempt = canonical_attempt(document)
        states[attempt["ball_state"]] += 1
        ball_instances = sum(
            item["label"] == "volleyball" for item in attempt["objects"]
        )
        instances["volleyball_boxes"] += ball_instances
        by_phase[frame["phase"]][attempt["ball_state"]] += 1
        by_phase[frame["phase"]]["volleyball_boxes"] += ball_instances
        annotation_hashes[frame["frame_id"]] = sha256_file(
            store.annotation_path(frame["frame_id"])
        )
    if pending:
        raise ValueError(
            "ball-density census requires resolved evaluation frames; "
            f"pending={len(pending)}"
        )
    certain = states["present"] + states["absent"]
    return {
        "schema_version": 1,
        "evidence_kind": "human-resolved-validation-ball-density-summary",
        "dataset_id": store.manifest["dataset_id"],
        "dataset_definition_sha256": dataset_definition_sha256(
            store.manifest
        ),
        "split": "validation",
        "frames": len(frames),
        "frame_ids": sorted(frame["frame_id"] for frame in frames),
        "ball_state_counts": dict(states),
        "volleyball_boxes": instances["volleyball_boxes"],
        "certain_positive_frame_rate": (
            round(states["present"] / certain, 6) if certain else None
        ),
        "by_phase": {
            phase: dict(counts) for phase, counts in sorted(by_phase.items())
        },
        "annotation_sha256_by_frame": dict(sorted(annotation_hashes.items())),
        "positive_instance_target_frozen": False,
        "human_review_required": True,
        "production_cutover_eligible": False,
    }


def require_blind_iaa_boundary(store: DatasetStoreV2) -> None:
    if (
        store.manifest.get("ontology_sha256") != sha256_file(ONTOLOGY_PATH)
        or store.manifest.get("iaa_policy_sha256") != sha256_file(IAA_PATH)
    ):
        raise ValueError("private manifest policy hashes do not match tracked v2 policy")
    if store.manifest.get("campaign_ready") is not True:
        raise ValueError("private manifest campaign_ready must be true")
    if store.manifest.get("calibration_complete") is not True:
        raise ValueError("private manifest calibration_complete must be true")
    calibration_path = evidence_path(
        store,
        store.manifest.get("calibration_receipt_path"),
        "calibration receipt",
    )
    calibration_hash = require_hash(
        store.manifest.get("calibration_receipt_sha256"),
        "manifest.calibration_receipt_sha256",
    )
    if sha256_file(calibration_path) != calibration_hash:
        raise ValueError("calibration receipt hash does not match the private manifest")
    calibration = validate_exact_keys(
        json.loads(calibration_path.read_text(encoding="utf-8")),
        CALIBRATION_APPROVAL_KEYS,
        "calibration approval",
    )
    if (
        calibration["schema_version"] != 1
        or
        calibration.get("dataset_id") != store.manifest["dataset_id"]
        or calibration.get("human_reviewed") is not True
        or calibration.get("calibration_frames") != 30
        or not isinstance(calibration.get("approved_by"), str)
        or not calibration["approved_by"].strip()
        or calibration.get("ontology_sha256") != store.manifest.get("ontology_sha256")
    ):
        raise ValueError("calibration receipt does not authorize the campaign")
    for field in ("receipt_id", "approved_by", "approved_at", "note"):
        if not isinstance(calibration[field], str) or not calibration[field].strip():
            raise ValueError(f"calibration approval {field} is required")
    require_timestamp(calibration["approved_at"], "calibration.approved_at")
    workspace_path = evidence_path(
        store,
        calibration["calibration_workspace_manifest_path"],
        "calibration workspace manifest",
    )
    if sha256_file(workspace_path) != require_hash(
        calibration["calibration_workspace_manifest_sha256"],
        "calibration_workspace_manifest_sha256",
    ):
        raise ValueError("calibration workspace manifest hash mismatch")
    workspace = json.loads(workspace_path.read_text(encoding="utf-8"))
    workspace_hash = sha256_file(workspace_path)
    blind_frame_ids = {
        frame["frame_id"]
        for frame in store.manifest["frames"]
        if frame["blind_iaa_required"]
    }
    workspace_frames = workspace.get("frames", [])
    workspace_frame_ids = [
        frame.get("frame_id")
        for frame in workspace_frames
        if isinstance(frame, dict)
    ]
    current_frames = {
        frame["frame_id"]: frame for frame in store.manifest["frames"]
    }
    expected_calibration_ids = [
        frame["frame_id"]
        for frame in select_calibration_frames(store.manifest["frames"])
    ]
    expected_calibration_events = selected_calibration_events(
        store.manifest["frames"]
    )
    if (
        workspace.get("dataset_id") != store.manifest["dataset_id"]
        or workspace.get("calibration_exercise") is not True
        or workspace.get("ontology_sha256") != store.manifest["ontology_sha256"]
        or len(workspace_frame_ids) != 30
        or len(set(workspace_frame_ids)) != 30
        or workspace_frame_ids != expected_calibration_ids
        or not set(workspace_frame_ids).isdisjoint(blind_frame_ids)
        or any(frame_id not in current_frames for frame_id in workspace_frame_ids)
    ):
        raise ValueError("calibration workspace manifest is invalid")
    result_path = evidence_path(
        store,
        calibration["computed_calibration_receipt_path"],
        "computed calibration receipt",
    )
    if sha256_file(result_path) != require_hash(
        calibration["computed_calibration_receipt_sha256"],
        "computed_calibration_receipt_sha256",
    ):
        raise ValueError("computed calibration receipt hash mismatch")
    result = validate_exact_keys(
        json.loads(result_path.read_text(encoding="utf-8")),
        CALIBRATION_RESULT_KEYS,
        "computed calibration receipt",
    )
    result_frames = result.get("frames")
    if not isinstance(result_frames, list):
        raise ValueError("computed calibration receipt frames are invalid")
    normalized_records = []
    for record in result_frames:
        record = validate_exact_keys(
            record,
            CALIBRATION_RESULT_FRAME_KEYS,
            "computed calibration frame",
        )
        for field in ("frame_sha256", "annotation_sha256"):
            require_hash(record[field], f"computed calibration frame {field}")
        require_string(
            record["canonical_attempt_id"],
            "computed calibration frame canonical_attempt_id",
        )
        normalized_records.append(record)
    result_frame_ids = [record["frame_id"] for record in normalized_records]
    annotation_hashes = {
        record["frame_id"]: record["annotation_sha256"]
        for record in normalized_records
    }
    snapshot = hashlib.sha256(
        json.dumps(
            annotation_hashes,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    workspace_by_id = {
        frame["frame_id"]: frame for frame in workspace_frames
    }
    if (
        result.get("schema_version") != 1
        or result.get("evidence_kind")
        != "computed-calibration-resolution-evidence-not-human-approval"
        or result.get("dataset_id") != store.manifest["dataset_id"]
        or result.get("workspace_manifest_sha256") != workspace_hash
        or result.get("ontology_sha256") != store.manifest["ontology_sha256"]
        or result.get("frame_count") != 30
        or result.get("phase_counts")
        != {"apex": 10, "play-end": 10, "post": 10}
        or result.get("split_counts")
        != {"train": 30}
        or result.get("split_phase_counts")
        != {
            f"train/{phase}": 10
            for phase in ("apex", "play-end", "post")
        }
        or result.get("event_counts")
        != {
            event_alias: 10
            for event_alias in expected_calibration_events
        }
        or result.get("event_phase_counts")
        != {
            f"{event_alias}/{phase}": quota
            for phase in ("apex", "play-end", "post")
            for event_alias, quota in zip(
                expected_calibration_events,
                calibration_event_quotas(phase),
                strict=True,
            )
        }
        or result.get("annotation_snapshot_sha256") != snapshot
        or result.get("human_reviewed") is not False
        or result.get("production_cutover_eligible") is not False
        or len(result_frame_ids) != 30
        or len(set(result_frame_ids)) != 30
        or set(result_frame_ids) != set(workspace_frame_ids)
        or any(
            record["split"] != workspace_by_id[record["frame_id"]]["split"]
            or record["event_alias"]
            != workspace_by_id[record["frame_id"]]["event_alias"]
            or record["phase"] != workspace_by_id[record["frame_id"]]["phase"]
            or record["sampling_source"] != "disposable-human-calibration"
            or workspace_by_id[record["frame_id"]]["sampling_source"]
            != "disposable-human-calibration"
            or record["frame_sha256"]
            != workspace_by_id[record["frame_id"]]["frame_sha256"]
            or record["frame_sha256"]
            != current_frames[record["frame_id"]]["frame_sha256"]
            for record in normalized_records
        )
    ):
        raise ValueError("computed calibration receipt is stale or incomplete")
    examples_path = evidence_path(
        store,
        calibration["worked_examples_path"],
        "calibration worked examples",
    )
    if sha256_file(examples_path) != require_hash(
        calibration["worked_examples_sha256"],
        "worked_examples_sha256",
    ):
        raise ValueError("calibration worked examples hash mismatch")
    density_path = evidence_path(
        store,
        store.manifest.get("ball_density_receipt_path"),
        "validation ball-density receipt",
    )
    density_hash = require_hash(
        store.manifest.get("ball_density_receipt_sha256"),
        "manifest.ball_density_receipt_sha256",
    )
    if sha256_file(density_path) != density_hash:
        raise ValueError("validation ball-density receipt hash mismatch")
    density = validate_exact_keys(
        json.loads(density_path.read_text(encoding="utf-8")),
        BALL_DENSITY_RESULT_KEYS,
        "validation ball-density receipt",
    )
    current_density = validation_ball_density_summary(store)
    if density != current_density:
        raise ValueError(
            "validation ball-density receipt is stale or incomplete"
        )
    if store.manifest.get("blind_iaa_passed") is not True:
        raise ValueError("private manifest blind_iaa_passed must be true")
    receipt_path = evidence_path(
        store,
        store.manifest.get("blind_iaa_receipt_path"),
        "blind IAA approval",
    )
    receipt_hash = require_hash(
        store.manifest.get("blind_iaa_receipt_sha256"),
        "manifest.blind_iaa_receipt_sha256",
    )
    if sha256_file(receipt_path) != receipt_hash:
        raise ValueError("blind IAA receipt hash does not match the private manifest")
    receipt = validate_exact_keys(
        json.loads(receipt_path.read_text(encoding="utf-8")),
        IAA_APPROVAL_KEYS,
        "blind IAA approval",
    )
    if (
        receipt["schema_version"] != 1
        or
        receipt.get("dataset_id") != store.manifest["dataset_id"]
        or receipt.get("policy_id") != "frv-iaa/2"
        or receipt.get("human_independence_attested") is not True
        or not isinstance(receipt.get("human_independence_attested_by"), str)
        or not receipt["human_independence_attested_by"].strip()
        or receipt.get("training_gate_passed") is not True
    ):
        raise ValueError("blind IAA receipt does not authorize the training gate")
    for field in (
        "receipt_id",
        "human_independence_attested_by",
        "attested_at",
        "note",
    ):
        if not isinstance(receipt[field], str) or not receipt[field].strip():
            raise ValueError(f"blind IAA approval {field} is required")
    require_timestamp(receipt["attested_at"], "blind IAA attested_at")
    metrics_path = evidence_path(
        store,
        receipt["computed_metrics_receipt_path"],
        "computed IAA metric receipt",
    )
    metrics_hash = require_hash(
        receipt["computed_metrics_receipt_sha256"],
        "computed_metrics_receipt_sha256",
    )
    if sha256_file(metrics_path) != metrics_hash:
        raise ValueError("computed IAA metric receipt hash mismatch")
    metrics_receipt = json.loads(metrics_path.read_text(encoding="utf-8"))
    if (
        metrics_receipt.get("dataset_id") != store.manifest["dataset_id"]
        or metrics_receipt.get("policy_id") != "frv-iaa/2"
        or metrics_receipt.get("metric_gate_passed") is not True
        or metrics_receipt.get("human_independence_attested") is not False
        or metrics_receipt.get("training_gate_passed") is not False
    ):
        raise ValueError("computed IAA metrics do not pass the frozen policy")
    if (
        metrics_receipt.get("dataset_definition_sha256")
        != dataset_definition_sha256(store.manifest)
        or metrics_receipt.get("policy_sha256") != sha256_file(IAA_PATH)
    ):
        raise ValueError("computed IAA metrics are stale for this dataset definition")
    from summarize_iaa_v2 import summarize

    current_metrics = summarize(store.root, IAA_PATH)
    if set(metrics_receipt) != set(current_metrics):
        raise ValueError("computed IAA metric receipt fields are invalid")
    for field, current_value in current_metrics.items():
        if field == "dataset_manifest_sha256":
            continue
        if metrics_receipt.get(field) != current_value:
            raise ValueError(
                f"computed IAA metrics are stale or incomplete at {field}"
            )


def require_training_boundary(store: DatasetStoreV2) -> None:
    if store.authorization["scopes"]["model_training"] != "allowed":
        raise ValueError("authorization scope model_training is not allowed")
    require_blind_iaa_boundary(store)
    pending = []
    for frame in store.manifest["frames"]:
        if frame["split"] not in TRAINING_SPLITS:
            continue
        document = store.annotation(frame["frame_id"])
        if document["workflow"]["state"] not in RESOLVED_STATES:
            pending.append(frame["frame_id"])
    if pending:
        raise ValueError(
            f"{len(pending)} train/validation frames are not independently resolved"
        )


def bbox_pixels(box: dict, frame: dict) -> list[float]:
    return [
        box["x"] * frame["width"],
        box["y"] * frame["height"],
        box["width"] * frame["width"],
        box["height"] * frame["height"],
    ]


def _export_coco_locked(store: DatasetStoreV2, output_root: Path) -> dict:
    summary = {}
    resolution_ledger = []
    artifact_paths = []
    for split in TRAINING_SPLITS:
        coco_split = "val" if split == "validation" else split
        images = []
        annotations = []
        image_index = 1
        annotation_index = 1
        for frame in store.manifest["frames"]:
            if frame["split"] != split:
                continue
            document = store.annotation(frame["frame_id"])
            attempt = canonical_attempt(document)
            uncertain_ball = attempt["ball_state"] == "uncertain"
            if uncertain_ball:
                summary.setdefault(split, {}).setdefault(
                    "uncertain_frames_with_ball_supervision_ignored",
                    0,
                )
                summary[split][
                    "uncertain_frames_with_ball_supervision_ignored"
                ] += 1
            filename = f"{frame['frame_id']}.jpg"
            split_root = output_root / "images" / coco_split
            destination = split_root / filename
            if not within(split_root, destination):
                raise ValueError(
                    f"export image destination escapes its split: {frame['frame_id']}"
                )
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(store.image_path(frame["frame_id"]), destination)
            artifact_paths.append(destination)
            images.append(
                {
                    "id": image_index,
                    "file_name": filename,
                    "width": frame["width"],
                    "height": frame["height"],
                    "film_room_frame_id": frame["frame_id"],
                    "film_room_phase": frame["phase"],
                    "film_room_clip_id": frame["clip_id"],
                }
            )
            for item in attempt["objects"]:
                x, y, width, height = bbox_pixels(item["bbox"], frame)
                annotations.append(
                    {
                        "id": annotation_index,
                        "image_id": image_index,
                        "category_id": CATEGORIES[item["label"]],
                        "bbox": [x, y, width, height],
                        "area": width * height,
                        "iscrowd": 0,
                        "film_room_visibility": item["visibility"],
                        "film_room_truncated": item["truncated"],
                    }
                )
                annotation_index += 1
            for region in attempt["ignore_regions"]:
                for label in region["applies_to"]:
                    x, y, width, height = bbox_pixels(region["bbox"], frame)
                    annotations.append(
                        {
                            "id": annotation_index,
                            "image_id": image_index,
                            "category_id": CATEGORIES[label],
                            "bbox": [x, y, width, height],
                            "area": width * height,
                            "iscrowd": 1,
                            "ignore": 1,
                            "film_room_ignore_reason": region["reason"],
                        }
                    )
                    annotation_index += 1
            if uncertain_ball:
                annotations.append(
                    {
                        "id": annotation_index,
                        "image_id": image_index,
                        "category_id": CATEGORIES["volleyball"],
                        "bbox": [0, 0, frame["width"], frame["height"]],
                        "area": frame["width"] * frame["height"],
                        "iscrowd": 1,
                        "ignore": 1,
                        "film_room_ignore_reason": "uncertain-ball-state-full-frame",
                    }
                )
                annotation_index += 1
            resolution_ledger.append(
                {
                    "frame_id": frame["frame_id"],
                    "split": split,
                    "canonical_attempt_id": attempt["attempt_id"],
                    "annotation_sha256": sha256_file(
                        store.annotation_path(frame["frame_id"])
                    ),
                }
            )
            image_index += 1
        document = {
            "info": {
                "description": "Film Room-owned independently resolved court detector data v2",
                "dataset_id": store.manifest["dataset_id"],
                "split": split,
                "test_split_included": False,
                "ignore_regions_encoded": True,
            },
            "images": images,
            "annotations": annotations,
            "categories": [
                {"id": 1, "name": "person", "supercategory": "court"},
                {"id": 2, "name": "volleyball", "supercategory": "court"},
            ],
        }
        annotation_output = (
            output_root / "annotations" / f"instances_{coco_split}.json"
        )
        write_json(annotation_output, document)
        artifact_paths.append(annotation_output)
        summary[split] = {
            **summary.get(split, {}),
            "images": len(images),
            "annotations_including_ignore": len(annotations),
        }

    resolution_ledger_path = output_root / "RESOLUTION-LEDGER.json"
    write_json(resolution_ledger_path, resolution_ledger)
    artifact_paths.append(resolution_ledger_path)
    ledger_sha256 = sha256_file(resolution_ledger_path)
    artifact_sha256_by_path = {
        path.relative_to(output_root).as_posix(): sha256_file(path)
        for path in sorted(
            artifact_paths,
            key=lambda candidate: str(candidate.relative_to(output_root)),
        )
    }
    write_json(
        output_root / "EXPORT-BOUNDARY.json",
        {
            "schema_version": 2,
            "format": "coco",
            "dataset_id": store.manifest["dataset_id"],
            "dataset_manifest_sha256": sha256_file(store.manifest_path),
            "authorization_id": store.authorization["authorization_id"],
            "authorization_sha256": store.authorization_sha256,
            "ontology_sha256": store.manifest["ontology_sha256"],
            "iaa_policy_sha256": store.manifest["iaa_policy_sha256"],
            "resolution_ledger_sha256": ledger_sha256,
            "artifact_sha256_by_path": artifact_sha256_by_path,
            "included_splits": list(TRAINING_SPLITS),
            "test_split_included": False,
            "comparator_labels_included": False,
            "production_cutover_eligible": False,
            "summary": summary,
        },
    )
    return summary


def export_coco(store: DatasetStoreV2, output_root: Path) -> dict:
    clean_output(output_root)
    with store.read_transaction():
        require_training_boundary(store)
        return _export_coco_locked(store, output_root)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    store = DatasetStoreV2(args.dataset_root, "annotate", "training-export-v2")
    summary = export_coco(store, args.output_root)
    print(
        json.dumps(
            {
                "summary": summary,
                "export_boundary_sha256": sha256_file(
                    args.output_root / "EXPORT-BOUNDARY.json"
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
