#!/usr/bin/env python3
"""Prepare the private Film Room Vision annotation pilot.

This script uses historical feature documents only to spread the sample across
known coverage dimensions. It never converts comparator detections to labels.
Frames and annotation records are written to a gitignored local dataset root.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PLAN_PATH = ROOT / "research" / "vision-dataset" / "pilot-v1.json"
SCHEMA_PATH = ROOT / "research" / "vision-dataset" / "annotation.schema.json"
VALID_SPLITS = ("train", "validation", "test")
PHASES = ("apex", "play-end", "post")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        json.dump(document, handle, indent=2)
        handle.write("\n")
        temporary = Path(handle.name)
    temporary.replace(path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stable_frame_id(event_alias: str, clip: str, phase: str, time_s: float) -> str:
    identity = f"{event_alias}\0{clip}\0{phase}\0{time_s:.3f}".encode()
    return f"frv-{hashlib.sha256(identity).hexdigest()[:20]}"


def quantile_boundaries(values: list[float]) -> tuple[float, float]:
    ordered = sorted(values)
    if not ordered:
        return 0.0, 0.0
    last = len(ordered) - 1
    return ordered[round(last / 3)], ordered[round(2 * last / 3)]


def quantile_bin(value: float, boundaries: tuple[float, float]) -> int:
    if value <= boundaries[0]:
        return 0
    if value <= boundaries[1]:
        return 1
    return 2


def feature_value(record: dict, name: str) -> float:
    if name in record:
        return float(record.get(name) or 0.0)
    return float(record.get("features", {}).get(name) or 0.0)


def coverage_key(record: dict, boundaries: dict[str, tuple[float, float]]) -> tuple:
    return (
        quantile_bin(feature_value(record, "duration_s"), boundaries["duration_s"]),
        quantile_bin(
            feature_value(record, "mean_persons_per_frame"),
            boundaries["mean_persons_per_frame"],
        ),
        quantile_bin(
            feature_value(record, "subject_size_at_apex"),
            boundaries["subject_size_at_apex"],
        ),
        quantile_bin(
            feature_value(record, "ball_area_px"),
            boundaries["ball_area_px"],
        ),
        bool(record.get("post_fallback_last25pct")),
    )


def select_records(records: list[dict], count: int, event_alias: str) -> list[dict]:
    if count > len(records):
        raise ValueError(f"{event_alias} has {len(records)} clips; {count} required")
    metrics = (
        "duration_s",
        "mean_persons_per_frame",
        "subject_size_at_apex",
        "ball_area_px",
    )
    boundaries = {
        metric: quantile_boundaries([feature_value(record, metric) for record in records])
        for metric in metrics
    }
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for record in records:
        groups[coverage_key(record, boundaries)].append(record)
    for key, group in groups.items():
        group.sort(
            key=lambda record: hashlib.sha256(
                f"{event_alias}\0{key}\0{record['clip']}".encode()
            ).hexdigest()
        )

    selected: list[dict] = []
    keys = sorted(groups)
    depth = 0
    while len(selected) < count:
        progressed = False
        for key in keys:
            group = groups[key]
            if depth < len(group):
                selected.append(group[depth])
                progressed = True
                if len(selected) == count:
                    break
        if not progressed:
            raise RuntimeError("coverage selection exhausted unexpectedly")
        depth += 1
    return sorted(selected, key=lambda record: record["clip"].lower())


def clamped_time(value: float, duration: float) -> float:
    if duration <= 0:
        return 0.0
    return round(min(max(float(value), 0.0), max(0.0, duration - 0.01)), 3)


def frame_specs(record: dict) -> list[tuple[str, float]]:
    duration = float(record["duration_s"])
    apex_times = [float(value) for value in record.get("apex_times_s") or []]
    apex = apex_times[len(apex_times) // 2] if apex_times else duration / 2
    play_end = max(0.0, float(record.get("play_end_s") or apex) - 0.25)
    post_window = record.get("post_window_s") or []
    post = (
        (float(post_window[0]) + float(post_window[1])) / 2
        if len(post_window) >= 2
        else duration * 0.875
    )
    proposed = [
        ("apex", clamped_time(apex, duration)),
        ("play-end", clamped_time(play_end, duration)),
        ("post", clamped_time(post, duration)),
    ]

    # Very short or malformed clips can collapse phase times. Preserve three
    # distinct samples when the duration permits it without falsifying phases.
    used: list[float] = []
    output: list[tuple[str, float]] = []
    fallbacks = (duration * 0.25, duration * 0.5, duration * 0.875)
    for index, (phase, value) in enumerate(proposed):
        if any(abs(value - existing) < 0.04 for existing in used) and duration >= 0.3:
            value = clamped_time(fallbacks[index], duration)
        used.append(value)
        output.append((phase, value))
    return output


def parse_events(values: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for value in values:
        split, separator, event = value.partition("=")
        if not separator or split not in VALID_SPLITS or not event:
            raise ValueError(
                f"invalid --event {value!r}; expected train=EVENT, "
                "validation=EVENT, or test=EVENT"
            )
        if split in mapping:
            raise ValueError(f"duplicate event mapping for {split}")
        mapping[split] = event
    missing = set(VALID_SPLITS) - set(mapping)
    if missing:
        raise ValueError(f"missing event mapping for {', '.join(sorted(missing))}")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("one source event cannot cross dataset splits")
    return mapping


def require_ignored_output(output_root: Path) -> None:
    lexical = Path(os.path.abspath(output_root.expanduser()))
    if lexical.is_symlink():
        raise ValueError(f"output root may not be a symlink: {lexical}")
    candidates = {lexical, lexical.resolve()}
    for candidate in candidates:
        try:
            relative = candidate.relative_to(ROOT.resolve())
        except ValueError:
            continue
        result = subprocess.run(
            ["git", "check-ignore", "-q", "--", str(relative)],
            cwd=ROOT,
            check=False,
        )
        if result.returncode:
            raise ValueError(
                f"output root {candidate} is inside the repository but is not gitignored"
            )


def extract_frame(ffmpeg: str, source: Path, time_s: float, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{time_s:.3f}",
            "-i",
            str(source),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-y",
            str(output),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(f"frame extraction failed for {source}: {result.stderr.strip()}")


def image_dimensions(ffprobe: str, path: Path) -> tuple[int, int]:
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    stream = json.loads(result.stdout)["streams"][0]
    return int(stream["width"]), int(stream["height"])


def annotation_stub(
    plan: dict,
    frame: dict,
    authorized_by: str,
) -> dict:
    return {
        "schema_version": 1,
        "dataset_id": plan["dataset_id"],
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
        "objects": [],
        "no_volleyball_visible": False,
        "review": {
            "status": "unreviewed",
            "source_use_authorized": True,
            "small_background_people_checked": False,
            "ball_lookalikes_checked": False,
            "note": f"Source authorization asserted by {authorized_by}; objects require human annotation.",
        },
    }


def ensure_annotation_revision(path: Path) -> None:
    document = read_json(path)
    if "revision" in document:
        return
    document["revision"] = 0
    atomic_json(path, document)


def prepare(args: argparse.Namespace) -> dict:
    plan = read_json(PLAN_PATH)
    events = parse_events(args.event)
    output_root = args.output_root.resolve()
    require_ignored_output(output_root)
    if output_root.exists() and any(output_root.iterdir()) and not args.resume:
        raise ValueError(f"output root is not empty: {output_root}; use --resume")
    output_root.mkdir(parents=True, exist_ok=True)

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg and ffprobe are required")

    split_plan = {item["name"]: item for item in plan["splits"]}
    manifest = {
        "schema_version": 1,
        "dataset_id": plan["dataset_id"],
        "plan_sha256": sha256_file(PLAN_PATH),
        "annotation_schema_sha256": sha256_file(SCHEMA_PATH),
        "source_use_authorized_by": args.source_use_authorized_by,
        "production_cutover_eligible": False,
        "labels_from_comparator": False,
        "events": [],
        "frames": [],
    }

    total = sum(item["target_frames"] for item in plan["splits"])
    completed = 0
    for split in VALID_SPLITS:
        event_name = events[split]
        spec = split_plan[split]
        alias = spec["event_alias"]
        features_path = args.data_root / "analysis" / event_name / "features-raw.json"
        proxies_root = args.data_root / "proxies" / event_name
        if not features_path.is_file() or not proxies_root.is_dir():
            raise FileNotFoundError(f"missing analyzed event {event_name} under {args.data_root}")
        records = read_json(features_path)
        if len(records) != spec["available_clips"]:
            raise ValueError(
                f"{event_name} has {len(records)} feature records; "
                f"plan freezes {spec['available_clips']}"
            )
        selected = select_records(records, spec["selected_clips"], alias)
        manifest["events"].append(
            {
                "split": split,
                "event_alias": alias,
                "local_event_name": event_name,
                "available_clips": len(records),
                "selected_clips": len(selected),
                "comparator_use": "coverage-stratification-only",
            }
        )

        for record in selected:
            clip = record["clip"]
            source = proxies_root / f"{clip}.mp4"
            if not source.is_file():
                raise FileNotFoundError(f"missing proxy: {source}")
            for phase, time_s in frame_specs(record):
                frame_id = stable_frame_id(alias, clip, phase, time_s)
                image_relpath = Path("images") / split / f"{frame_id}.jpg"
                annotation_relpath = (
                    Path("annotations") / split / f"{frame_id}.json"
                )
                image_path = output_root / image_relpath
                annotation_path = output_root / annotation_relpath
                if not image_path.is_file():
                    extract_frame(ffmpeg, source, time_s, image_path)
                width, height = image_dimensions(ffprobe, image_path)
                frame = {
                    "frame_id": frame_id,
                    "split": split,
                    "event_alias": alias,
                    "clip_id": clip,
                    "phase": phase,
                    "time_s": time_s,
                    "image_path": str(image_relpath),
                    "annotation_path": str(annotation_relpath),
                    "frame_sha256": sha256_file(image_path),
                    "width": width,
                    "height": height,
                    "comparator_only": {
                        "coverage_cell_inputs": {
                            "duration_s": feature_value(record, "duration_s"),
                            "mean_persons_per_frame": feature_value(
                                record, "mean_persons_per_frame"
                            ),
                            "subject_size_at_apex": feature_value(
                                record, "subject_size_at_apex"
                            ),
                            "ball_area_px": feature_value(record, "ball_area_px"),
                            "post_fallback_last25pct": bool(
                                record.get("post_fallback_last25pct")
                            ),
                        },
                        "never_ground_truth": True,
                    },
                }
                if not annotation_path.exists():
                    atomic_json(
                        annotation_path,
                        annotation_stub(
                            plan,
                            frame,
                            args.source_use_authorized_by,
                        ),
                    )
                else:
                    ensure_annotation_revision(annotation_path)
                manifest["frames"].append(frame)
                completed += 1
                if completed % 50 == 0 or completed == total:
                    print(f"prepared {completed}/{total} frames", flush=True)

    if len(manifest["frames"]) != total:
        raise RuntimeError(
            f"prepared {len(manifest['frames'])} frames; plan requires {total}"
        )
    atomic_json(output_root / "manifest.json", manifest)
    shutil.copyfile(SCHEMA_PATH, output_root / "annotation.schema.json")
    summary = {
        "dataset_id": plan["dataset_id"],
        "frames": len(manifest["frames"]),
        "splits": {
            split: sum(frame["split"] == split for frame in manifest["frames"])
            for split in VALID_SPLITS
        },
        "output_root": str(output_root),
        "manifest_sha256": sha256_file(output_root / "manifest.json"),
        "production_cutover_eligible": False,
    }
    atomic_json(output_root / "preparation-summary.json", summary)
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument(
        "--event",
        action="append",
        default=[],
        help="event mapping, e.g. train=event-03",
    )
    parser.add_argument("--source-use-authorized-by", required=True)
    parser.add_argument("--resume", action="store_true")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    summary = prepare(args)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
