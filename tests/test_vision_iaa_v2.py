#!/usr/bin/env python3
"""Aggregate blind-IAA metric and human-boundary tests."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary) / "dataset"
        fixture.build_campaign(root)
        receipt = json.loads(
            (root / "evidence" / "blind-iaa-metrics.json").read_text()
        )
        assert receipt["metric_gate_passed"] is True
        assert receipt["human_independence_attested"] is False
        assert receipt["training_gate_passed"] is False
        assert receipt["frame_count"] == 120
        assert receipt["split_counts"] == {
            "train": 60,
            "validation": 60,
        }
        assert all(
            not key.startswith("test/")
            for key in receipt["split_phase_counts"]
        )
        assert all(
            count == 20
            for count in receipt["split_phase_counts"].values()
        )
        assert receipt["metrics"]["joint_pose_evaluable_coverage"]["value"] == 1
        assert len(receipt["annotation_snapshot_sha256"]) == 64
        assert len(receipt["dataset_definition_sha256"]) == 64

    print("Film Room Vision blind IAA v2: PASS")


if __name__ == "__main__":
    main()
