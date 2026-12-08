#!/usr/bin/env python3
"""Run the native Film Room Vision person/pose prototype on a fixed sample.

The generated frames and JSON stay outside the repository. Existing
Ultralytics results are read only as a separately labeled historical
comparator; they are not annotations and never become training data.
"""

from __future__ import annotations

import argparse
import json
import shutil
import statistics
import subprocess
import tempfile
from pathlib import Path


EVENTS = ("bell-pepper-2026", "jpo", "event-03")
CLIPS_PER_EVENT = 6


def choose(records: list[dict], count: int) -> list[dict]:
    if len(records) <= count:
        return records
    last = len(records) - 1
    indices = sorted({round(index * last / (count - 1)) for index in range(count)})
    return [records[index] for index in indices]


def sample_times(record: dict) -> list[tuple[str, float]]:
    apex = record.get("apex_times_s") or [record["duration_s"] / 2]
    post = record.get("post_window_s")
    times = [("apex", float(apex[len(apex) // 2]))]
    if post:
        times.append(("post", (float(post[0]) + float(post[1])) / 2))
    return times


def extract_frame(ffmpeg: str, source: Path, at: float, output: Path) -> None:
    result = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{at:.3f}",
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
        raise RuntimeError(f"frame extraction failed for {source}: {result.stderr}")


def raised_wrist(pose: dict, confidence: float = 0.3) -> int:
    joints = pose["joints"]
    shoulders = [
        joints.get("left_shoulder"),
        joints.get("right_shoulder"),
    ]
    shoulders = [point for point in shoulders if point and point["confidence"] >= confidence]
    if not shoulders:
        return 0
    higher_shoulder = min(point["y"] for point in shoulders)
    wrists = [joints.get("left_wrist"), joints.get("right_wrist")]
    return sum(
        1
        for point in wrists
        if point
        and point["confidence"] >= confidence
        and point["y"] < higher_shoulder
    )


def summarize(document: dict, manifest: list[dict]) -> dict:
    frames = document["frames"]
    if len(frames) != len(manifest):
        raise RuntimeError("probe returned the wrong frame count")
    rows = []
    for source, observed in zip(manifest, frames):
        heights = [
            person["height"] * observed["height"]
            for person in observed["persons"]
        ]
        rows.append(
            {
                **source,
                "persons": len(observed["persons"]),
                "poses": len(observed["poses"]),
                "raised_wrists": sum(raised_wrist(pose) for pose in observed["poses"]),
                "smallest_person_height_px": round(min(heights), 1) if heights else None,
                "errors": observed["errors"],
            }
        )
    valid = [row for row in rows if not row["errors"]]
    people_counts = [row["persons"] for row in valid]
    pose_counts = [row["poses"] for row in valid]
    heights = [
        row["smallest_person_height_px"]
        for row in valid
        if row["smallest_person_height_px"] is not None
    ]
    return {
        "evidence_kind": "synthetic-shadow-probe",
        "engine": document["engine"],
        "frames_requested": len(rows),
        "frames_valid": len(valid),
        "frames_with_person": sum(row["persons"] > 0 for row in valid),
        "frames_with_pose": sum(row["poses"] > 0 for row in valid),
        "mean_people_per_frame": round(statistics.mean(people_counts), 3)
        if people_counts
        else 0.0,
        "mean_poses_per_frame": round(statistics.mean(pose_counts), 3)
        if pose_counts
        else 0.0,
        "smallest_person_height_px": round(min(heights), 1) if heights else None,
        "volleyball_provider": "unimplemented",
        "cutover_eligible": False,
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("ffmpeg is required for the shadow probe")

    manifest: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="film-room-vision-") as temp:
        frames_dir = Path(temp)
        frame_paths = []
        for event in EVENTS:
            features_path = args.data_root / "analysis" / event / "features-raw.json"
            proxies = args.data_root / "proxies" / event
            records = json.loads(features_path.read_text(encoding="utf-8"))
            for record in choose(records, CLIPS_PER_EVENT):
                clip = record["clip"]
                for phase, at in sample_times(record):
                    frame = frames_dir / f"{event}--{clip}--{phase}.jpg"
                    extract_frame(ffmpeg, proxies / f"{clip}.mp4", at, frame)
                    frame_paths.append(frame)
                    manifest.append(
                        {
                            "event": event,
                            "clip": clip,
                            "phase": phase,
                            "time_s": round(at, 3),
                            "legacy_mean_persons_per_frame": record[
                                "mean_persons_per_frame"
                            ],
                        }
                    )

        result = subprocess.run(
            [str(args.probe), *(str(path) for path in frame_paths)],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise SystemExit(result.stderr)
        document = json.loads(result.stdout)
        report = summarize(document, manifest)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({key: value for key, value in report.items() if key != "rows"},
                     indent=2))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
