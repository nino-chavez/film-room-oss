#!/usr/bin/env python3
"""Seal a non-semantic readiness index before model selection.

This compiler belongs to the annotation campaign, not model evaluation. It
opens test annotations while annotation roles still own them, verifies that
every test frame has a canonical resolution, and publishes only frame IDs and
file hashes. Evaluators may hash those opaque files before reservation, but
must not parse test-label semantics until a selected ledger slot is reserved.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from annotation_server import atomic_json
from annotation_server_v2 import (
    DatasetStoreV2,
    dataset_definition_sha256,
    sha256_file,
)
from prepare_annotation_pilot import require_ignored_output


RESOLVED_STATES = {"independently-verified", "adjudicated"}


def summarize(dataset_root: Path) -> dict:
    store = DatasetStoreV2(
        dataset_root,
        "adjudicate",
        "locked-test-readiness-compiler-v2",
    )
    with store.read_transaction():
        frames = [
            frame for frame in store.manifest["frames"] if frame["split"] == "test"
        ]
        if not frames:
            raise ValueError("locked-test readiness requires test frames")
        annotation_hashes = {}
        frame_ids = []
        for frame in frames:
            document = store.annotation(frame["frame_id"])
            if document["workflow"]["state"] not in RESOLVED_STATES:
                raise ValueError(
                    f"locked-test frame is not resolved: {frame['frame_id']}"
                )
            canonical_id = document["workflow"]["canonical_attempt_id"]
            if not any(
                attempt["attempt_id"] == canonical_id
                and attempt["sealed"] is True
                for attempt in document["attempts"]
            ):
                raise ValueError(
                    f"locked-test frame lacks a sealed canonical attempt: "
                    f"{frame['frame_id']}"
                )
            frame_ids.append(frame["frame_id"])
            annotation_hashes[frame["frame_id"]] = sha256_file(
                store.annotation_path(frame["frame_id"])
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
                "annotation-campaign-locked-test-readiness-no-label-semantics"
            ),
            "dataset_id": store.manifest["dataset_id"],
            "dataset_definition_sha256": dataset_definition_sha256(store.manifest),
            "split": "test",
            "frame_count": len(frames),
            "frame_ids": sorted(frame_ids),
            "annotation_snapshot_sha256": snapshot,
            "annotation_sha256_by_frame": dict(sorted(annotation_hashes.items())),
            "all_frames_resolved": True,
            "human_evidence": False,
            "model_evaluation_eligible": False,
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
