#!/usr/bin/env python3
"""Promote a terminal hosted calibration export into a new private v2 workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from annotation_server import atomic_json, within
from annotation_server_v2 import (
    DatasetStoreV2,
    compare_attempts,
    sha256_file,
    validate_annotation_document,
)
from prepare_annotation_pilot import require_ignored_output
from summarize_calibration_v2 import summarize


CAMPAIGN_ID = "campaign-a803e2d628b24863a17fddb5cd477647"
MANIFEST_SHA256 = (
    "7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255"
)
AUTHORIZATION_SHA256 = (
    "e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096"
)
ONTOLOGY_SHA256 = (
    "980f30046964b1fe1d41d0be0d6da17c577797172e44d1e2e6bd174ab7f28ed1"
)
IAA_POLICY_SHA256 = (
    "2b6ef7f5f40245fd77cf4bae82a182e9287f91435e3b89e610e2537572daa783"
)
DATABASE_NAME = "film-room-vision-review"
DATABASE_ID = "5d76d8e8-b7f6-4f16-80a0-dfa68a111f52"
RESULTS_FILENAME = "campaign-results-v1.json"
EXPORT_RECEIPT_FILENAME = "export-receipt.json"
PROMOTION_RECEIPT_PATH = Path("evidence/hosted-campaign-promotion-v1.json")
CALIBRATION_EVIDENCE_PATH = Path("evidence/calibration-resolution-evidence.json")
ATTEMPT_ID_PATTERN = re.compile(r"^attempt-[a-z0-9-]+$")
COMPARISON_ID_PATTERN = re.compile(r"^comparison-[a-z0-9-]+$")
ACTIVE_REVIEWER_STATES = {"invited", "opened", "complete"}

PRODUCTION_BOUNDARY = {
    "campaign_id": CAMPAIGN_ID,
    "database_name": DATABASE_NAME,
    "database_id": DATABASE_ID,
    "manifest_sha256": MANIFEST_SHA256,
    "authorization_sha256": AUTHORIZATION_SHA256,
    "ontology_sha256": ONTOLOGY_SHA256,
    "iaa_policy_sha256": IAA_POLICY_SHA256,
}


def canonical_json(document: object) -> bytes:
    return json.dumps(
        document,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read_json_file(path: Path, name: str) -> dict:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{name} must be a regular file: {path}")
    try:
        document = json.loads(path.read_bytes())
    except json.JSONDecodeError as error:
        raise ValueError(f"{name} is not valid JSON") from error
    if not isinstance(document, dict):
        raise ValueError(f"{name} must contain an object")
    return document


def exact_keys(document: object, expected: set[str], name: str) -> dict:
    if not isinstance(document, dict):
        raise ValueError(f"{name} must be an object")
    if set(document) != expected:
        raise ValueError(f"{name} fields differ from the promotion contract")
    return document


def require_string(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value


def require_timestamp(value: object, name: str) -> str:
    text = require_string(value, name)
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"{name} must be an ISO timestamp") from error
    return text


def reject_raw_capabilities(value: object, name: str = "export") -> None:
    if isinstance(value, str):
        if "#token=" in value or re.search(r"\bBearer\s+[A-Za-z0-9_-]{20,}", value):
            raise ValueError(f"{name} contains a raw capability")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            reject_raw_capabilities(item, f"{name}[{index}]")
        return
    if not isinstance(value, dict):
        return
    for key, item in value.items():
        if (
            key
            in {"token", "invite_url", "owner_url", "reviewer_url", "reviewer_urls"}
            and item is not None
            and item is not False
        ):
            raise ValueError(f"{name}.{key} may not contain capability material")
        reject_raw_capabilities(item, f"{name}.{key}")


def load_export(
    export_dir: Path,
    expected: dict[str, str] = PRODUCTION_BOUNDARY,
) -> tuple[dict, dict, dict]:
    export_dir = export_dir.resolve()
    results_path = export_dir / RESULTS_FILENAME
    receipt_path = export_dir / EXPORT_RECEIPT_FILENAME
    results_bytes = results_path.read_bytes() if results_path.is_file() else b""
    results = read_json_file(results_path, "campaign results")
    receipt = read_json_file(receipt_path, "export receipt")
    exact_keys(
        results,
        {
            "schema_version",
            "evidence_kind",
            "exported_at",
            "source",
            "snapshot_sha256",
            "snapshot",
        },
        "campaign results",
    )
    exact_keys(
        receipt,
        {
            "schema_version",
            "evidence_kind",
            "exported_at",
            "campaign_id",
            "database_name",
            "database_id",
            "dataset_manifest_sha256",
            "authorization_sha256",
            "ontology_sha256",
            "iaa_policy_sha256",
            "results_file",
            "results_file_sha256",
            "snapshot_sha256",
            "select_only",
            "two_identical_reads",
            "raw_capabilities_included",
            "human_identity_verified",
            "human_calibration_approved",
            "production_cutover_eligible",
        },
        "export receipt",
    )
    snapshot = results["snapshot"]
    if not isinstance(snapshot, dict):
        raise ValueError("campaign results snapshot must be an object")
    snapshot_sha256 = sha256_bytes(canonical_json(snapshot))
    expected_receipt = {
        "campaign_id": expected["campaign_id"],
        "database_name": expected["database_name"],
        "database_id": expected["database_id"],
        "dataset_manifest_sha256": expected["manifest_sha256"],
        "authorization_sha256": expected["authorization_sha256"],
        "ontology_sha256": expected["ontology_sha256"],
        "iaa_policy_sha256": expected["iaa_policy_sha256"],
    }
    if (
        results["schema_version"] != 1
        or results["evidence_kind"]
        != "private-hosted-calibration-results-export"
        or results["snapshot_sha256"] != snapshot_sha256
        or receipt["schema_version"] != 1
        or receipt["evidence_kind"]
        != "hosted-calibration-results-export-receipt"
        or any(receipt.get(key) != value for key, value in expected_receipt.items())
        or receipt["results_file"] != RESULTS_FILENAME
        or receipt["results_file_sha256"] != sha256_bytes(results_bytes)
        or receipt["snapshot_sha256"] != snapshot_sha256
        or receipt["exported_at"] != results["exported_at"]
        or receipt["select_only"] is not True
        or receipt["two_identical_reads"] is not True
        or receipt["raw_capabilities_included"] is not False
        or receipt["human_identity_verified"] is not False
        or receipt["human_calibration_approved"] is not False
        or receipt["production_cutover_eligible"] is not False
    ):
        raise ValueError("campaign results and export receipt do not match the pinned boundary")
    require_timestamp(results["exported_at"], "results.exported_at")
    exact_keys(
        results["source"],
        {
            "mechanism",
            "database_name",
            "database_id",
            "campaign_id",
            "identical_read_count",
        },
        "results.source",
    )
    if (
        results["source"]["mechanism"] != "wrangler-d1-select-only"
        or results["source"]["database_name"] != expected["database_name"]
        or results["source"]["database_id"] != expected["database_id"]
        or results["source"]["campaign_id"] != expected["campaign_id"]
        or results["source"]["identical_read_count"] != 2
    ):
        raise ValueError("campaign results source is outside the select-only boundary")
    reject_raw_capabilities(results)
    reject_raw_capabilities(receipt)
    return results, receipt, validate_snapshot(snapshot, expected)


def validate_snapshot(snapshot: dict, expected: dict[str, str]) -> dict:
    required = {
        "schema_version",
        "evidence_kind",
        "campaign",
        "frames",
        "reviewer_seats",
        "draft_counts",
        "reviewer_attempts",
        "reviewer_feedback",
        "pairwise_comparisons",
        "adjudicator_seats",
        "adjudications",
        "campaign_audit",
    }
    exact_keys(snapshot, required, "results snapshot")
    campaign = snapshot["campaign"]
    if (
        snapshot["schema_version"] != 1
        or snapshot["evidence_kind"]
        != "terminal-hosted-calibration-campaign-results"
        or campaign.get("id") != expected["campaign_id"]
        or campaign.get("dataset_manifest_sha256")
        != expected["manifest_sha256"]
        or campaign.get("authorization_sha256")
        != expected["authorization_sha256"]
        or campaign.get("ontology_sha256") != expected["ontology_sha256"]
        or campaign.get("iaa_policy_sha256") != expected["iaa_policy_sha256"]
        or campaign.get("policy_id") != "frv-ontology/2"
        or campaign.get("frame_count") != 30
        or campaign.get("status") not in {"closed", "adjudicated"}
    ):
        raise ValueError("results snapshot campaign is outside the pinned terminal boundary")
    if snapshot["draft_counts"] != {"reviewer": 0, "adjudicator": 0}:
        raise ValueError("results snapshot contains residual drafts")
    frames = snapshot["frames"]
    if not isinstance(frames, list) or len(frames) != 30:
        raise ValueError("results snapshot must contain exactly 30 frames")
    frame_index = {}
    for ordinal, frame in enumerate(frames, start=1):
        if (
            frame.get("campaign_id") != expected["campaign_id"]
            or frame.get("ordinal") != ordinal
            or frame.get("blind_iaa_required") is not True
            or frame.get("frame_id") in frame_index
        ):
            raise ValueError("results snapshot frame assignment is invalid")
        frame_index[require_string(frame.get("frame_id"), "frame_id")] = frame
    seats = snapshot["reviewer_seats"]
    if not isinstance(seats, list):
        raise ValueError("results snapshot reviewer seats must be an array")
    seat_index = {seat.get("id"): seat for seat in seats}
    if len(seat_index) != len(seats) or None in seat_index:
        raise ValueError("results snapshot reviewer seat ids repeat")
    active = [seat for seat in seats if seat.get("status") in ACTIVE_REVIEWER_STATES]
    if len(active) != 2 or any(seat.get("status") != "complete" for seat in active):
        raise ValueError("promotion requires exactly two completed active reviewers")
    active_ids = {seat["id"] for seat in active}
    attempts = snapshot["reviewer_attempts"]
    if not isinstance(attempts, list) or len(attempts) != 60:
        raise ValueError("promotion requires exactly 60 reviewer attempts")
    assignment_index = {}
    attempt_ids = set()
    for attempt in attempts:
        key = (attempt.get("seat_id"), attempt.get("frame_id"))
        if (
            attempt.get("campaign_id") != expected["campaign_id"]
            or key[0] not in active_ids
            or key[1] not in frame_index
            or key in assignment_index
            or attempt.get("id") in attempt_ids
            or attempt.get("frame_sha256")
            != frame_index[key[1]].get("frame_sha256")
            or not ATTEMPT_ID_PATTERN.fullmatch(str(attempt.get("id", "")))
            or not isinstance(attempt.get("payload"), dict)
        ):
            raise ValueError("results snapshot reviewer attempt is invalid")
        require_timestamp(attempt.get("sealed_at"), "reviewer attempt sealed_at")
        assignment_index[key] = attempt
        attempt_ids.add(attempt["id"])
    comparisons = snapshot["pairwise_comparisons"]
    if not isinstance(comparisons, list) or len(comparisons) != 30:
        raise ValueError("promotion requires one pairwise comparison per frame")
    comparison_index = {}
    disagreements = set()
    for comparison in comparisons:
        frame_id = comparison.get("frame_id")
        pair = {comparison.get("left_seat_id"), comparison.get("right_seat_id")}
        if (
            comparison.get("campaign_id") != expected["campaign_id"]
            or frame_id not in frame_index
            or pair != active_ids
            or frame_id in comparison_index
            or not COMPARISON_ID_PATTERN.fullmatch(str(comparison.get("id", "")))
            or not isinstance(comparison.get("agreement"), bool)
            or not isinstance(comparison.get("details"), dict)
        ):
            raise ValueError("results snapshot pairwise comparison is invalid")
        require_timestamp(comparison.get("computed_at"), "comparison computed_at")
        left = assignment_index[(comparison["left_seat_id"], frame_id)]
        right = assignment_index[(comparison["right_seat_id"], frame_id)]
        computed = compare_attempts(
            {"attempt_id": left["id"], **left["payload"]},
            {"attempt_id": right["id"], **right["payload"]},
            frame_index[frame_id],
        )
        if (
            comparison["agreement"] != computed["agreement"]
            or comparison["details"] != computed["details"]
        ):
            raise ValueError("results snapshot comparison does not match reviewer attempts")
        if not comparison["agreement"]:
            disagreements.add(frame_id)
        comparison_index[frame_id] = comparison
    adjudicator_seats = snapshot["adjudicator_seats"]
    if not isinstance(adjudicator_seats, list):
        raise ValueError("results snapshot adjudicator seats must be an array")
    active_adjudicators = [
        seat for seat in adjudicator_seats if seat.get("status") != "revoked"
    ]
    adjudications = snapshot["adjudications"]
    if not isinstance(adjudications, list):
        raise ValueError("results snapshot adjudications must be an array")
    if not disagreements:
        if (
            campaign["status"] != "closed"
            or campaign.get("adjudicated_at") is not None
            or active_adjudicators
            or adjudications
        ):
            raise ValueError("agreement-only snapshot contains adjudication state")
    elif (
        campaign["status"] != "adjudicated"
        or not campaign.get("adjudicated_at")
        or len(active_adjudicators) != 1
        or active_adjudicators[0].get("status") != "complete"
        or len(adjudications) != len(disagreements)
    ):
        raise ValueError("results snapshot has unresolved disagreements")
    adjudication_index = {}
    for adjudication in adjudications:
        frame_id = adjudication.get("frame_id")
        local_id = f"attempt-{adjudication.get('id', '')}"
        if (
            adjudication.get("campaign_id") != expected["campaign_id"]
            or frame_id not in disagreements
            or frame_id in adjudication_index
            or adjudication.get("adjudicator_id")
            != active_adjudicators[0].get("id")
            or adjudication.get("frame_sha256")
            != frame_index[frame_id].get("frame_sha256")
            or not ATTEMPT_ID_PATTERN.fullmatch(local_id)
            or not isinstance(adjudication.get("payload"), dict)
        ):
            raise ValueError("results snapshot adjudication is invalid")
        require_timestamp(adjudication.get("sealed_at"), "adjudication sealed_at")
        adjudication_index[frame_id] = adjudication
    reject_raw_capabilities(snapshot)
    return {
        "snapshot": snapshot,
        "campaign": campaign,
        "frames": frame_index,
        "seats": seat_index,
        "active_seats": active,
        "assignments": assignment_index,
        "comparisons": comparison_index,
        "adjudications": adjudication_index,
    }


def source_snapshot(store: DatasetStoreV2) -> dict[str, str]:
    paths = {
        store.manifest_path,
        store.authorization_path,
        store.root / store.manifest["ontology_path"],
        store.root / store.manifest["iaa_policy_path"],
    }
    embedded_schema = store.root / "annotation-v2.schema.json"
    if embedded_schema.is_file():
        paths.add(embedded_schema)
    for frame in store.manifest["frames"]:
        paths.add(store.root / frame["image_path"])
        paths.add(store.root / frame["annotation_path"])
    return {
        str(item.relative_to(store.root)): sha256_file(item)
        for item in sorted(paths)
    }


def validate_source(
    source_root: Path,
    validated: dict,
    expected: dict[str, str],
) -> tuple[DatasetStoreV2, dict[str, str]]:
    if source_root.is_symlink():
        raise ValueError("source workspace may not be a symlink")
    source_root = source_root.resolve()
    if not source_root.is_dir():
        raise ValueError("source workspace must be a regular directory")
    if sha256_file(source_root / "manifest.json") != expected["manifest_sha256"]:
        raise ValueError("source workspace manifest does not match the hosted campaign")
    store = DatasetStoreV2(
        source_root,
        "adjudicate",
        "hosted-calibration-promotion-validator-v2",
        allow_pristine_embedded_schema=True,
    )
    manifest = store.manifest
    if (
        manifest.get("calibration_exercise") is not True
        or len(manifest.get("frames", [])) != 30
        or manifest.get("authorization_sha256") != expected["authorization_sha256"]
        or manifest.get("ontology_sha256") != expected["ontology_sha256"]
        or manifest.get("iaa_policy_sha256") != expected["iaa_policy_sha256"]
        or manifest.get("production_cutover_eligible") is not False
        or manifest.get("campaign_ready") is not False
        or manifest.get("calibration_complete") is not False
        or manifest.get("blind_iaa_passed") is not False
        or manifest.get("uniform_control_complete") is not False
    ):
        raise ValueError("source workspace is outside the pristine calibration boundary")
    if manifest.get("dataset_id") != validated["campaign"].get("dataset_id"):
        raise ValueError("source dataset identity differs from the hosted campaign")
    source_frames = {frame["frame_id"]: frame for frame in manifest["frames"]}
    if set(source_frames) != set(validated["frames"]):
        raise ValueError("source and hosted campaign frame sets differ")
    for frame_id, frame in source_frames.items():
        hosted = validated["frames"][frame_id]
        for field in (
            "split",
            "event_alias",
            "clip_id",
            "phase",
            "width",
            "height",
            "frame_sha256",
            "blind_iaa_required",
        ):
            if frame.get(field) != hosted.get(field):
                raise ValueError(f"source frame identity differs for {frame_id}: {field}")
        if float(frame.get("time_s")) != float(hosted.get("time_s")):
            raise ValueError(f"source frame identity differs for {frame_id}: time_s")
        document = store.annotation(frame_id)
        if (
            document["revision"] != 0
            or document["workflow"]
            != {
                "state": "unreviewed",
                "round": 1,
                "blind_iaa_required": True,
                "canonical_attempt_id": None,
            }
            or document["attempts"]
            or document["comparisons"]
            or document["resolutions"]
            or document["audit"]
        ):
            raise ValueError(f"source annotation is not pristine: {frame_id}")
        store.image_path(frame_id)
    return store, source_snapshot(store)


def reviewer_actor(seat_id: str) -> str:
    return f"hosted-reviewer-seat:{seat_id}"


def adjudicator_actor(seat_id: str) -> str:
    return f"hosted-adjudicator-seat:{seat_id}"


def attempt_record(source: dict, kind: str, actor: str, attempt_id: str) -> dict:
    return {
        "attempt_id": attempt_id,
        "kind": kind,
        "round": 1,
        "actor": actor,
        "submitted_at": source["sealed_at"],
        **deepcopy(source["payload"]),
        "sealed": True,
    }


def audit_event(
    event_id: str,
    event: str,
    actor: str,
    at: str,
    revision: int,
    reason: str | None = None,
) -> dict:
    return {
        "event_id": event_id,
        "event": event,
        "actor": actor,
        "at": at,
        "revision": revision,
        "reason": reason,
    }


def promoted_document(
    pristine: dict,
    frame_id: str,
    validated: dict,
) -> tuple[dict, dict | None]:
    comparison = validated["comparisons"][frame_id]
    left = validated["assignments"][(comparison["left_seat_id"], frame_id)]
    right = validated["assignments"][(comparison["right_seat_id"], frame_id)]
    primary = attempt_record(
        left,
        "annotation",
        reviewer_actor(left["seat_id"]),
        left["id"],
    )
    verifier = attempt_record(
        right,
        "blind-verification",
        reviewer_actor(right["seat_id"]),
        right["id"],
    )
    comparison_record = {
        "comparison_id": comparison["id"],
        "policy_id": "frv-iaa/2",
        "attempt_ids": [primary["attempt_id"], verifier["attempt_id"]],
        "computed_at": comparison["computed_at"],
        "agreement": comparison["agreement"],
        "requires_adjudication": not comparison["agreement"],
        "details": deepcopy(comparison["details"]),
    }
    document = deepcopy(pristine)
    document["attempts"] = [primary, verifier]
    document["comparisons"] = [comparison_record]
    document["audit"] = [
        audit_event(
            f"event-{primary['attempt_id']}",
            "attempt-submitted",
            primary["actor"],
            primary["submitted_at"],
            1,
        ),
        audit_event(
            f"event-{verifier['attempt_id']}",
            "attempt-submitted",
            verifier["actor"],
            verifier["submitted_at"],
            2,
        ),
        audit_event(
            f"event-{comparison['id']}",
            "comparison-computed",
            "system-comparison",
            comparison["computed_at"],
            2,
        ),
    ]
    mapping = None
    if comparison["agreement"]:
        document["revision"] = 2
        document["workflow"]["state"] = "independently-verified"
        document["workflow"]["canonical_attempt_id"] = primary["attempt_id"]
        document["resolutions"] = [
            {
                "attempt_id": primary["attempt_id"],
                "resolved_at": comparison["computed_at"],
                "resolved_by": "system-comparison",
                "reason": "attempts met frozen per-frame agreement policy",
                "round": 1,
            }
        ]
    else:
        source_adjudication = validated["adjudications"][frame_id]
        local_id = f"attempt-{source_adjudication['id']}"
        adjudication = attempt_record(
            source_adjudication,
            "adjudication",
            adjudicator_actor(source_adjudication["adjudicator_id"]),
            local_id,
        )
        document["revision"] = 3
        document["attempts"].append(adjudication)
        document["workflow"]["state"] = "adjudicated"
        document["workflow"]["canonical_attempt_id"] = local_id
        document["resolutions"] = [
            {
                "attempt_id": local_id,
                "resolved_at": adjudication["submitted_at"],
                "resolved_by": adjudication["actor"],
                "reason": "separate hosted adjudication attempt sealed for this disagreement",
                "round": 1,
            }
        ]
        document["audit"].extend(
            [
                audit_event(
                    f"event-{local_id}",
                    "attempt-submitted",
                    adjudication["actor"],
                    adjudication["submitted_at"],
                    3,
                ),
                audit_event(
                    f"event-resolution-{source_adjudication['id']}",
                    "resolution-submitted",
                    adjudication["actor"],
                    adjudication["submitted_at"],
                    3,
                ),
            ]
        )
        mapping = {
            "frame_id": frame_id,
            "hosted_adjudication_id": source_adjudication["id"],
            "local_attempt_id": local_id,
        }
    return document, mapping


def make_private(root: Path) -> None:
    for directory, directories, files in os.walk(root):
        os.chmod(directory, 0o700)
        for name in directories:
            os.chmod(Path(directory) / name, 0o700)
        for name in files:
            os.chmod(Path(directory) / name, 0o600)


def copy_workspace_files(
    source_root: Path,
    output_root: Path,
    expected_hashes: dict[str, str],
) -> None:
    for relative, expected_hash in expected_hashes.items():
        relative_path = Path(relative)
        source = source_root / relative_path
        destination = output_root / relative_path
        if (
            relative_path.is_absolute()
            or ".." in relative_path.parts
            or source.is_symlink()
            or not source.is_file()
            or not within(source_root, source)
            or not within(output_root, destination)
            or sha256_file(source) != expected_hash
        ):
            raise ValueError(f"source workspace file changed before copy: {relative}")
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        shutil.copy2(source, destination)
        os.chmod(destination, 0o600)


def promote(
    export_dir: Path,
    source_root: Path,
    output_root: Path,
    *,
    expected: dict[str, str] = PRODUCTION_BOUNDARY,
) -> dict:
    export_dir = export_dir.resolve()
    source_lexical = Path(os.path.abspath(source_root.expanduser()))
    if source_lexical.is_symlink():
        raise ValueError("source workspace may not be a symlink")
    source_root = source_lexical.resolve()
    output_root = Path(os.path.abspath(output_root.expanduser()))
    require_ignored_output(output_root)
    if output_root.is_symlink() or output_root.exists():
        raise ValueError(f"promotion output already exists: {output_root}")
    if output_root == source_root or within(source_root, output_root) or within(output_root, source_root):
        raise ValueError("promotion output and pristine source must be separate trees")
    results, _, validated = load_export(export_dir, expected)
    source_store, before = validate_source(source_root, validated, expected)
    created = False
    prior_umask = os.umask(0o077)
    try:
        output_root.mkdir(mode=0o700)
        created = True
        copy_workspace_files(source_root, output_root, before)
        make_private(output_root)
        mappings = []
        annotation_hashes = {}
        for frame in source_store.manifest["frames"]:
            frame_id = frame["frame_id"]
            pristine = source_store.annotation(frame_id)
            document, mapping = promoted_document(pristine, frame_id, validated)
            validate_annotation_document(
                document,
                source_store.manifest,
                frame,
                source_store.authorization,
                source_store.authorization_sha256,
            )
            destination = output_root / frame["annotation_path"]
            atomic_json(destination, document)
            os.chmod(destination, 0o600)
            annotation_hashes[frame_id] = sha256_file(destination)
            if mapping:
                mappings.append(mapping)
        promoted = DatasetStoreV2(
            output_root,
            "adjudicate",
            "hosted-calibration-promotion-verifier-v2",
        )
        for frame in promoted.manifest["frames"]:
            promoted.annotation(frame["frame_id"])
            promoted.image_path(frame["frame_id"])
        evidence = summarize(output_root)
        evidence_path = output_root / CALIBRATION_EVIDENCE_PATH
        evidence_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        atomic_json(evidence_path, evidence, overwrite=False)
        os.chmod(evidence_path, 0o600)
        after = source_snapshot(source_store)
        if before != after:
            raise ValueError("pristine source workspace changed during promotion")
        results_path = export_dir / RESULTS_FILENAME
        promotion_receipt = {
            "schema_version": 1,
            "evidence_kind": "hosted-calibration-local-promotion-receipt",
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "campaign_id": expected["campaign_id"],
            "database_name": expected["database_name"],
            "database_id": expected["database_id"],
            "campaign_status": validated["campaign"]["status"],
            "source_workspace_manifest_sha256": expected["manifest_sha256"],
            "export_results_file_sha256": sha256_file(results_path),
            "export_snapshot_sha256": results["snapshot_sha256"],
            "calibration_evidence_path": str(CALIBRATION_EVIDENCE_PATH),
            "calibration_evidence_sha256": sha256_file(evidence_path),
            "annotation_snapshot_sha256": sha256_bytes(canonical_json(annotation_hashes)),
            "annotation_hashes": dict(sorted(annotation_hashes.items())),
            "adjudication_id_mappings": sorted(mappings, key=lambda item: item["frame_id"]),
            "completed_reviewer_seats": 2,
            "human_label_records_present": True,
            "source_workspace_unchanged": True,
            "raw_capabilities_included": False,
            "human_identity_verified": False,
            "human_calibration_approved": False,
            "human_reviewed": False,
            "production_cutover_eligible": False,
        }
        receipt_path = output_root / PROMOTION_RECEIPT_PATH
        atomic_json(receipt_path, promotion_receipt, overwrite=False)
        os.chmod(receipt_path, 0o600)
        make_private(output_root)
        return promotion_receipt
    except Exception:
        if created:
            shutil.rmtree(output_root)
        raise
    finally:
        os.umask(prior_umask)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--export-dir", type=Path, required=True)
    parser.add_argument("--source-workspace", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    receipt = promote(args.export_dir, args.source_workspace, args.output_root)
    print(
        json.dumps(
            {
                "campaign_id": receipt["campaign_id"],
                "campaign_status": receipt["campaign_status"],
                "completed_reviewer_seats": 2,
                "promoted_frames": len(receipt["annotation_hashes"]),
                "adjudicated_frames": len(receipt["adjudication_id_mappings"]),
                "private_output_directory": str(args.output_root.resolve()),
                "human_approval_claimed": False,
                "production_cutover_claimed": False,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
