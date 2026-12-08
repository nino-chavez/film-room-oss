#!/usr/bin/env python3
"""Summarize human-resolved volleyball density without freezing a target."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from annotation_server import atomic_json
from annotation_server_v2 import DatasetStoreV2
from export_training_dataset_v2 import validation_ball_density_summary
from prepare_annotation_pilot import require_ignored_output


def summarize(dataset_root: Path) -> dict:
    store = DatasetStoreV2(dataset_root, "adjudicate", "ball-density-compiler-v2")
    with store.read_transaction():
        return validation_ball_density_summary(store)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require_ignored_output(args.out)
    report = summarize(args.dataset_root)
    atomic_json(args.out, report, overwrite=False)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
