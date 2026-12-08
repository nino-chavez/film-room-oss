#!/usr/bin/env python3
"""Synthetic checks for no-comparator training-event expansion."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION_DIR = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION_DIR))
sys.path.insert(0, str(ROOT / "tests"))

import append_training_events_v2 as expansion  # noqa: E402
import inventory_source_event_v2 as inventory  # noqa: E402
import vision_v2_fixture as fixture  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def source_receipt(alias: str, local_name: str, source: Path) -> dict:
    records = []
    for index in range(30):
        path = source / f"C{index:04d}.MP4"
        path.write_bytes(f"{alias}-{index}".encode())
        records.append(
            {
                "relative_path": path.name,
                "kind": "video",
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "video": {
                    "codec": "h264",
                    "width": 1920,
                    "height": 1080,
                    "pixel_format": "yuv420p",
                    "color_space": "bt709",
                    "frame_rate": "30/1",
                    "duration_seconds": float(index + 1),
                    "bytes": path.stat().st_size,
                },
            }
        )
    identity_records = [
        {
            "relative_path": record["relative_path"],
            "kind": record["kind"],
            "bytes": record["bytes"],
            "sha256": record["sha256"],
        }
        for record in records
    ]
    return {
        "schema_version": 1,
        "receipt_kind": "private-source-event-inventory-v2",
        "event": {
            "event_alias": alias,
            "proposed_split": "train",
            "local_event_name": local_name,
            "assignment_status": "existing-exact-assignment",
        },
        "source_identity": {
            "portable_content_map_sha256": inventory.canonical_sha256(
                identity_records
            ),
            "files": records,
            "absolute_source_path_recorded": False,
        },
    }


def main() -> None:
    expect_error(
        lambda: expansion.parse_alias_paths(
            ["event-train-02=relative/source"],
            "--source",
        ),
        "path must be absolute",
    )
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        dataset = root / "dataset"
        fixture.build_campaign(dataset)
        manifest_path = dataset / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        original_validation = sum(
            frame["split"] == "validation" for frame in manifest["frames"]
        )
        original_test = sum(frame["split"] == "test" for frame in manifest["frames"])
        manifest["source_pool"]["events"] = [
            event
            for event in manifest["source_pool"]["events"]
            if event["event_alias"]
            in {"event-train-01", "event-validation-01", "event-test-01"}
        ]
        fixture.write_json(manifest_path, manifest)

        assignment_path = root / "assignments.json"
        assignment_events = [
            {
                "split": "train",
                "event_alias": "event-train-01",
                "local_event_name": "local-train-01",
                "available_clips": 30,
                "selected_clips": 30,
                "sampling_source": "synthetic-existing",
            },
            {
                "split": "train",
                "event_alias": "event-train-02",
                "local_event_name": "local-train-02",
                "available_clips": 30,
                "selected_clips": 24,
                "sampling_source": expansion.SAMPLING_SOURCE,
            },
            {
                "split": "train",
                "event_alias": "event-train-03",
                "local_event_name": "local-train-03",
                "available_clips": 30,
                "selected_clips": 24,
                "sampling_source": expansion.SAMPLING_SOURCE,
            },
            {
                "split": "validation",
                "event_alias": "event-validation-01",
                "local_event_name": "local-validation",
                "available_clips": 30,
                "selected_clips": 30,
                "sampling_source": "synthetic-existing",
            },
            {
                "split": "test",
                "event_alias": "event-test-01",
                "local_event_name": "local-test",
                "available_clips": 30,
                "selected_clips": 30,
                "sampling_source": "synthetic-existing",
            },
        ]
        fixture.write_json(
            assignment_path,
            {
                "schema_version": 2,
                "dataset_id": fixture.DATASET_ID,
                "source_pool": {"events": assignment_events},
            },
        )

        sources = {}
        receipts = {}
        receipt_documents = {}
        for number in (2, 3):
            alias = f"event-train-{number:02d}"
            local_name = f"local-train-{number:02d}"
            source = root / local_name
            source.mkdir()
            document = source_receipt(alias, local_name, source)
            receipt_path = root / f"{alias}.json"
            fixture.write_json(receipt_path, document)
            sources[alias] = source
            receipts[alias] = receipt_path
            receipt_documents[alias] = document

        identities = []
        for event in assignment_events:
            alias = event["event_alias"]
            split = event["split"]
            local_name = event["local_event_name"]
            if alias in receipt_documents:
                receipt_path = receipts[alias]
                receipt_sha256 = fixture.sha256(receipt_path)
                portable = receipt_documents[alias]["source_identity"][
                    "portable_content_map_sha256"
                ]
            else:
                receipt_sha256 = hashlib.sha256(f"receipt-{alias}".encode()).hexdigest()
                portable = hashlib.sha256(f"portable-{alias}".encode()).hexdigest()
            identities.append(
                {
                    "event_alias": alias,
                    "split": split,
                    "normalized_local_event_name": local_name,
                    "receipt_sha256": receipt_sha256,
                    "portable_content_map_sha256": portable,
                    "status": "bound-private-receipt",
                }
            )
        registry_path = root / "source-identities-v2.json"
        fixture.write_json(
            registry_path,
            {
                "schema_version": 1,
                "dataset_id": fixture.DATASET_ID,
                "registry_kind": "redacted-private-source-bindings-v2",
                "identities": identities,
            },
        )

        for alias, document in receipt_documents.items():
            selected = expansion.duration_stratified_videos(document, alias)
            assert len(selected) == 24
            durations = [record["video"]["duration_seconds"] for record in selected]
            assert sum(duration <= 10 for duration in durations) == 8
            assert sum(10 < duration <= 20 for duration in durations) == 8
            assert sum(duration > 20 for duration in durations) == 8
            assert selected == expansion.duration_stratified_videos(document, alias)

        original_registry_path = expansion.IDENTITY_REGISTRY_PATH
        original_extract = expansion.extract_normalized_frames
        original_dimensions = expansion.image_dimensions
        original_which = expansion.shutil.which
        expansion.IDENTITY_REGISTRY_PATH = registry_path
        expansion.shutil.which = lambda name: name

        def fake_extract(_ffmpeg, source, _record, targets):
            for time_s, destination in targets:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(f"{source.name}:{time_s}".encode())

        expansion.extract_normalized_frames = fake_extract
        expansion.image_dimensions = lambda _ffprobe, _path: (1280, 720)
        try:
            receipt = expansion.append_training_events(
                dataset,
                assignment_path,
                sources,
                receipts,
            )
            assert receipt["frames"] == 144
            assert receipt["human_annotation_complete"] is False
            assert receipt["training_started"] is False
            assert receipt["selection"]["comparator_outputs_consulted"] is False
            expanded = json.loads(manifest_path.read_text())
            assert len(expanded["frames"]) == len(manifest["frames"]) + 144
            assert sum(
                frame["split"] == "validation" for frame in expanded["frames"]
            ) == original_validation
            assert sum(frame["split"] == "test" for frame in expanded["frames"]) == (
                original_test
            )
            added = [
                frame
                for frame in expanded["frames"]
                if frame["sampling_source"] == expansion.SAMPLING_SOURCE
            ]
            assert len(added) == 144
            assert {frame["event_alias"] for frame in added} == {
                "event-train-02",
                "event-train-03",
            }
            assert {frame["phase"] for frame in added} == set(expansion.PHASES)
            assert all(
                frame["split"] == "train"
                and frame["blind_iaa_required"] is False
                and frame["comparator_labels_imported"] is False
                for frame in added
            )
            first_annotation = json.loads(
                (dataset / added[0]["annotation_path"]).read_text()
            )
            assert first_annotation["workflow"]["state"] == "unreviewed"
            assert first_annotation["attempts"] == []
            expect_error(
                lambda: expansion.append_training_events(
                    dataset,
                    assignment_path,
                    sources,
                    receipts,
                ),
                "already expanded",
            )
        finally:
            expansion.IDENTITY_REGISTRY_PATH = original_registry_path
            expansion.extract_normalized_frames = original_extract
            expansion.image_dimensions = original_dimensions
            expansion.shutil.which = original_which

    print("Film Room Vision training-event expansion v2: PASS")


if __name__ == "__main__":
    main()
