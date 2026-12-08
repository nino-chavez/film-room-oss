#!/usr/bin/env python3
"""Append incumbent-independent uniform evaluation controls to a private v2 pool."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from annotation_server import atomic_json, require_string, within
from annotation_server_v2 import DatasetStoreV2, sha256_file
from prepare_annotation_pilot import (
    extract_frame,
    image_dimensions,
    require_ignored_output,
    stable_frame_id,
)
from prepare_annotation_pilot_v2 import annotation_stub


EVALUATION_SPLITS = ("validation", "test")
DEFAULT_FRAMES_PER_EVENT = 72


def probe_duration(ffprobe: str, path: Path) -> float:
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    duration = float(result.stdout.strip())
    if duration <= 0:
        raise ValueError(f"proxy has no positive duration: {path}")
    return duration


def stable_candidates(
    proxies_root: Path,
    event_alias: str,
    count: int,
) -> list[Path]:
    candidates = []
    for candidate in proxies_root.glob("*.mp4"):
        resolved = candidate.resolve()
        if (
            candidate.is_symlink()
            or not resolved.is_file()
            or not within(proxies_root, resolved)
        ):
            raise ValueError(
                f"uniform-control proxy must be a contained regular file: {candidate}"
            )
        candidates.append(resolved)
    candidates = sorted(
        candidates,
        key=lambda path: hashlib.sha256(
            f"{event_alias}\0{path.name}".encode()
        ).hexdigest(),
    )
    if len(candidates) < count:
        raise ValueError(
            f"{event_alias} has {len(candidates)} proxies; {count} controls required"
        )
    return candidates[:count]


def stable_time(event_alias: str, clip_id: str, duration: float) -> float:
    digest = hashlib.sha256(f"{event_alias}\0{clip_id}\0uniform".encode()).digest()
    fraction = int.from_bytes(digest[:8], "big") / ((1 << 64) - 1)
    return round(min(max(duration * (0.15 + 0.7 * fraction), 0.0), duration - 0.01), 3)


def append_controls(
    dataset_root: Path,
    data_root: Path,
    frames_per_event: int = DEFAULT_FRAMES_PER_EVENT,
) -> dict:
    dataset_root = dataset_root.resolve()
    data_root = data_root.resolve()
    if frames_per_event != DEFAULT_FRAMES_PER_EVENT:
        raise ValueError(
            f"uniform controls require exactly {DEFAULT_FRAMES_PER_EVENT} "
            "frames per evaluation event"
        )
    require_ignored_output(dataset_root)
    store = DatasetStoreV2(dataset_root, "annotate", "uniform-control-preparer-v2")
    if store.manifest.get("uniform_control_complete") is not False:
        raise ValueError("uniform controls are already complete or not in a clean state")
    if any(
        frame.get("sampling_source") == "uniform-control"
        for frame in store.manifest["frames"]
    ):
        raise ValueError("partial uniform controls require explicit recovery")
    events = store.manifest.get("source_pool", {}).get("events")
    if not isinstance(events, list):
        raise ValueError("private source pool lacks event mappings")
    by_split = {
        event["split"]: event
        for event in events
        if isinstance(event, dict) and event.get("split") in EVALUATION_SPLITS
    }
    if set(by_split) != set(EVALUATION_SPLITS):
        raise ValueError("validation and test event mappings are required")
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg and ffprobe are required")

    new_frames = []
    lock_path = dataset_root / ".annotation-v2-write.lock"
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            for split in EVALUATION_SPLITS:
                event = by_split[split]
                event_alias = event["event_alias"]
                local_event_name = require_string(
                    event.get("local_event_name"),
                    f"{split}.local_event_name",
                )
                proxies_base = (data_root / "proxies").resolve()
                proxies_root = (proxies_base / local_event_name).resolve()
                if not within(proxies_base, proxies_root):
                    raise ValueError(
                        f"{split} proxy event escapes the private data root"
                    )
                if not proxies_root.is_dir():
                    raise FileNotFoundError(f"missing proxy event: {proxies_root}")
                for proxy in stable_candidates(
                    proxies_root,
                    event_alias,
                    frames_per_event,
                ):
                    clip_id = proxy.stem
                    time_s = stable_time(
                        event_alias,
                        clip_id,
                        probe_duration(ffprobe, proxy),
                    )
                    frame_id = stable_frame_id(
                        event_alias,
                        clip_id,
                        "uniform",
                        time_s,
                    )
                    image_relpath = Path("images") / split / f"{frame_id}.jpg"
                    annotation_relpath = (
                        Path("annotations") / split / f"{frame_id}.json"
                    )
                    image_path = dataset_root / image_relpath
                    annotation_path = dataset_root / annotation_relpath
                    if image_path.exists() or annotation_path.exists():
                        raise ValueError(f"uniform control already exists: {frame_id}")
                    extract_frame(ffmpeg, proxy, time_s, image_path)
                    width, height = image_dimensions(ffprobe, image_path)
                    frame = {
                        "frame_id": frame_id,
                        "split": split,
                        "event_alias": event_alias,
                        "clip_id": clip_id,
                        "phase": "uniform",
                        "time_s": time_s,
                        "image_path": str(image_relpath),
                        "annotation_path": str(annotation_relpath),
                        "frame_sha256": sha256_file(image_path),
                        "width": width,
                        "height": height,
                        "blind_iaa_required": False,
                        "sampling_source": "uniform-control",
                        "comparator_labels_imported": False,
                    }
                    atomic_json(
                        annotation_path,
                        annotation_stub(
                            frame,
                            store.authorization,
                            store.authorization_sha256,
                        ),
                    )
                    new_frames.append(frame)

            receipt = {
                "schema_version": 1,
                "evidence_kind": (
                    "incumbent-independent-clip-balanced-central-control-sample"
                ),
                "dataset_id": store.manifest["dataset_id"],
                "frames_per_evaluation_event": frames_per_event,
                "events": [
                    {
                        "split": split,
                        "event_alias": by_split[split]["event_alias"],
                        "frames": sum(
                            frame["split"] == split for frame in new_frames
                        ),
                    }
                    for split in EVALUATION_SPLITS
                ],
                "frame_ids": sorted(frame["frame_id"] for frame in new_frames),
                "comparator_outputs_consulted": False,
                "production_cutover_eligible": False,
            }
            receipt_path = dataset_root / "evidence" / "uniform-controls-v2.json"
            atomic_json(receipt_path, receipt)
            store.manifest["frames"].extend(new_frames)
            store.manifest["uniform_control_complete"] = True
            store.manifest[
                "uniform_control_receipt_path"
            ] = "evidence/uniform-controls-v2.json"
            store.manifest["uniform_control_receipt_sha256"] = sha256_file(
                receipt_path
            )
            atomic_json(store.manifest_path, store.manifest)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument(
        "--frames-per-evaluation-event",
        type=int,
        default=DEFAULT_FRAMES_PER_EVENT,
    )
    args = parser.parse_args()
    print(
        json.dumps(
            append_controls(
                args.dataset_root,
                args.data_root,
                args.frames_per_evaluation_event,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
