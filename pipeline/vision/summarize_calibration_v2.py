#!/usr/bin/env python3
"""Compile machine-checkable evidence from a completed calibration workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from annotation_server import atomic_json
from annotation_server_v2 import DatasetStoreV2, sha256_file
from prepare_annotation_pilot import require_ignored_output
from prepare_calibration_v2 import (
    CALIBRATION_EVENT_COUNT,
    calibration_event_quotas,
)


RESOLVED_STATES = {"independently-verified", "adjudicated"}
PHASES = ("apex", "play-end", "post")


def summarize(dataset_root: Path) -> dict:
    store = DatasetStoreV2(
        dataset_root,
        "adjudicate",
        "calibration-evidence-compiler-v2",
    )
    with store.read_transaction():
        if store.manifest.get("calibration_exercise") is not True:
            raise ValueError("dataset is not a calibration workspace")
        if len(store.manifest.get("frames", [])) != 30:
            raise ValueError("calibration workspace must contain exactly 30 frames")
        records = []
        phase_counts = Counter()
        split_counts = Counter()
        split_phase_counts = Counter()
        event_counts = Counter()
        event_phase_counts = Counter()
        annotation_hashes = {}
        for frame in store.manifest["frames"]:
            document = store.annotation(frame["frame_id"])
            if document["workflow"]["state"] not in RESOLVED_STATES:
                raise ValueError(
                    f"calibration frame is not independently resolved: {frame['frame_id']}"
                )
            canonical_id = document["workflow"]["canonical_attempt_id"]
            if not any(
                attempt["attempt_id"] == canonical_id
                and attempt["sealed"] is True
                for attempt in document["attempts"]
            ):
                raise ValueError(
                    f"calibration frame lacks a sealed canonical attempt: {frame['frame_id']}"
                )
            annotation_sha256 = sha256_file(
                store.annotation_path(frame["frame_id"])
            )
            annotation_hashes[frame["frame_id"]] = annotation_sha256
            phase_counts[frame["phase"]] += 1
            split_counts[frame["split"]] += 1
            split_phase_counts[(frame["split"], frame["phase"])] += 1
            event_counts[frame["event_alias"]] += 1
            event_phase_counts[(frame["event_alias"], frame["phase"])] += 1
            records.append(
                {
                    "frame_id": frame["frame_id"],
                    "split": frame["split"],
                    "event_alias": frame["event_alias"],
                    "phase": frame["phase"],
                    "sampling_source": frame["sampling_source"],
                    "frame_sha256": frame["frame_sha256"],
                    "annotation_sha256": annotation_sha256,
                    "canonical_attempt_id": canonical_id,
                }
            )
        if phase_counts != Counter({phase: 10 for phase in PHASES}):
            raise ValueError("calibration workspace must contain 10 frames per phase")
        event_aliases = sorted(
            {frame["event_alias"] for frame in store.manifest["frames"]},
            key=lambda alias: hashlib.sha256(
                f"frv-calibration-event/2\0{alias}".encode()
            ).hexdigest(),
        )
        if len(event_aliases) != CALIBRATION_EVENT_COUNT:
            raise ValueError(
                "calibration workspace must contain exactly three "
                "training-side events"
            )
        expected_event_phase = {
            (event_alias, phase): quota
            for phase in PHASES
            for event_alias, quota in zip(
                event_aliases,
                calibration_event_quotas(phase),
                strict=True,
            )
        }
        if (
            split_counts != Counter({"train": 30})
            or split_phase_counts
            != Counter({("train", phase): 10 for phase in PHASES})
            or event_phase_counts != Counter(expected_event_phase)
            or any(
                frame["sampling_source"] != "disposable-human-calibration"
                for frame in store.manifest["frames"]
            )
        ):
            raise ValueError(
                "calibration workspace must preserve the frozen three-event composition"
            )
        snapshot = hashlib.sha256(
            json.dumps(
                annotation_hashes,
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        return {
            "schema_version": 1,
            "evidence_kind": (
                "computed-calibration-resolution-evidence-not-human-approval"
            ),
            "dataset_id": store.manifest["dataset_id"],
            "workspace_manifest_sha256": sha256_file(store.manifest_path),
            "ontology_sha256": store.manifest["ontology_sha256"],
            "frame_count": 30,
            "phase_counts": dict(sorted(phase_counts.items())),
            "split_counts": dict(sorted(split_counts.items())),
            "split_phase_counts": {
                f"train/{phase}": split_phase_counts[("train", phase)]
                for phase in PHASES
            },
            "event_counts": dict(sorted(event_counts.items())),
            "event_phase_counts": {
                f"{event_alias}/{phase}": event_phase_counts[
                    (event_alias, phase)
                ]
                for event_alias in event_aliases
                for phase in PHASES
            },
            "annotation_snapshot_sha256": snapshot,
            "frames": sorted(records, key=lambda item: item["frame_id"]),
            "human_reviewed": False,
            "production_cutover_eligible": False,
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require_ignored_output(args.out)
    document = summarize(args.dataset_root)
    atomic_json(args.out, document, overwrite=False)
    print(json.dumps(document, indent=2))


if __name__ == "__main__":
    main()
