#!/usr/bin/env python3
"""Synthetic source-event inventory and split-integrity tests."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION_DIR = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION_DIR))
MODULE_PATH = VISION_DIR / "inventory_source_event_v2.py"


def load_module():
    spec = importlib.util.spec_from_file_location(
        "inventory_source_event_v2",
        MODULE_PATH,
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def existing_manifest(path: Path) -> None:
    write_json(
        path,
        {
            "schema_version": 1,
            "dataset_id": "film-room-owned-court-pilot-v1",
            "events": [
                {
                    "split": "train",
                    "event_alias": "event-train-01",
                    "local_event_name": "event-03",
                },
                {
                    "split": "validation",
                    "event_alias": "event-validation-01",
                    "local_event_name": "mens-grass-tournament",
                },
                {
                    "split": "test",
                    "event_alias": "event-test-01",
                    "local_event_name": "jpo",
                },
            ],
        },
    )


def fake_probe(path: Path) -> dict:
    width, height = ((3840, 2160) if path.name == "B.MP4" else (1920, 1080))
    return {
        "codec": "h264",
        "width": width,
        "height": height,
        "pixel_format": "yuv420p",
        "color_space": "bt709",
        "frame_rate": "120000/1001",
        "duration_seconds": 5.5,
        "bytes": path.stat().st_size,
    }


def main() -> None:
    module = load_module()
    assert module.SOURCE_STABLE_FIELDS == (
        "st_dev",
        "st_ino",
        "st_size",
        "st_mtime_ns",
    )
    tracked_identities, tracked_registry_sha256 = module.identity_registry(
        module.IDENTITY_REGISTRY_PATH
    )
    assert tracked_registry_sha256 == (
        "844760a907de4672ba4e32fc59600a42fa83fadedbb9228bd8d62f269ef181a3"
    )
    assert set(tracked_identities) == {
        ("event-train-01", "train", "event-03"),
        ("event-train-02", "train", "event-05"),
        ("event-train-03", "train", "event-04"),
        ("event-validation-01", "validation", "mens-grass-tournament"),
        ("event-test-01", "test", "jpo"),
    }
    assert tracked_identities[
        ("event-test-01", "test", "jpo")
    ]["receipt_sha256"] == (
        "a318f98c27b1dc75ec46795ea596aee18012df9e69b7e414a2b61dc938c1250a"
    )
    original_probe = module.probe_video
    original_probe_version = module.probe_version
    module.probe_video = lambda _ffprobe, path, _source_fd: fake_probe(path)
    module.probe_version = lambda _ffprobe: "synthetic ffprobe 1.0"
    try:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest_path = root / "manifest.json"
            existing_manifest(manifest_path)
            event01_dir = root / "jpo"
            event01_dir.mkdir()
            (event01_dir / "J001.MP4").write_bytes(b"locked-test-video")
            (event01_dir / "J001M01.XML").write_bytes(b"locked-test-sidecar")
            event01_receipt = module.inventory(
                event01_dir,
                "event-test-01",
                "test",
                [manifest_path],
                ffprobe="synthetic-ffprobe",
            )
            drive_named_source = root / "Drive Export Folder"
            drive_named_source.mkdir()
            (drive_named_source / "C6628.MP4").write_bytes(
                b"historical-training-video"
            )
            historical_train = module.inventory(
                drive_named_source,
                "event-train-01",
                "train",
                [manifest_path],
                ffprobe="synthetic-ffprobe",
                local_event_name="event-03",
            )
            assert historical_train["event"] == {
                "event_alias": "event-train-01",
                "proposed_split": "train",
                "local_event_name": "event-03",
                "assignment_status": "existing-exact-assignment",
            }
            assert str(drive_named_source) not in json.dumps(historical_train)
            expect_error(
                lambda: module.inventory(
                    drive_named_source,
                    "event-train-01",
                    "train",
                    [manifest_path],
                    ffprobe="synthetic-ffprobe",
                    local_event_name=" ",
                ),
                "local event name must be a nonempty string",
            )
            known_event01_path = root / "jpo-source-receipt.json"
            write_json(known_event01_path, event01_receipt)
            registry_path = root / "source-identities-v2.json"
            write_json(
                registry_path,
                {
                    "schema_version": 1,
                    "dataset_id": "film-room-owned-court-pilot-v2",
                    "registry_kind": "redacted-private-source-bindings-v2",
                    "identities": [
                        {
                            "event_alias": "event-test-01",
                            "split": "test",
                            "normalized_local_event_name": "jpo",
                            "receipt_sha256": hashlib.sha256(
                                known_event01_path.read_bytes()
                            ).hexdigest(),
                            "portable_content_map_sha256": event01_receipt[
                                "source_identity"
                            ]["portable_content_map_sha256"],
                            "status": "bound-private-receipt",
                        }
                    ],
                },
            )
            source = root / "event-05"
            source.mkdir()
            (source / "A.MP4").write_bytes(b"video-a")
            (source / "A.XML").write_bytes(b"sidecar-a")
            (source / "B.MP4").write_bytes(b"video-b")
            (source / "C.MP4").write_bytes(b"video-c")
            (source / "CM01.XML").write_bytes(b"sidecar-c")
            (source / "orphan.xml").write_bytes(b"orphan")
            receipt = module.inventory(
                source,
                "event-train-02",
                "train",
                [manifest_path],
                [known_event01_path],
                ffprobe="synthetic-ffprobe",
                identity_registry_path=registry_path,
            )
            assert receipt["event"] == {
                "event_alias": "event-train-02",
                "proposed_split": "train",
                "local_event_name": "event-05",
                "assignment_status": "new-source-candidate",
            }
            assert receipt["media_summary"]["video_count"] == 3
            assert receipt["media_summary"]["paired_video_count"] == 2
            assert receipt["media_summary"]["missing_sidecars"] == ["B.MP4"]
            assert receipt["media_summary"]["orphan_sidecars"] == ["orphan.xml"]
            assert receipt["media_summary"]["duration_seconds"] == 16.5
            assert [item["video_count"] for item in receipt["media_summary"]["stream_profiles"]] == [2, 1]
            assert receipt["calibration"] == {
                "required_independent_training_events": 3,
                "existing_training_event_assignments": 1,
                "proposed_training_event_count_if_admitted": 2,
                "missing_events_if_admitted": 1,
                "candidate_independence_verified": False,
                "calibration_ready": False,
            }
            assert receipt["identity_coverage"] == {
                "existing_assignments": 3,
                "assignments_with_source_receipts": 1,
                "all_existing_source_identities_covered": False,
                "locked_test_source_identities_covered": True,
            }
            assert receipt["claims"] == {
                "source_inventory_complete": True,
                "source_files_mutated": False,
                "frames_extracted": False,
                "dataset_mutated": False,
                "authorization_granted": False,
                "human_annotation_complete": False,
                "training_started": False,
                "training_eligible": False,
            }
            assert receipt["source_identity"]["absolute_source_path_recorded"] is False
            assert str(source) not in json.dumps(receipt)
            expected_files = receipt["source_identity"]["files"]
            identity_files = [
                {
                    key: item[key]
                    for key in ("relative_path", "kind", "bytes", "sha256")
                }
                for item in expected_files
            ]
            assert receipt["source_identity"]["portable_content_map_sha256"] == (
                hashlib.sha256(
                    json.dumps(
                        identity_files,
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode()
                ).hexdigest()
            )

            same = module.inventory(
                source,
                "event-train-02",
                "train",
                [manifest_path],
                [known_event01_path],
                ffprobe="synthetic-ffprobe",
                identity_registry_path=registry_path,
            )
            assert same == receipt

            manifest_with_two_train = json.loads(manifest_path.read_text())
            manifest_with_two_train["events"].append(
                {
                    "split": "train",
                    "event_alias": "event-train-02",
                    "local_event_name": "other-train",
                }
            )
            manifest_with_two_train_path = root / "manifest-two-train.json"
            write_json(manifest_with_two_train_path, manifest_with_two_train)
            proposed_three = module.inventory(
                source,
                "event-train-03",
                "train",
                [manifest_with_two_train_path],
                [known_event01_path],
                ffprobe="synthetic-ffprobe",
                identity_registry_path=registry_path,
            )
            assert (
                proposed_three["calibration"][
                    "proposed_training_event_count_if_admitted"
                ]
                == 3
            )
            assert proposed_three["calibration"]["calibration_ready"] is False
            assert (
                proposed_three["calibration"]["candidate_independence_verified"]
                is False
            )

            steady_probe = module.probe_video

            def changing_probe(
                _ffprobe: str,
                path: Path,
                _source_fd: int,
            ) -> dict:
                result = fake_probe(path)
                path.write_bytes(path.read_bytes() + b"-changed")
                return result

            module.probe_video = changing_probe
            expect_error(
                lambda: module.inventory(
                    source,
                    "event-train-02",
                    "train",
                    [manifest_path],
                    [known_event01_path],
                    ffprobe="synthetic-ffprobe",
                    identity_registry_path=registry_path,
                ),
                "source file changed during inventory",
            )
            module.probe_video = steady_probe

            added_member = False

            def adding_probe(
                _ffprobe: str,
                path: Path,
                _source_fd: int,
            ) -> dict:
                nonlocal added_member
                result = fake_probe(path)
                if not added_member:
                    (path.parent / "D.MP4").write_bytes(b"added-video")
                    (path.parent / "DM01.XML").write_bytes(b"added-sidecar")
                    added_member = True
                return result

            module.probe_video = adding_probe
            expect_error(
                lambda: module.inventory(
                    source,
                    "event-train-02",
                    "train",
                    [manifest_path],
                    [known_event01_path],
                    ffprobe="synthetic-ffprobe",
                    identity_registry_path=registry_path,
                ),
                "source event membership changed",
            )
            module.probe_video = steady_probe

            first_probed_path = None
            prior_member_changed = False

            def changing_prior_probe(
                _ffprobe: str,
                path: Path,
                _source_fd: int,
            ) -> dict:
                nonlocal first_probed_path, prior_member_changed
                result = fake_probe(path)
                if first_probed_path is None:
                    first_probed_path = path
                elif not prior_member_changed:
                    first_probed_path.write_bytes(
                        first_probed_path.read_bytes() + b"-late-change"
                    )
                    prior_member_changed = True
                return result

            module.probe_video = changing_prior_probe
            expect_error(
                lambda: module.inventory(
                    source,
                    "event-train-02",
                    "train",
                    [manifest_path],
                    [known_event01_path],
                    ffprobe="synthetic-ffprobe",
                    identity_registry_path=registry_path,
                ),
                "changed before event inventory completed",
            )
            module.probe_video = steady_probe

            expect_error(
                lambda: module.inspect_assignment(
                    "event-train-02",
                    "train",
                    "jpo",
                    [json.loads(manifest_path.read_text())],
                ),
                "locked to test",
            )
            expect_error(
                lambda: module.inspect_assignment(
                    "event-train-02",
                    "train",
                    "JPO",
                    [json.loads(manifest_path.read_text())],
                ),
                "locked to test",
            )
            expect_error(
                lambda: module.inspect_assignment(
                    "event-train-02",
                    "train",
                    "new-event",
                    [],
                ),
                "authoritative existing manifest",
            )
            malformed_manifest = {
                "schema_version": 1,
                "dataset_id": "film-room-owned-court-pilot-v1",
                "events": "not-a-ledger",
            }
            expect_error(
                lambda: module.manifest_events(malformed_manifest),
                "ledger must be nonempty",
            )
            status, assignments = module.inspect_assignment(
                "event-test-01",
                "test",
                "jpo",
                [json.loads(manifest_path.read_text())],
            )
            assert status == "existing-exact-assignment"
            assert len(assignments) == 3
            jpo_copy = root / "jpo-copy"
            shutil.copytree(event01_dir, jpo_copy)
            expect_error(
                lambda: module.inventory(
                    jpo_copy,
                    "event-train-02",
                    "train",
                    [manifest_path],
                    [known_event01_path],
                    ffprobe="synthetic-ffprobe",
                    identity_registry_path=registry_path,
                ),
                "source bytes are already assigned to test/event-test-01",
            )
            expect_error(
                lambda: module.inventory(
                    source,
                    "event-train-02",
                    "train",
                    [manifest_path],
                    [],
                    ffprobe="synthetic-ffprobe",
                    identity_registry_path=registry_path,
                ),
                "known-source receipts for every locked-test event",
            )
            forged_receipt = json.loads(known_event01_path.read_text())
            forged_receipt["source_identity"][
                "portable_content_map_sha256"
            ] = "0" * 64
            forged_receipt_path = root / "forged-source-receipt.json"
            write_json(forged_receipt_path, forged_receipt)
            expect_error(
                lambda: module.known_source_receipts(
                    [forged_receipt_path],
                    assignments,
                    registry_path,
                ),
                "content identity does not reproduce",
            )
            empty_ledger_receipt = json.loads(known_event01_path.read_text())
            empty_ledger_receipt["source_identity"]["files"] = []
            empty_ledger_path = root / "empty-ledger-source-receipt.json"
            write_json(empty_ledger_path, empty_ledger_receipt)
            expect_error(
                lambda: module.known_source_receipts(
                    [empty_ledger_path],
                    assignments,
                    registry_path,
                ),
                "has no source file ledger",
            )
            expect_error(
                lambda: module.validate_event_alias(
                    "event-test-02",
                    "train",
                ),
                "does not match proposed split",
            )
            out = root / "new-receipt.json"
            written_sha = module.write_new_json(out, {"ok": True}, source)
            assert written_sha == hashlib.sha256(out.read_bytes()).hexdigest()
            expect_error(
                lambda: module.write_new_json(out, {"ok": False}, source),
                "will not be overwritten",
            )
            expect_error(
                lambda: module.write_new_json(
                    source / "inside-source.json",
                    {"ok": False},
                    source,
                ),
                "outside the private source event",
            )
            nested_source = source / "nested"
            nested_source.mkdir()
            source_alias = root / "source-alias"
            source_alias.symlink_to(source, target_is_directory=True)
            expect_error(
                lambda: module.write_new_json(
                    source_alias / "nested" / "ancestor-linked.json",
                    {"ok": False},
                    source,
                ),
                "outside the private source event",
            )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            source.mkdir()
            target = root / "outside.MP4"
            target.write_bytes(b"outside")
            (source / "escaped.MP4").symlink_to(target)
            expect_error(
                lambda: module.source_files(source),
                "may not contain symlinks",
            )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            source.mkdir()
            (source / "A.MP4").write_bytes(b"a")
            files = [source / "A.MP4", source / "a.mp4"]
            expect_error(
                lambda: module.validate_unique_stems(source, files),
                "case-insensitive duplicate",
            )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "A.MP4").write_bytes(b"a")
            (root / "AM01.MP4").write_bytes(b"am01")
            (root / "AM01.XML").write_bytes(b"ambiguous")
            expect_error(
                lambda: module.sidecar_target_key(
                    root,
                    root / "AM01.XML",
                    {"a", "am01"},
                ),
                "ambiguous",
            )
    finally:
        module.probe_video = original_probe
        module.probe_version = original_probe_version

    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "video.mp4"
        path.write_bytes(b"video")
        file_descriptor = os.open(path, os.O_RDONLY)
        original_run = module.subprocess.run

        class Result:
            returncode = 0
            stderr = ""
            stdout = json.dumps(
                {
                    "streams": [
                        {
                            "codec_name": "h264",
                            "width": 1920,
                            "height": 1080,
                            "pix_fmt": "yuv420p",
                            "color_space": "bt709",
                            "r_frame_rate": "120000/1001",
                        }
                    ],
                    "format": {"duration": "nan", "size": "5"},
                }
            )

        observed_ffprobe_command = None

        def invalid_metadata_run(*args, **_kwargs):
            nonlocal observed_ffprobe_command
            observed_ffprobe_command = args[0]
            return Result()

        module.subprocess.run = invalid_metadata_run
        try:
            expect_error(
                lambda: module.probe_video(
                    "synthetic-ffprobe",
                    path,
                    file_descriptor,
                ),
                "invalid video metadata",
            )
            assert observed_ffprobe_command[-3:] == ["-fd", str(file_descriptor), "fd:"]
        finally:
            module.subprocess.run = original_run
            os.close(file_descriptor)

    print("Film Room Vision source-event inventory v2: PASS")


if __name__ == "__main__":
    main()
