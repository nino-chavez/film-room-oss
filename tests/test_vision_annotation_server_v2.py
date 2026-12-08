#!/usr/bin/env python3
"""Behavior, privacy, and append-only tests for annotation workflow v2."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread


ROOT = Path(__file__).resolve().parents[1]
VISION_DIR = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION_DIR))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


server = load_module("annotation_server_v2", VISION_DIR / "annotation_server_v2.py")


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def authorization(dataset_id: str) -> dict:
    return {
        "schema_version": 1,
        "authorization_id": "auth-test-only",
        "dataset_id": dataset_id,
        "asserted_by": "synthetic-test-fixture",
        "asserted_at": "2026-07-25T00:00:00Z",
        "scopes": {
            "local_analysis": "allowed",
            "human_annotation": "allowed",
            "model_training": "denied",
            "validation_test_evaluation": "denied",
            "third_party_transfer": "denied",
            "derived_weight_distribution": "denied",
        },
        "evidence_ref": "disposable synthetic fixture",
        "expires_at": None,
        "note": "Tests workflow mechanics only; grants no footage rights.",
    }


def annotation(frame: dict, auth: dict, auth_hash: str) -> dict:
    return {
        "schema_version": 2,
        "dataset_id": auth["dataset_id"],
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
        "policy_ref": {"ontology": "frv-ontology/2", "iaa": "frv-iaa/2"},
        "authorization_ref": {
            "authorization_id": auth["authorization_id"],
            "sha256": auth_hash,
        },
        "workflow": {
            "state": "unreviewed",
            "round": 1,
            "blind_iaa_required": frame["blind_iaa_required"],
            "canonical_attempt_id": None,
        },
        "attempts": [],
        "comparisons": [],
        "resolutions": [],
        "audit": [],
    }


def fixture(root: Path) -> list[str]:
    dataset_id = "film-room-owned-court-pilot-v2"
    schema_source = ROOT / "research" / "vision-dataset" / "annotation-v2.schema.json"
    ontology_source = ROOT / "research" / "vision-dataset" / "ontology-v2.md"
    iaa_source = ROOT / "research" / "vision-dataset" / "iaa-v2.json"
    (root / "annotation-v2.schema.json").write_bytes(schema_source.read_bytes())
    (root / "ontology-v2.md").write_bytes(ontology_source.read_bytes())
    (root / "iaa-v2.json").write_bytes(iaa_source.read_bytes())
    auth = authorization(dataset_id)
    auth_path = root / "authorization.json"
    write_json(auth_path, auth)
    auth_hash = hashlib.sha256(auth_path.read_bytes()).hexdigest()
    frames = []
    for index, blind in enumerate((True, False), start=1):
        frame_id = f"frv-{index:020x}"
        frame = {
            "frame_id": frame_id,
            "split": "train",
            "event_alias": "event-train-01",
            "clip_id": f"CLIP-{index:03d}",
            "phase": "apex",
            "time_s": float(index),
            "image_path": f"images/train/{frame_id}.jpg",
            "annotation_path": f"annotations/train/{frame_id}.json",
            "frame_sha256": f"{index:064x}",
            "width": 100,
            "height": 200,
            "blind_iaa_required": blind,
            "sampling_source": "synthetic-test",
            "comparator_labels_imported": False,
        }
        frames.append(frame)
        image = root / frame["image_path"]
        image.parent.mkdir(parents=True, exist_ok=True)
        image.write_bytes(b"synthetic-image")
        frame["frame_sha256"] = hashlib.sha256(image.read_bytes()).hexdigest()
        write_json(root / frame["annotation_path"], annotation(frame, auth, auth_hash))
    write_json(
        root / "manifest.json",
        {
            "schema_version": 2,
            "dataset_id": dataset_id,
            "annotation_schema_sha256": hashlib.sha256(
                (root / "annotation-v2.schema.json").read_bytes()
            ).hexdigest(),
            "ontology_path": "ontology-v2.md",
            "ontology_sha256": hashlib.sha256(
                (root / "ontology-v2.md").read_bytes()
            ).hexdigest(),
            "iaa_policy_path": "iaa-v2.json",
            "iaa_policy_sha256": hashlib.sha256(
                (root / "iaa-v2.json").read_bytes()
            ).hexdigest(),
            "authorization_path": "authorization.json",
            "authorization_sha256": auth_hash,
            "production_cutover_eligible": False,
            "campaign_ready": False,
            "frames": frames,
        },
    )
    return [frame["frame_id"] for frame in frames]


def valid_attempt(person: bool = False) -> dict:
    objects = []
    if person:
        objects.append(
            {
                "id": "person-1",
                "label": "person",
                "bbox": {"x": 0.1, "y": 0.1, "width": 0.1, "height": 0.2},
                "box_basis": "visible-extent",
                "visibility": "clear",
                "truncated": False,
                "person_context": "participant-or-official",
            }
        )
    return {
        "objects": objects,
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


def submit(store, frame_id: str, revision: int, attempt: dict):
    return store.submit_attempt(
        frame_id,
        {"revision": revision, "attempt": attempt},
    )


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def main() -> None:
    trusted_origin = "https://calibration-review.trycloudflare.com"
    assert server.validate_trusted_origin(
        "https://CALIBRATION-REVIEW.trycloudflare.com/"
    ) == trusted_origin
    for invalid_origin in (
        "http://calibration-review.trycloudflare.com",
        "https://calibration-review.trycloudflare.com/path",
        "https://calibration-review.trycloudflare.com:8443",
        "https://*.trycloudflare.com",
        "https://127.0.0.1",
    ):
        expect_error(
            lambda value=invalid_origin: server.validate_trusted_origin(value),
            "trusted_origin",
        )

    source = {
        "width": 100,
        "height": 200,
        "phase": "apex",
    }
    def weighted_person(identifier: str, width: float) -> dict:
        return {
            "id": identifier,
            "label": "person",
            "bbox": {"x": 0.0, "y": 0.0, "width": width, "height": 0.5},
            "box_basis": "visible-extent",
            "visibility": "clear",
            "truncated": False,
            "person_context": "participant-or-official",
        }

    weighted_pairs, _, _ = server.match_objects(
        [weighted_person("left-1", 0.2), weighted_person("left-2", 0.25)],
        [weighted_person("right-1", 0.2), weighted_person("right-2", 0.35)],
        {"width": 100, "height": 100},
    )
    assert {
        (pair["left_id"], pair["right_id"]) for pair in weighted_pairs
    } == {("left-1", "right-1"), ("left-2", "right-2")}

    uncertain_left = {
        "attempt_id": "attempt-left",
        **valid_attempt(),
        "ball_state": "uncertain",
        "non_targets": [
            {
                "id": "lookalike-left",
                "kind": "volleyball-lookalike",
                "subtype": "round-background-object",
                "bbox": {"x": 0.4, "y": 0.4, "width": 0.1, "height": 0.1},
            }
        ],
    }
    uncertain_right = json.loads(json.dumps(uncertain_left))
    uncertain_right["attempt_id"] = "attempt-right"
    assert (
        server.compare_attempts(uncertain_left, uncertain_right, source)["agreement"]
        is False
    )

    ball_left = {
        "attempt_id": "attempt-ball-left",
        **valid_attempt(),
        "objects": [
            {
                "id": "ball-small",
                "label": "volleyball",
                "bbox": {"x": 0.47, "y": 0.47, "width": 0.06, "height": 0.06},
                "box_basis": "visible-extent",
                "visibility": "clear",
                "truncated": False,
                "ball_motion": "airborne",
            }
        ],
        "ball_state": "present",
    }
    ball_right = json.loads(json.dumps(ball_left))
    ball_right["attempt_id"] = "attempt-ball-right"
    ball_right["objects"][0]["id"] = "ball-huge"
    ball_right["objects"][0]["bbox"] = {
        "x": 0.25,
        "y": 0.25,
        "width": 0.5,
        "height": 0.5,
    }
    assert (
        server.compare_attempts(ball_left, ball_right, source)["agreement"] is False
    )

    tolerant_left = {
        "attempt_id": "attempt-tolerant-left",
        **valid_attempt(),
        "non_targets": [
            {
                "id": "lookalike-left",
                "kind": "volleyball-lookalike",
                "subtype": "non-game-volleyball",
                "bbox": {"x": 0.2, "y": 0.2, "width": 0.2, "height": 0.2},
            }
        ],
        "ignore_regions": [
            {
                "id": "ignore-left",
                "applies_to": ["person"],
                "reason": "crowd",
                "bbox": {"x": 0.5, "y": 0.5, "width": 0.4, "height": 0.4},
            }
        ],
    }
    tolerant_right = json.loads(json.dumps(tolerant_left))
    tolerant_right["attempt_id"] = "attempt-tolerant-right"
    tolerant_right["non_targets"][0]["id"] = "lookalike-right"
    tolerant_right["non_targets"][0]["bbox"]["x"] = 0.23
    tolerant_right["ignore_regions"][0]["id"] = "ignore-right"
    tolerant_right["ignore_regions"][0]["bbox"]["x"] = 0.55
    tolerant = server.compare_attempts(tolerant_left, tolerant_right, source)
    assert tolerant["agreement"] is True
    assert tolerant["details"]["lookalikes_equal"] is True
    assert tolerant["details"]["ignore_regions_equal"] is True
    assert tolerant["details"]["lookalike_pairs"][0]["iou"] > 0.5
    assert tolerant["details"]["ignore_region_pairs"][0]["iou"] > 0.5

    unreviewable = valid_attempt()
    unreviewable.update(
        {
            "scene_state": "uncertain",
            "ball_state": "uncertain",
            "ignore_regions": [
                {
                    "id": "ignore-unreviewable",
                    "applies_to": ["person", "volleyball"],
                    "reason": "frame-unreviewable",
                    "bbox": {"x": 0, "y": 0, "width": 1, "height": 1},
                }
            ],
        }
    )
    server.validate_attempt_payload(unreviewable, source)
    invalid_unreviewable = json.loads(json.dumps(unreviewable))
    invalid_unreviewable["scene_state"] = "active-play"
    expect_error(
        lambda: server.validate_attempt_payload(invalid_unreviewable, source),
        "frame-unreviewable requires",
    )

    participant = weighted_person("pose-participant", 0.2)
    other = weighted_person("pose-other", 0.2)
    other["id"] = "pose-other"
    other["person_context"] = "other-person"
    pose_attempt = valid_attempt()
    pose_attempt["objects"] = [participant, other]
    pose_attempt["scene_state"] = "post-play"
    visible_point = {"x": 0.1, "y": 0.1, "visibility": "visible"}
    pose_attempt["pose_labels"] = [
        {
            "person_object_id": participant["id"],
            "pose_evaluable": True,
            "left_shoulder": visible_point,
            "right_shoulder": visible_point,
            "left_wrist": visible_point,
            "right_wrist": visible_point,
            "reason": None,
        }
    ]
    server.validate_attempt_payload(
        pose_attempt,
        {"width": 100, "height": 200, "phase": "apex"},
    )
    pose_for_other = json.loads(json.dumps(pose_attempt))
    pose_for_other["pose_labels"].append(
        {
            **pose_for_other["pose_labels"][0],
            "person_object_id": other["id"],
        }
    )
    expect_error(
        lambda: server.validate_attempt_payload(
            pose_for_other,
            {"width": 100, "height": 200, "phase": "post"},
        ),
        "participant-or-official",
    )

    with tempfile.TemporaryDirectory() as temporary:
        legacy_root = Path(temporary)
        legacy_frame, _ = fixture(legacy_root)
        embedded_schema = legacy_root / "annotation-v2.schema.json"
        embedded_schema.write_bytes(embedded_schema.read_bytes() + b"\n")
        legacy_manifest_path = legacy_root / "manifest.json"
        legacy_manifest = json.loads(legacy_manifest_path.read_text())
        legacy_manifest["annotation_schema_sha256"] = hashlib.sha256(
            embedded_schema.read_bytes()
        ).hexdigest()
        write_json(legacy_manifest_path, legacy_manifest)
        expect_error(
            lambda: server.DatasetStoreV2(
                legacy_root,
                "annotate",
                "legacy-normal-open",
            ),
            "does not match tracked schema",
        )
        legacy_store = server.DatasetStoreV2(
            legacy_root,
            "annotate",
            "legacy-pristine-open",
            allow_pristine_embedded_schema=True,
        )
        assert legacy_store.uses_pristine_embedded_schema is True
        expect_error(
            lambda: legacy_store.submit_attempt(
                legacy_frame,
                {"revision": 0, "attempt": valid_attempt()},
            ),
            "compatibility is read-only",
        )

    with tempfile.TemporaryDirectory() as temporary:
        operated_root = Path(temporary)
        operated_frame, _ = fixture(operated_root)
        operated_store = server.DatasetStoreV2(
            operated_root,
            "annotate",
            "legacy-operated-author",
        )
        operated_store.submit_attempt(
            operated_frame,
            {"revision": 0, "attempt": valid_attempt()},
        )
        operated_schema = operated_root / "annotation-v2.schema.json"
        operated_schema.write_bytes(operated_schema.read_bytes() + b"\n")
        operated_manifest_path = operated_root / "manifest.json"
        operated_manifest = json.loads(operated_manifest_path.read_text())
        operated_manifest["annotation_schema_sha256"] = hashlib.sha256(
            operated_schema.read_bytes()
        ).hexdigest()
        write_json(operated_manifest_path, operated_manifest)
        expect_error(
            lambda: server.DatasetStoreV2(
                operated_root,
                "annotate",
                "legacy-operated-open",
                allow_pristine_embedded_schema=True,
            ),
            "wholly pristine unreviewed source pool",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        blind_frame, visible_frame = fixture(root)

        primary = server.DatasetStoreV2(root, "annotate", "human-a")
        assert all(
            frame["blind_iaa_required"] is False
            for frame in primary.dataset_payload()["frames"]
        )
        assert (
            primary.role_view(blind_frame)["workflow"]["blind_iaa_required"]
            is None
        )
        crafted = {
            "revision": 0,
            "status": "unreviewed",
            "attempt": valid_attempt(),
        }
        expect_error(
            lambda: primary.submit_attempt(blind_frame, crafted),
            "extra=['status']",
        )
        first = submit(primary, blind_frame, 0, valid_attempt())
        assert first["workflow"]["state"] == "awaiting-blind-verification"
        assert len(primary.annotation(blind_frame)["attempts"]) == 1

        same_actor = server.DatasetStoreV2(root, "blind-verify", "human-a")
        expect_error(
            lambda: submit(same_actor, blind_frame, 1, valid_attempt()),
            "must be distinct",
        )
        blind = server.DatasetStoreV2(root, "blind-verify", "human-b")
        blind_view = blind.role_view(blind_frame)
        assert blind_view["attempts"] == []
        assert "person-1" not in json.dumps(blind_view)
        resolved = submit(blind, blind_frame, 1, valid_attempt())
        assert resolved["workflow"]["state"] == "independently-verified"
        stored = blind.annotation(blind_frame)
        assert len(stored["attempts"]) == 2
        assert len(stored["comparisons"]) == 1
        assert stored["comparisons"][0]["agreement"] is True
        assert len(stored["resolutions"]) == 1
        resolved_view = blind.role_view(blind_frame)
        assert [item["attempt_id"] for item in resolved_view["attempts"]] == [
            resolved_view["workflow"]["canonical_attempt_id"]
        ]

        adjudicator = server.DatasetStoreV2(root, "adjudicate", "human-c")
        reopened = adjudicator.reopen(
            blind_frame,
            {"revision": 2, "reason": "policy calibration changed"},
        )
        assert reopened["workflow"]["state"] == "reopened"
        assert reopened["workflow"]["round"] == 2
        assert len(adjudicator.annotation(blind_frame)["attempts"]) == 2

        primary_two = server.DatasetStoreV2(root, "annotate", "human-d")
        awaiting = submit(primary_two, blind_frame, 3, valid_attempt(person=True))
        assert awaiting["workflow"]["state"] == "awaiting-blind-verification"
        blind_two = server.DatasetStoreV2(root, "blind-verify", "human-e")
        disagreement = submit(blind_two, blind_frame, 4, valid_attempt())
        assert disagreement["workflow"]["state"] == "needs-adjudication"
        comparison = blind_two.annotation(blind_frame)["comparisons"][-1]
        assert comparison["agreement"] is False
        assert comparison["details"]["unmatched_left"] == ["person-1"]

        adjudication_attempt = valid_attempt(person=True)
        adjudicated = submit(adjudicator, blind_frame, 5, adjudication_attempt)
        assert adjudicated["workflow"]["state"] == "adjudicated"
        assert {
            item["kind"] for item in adjudicated["attempts"]
        } == {"annotation", "blind-verification", "adjudication"}
        assert len(adjudicator.annotation(blind_frame)["resolutions"]) == 2
        primary_resolved_view = primary_two.role_view(blind_frame)
        assert [
            item["attempt_id"] for item in primary_resolved_view["attempts"]
        ] == [primary_resolved_view["workflow"]["canonical_attempt_id"]]

        visible_primary = server.DatasetStoreV2(root, "annotate", "human-f")
        visible_waiting = submit(visible_primary, visible_frame, 0, valid_attempt(person=True))
        assert visible_waiting["workflow"]["state"] == "awaiting-visible-verification"
        verifier = server.DatasetStoreV2(root, "verify", "human-g")
        visible_view = verifier.role_view(visible_frame)
        assert visible_view["attempts"] == []
        assert "person-1" not in json.dumps(visible_view)
        visible_resolved = submit(verifier, visible_frame, 1, valid_attempt(person=True))
        assert visible_resolved["workflow"]["state"] == "independently-verified"
        assert [item["attempt_id"] for item in visible_resolved["attempts"]] == [
            visible_resolved["workflow"]["canonical_attempt_id"]
        ]
        inconsistent = verifier.annotation(visible_frame)
        schema = ROOT / "research" / "vision-dataset" / "annotation-v2.schema.json"
        schema_check = """
          import Ajv2020 from 'ajv/dist/2020.js';
          import fs from 'node:fs';
          const schema = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
          const document = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
          const validate = new Ajv2020({allErrors: true, validateFormats: false}).compile(schema);
          if (!validate(document)) {
            console.error(JSON.stringify(validate.errors));
            process.exit(2);
          }
        """
        subprocess.run(
            [
                "node",
                "--input-type=module",
                "-e",
                schema_check,
                str(schema),
                str(verifier.annotation_path(visible_frame)),
            ],
            cwd=ROOT,
            check=True,
        )
        invalid_schema_document = json.loads(json.dumps(inconsistent))
        invalid_schema_document["attempts"][0]["objects"][0]["ball_motion"] = "airborne"
        invalid_path = root / "invalid-schema-document.json"
        write_json(invalid_path, invalid_schema_document)
        invalid_result = subprocess.run(
            [
                "node",
                "--input-type=module",
                "-e",
                schema_check,
                str(schema),
                str(invalid_path),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        assert invalid_result.returncode == 2, invalid_result.stderr
        inconsistent["workflow"]["state"] = "adjudicated"
        expect_error(
            lambda: server.validate_workflow_invariants(inconsistent),
            "adjudicated history is inconsistent",
        )

        tampered = adjudicator.annotation(blind_frame)
        tampered["source"]["clip_id"] = "TAMPERED"
        write_json(adjudicator.annotation_path(blind_frame), tampered)
        expect_error(
            lambda: adjudicator.annotation(blind_frame),
            "private manifest identity",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        _, visible_frame = fixture(root)
        stores = [
            server.DatasetStoreV2(root, "annotate", "race-a"),
            server.DatasetStoreV2(root, "annotate", "race-b"),
        ]

        def race(store):
            try:
                submit(store, visible_frame, 0, valid_attempt())
                return "saved"
            except ValueError:
                return "rejected"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(race, stores))
        assert sorted(results) == ["rejected", "saved"]
        final = stores[0].annotation(visible_frame)
        assert final["revision"] == 1
        assert len(final["attempts"]) == 1

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        fixture(root)
        manifest = json.loads((root / "manifest.json").read_text())
        manifest["frames"][0]["frame_id"] = "../escaped"
        write_json(root / "manifest.json", manifest)
        expect_error(
            lambda: server.DatasetStoreV2(root, "annotate", "human-a"),
            "manifest frame_id is invalid",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        fixture(root)
        auth = json.loads((root / "authorization.json").read_text())
        auth["scopes"]["human_annotation"] = "denied"
        write_json(root / "authorization.json", auth)
        manifest = json.loads((root / "manifest.json").read_text())
        manifest["authorization_sha256"] = hashlib.sha256(
            (root / "authorization.json").read_bytes()
        ).hexdigest()
        write_json(root / "manifest.json", manifest)
        expect_error(
            lambda: server.DatasetStoreV2(root, "annotate", "human-a"),
            "human_annotation is not allowed",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        frame_id, _ = fixture(root)
        live = server.DatasetStoreV2(root, "annotate", "human-live")
        live.image_path(frame_id)
        image_path = live.image_path(frame_id)
        image_path.write_bytes(b"mutated-after-first-read")
        expect_error(
            lambda: live.image_path(frame_id),
            "frame bytes do not match",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        frame_id, _ = fixture(root)
        live = server.DatasetStoreV2(root, "annotate", "human-live")
        auth_document = json.loads((root / "authorization.json").read_text())
        auth_document["scopes"]["human_annotation"] = "denied"
        write_json(root / "authorization.json", auth_document)
        expect_error(
            lambda: live.role_view(frame_id),
            "changed or was revoked",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        fixture(root)
        auth = json.loads((root / "authorization.json").read_text())
        auth["expires_at"] = "2020-01-01T00:00:00Z"
        write_json(root / "authorization.json", auth)
        manifest = json.loads((root / "manifest.json").read_text())
        manifest["authorization_sha256"] = hashlib.sha256(
            (root / "authorization.json").read_bytes()
        ).hexdigest()
        write_json(root / "manifest.json", manifest)
        expect_error(
            lambda: server.DatasetStoreV2(root, "annotate", "human-a"),
            "must follow asserted_at",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        fixture(root)
        auth = json.loads((root / "authorization.json").read_text())
        auth["expires_at"] = "2099-01-01T00:00:00Z"
        write_json(root / "authorization.json", auth)
        manifest = json.loads((root / "manifest.json").read_text())
        manifest["authorization_sha256"] = hashlib.sha256(
            (root / "authorization.json").read_bytes()
        ).hexdigest()
        write_json(root / "manifest.json", manifest)
        server.DatasetStoreV2(root, "annotate", "human-a")
        auth["expires_at"] = "2026-07-25T00:00:01Z"
        write_json(root / "authorization.json", auth)
        manifest["authorization_sha256"] = hashlib.sha256(
            (root / "authorization.json").read_bytes()
        ).hexdigest()
        write_json(root / "manifest.json", manifest)
        expect_error(
            lambda: server.DatasetStoreV2(root, "annotate", "human-a"),
            "authorization has expired",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        blind_frame, visible_frame = fixture(root)

        denied_store = server.DatasetStoreV2(
            root,
            "annotate",
            "http-denied",
        )
        expect_error(
            lambda: server.authorized_trusted_origin(
                denied_store,
                trusted_origin,
            ),
            "third_party_transfer",
        )
        auth_path = root / "authorization.json"
        auth = json.loads(auth_path.read_text())
        auth["scopes"]["third_party_transfer"] = "allowed"
        write_json(auth_path, auth)
        manifest_path = root / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        remote_auth_hash = hashlib.sha256(auth_path.read_bytes()).hexdigest()
        manifest["authorization_sha256"] = remote_auth_hash
        write_json(manifest_path, manifest)
        for frame in manifest["frames"]:
            annotation_path = root / frame["annotation_path"]
            document = json.loads(annotation_path.read_text())
            document["authorization_ref"]["sha256"] = remote_auth_hash
            write_json(annotation_path, document)
        live_store = server.DatasetStoreV2(root, "annotate", "http-human")

        class QuietHandler(server.AnnotationV2Handler):
            def log_message(self, format: str, *args) -> None:
                pass

        http = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        http.store = live_store
        http.trusted_origin = server.authorized_trusted_origin(
            live_store,
            trusted_origin,
        )
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        port = http.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        body = json.dumps(
            {"revision": 0, "attempt": valid_attempt()}
        ).encode()

        def request(
            path: str,
            *,
            method: str = "GET",
            origin: str | None = None,
            host: str | None = None,
            data: bytes | None = None,
        ):
            headers = {"Content-Type": "application/json"}
            if origin:
                headers["Origin"] = origin
            request_document = urllib.request.Request(
                f"{base_url}{path}",
                method=method,
                headers=headers,
                data=data,
            )
            if host:
                request_document.add_unredirected_header("Host", host)
            return urllib.request.urlopen(request_document)

        try:
            for origin in (None, f"http://localhost:{port}"):
                try:
                    request(
                        f"/api/attempt/{visible_frame}",
                        method="PUT",
                        origin=origin,
                        data=body,
                    )
                except urllib.error.HTTPError as error:
                    assert error.code == 403
                else:
                    raise AssertionError("cross-origin v2 attempt write was accepted")
            with request(
                f"/api/attempt/{visible_frame}",
                method="PUT",
                origin=f"http://127.0.0.1:{port}",
                data=body,
            ) as response:
                assert response.status == 200
                assert response.headers["X-Frame-Options"] == "DENY"
                assert "default-src 'none'" in response.headers[
                    "Content-Security-Policy"
                ]

            for host in (
                "other-review.trycloudflare.com",
                "calibration-review.trycloudflare.com:443",
            ):
                try:
                    request("/api/dataset", host=host)
                except urllib.error.HTTPError as error:
                    assert error.code == 421
                else:
                    raise AssertionError("non-exact remote Host was accepted")
            with request(
                "/api/dataset",
                host="calibration-review.trycloudflare.com",
            ) as response:
                assert response.status == 200

            for origin in (
                None,
                "https://other-review.trycloudflare.com",
                "http://calibration-review.trycloudflare.com",
            ):
                try:
                    request(
                        f"/api/attempt/{blind_frame}",
                        method="PUT",
                        origin=origin,
                        host="calibration-review.trycloudflare.com",
                        data=body,
                    )
                except urllib.error.HTTPError as error:
                    assert error.code == 403
                else:
                    raise AssertionError("non-exact remote Origin was accepted")
            with request(
                f"/api/attempt/{blind_frame}",
                method="PUT",
                origin=trusted_origin,
                host="calibration-review.trycloudflare.com",
                data=body,
            ) as response:
                assert response.status == 200
        finally:
            http.shutdown()
            http.server_close()
            thread.join()

    print("Film Room Vision annotation server v2: PASS")


if __name__ == "__main__":
    main()
