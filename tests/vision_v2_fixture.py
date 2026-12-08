"""Synthetic-only helpers for executable Film Room Vision v2 mechanism tests."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION_DIR = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION_DIR))

import annotation_server_v2 as server  # noqa: E402
import prepare_annotation_pilot_v2 as prepare  # noqa: E402
import prepare_calibration_v2 as calibration  # noqa: E402
import summarize_ball_density_v2 as ball_density  # noqa: E402
import summarize_iaa_v2 as iaa  # noqa: E402
import summarize_locked_test_readiness_v2 as readiness  # noqa: E402


DATASET_ID = "film-room-owned-court-pilot-v2"
PHASES = ("apex", "play-end", "post")
SPLITS = ("train", "validation", "test")


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def attempt(phase: str, with_ball: bool = True) -> dict:
    person_id = "person-1"
    objects = [
        {
            "id": person_id,
            "label": "person",
            "bbox": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.4},
            "box_basis": "visible-extent",
            "visibility": "clear",
            "truncated": False,
            "person_context": "participant-or-official",
        }
    ]
    if with_ball:
        objects.append(
            {
                "id": "ball-1",
                "label": "volleyball",
                "bbox": {"x": 0.6, "y": 0.2, "width": 0.08, "height": 0.08},
                "box_basis": "visible-extent",
                "visibility": "clear",
                "truncated": False,
                "ball_motion": "airborne",
            }
        )
    poses = []
    if phase == "post":
        point = lambda x, y: {"x": x, "y": y, "visibility": "visible"}
        poses.append(
            {
                "person_object_id": person_id,
                "pose_evaluable": True,
                "left_shoulder": point(0.14, 0.2),
                "right_shoulder": point(0.22, 0.2),
                "left_wrist": point(0.14, 0.12),
                "right_wrist": point(0.22, 0.3),
                "reason": None,
            }
        )
    return {
        "objects": objects,
        "scene_state": "post-play" if phase == "post" else "active-play",
        "ball_state": "present" if with_ball else "absent",
        "pose_labels": poses,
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


def authorization(
    training_scope: str = "allowed",
    evaluation_scope: str = "allowed",
) -> dict:
    return {
        "schema_version": 1,
        "authorization_id": "auth-synthetic-v2-mechanism-test",
        "dataset_id": DATASET_ID,
        "asserted_by": "synthetic-test-fixture",
        "asserted_at": "2026-07-25T00:00:00Z",
        "scopes": {
            "local_analysis": "allowed",
            "human_annotation": "allowed",
            "model_training": training_scope,
            "validation_test_evaluation": evaluation_scope,
            "third_party_transfer": "denied",
            "derived_weight_distribution": "denied",
        },
        "evidence_ref": "synthetic mechanism test only",
        "expires_at": None,
        "note": "This fixture asserts no real footage rights or human evidence.",
    }


def build_campaign(
    root: Path,
    *,
    training_scope: str = "allowed",
    evaluation_scope: str = "allowed",
    include_uniform: bool = False,
    uncertain_splits: tuple[str, ...] = (),
) -> dict:
    if not set(uncertain_splits).issubset(SPLITS):
        raise ValueError("uncertain_splits contains an unsupported split")
    root.mkdir(parents=True, exist_ok=True)
    auth = authorization(training_scope, evaluation_scope)
    auth_path = root / "authorization.json"
    write_json(auth_path, auth)
    auth_hash = sha256(auth_path)
    for source, destination in (
        (prepare.SCHEMA_PATH, root / "annotation-v2.schema.json"),
        (prepare.ONTOLOGY_PATH, root / "ontology-v2.md"),
        (prepare.IAA_PATH, root / "iaa-v2.json"),
    ):
        destination.write_bytes(source.read_bytes())

    frames = []
    by_split = {split: [] for split in SPLITS}
    index = 0
    train_event_aliases = [f"event-train-{number:02d}" for number in range(1, 4)]
    ordered_calibration_aliases = sorted(
        train_event_aliases,
        key=lambda alias: hashlib.sha256(
            f"frv-calibration-event/2\0{alias}".encode()
        ).hexdigest(),
    )
    calibration_aliases = {
        phase: [
            alias
            for alias, quota in zip(
                ordered_calibration_aliases,
                calibration.calibration_event_quotas(phase),
                strict=True,
            )
            for _ in range(quota)
        ]
        for phase in PHASES
    }
    for split in SPLITS:
        for phase in PHASES:
            for offset in range(30):
                index += 1
                frame_id = f"frv-{index:020x}"
                event_alias = (
                    train_event_aliases[offset % len(train_event_aliases)]
                    if split == "train" and offset < 20
                    else calibration_aliases[phase][offset - 20]
                    if split == "train"
                    else f"event-{split}-01"
                )
                frame = _frame(
                    root,
                    frame_id,
                    split,
                    phase,
                    f"{split}-{phase}-{offset:02d}",
                    offset < 20,
                    "synthetic-blind-challenge",
                    auth,
                    auth_hash,
                    event_alias,
                )
                frames.append(frame)
                by_split[split].append(frame_id)
    if include_uniform:
        for split in ("validation", "test"):
            for offset in range(72):
                index += 1
                frame_id = f"frv-{index:020x}"
                frame = _frame(
                    root,
                    frame_id,
                    split,
                    "uniform",
                    f"{split}-uniform-{offset:02d}",
                    False,
                    "uniform-control",
                    auth,
                    auth_hash,
                    f"event-{split}-01",
                )
                frames.append(frame)
                by_split[split].append(frame_id)

    manifest = {
        "schema_version": 2,
        "dataset_id": DATASET_ID,
        "source_pool": {
            "dataset_id": "synthetic-mechanism-fixture",
            "manifest_sha256": "0" * 64,
            "events": [
                {
                    "split": split,
                    "event_alias": event_alias,
                    "local_event_name": event_alias,
                }
                for split, event_alias in (
                    *[("train", alias) for alias in train_event_aliases],
                    ("validation", "event-validation-01"),
                    ("test", "event-test-01"),
                )
            ],
        },
        "annotation_schema_sha256": sha256(root / "annotation-v2.schema.json"),
        "ontology_path": "ontology-v2.md",
        "ontology_sha256": sha256(root / "ontology-v2.md"),
        "iaa_policy_path": "iaa-v2.json",
        "iaa_policy_sha256": sha256(root / "iaa-v2.json"),
        "blind_subset_salt_sha256": "1" * 64,
        "authorization_path": "authorization.json",
        "authorization_sha256": auth_hash,
        "production_cutover_eligible": False,
        "campaign_ready": False,
        "calibration_complete": False,
        "calibration_receipt_path": None,
        "calibration_receipt_sha256": None,
        "ball_density_receipt_path": None,
        "ball_density_receipt_sha256": None,
        "blind_iaa_passed": False,
        "blind_iaa_receipt_path": None,
        "blind_iaa_receipt_sha256": None,
        "uniform_control_complete": include_uniform,
        "uniform_control_receipt_path": None,
        "uniform_control_receipt_sha256": None,
        "locked_test_readiness_receipt_path": None,
        "locked_test_readiness_receipt_sha256": None,
        "labels_from_comparator": False,
        "frames": frames,
    }
    if include_uniform:
        uniform_path = root / "evidence" / "uniform-controls-v2.json"
        uniform_ids = sorted(
            frame["frame_id"]
            for frame in frames
            if frame["sampling_source"] == "uniform-control"
        )
        write_json(
            uniform_path,
            {
                "schema_version": 1,
                "evidence_kind": (
                    "incumbent-independent-clip-balanced-central-control-sample"
                ),
                "dataset_id": DATASET_ID,
                "frames_per_evaluation_event": 72,
                "events": [
                    {
                        "split": split,
                        "event_alias": f"event-{split}-01",
                        "frames": 72,
                    }
                    for split in ("validation", "test")
                ],
                "frame_ids": uniform_ids,
                "comparator_outputs_consulted": False,
                "production_cutover_eligible": False,
            },
        )
        manifest["uniform_control_receipt_path"] = (
            "evidence/uniform-controls-v2.json"
        )
        manifest["uniform_control_receipt_sha256"] = sha256(uniform_path)
    write_json(root / "manifest.json", manifest)

    primary = server.DatasetStoreV2(root, "annotate", "synthetic-human-a")
    blind = server.DatasetStoreV2(root, "blind-verify", "synthetic-human-b")
    visible = server.DatasetStoreV2(root, "verify", "synthetic-human-b")
    adjudicator = server.DatasetStoreV2(
        root,
        "adjudicate",
        "synthetic-human-c",
    )
    uncertain_frame_ids = {
        by_split[split][0]
        for split in uncertain_splits
    }
    for frame in frames:
        evidence = attempt(
            frame["phase"],
            with_ball=int(frame["frame_id"].split("-")[1], 16) % 2 == 0,
        )
        if frame["frame_id"] in uncertain_frame_ids:
            evidence["objects"] = [
                item
                for item in evidence["objects"]
                if item["label"] != "volleyball"
            ]
            evidence["ball_state"] = "uncertain"
            evidence["ignore_regions"] = [
                {
                    "id": "uncertain-ball-region",
                    "applies_to": ["volleyball"],
                    "reason": "ambiguous-identity",
                    "bbox": {
                        "x": 0.4,
                        "y": 0.1,
                        "width": 0.2,
                        "height": 0.2,
                    },
                }
            ]
        primary.submit_attempt(
            frame["frame_id"],
            {"revision": 0, "attempt": evidence},
        )
        reviewer = blind if frame["blind_iaa_required"] else visible
        reviewed = reviewer.submit_attempt(
            frame["frame_id"],
            {"revision": 1, "attempt": evidence},
        )
        if frame["frame_id"] in uncertain_frame_ids:
            adjudicator.submit_attempt(
                frame["frame_id"],
                {
                    "revision": reviewed["document_revision"],
                    "attempt": evidence,
                },
            )

    _install_human_gate_fixtures(root)
    return {
        "dataset_id": DATASET_ID,
        "frames": frames,
        "by_split": by_split,
    }


def _frame(
    root: Path,
    frame_id: str,
    split: str,
    phase: str,
    clip_id: str,
    blind: bool,
    sampling_source: str,
    auth: dict,
    auth_hash: str,
    event_alias: str,
) -> dict:
    frame = {
        "frame_id": frame_id,
        "split": split,
        "event_alias": event_alias,
        "clip_id": clip_id,
        "phase": phase,
        "time_s": float(int(frame_id.split("-")[1], 16)),
        "image_path": f"images/{split}/{frame_id}.jpg",
        "annotation_path": f"annotations/{split}/{frame_id}.json",
        "frame_sha256": "",
        "width": 100,
        "height": 200,
        "blind_iaa_required": blind,
        "sampling_source": sampling_source,
        "comparator_labels_imported": False,
    }
    image = root / frame["image_path"]
    image.parent.mkdir(parents=True, exist_ok=True)
    image.write_bytes(f"synthetic-{frame_id}".encode())
    frame["frame_sha256"] = sha256(image)
    write_json(
        root / frame["annotation_path"],
        prepare.annotation_stub(frame, auth, auth_hash),
    )
    return frame


def _install_human_gate_fixtures(root: Path) -> None:
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    workspace_path = root / "evidence" / "calibration-workspace-manifest.json"
    calibration_frames = [
        {
            **json.loads(json.dumps(frame)),
            "blind_iaa_required": True,
            "sampling_source": "disposable-human-calibration",
        }
        for frame in calibration.select_calibration_frames(manifest["frames"])
    ]
    write_json(
        workspace_path,
        {
            "schema_version": 2,
            "dataset_id": DATASET_ID,
            "source_pool": {
                "dataset_id": DATASET_ID,
                "manifest_sha256": sha256(manifest_path),
            },
            "calibration_exercise": True,
            "ontology_sha256": manifest["ontology_sha256"],
            "frames": calibration_frames,
        },
    )
    computed_path = root / "evidence" / "computed-calibration-receipt.json"
    computed_records = []
    annotation_hashes = {}
    for frame in calibration_frames:
        annotation_path = root / frame["annotation_path"]
        annotation = json.loads(annotation_path.read_text(encoding="utf-8"))
        annotation_hash = sha256(annotation_path)
        annotation_hashes[frame["frame_id"]] = annotation_hash
        computed_records.append(
            {
                "frame_id": frame["frame_id"],
                "split": frame["split"],
                "event_alias": frame["event_alias"],
                "phase": frame["phase"],
                "sampling_source": frame["sampling_source"],
                "frame_sha256": frame["frame_sha256"],
                "annotation_sha256": annotation_hash,
                "canonical_attempt_id": annotation["workflow"][
                    "canonical_attempt_id"
                ],
            }
        )
    computed_snapshot = hashlib.sha256(
        json.dumps(
            annotation_hashes,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    calibration_events = calibration.selected_calibration_events(
        manifest["frames"]
    )
    write_json(
        computed_path,
        {
            "schema_version": 1,
            "evidence_kind": (
                "computed-calibration-resolution-evidence-not-human-approval"
            ),
            "dataset_id": DATASET_ID,
            "workspace_manifest_sha256": sha256(workspace_path),
            "ontology_sha256": manifest["ontology_sha256"],
            "frame_count": 30,
            "phase_counts": {"apex": 10, "play-end": 10, "post": 10},
            "split_counts": {"train": 30},
            "split_phase_counts": {
                f"train/{phase}": 10
                for phase in PHASES
            },
            "event_counts": {
                event_alias: 10
                for event_alias in calibration_events
            },
            "event_phase_counts": {
                f"{event_alias}/{phase}": quota
                for phase in PHASES
                for event_alias, quota in zip(
                    calibration_events,
                    calibration.calibration_event_quotas(phase),
                    strict=True,
                )
            },
            "annotation_snapshot_sha256": computed_snapshot,
            "frames": sorted(computed_records, key=lambda item: item["frame_id"]),
            "human_reviewed": False,
            "production_cutover_eligible": False,
        },
    )
    examples_path = root / "evidence" / "calibration-worked-examples.json"
    write_json(
        examples_path,
        {
            "evidence_kind": "synthetic-worked-examples-for-mechanism-test",
            "examples": [{"frame": index} for index in range(30)],
            "human_evidence": False,
        },
    )
    calibration_path = root / "evidence" / "calibration-receipt.json"
    write_json(
        calibration_path,
        {
            "schema_version": 1,
            "receipt_id": "calibration-synthetic-mechanism-test",
            "dataset_id": DATASET_ID,
            "ontology_sha256": manifest["ontology_sha256"],
            "calibration_frames": 30,
            "calibration_workspace_manifest_path": (
                "evidence/calibration-workspace-manifest.json"
            ),
            "calibration_workspace_manifest_sha256": sha256(workspace_path),
            "computed_calibration_receipt_path": (
                "evidence/computed-calibration-receipt.json"
            ),
            "computed_calibration_receipt_sha256": sha256(computed_path),
            "worked_examples_path": "evidence/calibration-worked-examples.json",
            "worked_examples_sha256": sha256(examples_path),
            "human_reviewed": True,
            "approved_by": "synthetic-human-role-for-mechanism-test",
            "approved_at": "2026-07-25T01:00:00Z",
            "note": "Synthetic gate fixture; not human evidence.",
        },
    )
    metrics_path = root / "evidence" / "blind-iaa-metrics.json"
    write_json(metrics_path, iaa.summarize(root, prepare.IAA_PATH))
    approval_path = root / "evidence" / "blind-iaa-receipt.json"
    write_json(
        approval_path,
        {
            "schema_version": 1,
            "receipt_id": "iaa-synthetic-mechanism-test",
            "dataset_id": DATASET_ID,
            "policy_id": "frv-iaa/2",
            "computed_metrics_receipt_path": "evidence/blind-iaa-metrics.json",
            "computed_metrics_receipt_sha256": sha256(metrics_path),
            "human_independence_attested": True,
            "human_independence_attested_by": (
                "synthetic-human-role-for-mechanism-test"
            ),
            "attested_at": "2026-07-25T01:05:00Z",
            "training_gate_passed": True,
            "note": "Synthetic gate fixture; not human evidence.",
        },
    )
    manifest["campaign_ready"] = True
    manifest["calibration_complete"] = True
    manifest["calibration_receipt_path"] = "evidence/calibration-receipt.json"
    manifest["calibration_receipt_sha256"] = sha256(calibration_path)
    density_path = root / "evidence" / "validation-ball-density.json"
    write_json(density_path, ball_density.summarize(root))
    manifest["ball_density_receipt_path"] = (
        "evidence/validation-ball-density.json"
    )
    manifest["ball_density_receipt_sha256"] = sha256(density_path)
    manifest["blind_iaa_passed"] = True
    manifest["blind_iaa_receipt_path"] = "evidence/blind-iaa-receipt.json"
    manifest["blind_iaa_receipt_sha256"] = sha256(approval_path)
    readiness_path = root / "evidence" / "locked-test-readiness.json"
    write_json(readiness_path, readiness.summarize(root))
    manifest["locked_test_readiness_receipt_path"] = (
        "evidence/locked-test-readiness.json"
    )
    manifest["locked_test_readiness_receipt_sha256"] = sha256(readiness_path)
    write_json(manifest_path, manifest)


def install_locked_test_selection(
    root: Path,
    validation_report: dict,
    validation_predictions: Path,
    slot: str = "selected-candidate",
) -> Path:
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    report_path = root / "evidence" / f"validation-report-{slot}.json"
    write_json(report_path, validation_report)
    retained_predictions_path = (
        root / "evidence" / f"validation-predictions-{slot}.json"
    )
    retained_predictions_path.write_bytes(validation_predictions.read_bytes())
    ledger_path = root / "evidence" / "locked-test-use-ledger.json"
    if not ledger_path.exists():
        write_json(ledger_path, {"schema_version": 1, "uses": []})
    receipt_path = root / "evidence" / f"{slot}.json"
    write_json(
        receipt_path,
        {
            "schema_version": 1,
            "receipt_id": f"selection-{slot}-synthetic-mechanism-test",
            "dataset_id": DATASET_ID,
            "dataset_definition_sha256": server.dataset_definition_sha256(
                manifest
            ),
            "slot": slot,
            "engine": validation_report["engine"],
            "inference": validation_report["inference"],
            "validation_report_path": str(report_path.relative_to(root)),
            "validation_report_sha256": sha256(report_path),
            "validation_predictions_path": str(
                retained_predictions_path.relative_to(root)
            ),
            "validation_annotation_snapshot_sha256": validation_report[
                "annotation_snapshot_sha256"
            ],
            "validation_predictions_sha256": validation_report[
                "predictions_sha256"
            ],
            "score_policy_sha256": validation_report["inference"][
                "score_policy_sha256"
            ],
            "selected_metric": "selected_operating_point",
            "locked_test_use_ledger_path": str(ledger_path.relative_to(root)),
            "locked_test_use_ledger_initial_sha256": sha256(ledger_path),
            "locked_test_readiness_receipt_path": manifest[
                "locked_test_readiness_receipt_path"
            ],
            "locked_test_readiness_receipt_sha256": manifest[
                "locked_test_readiness_receipt_sha256"
            ],
            "test_annotation_snapshot_sha256": json.loads(
                (
                    root / manifest["locked_test_readiness_receipt_path"]
                ).read_text(encoding="utf-8")
            )["annotation_snapshot_sha256"],
            "selected_by": "synthetic-human-role-for-mechanism-test",
            "selected_at": "2026-07-25T01:10:00Z",
            "authorized_for_locked_test": True,
            "note": "Synthetic selection fixture; not human evidence.",
        },
    )
    manifest.setdefault("locked_test_selection_receipts", {})[slot] = {
        "path": str(receipt_path.relative_to(root)),
        "sha256": sha256(receipt_path),
    }
    manifest["locked_test_use_ledger_path"] = str(ledger_path.relative_to(root))
    write_json(manifest_path, manifest)
    return receipt_path
