#!/usr/bin/env python3
"""Deterministic tests for the Film Room Vision annotation pilot."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "pipeline" / "vision" / "prepare_annotation_pilot.py"
PLAN_PATH = ROOT / "research" / "vision-dataset" / "pilot-v1.json"
SCHEMA_PATH = ROOT / "research" / "vision-dataset" / "annotation.schema.json"


def load_module():
    spec = importlib.util.spec_from_file_location("prepare_annotation_pilot", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def record(index: int) -> dict:
    return {
        "clip": f"CLIP-{index:03d}",
        "duration_s": 2.0 + index,
        "mean_persons_per_frame": float(index % 9),
        "apex_times_s": [0.5 + index / 10],
        "play_end_s": 1.5 + index / 10,
        "post_window_s": [1.6 + index / 10, 1.9 + index / 10],
        "post_fallback_last25pct": index % 2 == 0,
        "features": {
            "subject_size_at_apex": (index % 7) / 10,
            "ball_area_px": float((index % 11) * 100),
        },
    }


def main() -> None:
    module = load_module()
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    assert sum(split["target_frames"] for split in plan["splits"]) == 864
    assert [split["target_frames"] for split in plan["splits"]] == [432, 216, 216]
    assert plan["sample_size_derivation"]["normal_approximation_positive_examples"] == 139
    assert plan["production_cutover_eligible"] is False
    assert schema["properties"]["objects"]["items"]["properties"]["label"]["enum"] == [
        "person",
        "volleyball",
    ]
    assert schema["properties"]["source"]["properties"]["frame_sha256"]["pattern"]

    records = [record(index) for index in range(160)]
    first = module.select_records(records, 72, "event-test-01")
    second = module.select_records(list(reversed(records)), 72, "event-test-01")
    assert [item["clip"] for item in first] == [item["clip"] for item in second]
    assert len({item["clip"] for item in first}) == 72
    assert all(len(module.frame_specs(item)) == 3 for item in first)
    assert {
        phase for item in first for phase, _ in module.frame_specs(item)
    } == set(module.PHASES)

    mapping = module.parse_events(
        [
            "train=event-a",
            "validation=event-b",
            "test=event-c",
        ]
    )
    assert len(set(mapping.values())) == 3
    try:
        module.parse_events(
            [
                "train=event-a",
                "validation=event-a",
                "test=event-c",
            ]
        )
    except ValueError as error:
        assert "cannot cross" in str(error)
    else:
        raise AssertionError("event split leakage was accepted")

    source = {
        "frame_id": "frv-" + "a" * 20,
        "split": "test",
        "event_alias": "event-test-01",
        "clip_id": "CLIP-001",
        "phase": "apex",
        "time_s": 1.0,
        "frame_sha256": "b" * 64,
        "width": 720,
        "height": 1280,
    }
    stub = module.annotation_stub(plan, source, "test-operator")
    assert stub["objects"] == []
    assert stub["revision"] == 0
    assert stub["review"]["status"] == "unreviewed"
    assert stub["review"]["small_background_people_checked"] is False
    assert "comparator" not in json.dumps(stub).lower()

    print("Film Room Vision dataset pilot: PASS")


if __name__ == "__main__":
    main()
