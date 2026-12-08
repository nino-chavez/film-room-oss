#!/usr/bin/env python3
"""Verify private Film Room Vision frames, annotations, and split gates."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from annotation_server import DatasetStore, VALID_LABELS, validate_bbox


ROOT = Path(__file__).resolve().parents[2]
PLAN_PATH = ROOT / "research" / "vision-dataset" / "pilot-v1.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify(dataset_root: Path, check_frame_hashes: bool = True) -> dict:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    store = DatasetStore(dataset_root, "annotate", "integrity-check")
    if store.manifest.get("dataset_id") != plan["dataset_id"]:
        raise ValueError("private manifest dataset_id does not match the tracked plan")
    if store.manifest.get("production_cutover_eligible") is not False:
        raise ValueError("private pilot may not claim production cutover eligibility")
    if store.manifest.get("labels_from_comparator") is not False:
        raise ValueError("private manifest does not bar comparator labels")

    split_plan = {item["name"]: item for item in plan["splits"]}
    frame_counts = Counter()
    statuses = Counter()
    instance_counts: dict[str, Counter] = {
        split: Counter() for split in ("train", "validation", "test")
    }
    no_ball_counts = Counter({split: 0 for split in ("train", "validation", "test")})
    event_splits: dict[str, set[str]] = defaultdict(set)
    errors: list[str] = []
    seen_hashes: dict[str, tuple[str, str]] = {}

    for frame in store.manifest["frames"]:
        frame_id = frame["frame_id"]
        split = frame["split"]
        frame_counts[split] += 1
        event_splits[frame["event_alias"]].add(split)
        image_path = store.image_path(frame_id)
        if check_frame_hashes:
            actual_hash = sha256_file(image_path)
            if actual_hash != frame["frame_sha256"]:
                errors.append(f"{frame_id}: frame SHA-256 mismatch")
            prior = seen_hashes.get(actual_hash)
            identity = (frame["event_alias"], split)
            if prior and prior != identity:
                errors.append(
                    f"{frame_id}: duplicate frame bytes cross event/split boundary"
                )
            seen_hashes[actual_hash] = identity

        annotation = store.annotation(frame_id)
        revision = annotation.get("revision")
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
            errors.append(f"{frame_id}: annotation revision is invalid")
        source = annotation.get("source", {})
        immutable = {
            "clip_id": frame["clip_id"],
            "phase": frame["phase"],
            "time_s": frame["time_s"],
            "frame_sha256": frame["frame_sha256"],
            "width": frame["width"],
            "height": frame["height"],
        }
        if annotation.get("frame_id") != frame_id:
            errors.append(f"{frame_id}: annotation frame identity changed")
        if annotation.get("split") != split:
            errors.append(f"{frame_id}: annotation split changed")
        if annotation.get("event_alias") != frame["event_alias"]:
            errors.append(f"{frame_id}: annotation event alias changed")
        if source != immutable:
            errors.append(f"{frame_id}: annotation source identity changed")

        review = annotation.get("review", {})
        status = review.get("status")
        statuses[status] += 1
        if status == "verified":
            annotator = review.get("annotator")
            verifier = review.get("verifier")
            if not annotator or not verifier or annotator == verifier:
                errors.append(f"{frame_id}: independent verifier provenance is invalid")
            for check in (
                "source_use_authorized",
                "small_background_people_checked",
                "ball_lookalikes_checked",
            ):
                if review.get(check) is not True:
                    errors.append(f"{frame_id}: verified record is missing {check}")

        objects = annotation.get("objects")
        if not isinstance(objects, list):
            errors.append(f"{frame_id}: objects is not an array")
            continue
        ball_objects = 0
        for item in objects:
            try:
                if item.get("label") not in VALID_LABELS:
                    raise ValueError("invalid label")
                if item.get("provenance") != "human":
                    raise ValueError("non-human object in saved annotation")
                validate_bbox(item.get("bbox"))
            except (AttributeError, ValueError) as error:
                errors.append(f"{frame_id}: {error}")
                continue
            if status == "verified":
                instance_counts[split][item["label"]] += 1
            ball_objects += item["label"] == "volleyball"
        no_ball = annotation.get("no_volleyball_visible")
        if not isinstance(no_ball, bool):
            errors.append(f"{frame_id}: no_volleyball_visible is not boolean")
        elif no_ball:
            no_ball_counts[split] += 1
            if ball_objects:
                errors.append(f"{frame_id}: no-ball flag conflicts with volleyball box")

    for alias, splits in event_splits.items():
        if len(splits) != 1:
            errors.append(f"{alias}: event crosses splits {sorted(splits)}")
    for split, spec in split_plan.items():
        if frame_counts[split] != spec["target_frames"]:
            errors.append(
                f"{split}: {frame_counts[split]} frames; "
                f"{spec['target_frames']} required"
            )

    required_instances = plan["sample_size_derivation"][
        "normal_approximation_positive_examples"
    ]
    complete = statuses["verified"] == len(store.frames)
    evaluation_instance_gate = all(
        instance_counts[split][label] >= required_instances
        for split in ("validation", "test")
        for label in ("person", "volleyball")
    )
    summary = {
        "dataset_id": plan["dataset_id"],
        "manifest_sha256": sha256_file(store.manifest_path),
        "frames": len(store.frames),
        "frame_counts": dict(frame_counts),
        "statuses": {str(key): value for key, value in statuses.items()},
        "verified_instances": {
            split: dict(counts) for split, counts in instance_counts.items()
        },
        "no_volleyball_frames": dict(no_ball_counts),
        "all_frames_independently_verified": complete,
        "evaluation_instance_gate": evaluation_instance_gate,
        "training_export_eligible": complete and evaluation_instance_gate and not errors,
        "production_cutover_eligible": False,
        "errors": errors,
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--skip-frame-hashes", action="store_true")
    parser.add_argument("--require-training-eligible", action="store_true")
    args = parser.parse_args()
    summary = verify(
        args.dataset_root,
        check_frame_hashes=not args.skip_frame_hashes,
    )
    print(json.dumps(summary, indent=2))
    if summary["errors"]:
        raise SystemExit(1)
    if args.require_training_eligible and not summary["training_export_eligible"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
