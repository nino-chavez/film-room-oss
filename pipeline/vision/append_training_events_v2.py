#!/usr/bin/env python3
"""Append operator-assigned training events without comparator detections.

The expansion uses only exact private source receipts and documented temporal
fallback anchors. It creates unreviewed annotation stubs; it does not create
labels, satisfy calibration, or start training.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import stat
import subprocess
from pathlib import Path
from uuid import uuid4

from annotation_server import atomic_json, require_string, within
from annotation_server_v2 import DatasetStoreV2, sha256_file
from inventory_source_event_v2 import (
    IDENTITY_REGISTRY_PATH,
    SOURCE_STABLE_FIELDS,
    collect_assignments,
    identity_registry,
    known_source_receipts,
    read_stable_json,
    sha256_fd,
)
from prepare_annotation_pilot import (
    frame_specs,
    image_dimensions,
    require_ignored_output,
    stable_frame_id,
)
from prepare_annotation_pilot_v2 import annotation_stub


FRAMES_PER_EVENT = 72
CLIPS_PER_EVENT = 24
PHASES = ("apex", "play-end", "post")
SAMPLING_SOURCE = "raw-temporal-anchor-training-expansion"
RECEIPT_PATH = Path("evidence/training-event-expansion-v2.json")


def parse_alias_paths(values: list[str], flag: str) -> dict[str, Path]:
    mappings = {}
    for value in values:
        alias, separator, raw_path = value.partition("=")
        if not separator or not alias or not raw_path:
            raise ValueError(f"{flag} must use EVENT_ALIAS=/absolute/path")
        if alias in mappings:
            raise ValueError(f"{flag} repeats {alias}")
        path = Path(raw_path).expanduser()
        if not path.is_absolute():
            raise ValueError(f"{flag} path must be absolute for {alias}")
        mappings[alias] = path.absolute()
    return mappings


def training_event_records(assignment_manifest: dict) -> dict[str, dict]:
    source_pool = assignment_manifest.get("source_pool")
    events = source_pool.get("events") if isinstance(source_pool, dict) else None
    if not isinstance(events, list):
        raise ValueError("assignment manifest source_pool.events must be an array")
    records = {}
    for event in events:
        if not isinstance(event, dict) or event.get("split") != "train":
            continue
        alias = require_string(event.get("event_alias"), "event.event_alias")
        local_name = require_string(
            event.get("local_event_name"),
            "event.local_event_name",
        )
        if alias in records:
            raise ValueError(f"assignment manifest repeats {alias}")
        if (
            type(event.get("available_clips")) is not int
            or event["available_clips"] < 1
            or type(event.get("selected_clips")) is not int
            or event["selected_clips"] < 1
        ):
            raise ValueError(f"assignment manifest clip counts are invalid for {alias}")
        records[alias] = {
            "split": "train",
            "event_alias": alias,
            "local_event_name": local_name,
            "available_clips": event["available_clips"],
            "selected_clips": event["selected_clips"],
            "sampling_source": require_string(
                event.get("sampling_source"),
                "event.sampling_source",
            ),
        }
    return records


def receipt_video_records(receipt: dict) -> list[dict]:
    source_identity = receipt.get("source_identity")
    files = source_identity.get("files") if isinstance(source_identity, dict) else None
    if not isinstance(files, list):
        raise ValueError("source receipt has no file ledger")
    videos = [
        record
        for record in files
        if isinstance(record, dict) and record.get("kind") == "video"
    ]
    if any(not isinstance(record.get("video"), dict) for record in videos):
        raise ValueError("source receipt video metadata is incomplete")
    return videos


def duration_stratified_videos(
    receipt: dict,
    event_alias: str,
    count: int = CLIPS_PER_EVENT,
) -> list[dict]:
    if count != CLIPS_PER_EVENT:
        raise ValueError(f"training expansion requires exactly {CLIPS_PER_EVENT} clips")
    videos = sorted(
        receipt_video_records(receipt),
        key=lambda record: (
            float(record["video"]["duration_seconds"]),
            record["relative_path"].casefold(),
        ),
    )
    if len(videos) < count:
        raise ValueError(
            f"{event_alias} has {len(videos)} videos; {count} are required"
        )
    tiers = [
        videos[: len(videos) // 3],
        videos[len(videos) // 3 : 2 * len(videos) // 3],
        videos[2 * len(videos) // 3 :],
    ]
    selected = []
    for tier_index, tier in enumerate(tiers):
        ordered = sorted(
            tier,
            key=lambda record: hashlib.sha256(
                (
                    f"frv-training-expansion/2\0{event_alias}\0"
                    f"{tier_index}\0{record['relative_path']}"
                ).encode()
            ).hexdigest(),
        )
        selected.extend(ordered[: count // 3])
    return sorted(
        selected,
        key=lambda record: record["relative_path"].casefold(),
    )


def contained_source_member(source_root: Path, relative_path: str) -> Path:
    source_root = source_root.expanduser().absolute()
    if source_root.is_symlink():
        raise ValueError(f"source root may not be a symlink: {source_root}")
    source_root = source_root.resolve()
    candidate = (source_root / relative_path).absolute()
    current = candidate
    while current != source_root:
        if current.is_symlink():
            raise ValueError(f"source member crosses a symlink: {relative_path}")
        if source_root not in current.parents:
            break
        current = current.parent
    resolved = candidate.resolve()
    if (
        candidate.is_symlink()
        or not resolved.is_file()
        or not within(source_root, resolved)
    ):
        raise ValueError(f"source member escapes or is not regular: {relative_path}")
    return resolved


def extract_normalized_frames(
    ffmpeg: str,
    source: Path,
    source_record: dict,
    targets: list[tuple[float, Path]],
) -> None:
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    file_descriptor = os.open(source, flags)
    try:
        before = os.fstat(file_descriptor)
        before_snapshot = tuple(
            getattr(before, field) for field in SOURCE_STABLE_FIELDS
        )
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_size != source_record["bytes"]
            or sha256_fd(file_descriptor) != source_record["sha256"]
        ):
            raise ValueError(f"source bytes do not match receipt: {source.name}")
        for time_s, destination in targets:
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.lseek(file_descriptor, 0, os.SEEK_SET)
            result = subprocess.run(
                [
                    ffmpeg,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-ss",
                    f"{time_s:.3f}",
                    "-fd",
                    str(file_descriptor),
                    "-i",
                    "fd:",
                    "-frames:v",
                    "1",
                    "-vf",
                    (
                        "scale=1280:1280:"
                        "force_original_aspect_ratio=decrease:flags=lanczos"
                    ),
                    "-q:v",
                    "2",
                    "-y",
                    str(destination),
                ],
                capture_output=True,
                text=True,
                check=False,
                pass_fds=(file_descriptor,),
            )
            if result.returncode:
                raise ValueError(
                    f"frame extraction failed for {source.name}: "
                    f"{result.stderr.strip()}"
                )
        after_fd = os.fstat(file_descriptor)
        after_path = source.lstat()
        after_fd_snapshot = tuple(
            getattr(after_fd, field) for field in SOURCE_STABLE_FIELDS
        )
        after_path_snapshot = tuple(
            getattr(after_path, field) for field in SOURCE_STABLE_FIELDS
        )
        if (
            stat.S_ISLNK(after_path.st_mode)
            or before_snapshot != after_fd_snapshot
            or before_snapshot != after_path_snapshot
        ):
            raise ValueError(f"source changed during extraction: {source.name}")
    finally:
        os.close(file_descriptor)


def append_training_events(
    dataset_root: Path,
    assignment_manifest_path: Path,
    source_roots: dict[str, Path],
    receipt_paths: dict[str, Path],
) -> dict:
    dataset_root = dataset_root.expanduser().absolute().resolve()
    require_ignored_output(dataset_root)
    assignment_manifest, assignment_manifest_sha256 = read_stable_json(
        assignment_manifest_path,
        "source assignment manifest",
    )
    assignments = collect_assignments([assignment_manifest])
    assigned_training = training_event_records(assignment_manifest)
    registry, registry_sha256 = identity_registry(IDENTITY_REGISTRY_PATH)
    assignment_keys = {
        (
            event["event_alias"],
            event["split"],
            event["normalized_local_event_name"],
        )
        for event in assignments
    }
    if set(registry) != assignment_keys:
        raise ValueError("tracked source identities do not cover exact assignments")

    if set(source_roots) != set(receipt_paths):
        raise ValueError("source and receipt aliases must match")
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg and ffprobe are required")

    lock_path = dataset_root / ".annotation-v2-write.lock"
    staging_root = dataset_root / f".training-expansion-{uuid4().hex}"
    moved_paths: list[tuple[Path, Path]] = []
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            store = DatasetStoreV2(
                dataset_root,
                "annotate",
                "training-event-expansion-v2",
            )
            if store.manifest.get("training_event_expansion_receipt_path"):
                raise ValueError("training events are already expanded")
            existing_events = store.manifest.get("source_pool", {}).get("events")
            if not isinstance(existing_events, list):
                raise ValueError("dataset source pool has no event assignments")
            existing_aliases = {
                event.get("event_alias")
                for event in existing_events
                if isinstance(event, dict)
            }
            new_aliases = set(assigned_training) - existing_aliases
            if new_aliases != set(source_roots):
                raise ValueError(
                    "source inputs must be exactly the unexpanded training assignments"
                )
            if len(new_aliases) != 2:
                raise ValueError("training expansion requires exactly two new events")

            validated_receipts = known_source_receipts(
                [receipt_paths[alias] for alias in sorted(new_aliases)],
                assignments,
                IDENTITY_REGISTRY_PATH,
            )
            validated_by_alias = {
                receipt["event_alias"]: receipt
                for receipt in validated_receipts
            }
            staging_root.mkdir()
            new_frames = []
            receipt_events = []
            for alias in sorted(new_aliases):
                event = assigned_training[alias]
                if (
                    event["selected_clips"] != CLIPS_PER_EVENT
                    or event["sampling_source"] != SAMPLING_SOURCE
                ):
                    raise ValueError(f"training assignment policy is invalid for {alias}")
                receipt, receipt_sha256 = read_stable_json(
                    receipt_paths[alias],
                    f"{alias} source receipt",
                )
                if receipt["event"].get("assignment_status") != "existing-exact-assignment":
                    raise ValueError(f"{alias} receipt is not an exact assignment")
                selected = duration_stratified_videos(receipt, alias)
                event_frame_ids = []
                selected_clip_ids = set()
                for source_record in selected:
                    source = contained_source_member(
                        source_roots[alias],
                        source_record["relative_path"],
                    )
                    clip_id = source.stem
                    normalized_clip_id = clip_id.casefold()
                    if normalized_clip_id in selected_clip_ids:
                        raise ValueError(
                            f"{alias} selected duplicate clip ID {clip_id}"
                        )
                    selected_clip_ids.add(normalized_clip_id)
                    specs = frame_specs(
                        {
                            "duration_s": float(
                                source_record["video"]["duration_seconds"]
                            )
                        }
                    )
                    targets = []
                    prepared = []
                    for phase, time_s in specs:
                        frame_id = stable_frame_id(alias, clip_id, phase, time_s)
                        image_relpath = (
                            Path("images") / "train" / f"{frame_id}.jpg"
                        )
                        annotation_relpath = (
                            Path("annotations") / "train" / f"{frame_id}.json"
                        )
                        targets.append((time_s, staging_root / image_relpath))
                        prepared.append(
                            (
                                frame_id,
                                phase,
                                time_s,
                                image_relpath,
                                annotation_relpath,
                            )
                        )
                    extract_normalized_frames(
                        ffmpeg,
                        source,
                        source_record,
                        targets,
                    )
                    for (
                        frame_id,
                        phase,
                        time_s,
                        image_relpath,
                        annotation_relpath,
                    ) in prepared:
                        image_path = staging_root / image_relpath
                        width, height = image_dimensions(ffprobe, image_path)
                        frame = {
                            "frame_id": frame_id,
                            "split": "train",
                            "event_alias": alias,
                            "clip_id": clip_id,
                            "phase": phase,
                            "time_s": time_s,
                            "image_path": str(image_relpath),
                            "annotation_path": str(annotation_relpath),
                            "frame_sha256": sha256_file(image_path),
                            "width": width,
                            "height": height,
                            "blind_iaa_required": False,
                            "sampling_source": SAMPLING_SOURCE,
                            "comparator_labels_imported": False,
                        }
                        atomic_json(
                            staging_root / annotation_relpath,
                            annotation_stub(
                                frame,
                                store.authorization,
                                store.authorization_sha256,
                            ),
                        )
                        new_frames.append(frame)
                        event_frame_ids.append(frame_id)
                receipt_events.append(
                    {
                        "event_alias": alias,
                        "split": "train",
                        "source_receipt_sha256": receipt_sha256,
                        "portable_content_map_sha256": validated_by_alias[alias][
                            "portable_content_map_sha256"
                        ],
                        "available_clips": event["available_clips"],
                        "selected_clips": len(selected),
                        "frames": len(event_frame_ids),
                        "frame_ids": sorted(event_frame_ids),
                    }
                )

            if len(new_frames) != FRAMES_PER_EVENT * len(new_aliases):
                raise AssertionError("training expansion frame count is invalid")
            receipt = {
                "schema_version": 1,
                "evidence_kind": "unreviewed-training-event-expansion-v2",
                "dataset_id": store.manifest["dataset_id"],
                "assignment_manifest_sha256": assignment_manifest_sha256,
                "source_identity_registry_sha256": registry_sha256,
                "selection": {
                    "clips_per_event": CLIPS_PER_EVENT,
                    "frames_per_clip": len(PHASES),
                    "phases": list(PHASES),
                    "sampling_source": SAMPLING_SOURCE,
                    "duration_tiers": 3,
                    "clips_per_duration_tier": CLIPS_PER_EVENT // 3,
                    "comparator_outputs_consulted": False,
                },
                "events": receipt_events,
                "frames": len(new_frames),
                "human_annotation_complete": False,
                "calibration_complete": False,
                "training_started": False,
                "production_cutover_eligible": False,
            }
            atomic_json(staging_root / RECEIPT_PATH, receipt)

            final_paths = [
                dataset_root / frame[path_key]
                for frame in new_frames
                for path_key in ("image_path", "annotation_path")
            ] + [dataset_root / RECEIPT_PATH]
            if any(path.exists() for path in final_paths):
                raise ValueError("training expansion would overwrite existing evidence")
            for final_path in final_paths:
                staged_path = staging_root / final_path.relative_to(dataset_root)
                final_path.parent.mkdir(parents=True, exist_ok=True)
                os.replace(staged_path, final_path)
                moved_paths.append((final_path, staged_path))

            store.manifest["frames"].extend(new_frames)
            store.manifest["source_pool"]["events"].extend(
                assigned_training[alias] for alias in sorted(new_aliases)
            )
            store.manifest["source_pool"][
                "assignment_manifest_sha256"
            ] = assignment_manifest_sha256
            store.manifest["source_pool"][
                "source_identity_registry_sha256"
            ] = registry_sha256
            store.manifest[
                "training_event_expansion_receipt_path"
            ] = str(RECEIPT_PATH)
            store.manifest[
                "training_event_expansion_receipt_sha256"
            ] = sha256_file(dataset_root / RECEIPT_PATH)
            store.manifest["campaign_ready"] = False
            store.manifest["calibration_complete"] = False
            atomic_json(store.manifest_path, store.manifest)
            moved_paths.clear()
            return receipt
        except Exception:
            for final_path, staged_path in reversed(moved_paths):
                staged_path.parent.mkdir(parents=True, exist_ok=True)
                if final_path.exists():
                    os.replace(final_path, staged_path)
            raise
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            if staging_root.exists():
                shutil.rmtree(staging_root)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--assignment-manifest", type=Path, required=True)
    parser.add_argument(
        "--source",
        action="append",
        default=[],
        help="EVENT_ALIAS=/absolute/private/source/root",
    )
    parser.add_argument(
        "--receipt",
        action="append",
        default=[],
        help="EVENT_ALIAS=/absolute/private/source/receipt.json",
    )
    args = parser.parse_args()
    receipt = append_training_events(
        args.dataset_root,
        args.assignment_manifest,
        parse_alias_paths(args.source, "--source"),
        parse_alias_paths(args.receipt, "--receipt"),
    )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
