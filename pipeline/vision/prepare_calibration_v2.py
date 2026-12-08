#!/usr/bin/env python3
"""Prepare a disposable 30-frame ontology-calibration workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

from annotation_server import atomic_json, within
from annotation_server_v2 import (
    DatasetStoreV2,
    sha256_file,
    validate_authorization,
)
from prepare_annotation_pilot import require_ignored_output
from prepare_annotation_pilot_v2 import annotation_stub


PHASES = ("apex", "play-end", "post")
FRAMES_PER_PHASE = 10
CALIBRATION_EVENT_COUNT = 3


def calibration_event_quotas(phase: str) -> tuple[int, int, int]:
    if phase not in PHASES:
        raise ValueError(f"unsupported calibration phase: {phase}")
    index = PHASES.index(phase)
    quotas = [3, 3, 3]
    quotas[index] = 4
    return tuple(quotas)


def selected_calibration_events(frames: list[dict]) -> list[str]:
    eligible = {
        frame["event_alias"]
        for frame in frames
        if frame["split"] == "train"
        and frame["blind_iaa_required"] is False
        and frame.get("sampling_source") != "uniform-control"
    }
    ordered = sorted(
        eligible,
        key=lambda alias: hashlib.sha256(
            f"frv-calibration-event/2\0{alias}".encode()
        ).hexdigest(),
    )
    if len(ordered) < CALIBRATION_EVENT_COUNT:
        raise ValueError(
            "calibration requires three independent training-side events; "
            f"found={len(ordered)}"
        )
    return ordered[:CALIBRATION_EVENT_COUNT]


def select_calibration_frames(frames: list[dict]) -> list[dict]:
    event_aliases = selected_calibration_events(frames)
    selected = []
    for phase in PHASES:
        phase_selected = []
        for event_alias, quota in zip(
            event_aliases,
            calibration_event_quotas(phase),
            strict=True,
        ):
            candidates = [
                frame
                for frame in frames
                if frame["split"] == "train"
                and frame["event_alias"] == event_alias
                and frame["phase"] == phase
                and frame["blind_iaa_required"] is False
                and frame.get("sampling_source") != "uniform-control"
            ]
            candidates.sort(
                key=lambda frame: hashlib.sha256(
                    f"frv-calibration/2\0{frame['frame_id']}".encode()
                ).hexdigest()
            )
            if len(candidates) < quota:
                raise ValueError(
                    "calibration event lacks training-side frames; "
                    f"event={event_alias}, phase={phase}, "
                    f"required={quota}, found={len(candidates)}"
                )
            phase_selected.extend(candidates[:quota])
        if len(phase_selected) != FRAMES_PER_PHASE:
            raise AssertionError("calibration phase composition is invalid")
        selected.extend(phase_selected)
    return selected


def prepare_calibration(
    source_root: Path,
    output_root: Path,
    policy_root: Path | None = None,
    authorization_file: Path | None = None,
) -> dict:
    source_root = source_root.resolve()
    output_root = output_root.resolve()
    policy_root = (
        source_root if policy_root is None else policy_root.resolve()
    )
    require_ignored_output(output_root)
    if output_root.exists() and any(output_root.iterdir()):
        raise ValueError(f"calibration output is not empty: {output_root}")
    source = DatasetStoreV2(
        source_root,
        "annotate",
        "calibration-preparer-v2",
        allow_pristine_embedded_schema=True,
    )
    authorization_path = (
        source.authorization_path
        if authorization_file is None
        else authorization_file.resolve()
    )
    if not authorization_path.is_file():
        raise ValueError(
            f"calibration authorization file is missing: {authorization_path}"
        )
    authorization_bytes = authorization_path.read_bytes()
    try:
        authorization = validate_authorization(
            json.loads(authorization_bytes)
        )
    except json.JSONDecodeError as error:
        raise ValueError("calibration authorization is not valid JSON") from error
    if authorization["dataset_id"] != source.manifest["dataset_id"]:
        raise ValueError(
            "calibration authorization dataset_id does not match the source"
        )
    for scope in ("local_analysis", "human_annotation"):
        if authorization["scopes"].get(scope) != "allowed":
            raise ValueError(
                f"calibration authorization scope {scope} is not allowed"
            )
    authorization_sha256 = hashlib.sha256(authorization_bytes).hexdigest()
    selected = select_calibration_frames(source.manifest["frames"])
    output_root.mkdir(parents=True, exist_ok=True)
    policy_paths = {}
    for filename in (
        "annotation-v2.schema.json",
        "ontology-v2.md",
        "iaa-v2.json",
    ):
        source_path = policy_root / filename
        if not source_path.is_file():
            raise ValueError(
                f"calibration policy root lacks required file: {filename}"
            )
        policy_paths[filename] = source_path
    shutil.copy2(authorization_path, output_root / "authorization.json")
    for filename, source_path in policy_paths.items():
        shutil.copy2(source_path, output_root / filename)

    frames = []
    for original in selected:
        frame = json.loads(json.dumps(original))
        source_image = source.image_path(frame["frame_id"])
        source_annotation = source.annotation_path(frame["frame_id"])
        frame["image_path"] = str(source_image.relative_to(source.root))
        frame["annotation_path"] = str(source_annotation.relative_to(source.root))
        frame["blind_iaa_required"] = True
        frame["sampling_source"] = "disposable-human-calibration"
        image_path = output_root / frame["image_path"]
        if not within(output_root, image_path):
            raise ValueError(
                f"calibration image path escapes output: {frame['frame_id']}"
            )
        image_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_image, image_path)
        annotation_path = output_root / frame["annotation_path"]
        if not within(output_root, annotation_path):
            raise ValueError(
                f"calibration annotation path escapes output: {frame['frame_id']}"
            )
        atomic_json(
            annotation_path,
            annotation_stub(
                frame,
                authorization,
                authorization_sha256,
            ),
        )
        frames.append(frame)

    manifest = {
        "schema_version": 2,
        "dataset_id": source.manifest["dataset_id"],
        "source_pool": {
            "dataset_id": source.manifest["dataset_id"],
            "manifest_sha256": sha256_file(source.manifest_path),
        },
        "annotation_schema_sha256": sha256_file(
            output_root / "annotation-v2.schema.json"
        ),
        "ontology_path": "ontology-v2.md",
        "ontology_sha256": sha256_file(output_root / "ontology-v2.md"),
        "iaa_policy_path": "iaa-v2.json",
        "iaa_policy_sha256": sha256_file(output_root / "iaa-v2.json"),
        "authorization_path": "authorization.json",
        "authorization_sha256": authorization_sha256,
        "production_cutover_eligible": False,
        "calibration_exercise": True,
        "campaign_ready": False,
        "calibration_complete": False,
        "blind_iaa_passed": False,
        "uniform_control_complete": False,
        "labels_from_comparator": False,
        "frames": frames,
    }
    atomic_json(output_root / "manifest.json", manifest)
    DatasetStoreV2(
        output_root,
        "annotate",
        "calibration-policy-validator-v2",
    )
    counts = Counter(frame["phase"] for frame in frames)
    return {
        "dataset_id": manifest["dataset_id"],
        "evidence_kind": "disposable-human-calibration-workspace",
        "frames": len(frames),
        "phase_counts": dict(sorted(counts.items())),
        "human_calibration_complete": False,
        "production_cutover_eligible": False,
        "authorization_id": authorization["authorization_id"],
        "third_party_transfer": authorization["scopes"][
            "third_party_transfer"
        ],
        "output_root": str(output_root),
        "manifest_sha256": sha256_file(output_root / "manifest.json"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-v2-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument(
        "--policy-root",
        type=Path,
        help=(
            "directory containing the exact annotation-v2.schema.json, "
            "ontology-v2.md, and iaa-v2.json for this disposable workspace"
        ),
    )
    parser.add_argument(
        "--authorization-file",
        type=Path,
        help=(
            "exact authorization record to bind into this new disposable "
            "workspace; the source authorization remains unchanged"
        ),
    )
    args = parser.parse_args()
    print(
        json.dumps(
            prepare_calibration(
                args.source_v2_root,
                args.output_root,
                args.policy_root,
                args.authorization_file,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
