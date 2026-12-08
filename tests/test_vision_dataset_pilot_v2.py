#!/usr/bin/env python3
"""Deterministic migration and rights-boundary tests for dataset v2."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION_DIR = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION_DIR))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


prepare = load_module(
    "prepare_annotation_pilot_v2",
    VISION_DIR / "prepare_annotation_pilot_v2.py",
)
server = load_module("annotation_server_v2_test", VISION_DIR / "annotation_server_v2.py")
calibration = load_module(
    "prepare_calibration_v2_test",
    VISION_DIR / "prepare_calibration_v2.py",
)
calibration_evidence = load_module(
    "summarize_calibration_v2_test",
    VISION_DIR / "summarize_calibration_v2.py",
)
uniform = load_module(
    "append_uniform_controls_v2_test",
    VISION_DIR / "append_uniform_controls_v2.py",
)


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def build_source(root: Path, train_events: int = 3) -> int:
    frames = []
    index = 0
    for split in prepare.VALID_SPLITS:
        for phase in prepare.PHASES:
            frame_count = 30 * train_events if split == "train" else 30
            for offset in range(frame_count):
                index += 1
                frame_id = f"frv-{index:020x}"
                event_number = offset // 30 + 1 if split == "train" else 1
                event_alias = f"event-{split}-{event_number:02d}"
                image_relpath = f"images/{split}/{frame_id}.jpg"
                annotation_relpath = f"annotations/{split}/{frame_id}.json"
                image = root / image_relpath
                image.parent.mkdir(parents=True, exist_ok=True)
                image.write_bytes(f"synthetic-{split}-{phase}-{offset}".encode())
                frames.append(
                    {
                        "frame_id": frame_id,
                        "split": split,
                        "event_alias": event_alias,
                        "clip_id": f"{split}-{phase}-{offset:02d}",
                        "phase": phase,
                        "time_s": float(offset),
                        "image_path": image_relpath,
                        "annotation_path": annotation_relpath,
                        "frame_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
                        "width": 100,
                        "height": 200,
                    }
                )
                write_json(
                    root / annotation_relpath,
                    {
                        "schema_version": 1,
                        "dataset_id": "film-room-owned-court-pilot-v1",
                        "frame_id": frame_id,
                        "revision": 0,
                        "split": split,
                        "event_alias": event_alias,
                        "source": {
                            "clip_id": f"{split}-{phase}-{offset:02d}",
                            "phase": phase,
                            "time_s": float(offset),
                            "frame_sha256": hashlib.sha256(
                                image.read_bytes()
                            ).hexdigest(),
                            "width": 100,
                            "height": 200,
                        },
                        "objects": [],
                        "no_volleyball_visible": False,
                        "review": {
                            "status": "unreviewed",
                            "source_use_authorized": True,
                            "small_background_people_checked": False,
                            "ball_lookalikes_checked": False,
                            "note": "Synthetic pristine source fixture.",
                        },
                    },
                )
    write_json(
        root / "manifest.json",
        {
            "schema_version": 1,
            "dataset_id": "film-room-owned-court-pilot-v1",
            "production_cutover_eligible": False,
            "labels_from_comparator": False,
            "annotation_schema_sha256": prepare.sha256_file(
                prepare.V1_SCHEMA_PATH
            ),
            "events": [
                {
                    "split": split,
                    "event_alias": event_alias,
                    "local_event_name": (
                        event_alias
                        if split == "train"
                        else f"local-{split}"
                    ),
                }
                for split, event_alias in (
                    *[
                        ("train", f"event-train-{number:02d}")
                        for number in range(1, train_events + 1)
                    ],
                    ("validation", "event-validation-01"),
                    ("test", "event-test-01"),
                )
            ],
            "frames": frames,
        },
    )
    return index


def auth(scopes: str = "allowed") -> dict:
    return {
        "schema_version": 1,
        "authorization_id": "auth-synthetic-migration-test",
        "dataset_id": prepare.DATASET_ID,
        "asserted_by": "test-fixture",
        "asserted_at": "2026-07-25T00:00:00Z",
        "scopes": {
            "local_analysis": scopes,
            "human_annotation": scopes,
            "model_training": "denied",
            "validation_test_evaluation": "denied",
            "third_party_transfer": "denied",
            "derived_weight_distribution": "denied",
        },
        "evidence_ref": "synthetic fixture only",
        "expires_at": None,
        "note": "No real footage rights are asserted.",
    }


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def empty_attempt() -> dict:
    return {
        "objects": [],
        "scene_state": "active-play",
        "ball_state": "absent",
        "pose_labels": [],
        "non_targets": [],
        "ignore_regions": [],
        "attestation": {
            "policy_version": "frv-ontology/2",
            "checked_all_people": True,
            "checked_small_background_people": True,
            "checked_ball_and_lookalikes": True,
            "checked_pose_targets": True,
            "checked_ignore_regions": True,
        },
    }


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "source"
        output = root / "output"
        total = build_source(source)
        auth_path = root / "authorization.json"
        write_json(auth_path, auth())
        summary = prepare.prepare(source, output, auth_path)
        assert summary["frames"] == total == 450
        assert summary["blind_iaa_frames"] == 180
        assert summary["campaign_ready"] is False
        manifest = json.loads((output / "manifest.json").read_text())
        assert manifest["uniform_control_complete"] is False
        assert manifest["calibration_complete"] is False
        assert manifest["blind_iaa_passed"] is False
        assert manifest["labels_from_comparator"] is False
        assert len(
            manifest["source_pool"][
                "pristine_v1_annotation_snapshot_sha256"
            ]
        ) == 64
        assert sum(frame["blind_iaa_required"] for frame in manifest["frames"]) == 180
        assert (
            sum(not frame["blind_iaa_required"] for frame in manifest["frames"])
            == 270
        )
        assert all(
            frame["sampling_source"] == "v1-comparator-stratified-challenge-pool"
            for frame in manifest["frames"]
        )
        store = server.DatasetStoreV2(output, "annotate", "synthetic-test")
        assert store.dataset_payload()["counts"] == {"unreviewed": 450}
        first = store.annotation(manifest["frames"][0]["frame_id"])
        assert first["attempts"] == []
        assert first["comparisons"] == []
        assert "source_use_authorized" not in json.dumps(first)
        calibration_root = root / "calibration"
        calibration_summary = calibration.prepare_calibration(
            output,
            calibration_root,
        )
        assert calibration_summary["frames"] == 30
        assert calibration_summary["phase_counts"] == {
            "apex": 10,
            "play-end": 10,
            "post": 10,
        }
        calibration_manifest = json.loads(
            (calibration_root / "manifest.json").read_text()
        )
        blind_ids = {
            frame["frame_id"]
            for frame in manifest["frames"]
            if frame["blind_iaa_required"]
        }
        assert all(
            frame["blind_iaa_required"]
            and frame["sampling_source"] == "disposable-human-calibration"
            and frame["frame_id"] not in blind_ids
            and frame["split"] == "train"
            for frame in calibration_manifest["frames"]
        )
        assert {
            frame["event_alias"] for frame in calibration_manifest["frames"]
        } == {
            "event-train-01",
            "event-train-02",
            "event-train-03",
        }
        policy_root = root / "calibration-policy"
        policy_root.mkdir()
        for filename in (
            "annotation-v2.schema.json",
            "ontology-v2.md",
            "iaa-v2.json",
        ):
            shutil.copy2(ROOT / "research/vision-dataset" / filename, policy_root)
        with (policy_root / "ontology-v2.md").open("a", encoding="utf-8") as handle:
            handle.write("\nSynthetic policy-root override fixture.\n")
        calibration_override_root = root / "calibration-override"
        calibration.prepare_calibration(
            output,
            calibration_override_root,
            policy_root,
        )
        override_manifest = json.loads(
            (calibration_override_root / "manifest.json").read_text()
        )
        assert override_manifest["ontology_sha256"] == hashlib.sha256(
            (policy_root / "ontology-v2.md").read_bytes()
        ).hexdigest()
        assert (calibration_override_root / "ontology-v2.md").read_bytes() == (
            policy_root / "ontology-v2.md"
        ).read_bytes()
        shared_authorization = auth()
        shared_authorization["authorization_id"] = (
            "auth-synthetic-shared-calibration-test"
        )
        shared_authorization["scopes"]["third_party_transfer"] = "allowed"
        shared_authorization["evidence_ref"] = (
            "synthetic remote-review authorization fixture"
        )
        shared_authorization_path = root / "shared-authorization.json"
        write_json(shared_authorization_path, shared_authorization)
        shared_root = root / "calibration-shared"
        shared_summary = calibration.prepare_calibration(
            output,
            shared_root,
            policy_root,
            shared_authorization_path,
        )
        shared_manifest = json.loads(
            (shared_root / "manifest.json").read_text()
        )
        shared_authorization_sha256 = hashlib.sha256(
            shared_authorization_path.read_bytes()
        ).hexdigest()
        assert shared_summary["authorization_id"] == (
            "auth-synthetic-shared-calibration-test"
        )
        assert shared_summary["third_party_transfer"] == "allowed"
        assert (
            shared_root / "authorization.json"
        ).read_bytes() == shared_authorization_path.read_bytes()
        assert (
            shared_manifest["authorization_sha256"]
            == shared_authorization_sha256
        )
        for frame in shared_manifest["frames"]:
            shared_annotation = json.loads(
                (shared_root / frame["annotation_path"]).read_text()
            )
            assert shared_annotation["authorization_ref"] == {
                "authorization_id": "auth-synthetic-shared-calibration-test",
                "sha256": shared_authorization_sha256,
            }
            assert shared_annotation["workflow"]["state"] == "unreviewed"
            assert shared_annotation["attempts"] == []
        wrong_dataset_authorization = dict(shared_authorization)
        wrong_dataset_authorization["dataset_id"] = "wrong-dataset"
        wrong_dataset_authorization_path = (
            root / "wrong-dataset-authorization.json"
        )
        write_json(
            wrong_dataset_authorization_path,
            wrong_dataset_authorization,
        )
        wrong_dataset_output = root / "wrong-dataset-output"
        expect_error(
            lambda: calibration.prepare_calibration(
                output,
                wrong_dataset_output,
                policy_root,
                wrong_dataset_authorization_path,
            ),
            "dataset_id does not match",
        )
        assert not wrong_dataset_output.exists()
        missing_policy_root = root / "missing-calibration-policy"
        missing_policy_root.mkdir()
        expect_error(
            lambda: calibration.prepare_calibration(
                output,
                root / "missing-calibration-output",
                missing_policy_root,
            ),
            "lacks required file",
        )
        calibration_primary = server.DatasetStoreV2(
            calibration_root,
            "annotate",
            "synthetic-calibration-a",
        )
        calibration_verifier = server.DatasetStoreV2(
            calibration_root,
            "blind-verify",
            "synthetic-calibration-b",
        )
        for frame in calibration_manifest["frames"]:
            calibration_primary.submit_attempt(
                frame["frame_id"],
                {"revision": 0, "attempt": empty_attempt()},
            )
            calibration_verifier.submit_attempt(
                frame["frame_id"],
                {"revision": 1, "attempt": empty_attempt()},
            )
        calibration_receipt = calibration_evidence.summarize(
            calibration_root
        )
        assert calibration_receipt["frame_count"] == 30
        assert calibration_receipt["phase_counts"] == {
            "apex": 10,
            "play-end": 10,
            "post": 10,
        }
        assert calibration_receipt["human_reviewed"] is False
        data_root = root / "data"
        for split in ("validation", "test"):
            proxies = data_root / "proxies" / f"local-{split}"
            proxies.mkdir(parents=True)
            for index in range(72):
                (proxies / f"CLIP-{index:03d}.mp4").write_bytes(b"proxy")
        outside_proxy = root / "outside.mp4"
        outside_proxy.write_bytes(b"outside")
        escaped_proxy = (
            data_root / "proxies" / "local-validation" / "ESCAPED.mp4"
        )
        escaped_proxy.symlink_to(outside_proxy)
        original_which = uniform.shutil.which
        original_probe = uniform.probe_duration
        original_extract = uniform.extract_frame
        original_dimensions = uniform.image_dimensions
        uniform.shutil.which = lambda name: name
        uniform.probe_duration = lambda ffprobe, path: 10.0
        uniform.extract_frame = (
            lambda ffmpeg, source, time_s, destination:
            (
                destination.parent.mkdir(parents=True, exist_ok=True),
                destination.write_bytes(
                    f"{source.name}:{time_s}".encode()
                ),
            )
        )
        uniform.image_dimensions = lambda ffprobe, path: (100, 200)
        try:
            expect_error(
                lambda: uniform.append_controls(output, data_root),
                "contained regular file",
            )
            escaped_proxy.unlink()
            expect_error(
                lambda: uniform.append_controls(output, data_root, 0),
                "exactly 72",
            )
            uniform_receipt = uniform.append_controls(output, data_root)
        finally:
            uniform.shutil.which = original_which
            uniform.probe_duration = original_probe
            uniform.extract_frame = original_extract
            uniform.image_dimensions = original_dimensions
        assert len(uniform_receipt["frame_ids"]) == 144
        augmented = json.loads((output / "manifest.json").read_text())
        assert augmented["uniform_control_complete"] is True
        assert sum(
            frame["sampling_source"] == "uniform-control"
            for frame in augmented["frames"]
        ) == 144

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "source"
        build_source(source)
        auth_path = root / "authorization.json"
        write_json(auth_path, auth("undecided"))
        expect_error(
            lambda: prepare.prepare(source, root / "output", auth_path),
            "local_analysis must be allowed",
        )
        assert not (root / "output" / "manifest.json").exists()

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "source"
        build_source(source)
        manifest = json.loads((source / "manifest.json").read_text())
        annotation_path = source / manifest["frames"][0]["annotation_path"]
        annotation = json.loads(annotation_path.read_text())
        annotation["schema_version"] = True
        annotation["revision"] = False
        write_json(annotation_path, annotation)
        auth_path = root / "authorization.json"
        write_json(auth_path, auth())
        expect_error(
            lambda: prepare.prepare(source, root / "output", auth_path),
            "not a pristine v1 stub",
        )
        assert not (root / "output" / "manifest.json").exists()

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "source"
        build_source(source, train_events=1)
        auth_path = root / "authorization.json"
        write_json(auth_path, auth())
        output = root / "output"
        prepare.prepare(source, output, auth_path)
        expect_error(
            lambda: calibration.prepare_calibration(
                output,
                root / "calibration",
            ),
            "requires three independent training-side events",
        )
        assert not (root / "calibration" / "manifest.json").exists()

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "source"
        build_source(source)
        manifest = json.loads((source / "manifest.json").read_text())
        annotation_path = source / manifest["frames"][0]["annotation_path"]
        annotation = json.loads(annotation_path.read_text())
        annotation["revision"] = 1
        write_json(annotation_path, annotation)
        auth_path = root / "authorization.json"
        write_json(auth_path, auth())
        expect_error(
            lambda: prepare.prepare(source, root / "output", auth_path),
            "not a pristine v1 stub",
        )
        assert not (root / "output" / "manifest.json").exists()

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "source"
        build_source(source)
        manifest = json.loads((source / "manifest.json").read_text())
        manifest["frames"][0]["annotation_path"] = "../../escaped.json"
        write_json(source / "manifest.json", manifest)
        auth_path = root / "authorization.json"
        write_json(auth_path, auth())
        expect_error(
            lambda: prepare.prepare(source, root / "output", auth_path),
            "annotation path escapes",
        )
        assert not (root / "escaped.json").exists()

    print("Film Room Vision dataset pilot v2: PASS")


if __name__ == "__main__":
    main()
