#!/usr/bin/env python3
"""Synthetic-only checks for hosted calibration export promotion."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISION_DIR = ROOT / "pipeline" / "vision"
sys.path.insert(0, str(VISION_DIR))

import annotation_server_v2 as server  # noqa: E402
import prepare_annotation_pilot_v2 as prepare  # noqa: E402
import prepare_calibration_v2 as calibration  # noqa: E402
import promote_hosted_calibration_v2 as promotion  # noqa: E402


AT = "2026-08-10T02:00:00.000Z"
TEST_CAMPAIGN_ID = "campaign-synthetic-promotion-test"
LEFT = "seat-reviewer-a"
RIGHT = "seat-reviewer-b"


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def authorization(dataset_id: str) -> dict:
    return {
        "schema_version": 1,
        "authorization_id": "auth-synthetic-hosted-promotion-test",
        "dataset_id": dataset_id,
        "asserted_by": "synthetic-test-fixture",
        "asserted_at": AT,
        "scopes": {
            "local_analysis": "allowed",
            "human_annotation": "allowed",
            "model_training": "denied",
            "validation_test_evaluation": "denied",
            "third_party_transfer": "denied",
            "derived_weight_distribution": "denied",
        },
        "evidence_ref": "synthetic mechanism test only",
        "expires_at": None,
        "note": "No real footage rights or human evidence.",
    }


def empty_attempt(scene_state: str = "active-play") -> dict:
    return {
        "objects": [],
        "scene_state": scene_state,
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


def build_pristine_calibration(root: Path) -> tuple[dict, dict[str, str]]:
    dataset_id = prepare.DATASET_ID
    root.mkdir(parents=True)
    for source, destination in (
        (prepare.SCHEMA_PATH, root / "annotation-v2.schema.json"),
        (prepare.ONTOLOGY_PATH, root / "ontology-v2.md"),
        (prepare.IAA_PATH, root / "iaa-v2.json"),
    ):
        shutil.copy2(source, destination)
    auth = authorization(dataset_id)
    write_json(root / "authorization.json", auth)
    auth_hash = sha256(root / "authorization.json")
    aliases = sorted(
        ["event-train-01", "event-train-02", "event-train-03"],
        key=lambda alias: hashlib.sha256(
            f"frv-calibration-event/2\0{alias}".encode()
        ).hexdigest(),
    )
    frames = []
    index = 0
    for phase in calibration.PHASES:
        phase_aliases = [
            alias
            for alias, quota in zip(
                aliases,
                calibration.calibration_event_quotas(phase),
                strict=True,
            )
            for _ in range(quota)
        ]
        for alias in phase_aliases:
            index += 1
            frame_id = f"frv-{index:020x}"
            frame = {
                "frame_id": frame_id,
                "split": "train",
                "event_alias": alias,
                "clip_id": f"clip-{index:02d}",
                "phase": phase,
                "time_s": index + 0.5,
                "image_path": f"images/train/{frame_id}.jpg",
                "annotation_path": f"annotations/train/{frame_id}.json",
                "frame_sha256": "",
                "width": 720,
                "height": 1280,
                "blind_iaa_required": True,
                "sampling_source": "disposable-human-calibration",
                "comparator_labels_imported": False,
            }
            image = root / frame["image_path"]
            image.parent.mkdir(parents=True, exist_ok=True)
            image.write_bytes(f"synthetic-frame-{index}".encode())
            frame["frame_sha256"] = sha256(image)
            write_json(
                root / frame["annotation_path"],
                prepare.annotation_stub(frame, auth, auth_hash),
            )
            frames.append(frame)
    manifest = {
        "schema_version": 2,
        "dataset_id": dataset_id,
        "source_pool": {
            "dataset_id": dataset_id,
            "manifest_sha256": "0" * 64,
        },
        "annotation_schema_sha256": sha256(root / "annotation-v2.schema.json"),
        "ontology_path": "ontology-v2.md",
        "ontology_sha256": sha256(root / "ontology-v2.md"),
        "iaa_policy_path": "iaa-v2.json",
        "iaa_policy_sha256": sha256(root / "iaa-v2.json"),
        "authorization_path": "authorization.json",
        "authorization_sha256": auth_hash,
        "production_cutover_eligible": False,
        "calibration_exercise": True,
        "campaign_ready": False,
        "calibration_complete": False,
        "blind_iaa_passed": False,
        "uniform_control_complete": False,
        "labels_from_comparator": False,
        "frames": frames,
    }
    write_json(root / "manifest.json", manifest)
    expected = {
        "campaign_id": TEST_CAMPAIGN_ID,
        "database_name": "synthetic-d1",
        "database_id": "synthetic-d1-id",
        "manifest_sha256": sha256(root / "manifest.json"),
        "authorization_sha256": auth_hash,
        "ontology_sha256": manifest["ontology_sha256"],
        "iaa_policy_sha256": manifest["iaa_policy_sha256"],
    }
    server.DatasetStoreV2(
        root,
        "annotate",
        "synthetic-pristine-check",
        allow_pristine_embedded_schema=True,
    )
    return manifest, expected


def write_export(
    root: Path,
    manifest: dict,
    expected: dict[str, str],
    *,
    disagreement: bool,
) -> Path:
    export_dir = root / "export"
    export_dir.mkdir()
    frames = []
    attempts = []
    comparisons = []
    for ordinal, frame in enumerate(manifest["frames"], start=1):
        frames.append(
            {
                "campaign_id": TEST_CAMPAIGN_ID,
                "ordinal": ordinal,
                "frame_id": frame["frame_id"],
                "split": frame["split"],
                "event_alias": frame["event_alias"],
                "clip_id": frame["clip_id"],
                "phase": frame["phase"],
                "time_s": frame["time_s"],
                "width": frame["width"],
                "height": frame["height"],
                "frame_sha256": frame["frame_sha256"],
                "blind_iaa_required": True,
            }
        )
        left = empty_attempt()
        differs = disagreement and ordinal == 1
        right = empty_attempt("post-play" if differs else "active-play")
        attempts.extend(
            [
                {
                    "id": f"attempt-left-{ordinal}",
                    "campaign_id": TEST_CAMPAIGN_ID,
                    "seat_id": LEFT,
                    "frame_id": frame["frame_id"],
                    "frame_sha256": frame["frame_sha256"],
                    "sealed_at": AT,
                    "payload": left,
                },
                {
                    "id": f"attempt-right-{ordinal}",
                    "campaign_id": TEST_CAMPAIGN_ID,
                    "seat_id": RIGHT,
                    "frame_id": frame["frame_id"],
                    "frame_sha256": frame["frame_sha256"],
                    "sealed_at": AT,
                    "payload": right,
                },
            ]
        )
        computed = server.compare_attempts(
            {"attempt_id": f"attempt-left-{ordinal}", **left},
            {"attempt_id": f"attempt-right-{ordinal}", **right},
            frame,
        )
        comparisons.append(
            {
                "id": f"comparison-{ordinal}",
                "campaign_id": TEST_CAMPAIGN_ID,
                "frame_id": frame["frame_id"],
                "left_seat_id": LEFT,
                "right_seat_id": RIGHT,
                "agreement": computed["agreement"],
                "details": computed["details"],
                "computed_at": AT,
            }
        )
    seats = [
        {
            "id": LEFT,
            "campaign_id": TEST_CAMPAIGN_ID,
            "label": "Reviewer A",
            "status": "complete",
            "created_at": AT,
            "opened_at": AT,
            "completed_at": AT,
            "revoked_at": None,
            "removed_at": None,
        },
        {
            "id": RIGHT,
            "campaign_id": TEST_CAMPAIGN_ID,
            "label": "Reviewer B",
            "status": "complete",
            "created_at": AT,
            "opened_at": AT,
            "completed_at": AT,
            "revoked_at": None,
            "removed_at": None,
        },
    ]
    adjudicator_seats = []
    adjudications = []
    if disagreement:
        adjudicator_seats.append(
            {
                "id": "adjudicator-one",
                "campaign_id": TEST_CAMPAIGN_ID,
                "label": "Independent adjudicator",
                "status": "complete",
                "created_at": AT,
                "opened_at": AT,
                "completed_at": AT,
                "revoked_at": None,
            }
        )
        adjudications.append(
            {
                "id": "adjudication-one",
                "campaign_id": TEST_CAMPAIGN_ID,
                "adjudicator_id": "adjudicator-one",
                "frame_id": frames[0]["frame_id"],
                "frame_sha256": frames[0]["frame_sha256"],
                "sealed_at": AT,
                "payload": empty_attempt(),
            }
        )
    snapshot = {
        "schema_version": 1,
        "evidence_kind": "terminal-hosted-calibration-campaign-results",
        "campaign": {
            "id": TEST_CAMPAIGN_ID,
            "slug": "synthetic-promotion-test",
            "name": "Synthetic promotion test",
            "dataset_id": manifest["dataset_id"],
            "dataset_manifest_sha256": expected["manifest_sha256"],
            "authorization_id": "auth-synthetic-hosted-promotion-test",
            "authorization_sha256": expected["authorization_sha256"],
            "ontology_sha256": expected["ontology_sha256"],
            "iaa_policy_sha256": expected["iaa_policy_sha256"],
            "policy_id": "frv-ontology/2",
            "frame_count": 30,
            "status": "adjudicated" if disagreement else "closed",
            "created_at": AT,
            "closed_at": AT,
            "adjudicated_at": AT if disagreement else None,
        },
        "frames": frames,
        "reviewer_seats": seats,
        "draft_counts": {"reviewer": 0, "adjudicator": 0},
        "reviewer_attempts": attempts,
        "reviewer_feedback": [],
        "pairwise_comparisons": comparisons,
        "adjudicator_seats": adjudicator_seats,
        "adjudications": adjudications,
        "campaign_audit": [],
    }
    snapshot_hash = promotion.sha256_bytes(promotion.canonical_json(snapshot))
    results = {
        "schema_version": 1,
        "evidence_kind": "private-hosted-calibration-results-export",
        "exported_at": AT,
        "source": {
            "mechanism": "wrangler-d1-select-only",
            "database_name": "synthetic-d1",
            "database_id": "synthetic-d1-id",
            "campaign_id": TEST_CAMPAIGN_ID,
            "identical_read_count": 2,
        },
        "snapshot_sha256": snapshot_hash,
        "snapshot": snapshot,
    }
    results_path = export_dir / promotion.RESULTS_FILENAME
    write_json(results_path, results)
    receipt = {
        "schema_version": 1,
        "evidence_kind": "hosted-calibration-results-export-receipt",
        "exported_at": AT,
        "campaign_id": TEST_CAMPAIGN_ID,
        "database_name": "synthetic-d1",
        "database_id": "synthetic-d1-id",
        "dataset_manifest_sha256": expected["manifest_sha256"],
        "authorization_sha256": expected["authorization_sha256"],
        "ontology_sha256": expected["ontology_sha256"],
        "iaa_policy_sha256": expected["iaa_policy_sha256"],
        "results_file": promotion.RESULTS_FILENAME,
        "results_file_sha256": sha256(results_path),
        "snapshot_sha256": snapshot_hash,
        "select_only": True,
        "two_identical_reads": True,
        "raw_capabilities_included": False,
        "human_identity_verified": False,
        "human_calibration_approved": False,
        "production_cutover_eligible": False,
    }
    write_json(export_dir / promotion.EXPORT_RECEIPT_FILENAME, receipt)
    return export_dir


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except (FileExistsError, ValueError) as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected error containing {message!r}")


def run_case(root: Path, *, disagreement: bool) -> None:
    source = root / ("source-disagreement" if disagreement else "source-agreement")
    manifest, expected = build_pristine_calibration(source)
    (source / "unreferenced-private-note.txt").write_text(
        "must not be copied by manifest-bound promotion\n",
        encoding="utf-8",
    )
    export_dir = write_export(root, manifest, expected, disagreement=disagreement)
    source_before = promotion.source_snapshot(
        server.DatasetStoreV2(
            source,
            "adjudicate",
            "synthetic-source-snapshot",
            allow_pristine_embedded_schema=True,
        )
    )
    output = root / "promoted"
    receipt = promotion.promote(
        export_dir,
        source,
        output,
        expected=expected,
    )
    assert receipt["completed_reviewer_seats"] == 2
    assert receipt["human_label_records_present"] is True
    assert receipt["source_workspace_unchanged"] is True
    assert receipt["human_identity_verified"] is False
    assert receipt["human_calibration_approved"] is False
    assert receipt["human_reviewed"] is False
    assert receipt["production_cutover_eligible"] is False
    assert len(receipt["annotation_hashes"]) == 30
    assert len(receipt["adjudication_id_mappings"]) == (1 if disagreement else 0)
    assert not (output / "unreferenced-private-note.txt").exists()
    evidence = json.loads(
        (output / promotion.CALIBRATION_EVIDENCE_PATH).read_text(encoding="utf-8")
    )
    assert evidence["frame_count"] == 30
    assert evidence["human_reviewed"] is False
    assert evidence["production_cutover_eligible"] is False
    promoted = server.DatasetStoreV2(output, "adjudicate", "synthetic-output-check")
    states = {
        promoted.annotation(frame["frame_id"])["workflow"]["state"]
        for frame in promoted.manifest["frames"]
    }
    assert states == (
        {"independently-verified", "adjudicated"}
        if disagreement
        else {"independently-verified"}
    )
    assert source_before == promotion.source_snapshot(
        server.DatasetStoreV2(
            source,
            "adjudicate",
            "synthetic-source-recheck",
            allow_pristine_embedded_schema=True,
        )
    )
    receipt_bytes = (output / promotion.PROMOTION_RECEIPT_PATH).read_bytes()
    expect_error(
        lambda: promotion.promote(
            export_dir,
            source,
            output,
            expected=expected,
        ),
        "already exists",
    )
    assert (output / promotion.PROMOTION_RECEIPT_PATH).read_bytes() == receipt_bytes


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="film-room-hosted-promotion-") as temporary:
        root = Path(temporary)
        agreement_root = root / "agreement"
        agreement_root.mkdir()
        run_case(agreement_root, disagreement=False)

        disagreement_root = root / "disagreement"
        disagreement_root.mkdir()
        run_case(disagreement_root, disagreement=True)

        tampered_root = root / "tampered"
        tampered_root.mkdir()
        source = tampered_root / "source"
        manifest, expected = build_pristine_calibration(source)
        export_dir = write_export(tampered_root, manifest, expected, disagreement=False)
        results_path = export_dir / promotion.RESULTS_FILENAME
        results = json.loads(results_path.read_text(encoding="utf-8"))
        results["snapshot"]["frames"][0]["frame_sha256"] = "f" * 64
        write_json(results_path, results)
        output = tampered_root / "promoted"
        expect_error(
            lambda: promotion.promote(
                export_dir,
                source,
                output,
                expected=expected,
            ),
            "do not match the pinned boundary",
        )
        assert not output.exists()

    print("Film Room hosted calibration promotion v2 tests: PASS")


if __name__ == "__main__":
    main()
