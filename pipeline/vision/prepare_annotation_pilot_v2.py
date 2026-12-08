#!/usr/bin/env python3
"""Migrate the untouched private v1 frame pool into the v2 workflow.

This tool copies source frames only. It never promotes v1 annotations, grants
rights, or claims that the campaign/calibration gates are complete.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import secrets
import shutil
from pathlib import Path

from annotation_server import atomic_json, read_json, require_string, within
from annotation_server_v2 import (
    ROOT,
    sha256_file,
    validate_authorization,
)
from prepare_annotation_pilot import require_ignored_output


SCHEMA_PATH = ROOT / "research" / "vision-dataset" / "annotation-v2.schema.json"
V1_SCHEMA_PATH = ROOT / "research" / "vision-dataset" / "annotation.schema.json"
ONTOLOGY_PATH = ROOT / "research" / "vision-dataset" / "ontology-v2.md"
IAA_PATH = ROOT / "research" / "vision-dataset" / "iaa-v2.json"
DATASET_ID = "film-room-owned-court-pilot-v2"
BLIND_PER_SPLIT_PHASE = 20
VALID_SPLITS = ("train", "validation", "test")
PHASES = ("apex", "play-end", "post")
V1_ANNOTATION_KEYS = {
    "schema_version",
    "dataset_id",
    "frame_id",
    "revision",
    "split",
    "event_alias",
    "source",
    "objects",
    "no_volleyball_visible",
    "review",
}
V1_SOURCE_KEYS = {
    "clip_id",
    "phase",
    "time_s",
    "frame_sha256",
    "width",
    "height",
}
V1_PRISTINE_REVIEW_KEYS = {
    "status",
    "source_use_authorized",
    "small_background_people_checked",
    "ball_lookalikes_checked",
    "note",
}


def blind_ids(frames: list[dict], salt: str) -> set[str]:
    selected = set()
    for split in VALID_SPLITS:
        for phase in PHASES:
            candidates = [
                frame
                for frame in frames
                if frame["split"] == split and frame["phase"] == phase
            ]
            if len(candidates) < BLIND_PER_SPLIT_PHASE:
                raise ValueError(
                    f"{split}/{phase} has {len(candidates)} frames; "
                    f"{BLIND_PER_SPLIT_PHASE} required for the blind subset"
                )
            candidates.sort(
                key=lambda frame: hashlib.sha256(
                    f"frv-iaa/2\0{frame['frame_id']}".encode()
                    + salt.encode()
                ).hexdigest()
            )
            selected.update(
                frame["frame_id"]
                for frame in candidates[:BLIND_PER_SPLIT_PHASE]
            )
    return selected


def annotation_stub(
    frame: dict,
    authorization: dict,
    authorization_sha256: str,
) -> dict:
    return {
        "schema_version": 2,
        "dataset_id": DATASET_ID,
        "frame_id": frame["frame_id"],
        "revision": 0,
        "split": frame["split"],
        "event_alias": frame["event_alias"],
        "source": {
            "clip_id": frame["clip_id"],
            "phase": frame["phase"],
            "time_s": frame["time_s"],
            "frame_sha256": frame["frame_sha256"],
            "width": frame["width"],
            "height": frame["height"],
        },
        "policy_ref": {
            "ontology": "frv-ontology/2",
            "iaa": "frv-iaa/2",
        },
        "authorization_ref": {
            "authorization_id": authorization["authorization_id"],
            "sha256": authorization_sha256,
        },
        "workflow": {
            "state": "unreviewed",
            "round": 1,
            "blind_iaa_required": frame["blind_iaa_required"],
            "canonical_attempt_id": None,
        },
        "attempts": [],
        "comparisons": [],
        "resolutions": [],
        "audit": [],
    }


def validate_source_manifest(source_root: Path, manifest: dict) -> list[dict]:
    if manifest.get("schema_version") != 1:
        raise ValueError("source pool must be a schema_version 1 dataset")
    if manifest.get("production_cutover_eligible") is not False:
        raise ValueError("source pool may not claim production cutover")
    if manifest.get("labels_from_comparator") is not False:
        raise ValueError("source pool must prove comparator labels were not imported")
    if manifest.get("annotation_schema_sha256") != sha256_file(V1_SCHEMA_PATH):
        raise ValueError("source pool does not bind the tracked v1 annotation schema")
    frames = manifest.get("frames")
    if not isinstance(frames, list) or not frames:
        raise ValueError("source pool has no frames")
    frame_ids = set()
    annotation_paths = set()
    source_events = {}
    for frame in frames:
        frame_id = require_string(frame.get("frame_id"), "frame.frame_id")
        if frame_id in frame_ids:
            raise ValueError(f"duplicate source frame: {frame_id}")
        frame_ids.add(frame_id)
        if frame.get("split") not in VALID_SPLITS or frame.get("phase") not in PHASES:
            raise ValueError(f"source frame {frame_id} has invalid split or phase")
        event_alias = require_string(frame.get("event_alias"), "frame.event_alias")
        prior_split = source_events.setdefault(event_alias, frame["split"])
        if prior_split != frame["split"]:
            raise ValueError("one source event crosses dataset splits")
        image = source_root / require_string(frame.get("image_path"), "image_path")
        if not within(source_root, image) or not image.is_file():
            raise ValueError(f"source image is missing or escapes the pool: {frame_id}")
        annotation_path = source_root / require_string(
            frame.get("annotation_path"),
            "annotation_path",
        )
        if (
            not within(source_root, annotation_path)
            or annotation_path.is_symlink()
            or not annotation_path.is_file()
        ):
            raise ValueError(f"source annotation path escapes the pool: {frame_id}")
        canonical_annotation_path = annotation_path.resolve()
        if canonical_annotation_path in annotation_paths:
            raise ValueError("source frames reuse one annotation path")
        annotation_paths.add(canonical_annotation_path)
        annotation = read_json(annotation_path)
        expected_source = {
            field: frame[field]
            for field in (
                "clip_id",
                "phase",
                "time_s",
                "frame_sha256",
                "width",
                "height",
            )
        }
        review = annotation.get("review")
        if (
            not isinstance(annotation, dict)
            or set(annotation) != V1_ANNOTATION_KEYS
            or type(annotation["schema_version"]) is not int
            or annotation["schema_version"] != 1
            or annotation["dataset_id"] != manifest.get("dataset_id")
            or annotation["frame_id"] != frame_id
            or type(annotation["revision"]) is not int
            or annotation["revision"] != 0
            or annotation["split"] != frame["split"]
            or annotation["event_alias"] != frame["event_alias"]
            or not isinstance(annotation["source"], dict)
            or set(annotation["source"]) != V1_SOURCE_KEYS
            or annotation["source"] != expected_source
            or annotation["objects"] != []
            or annotation["no_volleyball_visible"] is not False
            or not isinstance(review, dict)
            or set(review) != V1_PRISTINE_REVIEW_KEYS
            or review["status"] != "unreviewed"
            or review["source_use_authorized"] is not True
            or review["small_background_people_checked"] is not False
            or review["ball_lookalikes_checked"] is not False
            or not isinstance(review["note"], str)
        ):
            raise ValueError(
                f"source annotation is not a pristine v1 stub: {frame_id}"
            )
        if sha256_file(image) != frame.get("frame_sha256"):
            raise ValueError(f"source image hash mismatch: {frame_id}")
    return frames


def _prepare_locked(
    source_root: Path,
    output_root: Path,
    authorization_path: Path,
) -> dict:
    source_root = source_root.resolve()
    output_root = output_root.resolve()
    authorization_path = authorization_path.resolve()
    require_ignored_output(output_root)
    if output_root.exists() and any(output_root.iterdir()):
        raise ValueError(f"output root is not empty: {output_root}")
    source_manifest_path = source_root / "manifest.json"
    if not source_manifest_path.is_file():
        raise ValueError(f"missing source manifest: {source_manifest_path}")
    source_manifest = read_json(source_manifest_path)
    source_frames = validate_source_manifest(source_root, source_manifest)
    source_annotation_hashes = {
        frame["frame_id"]: sha256_file(source_root / frame["annotation_path"])
        for frame in source_frames
    }
    source_annotation_snapshot_sha256 = hashlib.sha256(
        json.dumps(
            source_annotation_hashes,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()

    authorization = validate_authorization(read_json(authorization_path))
    if authorization["dataset_id"] != DATASET_ID:
        raise ValueError(f"authorization dataset_id must be {DATASET_ID}")
    for scope in ("local_analysis", "human_annotation"):
        if authorization["scopes"][scope] != "allowed":
            raise ValueError(f"authorization scope {scope} must be allowed")

    output_root.mkdir(parents=True, exist_ok=True)
    copied_authorization = output_root / "authorization.json"
    shutil.copy2(authorization_path, copied_authorization)
    authorization_sha256 = sha256_file(copied_authorization)
    blind_subset_salt = secrets.token_hex(32)
    selected_blind = blind_ids(source_frames, blind_subset_salt)
    migrated_frames = []
    for source_frame in source_frames:
        frame = {
            "frame_id": source_frame["frame_id"],
            "split": source_frame["split"],
            "event_alias": source_frame["event_alias"],
            "clip_id": source_frame["clip_id"],
            "phase": source_frame["phase"],
            "time_s": source_frame["time_s"],
            "image_path": source_frame["image_path"],
            "annotation_path": source_frame["annotation_path"],
            "frame_sha256": source_frame["frame_sha256"],
            "width": source_frame["width"],
            "height": source_frame["height"],
            "blind_iaa_required": source_frame["frame_id"] in selected_blind,
            "sampling_source": "v1-comparator-stratified-challenge-pool",
            "comparator_labels_imported": False,
        }
        source_image = source_root / source_frame["image_path"]
        output_image = output_root / frame["image_path"]
        output_annotation = output_root / frame["annotation_path"]
        if not within(output_root, output_image):
            raise ValueError(f"output image path escapes the dataset: {frame['frame_id']}")
        if not within(output_root, output_annotation):
            raise ValueError(
                f"output annotation path escapes the dataset: {frame['frame_id']}"
            )
        output_image.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_image, output_image)
        atomic_json(
            output_annotation,
            annotation_stub(frame, authorization, authorization_sha256),
        )
        migrated_frames.append(frame)

    manifest = {
        "schema_version": 2,
        "dataset_id": DATASET_ID,
        "source_pool": {
            "dataset_id": source_manifest["dataset_id"],
            "manifest_sha256": sha256_file(source_manifest_path),
            "pristine_v1_annotation_snapshot_sha256": (
                source_annotation_snapshot_sha256
            ),
            "events": source_manifest.get("events", []),
        },
        "annotation_schema_sha256": sha256_file(SCHEMA_PATH),
        "ontology_path": "ontology-v2.md",
        "ontology_sha256": sha256_file(ONTOLOGY_PATH),
        "iaa_policy_path": "iaa-v2.json",
        "iaa_policy_sha256": sha256_file(IAA_PATH),
        "blind_subset_salt_sha256": hashlib.sha256(
            blind_subset_salt.encode()
        ).hexdigest(),
        "authorization_path": "authorization.json",
        "authorization_sha256": authorization_sha256,
        "production_cutover_eligible": False,
        "campaign_ready": False,
        "calibration_complete": False,
        "calibration_receipt_path": None,
        "calibration_receipt_sha256": None,
        "ball_density_receipt_path": None,
        "ball_density_receipt_sha256": None,
        "blind_iaa_passed": False,
        "blind_iaa_receipt_path": None,
        "blind_iaa_receipt_sha256": None,
        "uniform_control_complete": False,
        "uniform_control_receipt_path": None,
        "uniform_control_receipt_sha256": None,
        "locked_test_readiness_receipt_path": None,
        "locked_test_readiness_receipt_sha256": None,
        "labels_from_comparator": False,
        "frames": migrated_frames,
    }
    shutil.copy2(SCHEMA_PATH, output_root / "annotation-v2.schema.json")
    shutil.copy2(ONTOLOGY_PATH, output_root / "ontology-v2.md")
    shutil.copy2(IAA_PATH, output_root / "iaa-v2.json")
    atomic_json(output_root / "manifest.json", manifest)
    return {
        "dataset_id": DATASET_ID,
        "frames": len(migrated_frames),
        "blind_iaa_frames": len(selected_blind),
        "campaign_ready": False,
        "production_cutover_eligible": False,
        "output_root": str(output_root),
        "manifest_sha256": sha256_file(output_root / "manifest.json"),
    }


def prepare(
    source_root: Path,
    output_root: Path,
    authorization_path: Path,
) -> dict:
    source_root = source_root.resolve()
    lock_path = source_root / ".annotation-write.lock"
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_SH)
        try:
            return _prepare_locked(
                source_root,
                output_root,
                authorization_path,
            )
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-v1-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            prepare(args.source_v1_root, args.output_root, args.authorization),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
