#!/usr/bin/env python3
"""Loopback-only Film Room Vision v2 annotation workflow.

The v2 server stores immutable human attempts, hides the first attempt during
blind review, computes deterministic comparisons, and requires a separately
authored adjudication when attempts disagree.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import mimetypes
import posixpath
import re
import unicodedata
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse
from uuid import uuid4

from annotation_server import (
    LOOPBACK_HOSTS,
    MAX_BODY_BYTES,
    atomic_json,
    read_json,
    require_string,
    same_loopback_origin,
    validate_bbox,
    within,
)


ROOT = Path(__file__).resolve().parents[2]
STATIC_ROOT = ROOT / "research" / "vision-annotation-v2"
VALID_ROLES = {"annotate", "blind-verify", "verify", "adjudicate"}
RESOLVED_STATES = {"independently-verified", "adjudicated"}
SUBMITTABLE_STATES = {
    "annotate": {"unreviewed", "reopened"},
    "blind-verify": {"awaiting-blind-verification"},
    "verify": {"awaiting-visible-verification"},
    "adjudicate": {"needs-adjudication"},
}
ROLE_KIND = {
    "annotate": "annotation",
    "blind-verify": "blind-verification",
    "verify": "visible-verification",
    "adjudicate": "adjudication",
}
PERSON_MIN_WIDTH_PX = 8
PERSON_MIN_HEIGHT_PX = 32
VOLLEYBALL_MIN_DIAMETER_PX = 6
FRAME_ID_PATTERN = re.compile(r"^frv-[a-f0-9]{20}$")
DNS_LABEL_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
MUTABLE_MANIFEST_GATE_FIELDS = {
    "campaign_ready",
    "calibration_complete",
    "calibration_receipt_path",
    "calibration_receipt_sha256",
    "ball_density_receipt_path",
    "ball_density_receipt_sha256",
    "blind_iaa_passed",
    "blind_iaa_receipt_path",
    "blind_iaa_receipt_sha256",
    "locked_test_selection_receipts",
    "locked_test_use_ledger_path",
    "locked_test_readiness_receipt_path",
    "locked_test_readiness_receipt_sha256",
}
ATTEMPT_KEYS = {
    "objects",
    "scene_state",
    "ball_state",
    "pose_labels",
    "non_targets",
    "ignore_regions",
    "attestation",
}
ATTESTATION_KEYS = {
    "policy_version",
    "checked_all_people",
    "checked_small_background_people",
    "checked_ball_and_lookalikes",
    "checked_pose_targets",
    "checked_ignore_regions",
}
AUTHORIZATION_KEYS = {
    "schema_version",
    "authorization_id",
    "dataset_id",
    "asserted_by",
    "asserted_at",
    "scopes",
    "evidence_ref",
    "expires_at",
    "note",
}
AUTHORIZATION_REQUIRED_KEYS = AUTHORIZATION_KEYS - {"expires_at", "note"}
AUTHORIZATION_SCOPES = {
    "local_analysis",
    "human_annotation",
    "model_training",
    "validation_test_evaluation",
    "third_party_transfer",
    "derived_weight_distribution",
}
ANNOTATION_KEYS = {
    "schema_version",
    "dataset_id",
    "frame_id",
    "revision",
    "split",
    "event_alias",
    "source",
    "policy_ref",
    "authorization_ref",
    "workflow",
    "attempts",
    "comparisons",
    "resolutions",
    "audit",
}
WORKFLOW_KEYS = {
    "state",
    "round",
    "blind_iaa_required",
    "canonical_attempt_id",
}
WORKFLOW_STATES = {
    "unreviewed",
    "awaiting-blind-verification",
    "awaiting-visible-verification",
    "needs-adjudication",
    "independently-verified",
    "adjudicated",
    "reopened",
}
ATTEMPT_RECORD_KEYS = {
    "attempt_id",
    "kind",
    "round",
    "actor",
    "submitted_at",
    "sealed",
} | ATTEMPT_KEYS
COMPARISON_KEYS = {
    "comparison_id",
    "policy_id",
    "attempt_ids",
    "computed_at",
    "agreement",
    "requires_adjudication",
    "details",
}
RESOLUTION_KEYS = {
    "attempt_id",
    "resolved_at",
    "resolved_by",
    "reason",
    "round",
}
AUDIT_KEYS = {
    "event_id",
    "event",
    "actor",
    "at",
    "revision",
    "reason",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def require_timestamp(value: object, name: str) -> datetime:
    text = require_string(value, name)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"{name} must be an ISO date-time") from error
    if parsed.tzinfo is None:
        raise ValueError(f"{name} must include a timezone")
    if parsed > datetime.now(timezone.utc):
        raise ValueError(f"{name} may not be in the future")
    return parsed


def actor_identity(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold().strip()


def validate_trusted_origin(value: str | None) -> str | None:
    if value is None:
        return None
    origin = require_string(value, "trusted_origin")
    parsed = urlparse(origin)
    try:
        port = parsed.port
    except ValueError as error:
        raise ValueError("trusted_origin port is invalid") from error
    if (
        parsed.scheme != "https"
        or parsed.username is not None
        or parsed.password is not None
        or port is not None
        or parsed.path not in {"", "/"}
        or parsed.params
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "trusted_origin must be one exact HTTPS origin without "
            "credentials, port, path, query, or fragment"
        )
    hostname = (parsed.hostname or "").casefold()
    labels = hostname.split(".")
    if (
        hostname in LOOPBACK_HOSTS
        or len(hostname) > 253
        or len(labels) < 2
        or any(not DNS_LABEL_PATTERN.fullmatch(label) for label in labels)
    ):
        raise ValueError("trusted_origin hostname is invalid")
    return f"https://{hostname}"


def authorized_trusted_origin(
    store: "DatasetStoreV2",
    value: str | None,
) -> str | None:
    origin = validate_trusted_origin(value)
    if (
        origin is not None
        and store.authorization["scopes"]["third_party_transfer"] != "allowed"
    ):
        raise ValueError(
            "trusted_origin requires allowed third_party_transfer authorization"
        )
    return origin


def validate_exact_keys(document: object, expected: set[str], name: str) -> dict:
    if not isinstance(document, dict):
        raise ValueError(f"{name} must be an object")
    if set(document) != expected:
        missing = sorted(expected - set(document))
        extra = sorted(set(document) - expected)
        raise ValueError(f"{name} fields are invalid; missing={missing}, extra={extra}")
    return document


def dataset_definition_sha256(manifest: dict) -> str:
    """Hash stable dataset identity without mutable human gate references."""
    definition = {
        key: value
        for key, value in manifest.items()
        if key not in MUTABLE_MANIFEST_GATE_FIELDS
    }
    encoded = json.dumps(
        definition,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def validate_authorization(document: object) -> dict:
    if not isinstance(document, dict):
        raise ValueError("authorization must be an object")
    missing = AUTHORIZATION_REQUIRED_KEYS - set(document)
    extra = set(document) - AUTHORIZATION_KEYS
    if missing or extra:
        raise ValueError(
            "authorization fields are invalid; "
            f"missing={sorted(missing)}, extra={sorted(extra)}"
        )
    if document["schema_version"] != 1:
        raise ValueError("authorization schema_version must be 1")
    for field in (
        "authorization_id",
        "dataset_id",
        "asserted_by",
        "asserted_at",
        "evidence_ref",
    ):
        require_string(document[field], f"authorization.{field}")
    if not document["authorization_id"].startswith("auth-"):
        raise ValueError("authorization_id must begin with auth-")
    asserted_at = require_timestamp(
        document["asserted_at"],
        "authorization.asserted_at",
    )
    now = datetime.now(timezone.utc)
    if document.get("expires_at") is not None:
        require_string(document["expires_at"], "authorization.expires_at")
        try:
            expires_at = datetime.fromisoformat(
                document["expires_at"].replace("Z", "+00:00")
            )
        except ValueError as error:
            raise ValueError(
                "authorization.expires_at must be an ISO date-time"
            ) from error
        if expires_at.tzinfo is None:
            raise ValueError("authorization.expires_at must include a timezone")
        if expires_at <= asserted_at:
            raise ValueError("authorization.expires_at must follow asserted_at")
        if expires_at <= now:
            raise ValueError("dataset authorization has expired")
    if not isinstance(document.get("note", ""), str):
        raise ValueError("authorization.note must be a string")
    scopes = validate_exact_keys(
        document["scopes"],
        AUTHORIZATION_SCOPES,
        "authorization.scopes",
    )
    for name, value in scopes.items():
        if value not in {"allowed", "denied", "undecided"}:
            raise ValueError(f"authorization scope {name} is invalid")
    return document


def validate_point(point: object, name: str) -> None:
    point = validate_exact_keys(point, {"x", "y", "visibility"}, name)
    visibility = point["visibility"]
    if visibility not in {
        "visible",
        "occluded",
        "outside-frame",
        "not-assessable",
    }:
        raise ValueError(f"{name}.visibility is invalid")
    for axis in ("x", "y"):
        value = point[axis]
        if visibility == "visible":
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value <= 1
            ):
                raise ValueError(f"{name}.{axis} must be normalized when visible")
        elif value is not None:
            raise ValueError(f"{name}.{axis} must be null when not visible")


def pixel_size(bbox: dict, source: dict) -> tuple[float, float]:
    return bbox["width"] * source["width"], bbox["height"] * source["height"]


def validate_object(item: object, source: dict) -> None:
    common = {
        "id",
        "label",
        "bbox",
        "box_basis",
        "visibility",
        "truncated",
    }
    if not isinstance(item, dict):
        raise ValueError("each object must be an object")
    label = item.get("label")
    expected = common | (
        {"person_context"} if label == "person" else {"ball_motion"}
    )
    validate_exact_keys(item, expected, "object")
    require_string(item["id"], "object.id")
    if label not in {"person", "volleyball"}:
        raise ValueError("object.label must be person or volleyball")
    if item["box_basis"] != "visible-extent":
        raise ValueError("object.box_basis must be visible-extent")
    if item["visibility"] not in {"clear", "occluded", "ambiguous"}:
        raise ValueError("object.visibility is invalid")
    if not isinstance(item["truncated"], bool):
        raise ValueError("object.truncated must be boolean")
    validate_bbox(item["bbox"])
    width_px, height_px = pixel_size(item["bbox"], source)
    if label == "person":
        if item["person_context"] not in {
            "participant-or-official",
            "other-person",
            "uncertain",
        }:
            raise ValueError("person_context is invalid")
        if width_px < PERSON_MIN_WIDTH_PX or height_px < PERSON_MIN_HEIGHT_PX:
            raise ValueError(
                "person box is below the provisional 8x32 pixel minimum; "
                "use an ignore region"
            )
    else:
        if item["ball_motion"] not in {
            "airborne",
            "ground-or-held",
            "uncertain",
        }:
            raise ValueError("ball_motion is invalid")
        if min(width_px, height_px) < VOLLEYBALL_MIN_DIAMETER_PX:
            raise ValueError(
                "volleyball box is below the provisional 6 pixel minimum; "
                "use an ignore region"
            )


def validate_pose_label(
    item: object,
    pose_person_ids: set[str],
    scene_state: str,
) -> None:
    expected = {
        "person_object_id",
        "pose_evaluable",
        "left_shoulder",
        "right_shoulder",
        "left_wrist",
        "right_wrist",
        "reason",
    }
    item = validate_exact_keys(item, expected, "pose label")
    if scene_state != "post-play":
        raise ValueError("pose labels are allowed only for observed post-play")
    if item["person_object_id"] not in pose_person_ids:
        raise ValueError(
            "pose label must reference a participant-or-official person"
        )
    if not isinstance(item["pose_evaluable"], bool):
        raise ValueError("pose_evaluable must be boolean")
    for name in ("left_shoulder", "right_shoulder", "left_wrist", "right_wrist"):
        validate_point(item[name], f"pose.{name}")
    if item["pose_evaluable"] and any(
        item[name]["visibility"] != "visible"
        for name in ("left_shoulder", "right_shoulder", "left_wrist", "right_wrist")
    ):
        raise ValueError("evaluable pose requires four visible points")
    if item["pose_evaluable"] and item["reason"] is not None:
        raise ValueError("evaluable pose must not carry a failure reason")
    if not item["pose_evaluable"]:
        require_string(item["reason"], "pose.reason")


def validate_non_target(item: object) -> None:
    item = validate_exact_keys(item, {"id", "kind", "subtype", "bbox"}, "non-target")
    require_string(item["id"], "non_target.id")
    if item["kind"] != "volleyball-lookalike":
        raise ValueError("non_target.kind must be volleyball-lookalike")
    if item["subtype"] not in {
        "overhead-light",
        "non-game-volleyball",
        "printed-ball-or-graphic",
        "clothing",
        "sign-or-logo",
        "bottle-or-equipment",
        "round-background-object",
        "other",
    }:
        raise ValueError("non_target.subtype is invalid")
    validate_bbox(item["bbox"])


def validate_ignore_region(item: object) -> None:
    item = validate_exact_keys(
        item,
        {"id", "applies_to", "reason", "bbox"},
        "ignore region",
    )
    require_string(item["id"], "ignore_region.id")
    applies_to = item["applies_to"]
    if (
        not isinstance(applies_to, list)
        or not applies_to
        or len(applies_to) != len(set(applies_to))
        or not set(applies_to) <= {"person", "volleyball"}
    ):
        raise ValueError("ignore_region.applies_to is invalid")
    if item["reason"] not in {
        "below-minimum",
        "ambiguous-identity",
        "individuation-impossible",
        "boundary-uncertain",
        "crowd",
        "frame-unreviewable",
    }:
        raise ValueError("ignore_region.reason is invalid")
    validate_bbox(item["bbox"])


def overlap_fraction(inner: dict, outer: dict) -> float:
    inner_x2 = inner["x"] + inner["width"]
    inner_y2 = inner["y"] + inner["height"]
    outer_x2 = outer["x"] + outer["width"]
    outer_y2 = outer["y"] + outer["height"]
    width = max(0.0, min(inner_x2, outer_x2) - max(inner["x"], outer["x"]))
    height = max(0.0, min(inner_y2, outer_y2) - max(inner["y"], outer["y"]))
    area = inner["width"] * inner["height"]
    return width * height / area if area > 0 else 0.0


def validate_attempt_payload(payload: object, source: dict) -> dict:
    payload = validate_exact_keys(payload, ATTEMPT_KEYS, "attempt")
    objects = payload["objects"]
    if not isinstance(objects, list):
        raise ValueError("attempt.objects must be an array")
    object_ids: set[str] = set()
    pose_person_ids: set[str] = set()
    ball_count = 0
    for item in objects:
        validate_object(item, source)
        object_id = item["id"]
        if object_id in object_ids:
            raise ValueError(f"duplicate object id: {object_id}")
        object_ids.add(object_id)
        if item["label"] == "person":
            if item["person_context"] == "participant-or-official":
                pose_person_ids.add(object_id)
        else:
            ball_count += 1

    scene_state = payload["scene_state"]
    if scene_state not in {"active-play", "post-play", "uncertain"}:
        raise ValueError(
            "scene_state must be active-play, post-play, or uncertain"
        )

    ball_state = payload["ball_state"]
    if ball_state not in {"present", "absent", "uncertain"}:
        raise ValueError("ball_state must be present, absent, or uncertain")
    if ball_state == "present" and ball_count == 0:
        raise ValueError("ball_state present requires a volleyball box")
    if ball_state in {"absent", "uncertain"} and ball_count:
        raise ValueError(f"ball_state {ball_state} cannot contain a volleyball box")

    non_targets = payload["non_targets"]
    if not isinstance(non_targets, list):
        raise ValueError("attempt.non_targets must be an array")
    for item in non_targets:
        validate_non_target(item)

    ignore_regions = payload["ignore_regions"]
    if not isinstance(ignore_regions, list):
        raise ValueError("attempt.ignore_regions must be an array")
    for item in ignore_regions:
        validate_ignore_region(item)
    unreviewable = [
        item for item in ignore_regions
        if item["reason"] == "frame-unreviewable"
    ]
    if unreviewable:
        if (
            len(unreviewable) != 1
            or len(ignore_regions) != 1
            or set(unreviewable[0]["applies_to"]) != {"person", "volleyball"}
            or unreviewable[0]["bbox"]["x"] > 0.01
            or unreviewable[0]["bbox"]["y"] > 0.01
            or unreviewable[0]["bbox"]["width"] < 0.98
            or unreviewable[0]["bbox"]["height"] < 0.98
            or objects
            or non_targets
            or scene_state != "uncertain"
            or ball_state != "uncertain"
        ):
            raise ValueError(
                "frame-unreviewable requires one approximately full-frame "
                "both-class ignore, uncertain scene/ball, and no object or "
                "lookalike marks"
            )
    for item in objects:
        if any(
            item["label"] in region["applies_to"]
            and overlap_fraction(item["bbox"], region["bbox"]) >= 0.5
            for region in ignore_regions
        ):
            raise ValueError(
                "an object cannot be mostly inside a same-class ignore region"
            )
    if ball_state == "uncertain":
        has_ball_evidence = bool(non_targets) or any(
            "volleyball" in item["applies_to"] for item in ignore_regions
        )
        if not has_ball_evidence:
            raise ValueError(
                "uncertain ball_state requires a localized lookalike or "
                "volleyball ignore region"
            )

    pose_labels = payload["pose_labels"]
    if not isinstance(pose_labels, list):
        raise ValueError("attempt.pose_labels must be an array")
    pose_ids = set()
    for item in pose_labels:
        validate_pose_label(item, pose_person_ids, scene_state)
        person_id = item["person_object_id"]
        if person_id in pose_ids:
            raise ValueError(f"duplicate pose label for {person_id}")
        pose_ids.add(person_id)
    if scene_state == "post-play" and pose_ids != pose_person_ids:
        raise ValueError(
            "observed post-play requires one pose label per "
            "participant-or-official"
        )
    if scene_state != "post-play" and pose_labels:
        raise ValueError("only observed post-play can contain pose labels")

    attestation = validate_exact_keys(
        payload["attestation"],
        ATTESTATION_KEYS,
        "attestation",
    )
    if attestation["policy_version"] != "frv-ontology/2":
        raise ValueError("attestation policy_version is invalid")
    for name in ATTESTATION_KEYS - {"policy_version"}:
        if attestation[name] is not True:
            raise ValueError(f"fresh attestation {name} is required")
    return json.loads(json.dumps(payload))


def intersection_over_union(left: dict, right: dict) -> float:
    left_x2 = left["x"] + left["width"]
    left_y2 = left["y"] + left["height"]
    right_x2 = right["x"] + right["width"]
    right_y2 = right["y"] + right["height"]
    intersection_width = max(0.0, min(left_x2, right_x2) - max(left["x"], right["x"]))
    intersection_height = max(
        0.0,
        min(left_y2, right_y2) - max(left["y"], right["y"]),
    )
    intersection = intersection_width * intersection_height
    union = (
        left["width"] * left["height"]
        + right["width"] * right["height"]
        - intersection
    )
    return intersection / union if union > 0 else 0.0


def center_distance_px(left: dict, right: dict, source: dict) -> float:
    left_x = (left["x"] + left["width"] / 2) * source["width"]
    left_y = (left["y"] + left["height"] / 2) * source["height"]
    right_x = (right["x"] + right["width"] / 2) * source["width"]
    right_y = (right["y"] + right["height"] / 2) * source["height"]
    return ((left_x - right_x) ** 2 + (left_y - right_y) ** 2) ** 0.5


def maximum_cardinality_weighted_matching(
    left_ids: list[str],
    right_ids: list[str],
    edge_scores: dict[tuple[str, str], tuple[float, float]],
) -> dict[str, str]:
    """Return right->left matching with IoU/distance/ID deterministic priority."""

    source = ("source", "")
    sink = ("sink", "")
    graph: dict[tuple[str, str], list[dict]] = {
        source: [],
        sink: [],
    }
    left_nodes = {item: ("left", item) for item in sorted(left_ids)}
    right_nodes = {item: ("right", item) for item in sorted(right_ids)}
    for node in [*left_nodes.values(), *right_nodes.values()]:
        graph[node] = []

    def add_edge(start, end, cost):
        forward = {
            "to": end,
            "reverse": len(graph[end]),
            "capacity": 1,
            "cost": cost,
        }
        reverse = {
            "to": start,
            "reverse": len(graph[start]),
            "capacity": 0,
            "cost": tuple(-value for value in cost),
        }
        graph[start].append(forward)
        graph[end].append(reverse)
        return forward

    zero = (0, 0, 0)
    for left_id, node in left_nodes.items():
        add_edge(source, node, zero)
    for right_id, node in right_nodes.items():
        add_edge(node, sink, zero)
    assignment_edges = {}
    right_rank = {item: index for index, item in enumerate(sorted(right_ids))}
    for left_rank, left_id in enumerate(sorted(left_ids)):
        for right_id in sorted(right_ids):
            score = edge_scores.get((left_id, right_id))
            if score is None:
                continue
            iou, distance = score
            cost = (
                -round(iou * 1_000_000),
                round(distance * 1_000),
                left_rank * max(1, len(right_ids)) + right_rank[right_id],
            )
            assignment_edges[(left_id, right_id)] = add_edge(
                left_nodes[left_id],
                right_nodes[right_id],
                cost,
            )

    nodes = list(graph)
    while True:
        distance = {node: None for node in nodes}
        previous = {}
        distance[source] = zero
        for _ in range(len(nodes) - 1):
            changed = False
            for node in nodes:
                if distance[node] is None:
                    continue
                for index, edge in enumerate(graph[node]):
                    if edge["capacity"] <= 0:
                        continue
                    candidate = tuple(
                        left + right
                        for left, right in zip(
                            distance[node],
                            edge["cost"],
                            strict=True,
                        )
                    )
                    target = edge["to"]
                    if distance[target] is None or candidate < distance[target]:
                        distance[target] = candidate
                        previous[target] = (node, index)
                        changed = True
            if not changed:
                break
        if distance[sink] is None:
            break
        node = sink
        while node != source:
            prior, index = previous[node]
            edge = graph[prior][index]
            edge["capacity"] -= 1
            graph[node][edge["reverse"]]["capacity"] += 1
            node = prior

    return {
        right_id: left_id
        for (left_id, right_id), edge in assignment_edges.items()
        if edge["capacity"] == 0
    }


def match_objects(
    left: list[dict],
    right: list[dict],
    source: dict,
) -> tuple[list[dict], list[str], list[str]]:
    left_by_id = {item["id"]: item for item in left}
    right_by_id = {item["id"]: item for item in right}
    edge_scores: dict[tuple[str, str], tuple[float, float]] = {}
    for left_item in left:
        for right_item in right:
            if right_item["label"] != left_item["label"]:
                continue
            iou = intersection_over_union(left_item["bbox"], right_item["bbox"])
            distance = center_distance_px(
                left_item["bbox"],
                right_item["bbox"],
                source,
            )
            left_area = left_item["bbox"]["width"] * left_item["bbox"]["height"]
            right_area = right_item["bbox"]["width"] * right_item["bbox"]["height"]
            area_ratio = min(left_area, right_area) / max(left_area, right_area)
            eligible = iou >= 0.5 or (
                left_item["label"] == "volleyball"
                and distance <= 8
                and area_ratio >= 0.5
            )
            if eligible:
                edge_scores[(left_item["id"], right_item["id"])] = (iou, distance)

    matched_right = maximum_cardinality_weighted_matching(
        list(left_by_id),
        list(right_by_id),
        edge_scores,
    )

    pairs = []
    for right_id, left_id in sorted(
        matched_right.items(),
        key=lambda item: item[1],
    ):
        left_item = left_by_id[left_id]
        right_item = right_by_id[right_id]
        iou, distance = edge_scores[(left_id, right_id)]
        metadata_equal = (
            left_item.get("person_context") == right_item.get("person_context")
            and left_item.get("ball_motion") == right_item.get("ball_motion")
            and left_item["visibility"] == right_item["visibility"]
            and left_item["truncated"] == right_item["truncated"]
        )
        pairs.append(
            {
                "left_id": left_item["id"],
                "right_id": right_item["id"],
                "label": left_item["label"],
                "iou": round(iou, 6),
                "center_distance_px": round(distance, 3),
                "metadata_equal": metadata_equal,
            }
        )
    matched_left = {item["left_id"] for item in pairs}
    matched_right = {item["right_id"] for item in pairs}
    return (
        pairs,
        [item["id"] for item in left if item["id"] not in matched_left],
        [item["id"] for item in right if item["id"] not in matched_right],
    )


def normalized_non_target(item: dict) -> tuple:
    bbox = item["bbox"]
    return (
        item["kind"],
        item["subtype"],
        round(bbox["x"], 3),
        round(bbox["y"], 3),
        round(bbox["width"], 3),
        round(bbox["height"], 3),
    )


def normalized_ignore(item: dict) -> tuple:
    bbox = item["bbox"]
    return (
        tuple(sorted(item["applies_to"])),
        item["reason"],
        round(bbox["x"], 3),
        round(bbox["y"], 3),
        round(bbox["width"], 3),
        round(bbox["height"], 3),
    )


def region_semantics(item: dict, kind: str) -> tuple:
    if kind == "non-target":
        return item["kind"], item["subtype"]
    return tuple(sorted(item["applies_to"])), item["reason"]


def match_regions(
    left: list[dict],
    right: list[dict],
    kind: str,
    minimum_iou: float = 0.5,
) -> list[dict]:
    left_by_id = {item["id"]: item for item in left}
    right_by_id = {item["id"]: item for item in right}
    edge_scores = {}
    for left_item in left:
        for right_item in right:
            if region_semantics(left_item, kind) != region_semantics(
                right_item,
                kind,
            ):
                continue
            iou = intersection_over_union(left_item["bbox"], right_item["bbox"])
            if iou >= minimum_iou:
                edge_scores[(left_item["id"], right_item["id"])] = (iou, 0.0)
    matched = maximum_cardinality_weighted_matching(
        list(left_by_id),
        list(right_by_id),
        edge_scores,
    )
    return [
        {
            "left_id": left_id,
            "right_id": right_id,
            "iou": round(edge_scores[(left_id, right_id)][0], 6),
        }
        for right_id, left_id in sorted(
            matched.items(),
            key=lambda item: item[1],
        )
    ]


def raised_wrist_state(pose: dict | None) -> str:
    if pose is None or not pose["pose_evaluable"]:
        return "not-assessable"
    reference = min(
        pose["left_shoulder"]["y"],
        pose["right_shoulder"]["y"],
    )
    return str(
        sum(
            pose[name]["y"] < reference
            for name in ("left_wrist", "right_wrist")
        )
    )


def compare_attempts(left: dict, right: dict, source: dict) -> dict:
    pairs, unmatched_left, unmatched_right = match_objects(
        left["objects"],
        right["objects"],
        source,
    )
    lookalike_pairs = match_regions(
        left["non_targets"],
        right["non_targets"],
        "non-target",
    )
    ignore_pairs = match_regions(
        left["ignore_regions"],
        right["ignore_regions"],
        "ignore",
    )
    details = {
        "scene_state_equal": left["scene_state"] == right["scene_state"],
        "ball_state_equal": left["ball_state"] == right["ball_state"],
        "object_pairs": pairs,
        "unmatched_left": unmatched_left,
        "unmatched_right": unmatched_right,
        "lookalike_pairs": lookalike_pairs,
        "lookalikes_equal": (
            len(lookalike_pairs)
            == len(left["non_targets"])
            == len(right["non_targets"])
        ),
        "ignore_region_pairs": ignore_pairs,
        "ignore_regions_equal": (
            len(ignore_pairs)
            == len(left["ignore_regions"])
            == len(right["ignore_regions"])
        ),
    }
    details["metadata_equal"] = all(item["metadata_equal"] for item in pairs)
    left_pose = {
        pose["person_object_id"]: pose for pose in left["pose_labels"]
    }
    right_pose = {
        pose["person_object_id"]: pose for pose in right["pose_labels"]
    }
    pose_pairs = [
        {
            "left_id": pair["left_id"],
            "right_id": pair["right_id"],
            "left_state": raised_wrist_state(left_pose.get(pair["left_id"])),
            "right_state": raised_wrist_state(right_pose.get(pair["right_id"])),
        }
        for pair in pairs
        if pair["label"] == "person"
    ]
    details["raised_wrist_pairs"] = pose_pairs
    details["raised_wrist_signature_equal"] = all(
        pair["left_state"] == pair["right_state"] for pair in pose_pairs
    )
    agreement = (
        details["scene_state_equal"]
        and details["ball_state_equal"]
        and left["ball_state"] != "uncertain"
        and not unmatched_left
        and not unmatched_right
        and details["metadata_equal"]
        and details["lookalikes_equal"]
        and details["ignore_regions_equal"]
        and details["raised_wrist_signature_equal"]
    )
    return {
        "comparison_id": f"comparison-{uuid4().hex}",
        "policy_id": "frv-iaa/2",
        "attempt_ids": [left["attempt_id"], right["attempt_id"]],
        "computed_at": now_iso(),
        "agreement": agreement,
        "requires_adjudication": not agreement,
        "details": details,
    }


def audit_event(event: str, actor: str, revision: int, reason: str | None = None) -> dict:
    return {
        "event_id": f"event-{uuid4().hex}",
        "event": event,
        "actor": actor,
        "at": now_iso(),
        "revision": revision,
        "reason": reason,
    }


def expected_source(frame: dict) -> dict:
    return {
        "clip_id": frame["clip_id"],
        "phase": frame["phase"],
        "time_s": frame["time_s"],
        "frame_sha256": frame["frame_sha256"],
        "width": frame["width"],
        "height": frame["height"],
    }


def validate_attempt_record(item: object, source: dict) -> dict:
    item = validate_exact_keys(item, ATTEMPT_RECORD_KEYS, "attempt record")
    require_string(item["attempt_id"], "attempt.attempt_id")
    if item["kind"] not in set(ROLE_KIND.values()):
        raise ValueError("attempt.kind is invalid")
    if not isinstance(item["round"], int) or item["round"] < 1:
        raise ValueError("attempt.round must be a positive integer")
    require_string(item["actor"], "attempt.actor")
    require_timestamp(item["submitted_at"], "attempt.submitted_at")
    if item["sealed"] is not True:
        raise ValueError("stored attempts must be sealed")
    validate_attempt_payload(
        {name: item[name] for name in ATTEMPT_KEYS},
        source,
    )
    return item


def validate_annotation_document(
    document: object,
    manifest: dict,
    frame: dict,
    authorization: dict,
    authorization_sha256: str,
) -> dict:
    document = validate_exact_keys(document, ANNOTATION_KEYS, "annotation")
    expected_identity = {
        "schema_version": 2,
        "dataset_id": manifest["dataset_id"],
        "frame_id": frame["frame_id"],
        "split": frame["split"],
        "event_alias": frame["event_alias"],
        "source": expected_source(frame),
        "policy_ref": {
            "ontology": "frv-ontology/2",
            "iaa": "frv-iaa/2",
        },
        "authorization_ref": {
            "authorization_id": authorization["authorization_id"],
            "sha256": authorization_sha256,
        },
    }
    for name, expected in expected_identity.items():
        if document[name] != expected:
            raise ValueError(f"{name} does not match the private manifest identity")
    if not isinstance(document["revision"], int) or document["revision"] < 0:
        raise ValueError("annotation revision must be a non-negative integer")

    workflow = validate_exact_keys(
        document["workflow"],
        WORKFLOW_KEYS,
        "annotation.workflow",
    )
    if workflow["state"] not in WORKFLOW_STATES:
        raise ValueError("annotation workflow state is invalid")
    if not isinstance(workflow["round"], int) or workflow["round"] < 1:
        raise ValueError("annotation workflow round must be positive")
    if workflow["blind_iaa_required"] is not frame["blind_iaa_required"]:
        raise ValueError("blind IAA identity does not match the private manifest")
    canonical_attempt_id = workflow["canonical_attempt_id"]
    if canonical_attempt_id is not None:
        require_string(canonical_attempt_id, "workflow.canonical_attempt_id")

    attempts = document["attempts"]
    if not isinstance(attempts, list):
        raise ValueError("annotation.attempts must be an array")
    attempt_ids = set()
    for attempt in attempts:
        validate_attempt_record(attempt, document["source"])
        attempt_id = attempt["attempt_id"]
        if attempt_id in attempt_ids:
            raise ValueError(f"duplicate attempt id: {attempt_id}")
        attempt_ids.add(attempt_id)
    if canonical_attempt_id is not None and canonical_attempt_id not in attempt_ids:
        raise ValueError("canonical_attempt_id does not reference a stored attempt")

    comparisons = document["comparisons"]
    if not isinstance(comparisons, list):
        raise ValueError("annotation.comparisons must be an array")
    comparison_ids = set()
    for comparison in comparisons:
        validate_exact_keys(comparison, COMPARISON_KEYS, "comparison")
        comparison_id = require_string(
            comparison["comparison_id"],
            "comparison.comparison_id",
        )
        if comparison_id in comparison_ids:
            raise ValueError(f"duplicate comparison id: {comparison_id}")
        comparison_ids.add(comparison_id)
        if comparison["policy_id"] != "frv-iaa/2":
            raise ValueError("comparison policy_id is invalid")
        attempt_refs = comparison["attempt_ids"]
        if (
            not isinstance(attempt_refs, list)
            or len(attempt_refs) != 2
            or any(item not in attempt_ids for item in attempt_refs)
        ):
            raise ValueError("comparison attempt_ids are invalid")
        computed_at = require_timestamp(
            comparison["computed_at"],
            "comparison.computed_at",
        )
        if not isinstance(comparison["agreement"], bool):
            raise ValueError("comparison.agreement must be boolean")
        if comparison["requires_adjudication"] is comparison["agreement"]:
            raise ValueError(
                "comparison.requires_adjudication must invert agreement"
            )
        if not isinstance(comparison["details"], dict):
            raise ValueError("comparison.details must be an object")
        referenced_attempts = [
            next(
                attempt
                for attempt in attempts
                if attempt["attempt_id"] == attempt_id
            )
            for attempt_id in attempt_refs
        ]
        if any(
            computed_at
            < require_timestamp(
                attempt["submitted_at"],
                "attempt.submitted_at",
            )
            for attempt in referenced_attempts
        ):
            raise ValueError("comparison predates a sealed attempt")
        recomputed = compare_attempts(
            referenced_attempts[0],
            referenced_attempts[1],
            document["source"],
        )
        for field in ("agreement", "requires_adjudication", "details"):
            if comparison[field] != recomputed[field]:
                raise ValueError("stored comparison does not match sealed attempts")

    resolutions = document["resolutions"]
    if not isinstance(resolutions, list):
        raise ValueError("annotation.resolutions must be an array")
    for resolution in resolutions:
        validate_exact_keys(resolution, RESOLUTION_KEYS, "resolution")
        if resolution["attempt_id"] not in attempt_ids:
            raise ValueError("resolution attempt_id is invalid")
        require_timestamp(resolution["resolved_at"], "resolution.resolved_at")
        for name in ("resolved_by", "reason"):
            require_string(resolution[name], f"resolution.{name}")
        if not isinstance(resolution["round"], int) or resolution["round"] < 1:
            raise ValueError("resolution.round must be positive")

    audit = document["audit"]
    if not isinstance(audit, list):
        raise ValueError("annotation.audit must be an array")
    event_ids = set()
    for event in audit:
        validate_exact_keys(event, AUDIT_KEYS, "audit event")
        for name in ("event_id", "event", "actor"):
            require_string(event[name], f"audit.{name}")
        require_timestamp(event["at"], "audit.at")
        if event["event_id"] in event_ids:
            raise ValueError("audit event_id must be unique")
        event_ids.add(event["event_id"])
        if event["event"] not in {
            "attempt-submitted",
            "comparison-computed",
            "resolution-submitted",
            "reopened",
        }:
            raise ValueError("audit event kind is invalid")
        if not isinstance(event["revision"], int) or event["revision"] < 0:
            raise ValueError("audit.revision must be non-negative")
        if event["reason"] is not None:
            require_string(event["reason"], "audit.reason")
    revisions = [event["revision"] for event in audit]
    if revisions != sorted(revisions) or any(
        revision > document["revision"] for revision in revisions
    ):
        raise ValueError("audit revision history is inconsistent")
    if document["revision"] and (
        not revisions or revisions[-1] != document["revision"]
    ):
        raise ValueError("audit does not reach the document revision")
    transition_revisions = [
        event["revision"]
        for event in audit
        if event["event"] in {"attempt-submitted", "reopened"}
    ]
    if transition_revisions != list(range(1, document["revision"] + 1)):
        raise ValueError("audit transition events do not reach every revision")
    event_counts = Counter(event["event"] for event in audit)
    if event_counts["attempt-submitted"] != len(document["attempts"]):
        raise ValueError("audit attempt count does not match sealed attempts")
    if event_counts["comparison-computed"] != len(document["comparisons"]):
        raise ValueError("audit comparison count does not match comparisons")
    adjudication_attempts = sum(
        attempt["kind"] == "adjudication" for attempt in document["attempts"]
    )
    if event_counts["resolution-submitted"] != adjudication_attempts:
        raise ValueError("audit resolution count does not match adjudications")
    if event_counts["reopened"] != document["workflow"]["round"] - 1:
        raise ValueError("audit reopen count does not match workflow round")
    attempt_events = [
        event for event in audit if event["event"] == "attempt-submitted"
    ]
    if any(
        actor_identity(event["actor"]) != actor_identity(attempt["actor"])
        for event, attempt in zip(attempt_events, attempts, strict=True)
    ):
        raise ValueError("audit attempt events do not bind sealed attempts")
    comparison_events = [
        event for event in audit if event["event"] == "comparison-computed"
    ]
    for event, comparison in zip(
        comparison_events,
        comparisons,
        strict=True,
    ):
        if (
            event["actor"] != "system-comparison"
        ):
            raise ValueError("audit comparison event does not bind its comparison")
    adjudication_resolutions = [
        resolution
        for resolution in resolutions
        if next(
            attempt
            for attempt in attempts
            if attempt["attempt_id"] == resolution["attempt_id"]
        )["kind"]
        == "adjudication"
    ]
    resolution_events = [
        event for event in audit if event["event"] == "resolution-submitted"
    ]
    if any(
        actor_identity(event["actor"])
        != actor_identity(resolution["resolved_by"])
        for event, resolution in zip(
            resolution_events,
            adjudication_resolutions,
            strict=True,
        )
    ):
        raise ValueError("audit resolution events do not bind adjudications")
    validate_workflow_invariants(document)
    return document


def validate_workflow_invariants(document: dict) -> None:
    attempts_by_round: dict[int, list[dict]] = {}
    attempt_index = {}
    for attempt in document["attempts"]:
        attempts_by_round.setdefault(attempt["round"], []).append(attempt)
        attempt_index[attempt["attempt_id"]] = attempt
    comparisons_by_round: dict[int, list[dict]] = {}
    for comparison in document["comparisons"]:
        referenced = [
            attempt_index[attempt_id]
            for attempt_id in comparison["attempt_ids"]
        ]
        rounds = {attempt["round"] for attempt in referenced}
        kinds = {attempt["kind"] for attempt in referenced}
        if len(rounds) != 1 or "annotation" not in kinds or not kinds & {
            "blind-verification",
            "visible-verification",
        }:
            raise ValueError("comparison does not bind one same-round review pair")
        comparisons_by_round.setdefault(rounds.pop(), []).append(comparison)
    resolutions_by_round: dict[int, list[dict]] = {}
    for resolution in document["resolutions"]:
        attempt = attempt_index[resolution["attempt_id"]]
        if resolution["round"] != attempt["round"]:
            raise ValueError("resolution round does not match its attempt")
        resolutions_by_round.setdefault(resolution["round"], []).append(resolution)

    workflow = document["workflow"]
    round_number = workflow["round"]
    recorded_rounds = (
        set(attempts_by_round)
        | set(comparisons_by_round)
        | set(resolutions_by_round)
    )
    if any(recorded_round > round_number for recorded_round in recorded_rounds):
        raise ValueError("workflow history contains a future round")
    expected_verification = (
        "blind-verification"
        if workflow["blind_iaa_required"]
        else "visible-verification"
    )
    for round_number, attempts in attempts_by_round.items():
        kinds = [attempt["kind"] for attempt in attempts]
        if len(kinds) != len(set(kinds)):
            raise ValueError(f"round {round_number} repeats an attempt kind")
        verification_count = sum(
            kind in {"blind-verification", "visible-verification"}
            for kind in kinds
        )
        if verification_count > 1:
            raise ValueError(f"round {round_number} has multiple verification attempts")
        if verification_count == 1 and expected_verification not in kinds:
            raise ValueError(
                f"round {round_number} verification mode contradicts the manifest"
            )
        if any(kind != "annotation" for kind in kinds) and "annotation" not in kinds:
            raise ValueError(f"round {round_number} has review without annotation")
        if "adjudication" in kinds and verification_count != 1:
            raise ValueError(
                f"round {round_number} has adjudication without one verification"
            )
        actors = [actor_identity(attempt["actor"]) for attempt in attempts]
        if len(actors) != len(set(actors)):
            raise ValueError(f"round {round_number} reuses an actor")
        if len(comparisons_by_round.get(round_number, [])) > 1:
            raise ValueError(f"round {round_number} has multiple comparisons")
        if len(resolutions_by_round.get(round_number, [])) > 1:
            raise ValueError(f"round {round_number} has multiple resolutions")

    round_number = workflow["round"]
    for prior_round in range(1, round_number):
        prior_attempts = attempts_by_round.get(prior_round, [])
        prior_kinds = {attempt["kind"] for attempt in prior_attempts}
        prior_comparisons = comparisons_by_round.get(prior_round, [])
        prior_resolutions = resolutions_by_round.get(prior_round, [])
        primary = next(
            (
                attempt
                for attempt in prior_attempts
                if attempt["kind"] == "annotation"
            ),
            None,
        )
        adjudication = next(
            (
                attempt
                for attempt in prior_attempts
                if attempt["kind"] == "adjudication"
            ),
            None,
        )
        if (
            primary is None
            or not prior_kinds
            & {"blind-verification", "visible-verification"}
            or len(prior_comparisons) != 1
            or len(prior_resolutions) != 1
        ):
            raise ValueError(
                f"superseded round {prior_round} was not resolved before reopen"
            )
        comparison = prior_comparisons[0]
        resolution = prior_resolutions[0]
        if comparison["agreement"] is True:
            valid_resolution = (
                adjudication is None
                and resolution["attempt_id"] == primary["attempt_id"]
            )
        else:
            valid_resolution = (
                adjudication is not None
                and resolution["attempt_id"] == adjudication["attempt_id"]
            )
        if not valid_resolution:
            raise ValueError(
                f"superseded round {prior_round} resolution is inconsistent"
            )
    current = attempts_by_round.get(round_number, [])
    kinds = {attempt["kind"] for attempt in current}
    comparisons = comparisons_by_round.get(round_number, [])
    resolutions = resolutions_by_round.get(round_number, [])
    state = workflow["state"]
    canonical = workflow["canonical_attempt_id"]
    verification_kinds = {"blind-verification", "visible-verification"}
    if state == "unreviewed":
        if round_number != 1 or current or comparisons or resolutions or canonical:
            raise ValueError("unreviewed workflow history is inconsistent")
    elif state == "reopened":
        if current or comparisons or resolutions or canonical:
            raise ValueError("reopened workflow history is inconsistent")
    elif state in {
        "awaiting-blind-verification",
        "awaiting-visible-verification",
    }:
        if kinds != {"annotation"} or comparisons or resolutions or canonical:
            raise ValueError("awaiting-verification history is inconsistent")
        expected_blind = state == "awaiting-blind-verification"
        if workflow["blind_iaa_required"] is not expected_blind:
            raise ValueError("verification mode contradicts the blind IAA manifest")
    elif state == "needs-adjudication":
        if (
            "annotation" not in kinds
            or not kinds & verification_kinds
            or "adjudication" in kinds
            or len(comparisons) != 1
            or comparisons[0]["requires_adjudication"] is not True
            or resolutions
            or canonical
        ):
            raise ValueError("needs-adjudication history is inconsistent")
    elif state == "independently-verified":
        primary = next(
            (attempt for attempt in current if attempt["kind"] == "annotation"),
            None,
        )
        if (
            primary is None
            or not kinds & verification_kinds
            or "adjudication" in kinds
            or len(comparisons) != 1
            or comparisons[0]["agreement"] is not True
            or len(resolutions) != 1
            or canonical != primary["attempt_id"]
            or resolutions[0]["attempt_id"] != canonical
        ):
            raise ValueError("independently-verified history is inconsistent")
    elif state == "adjudicated":
        adjudication = next(
            (attempt for attempt in current if attempt["kind"] == "adjudication"),
            None,
        )
        if (
            adjudication is None
            or "annotation" not in kinds
            or not kinds & verification_kinds
            or len(comparisons) != 1
            or comparisons[0]["requires_adjudication"] is not True
            or len(resolutions) != 1
            or canonical != adjudication["attempt_id"]
            or resolutions[0]["attempt_id"] != canonical
        ):
            raise ValueError("adjudicated history is inconsistent")


class DatasetStoreV2:
    def __init__(
        self,
        dataset_root: Path,
        role: str,
        actor: str,
        *,
        allow_pristine_embedded_schema: bool = False,
    ):
        self.root = dataset_root.resolve()
        if role not in VALID_ROLES:
            raise ValueError(f"invalid workflow role: {role}")
        self.role = role
        self.actor = require_string(actor, "actor")
        self.manifest_path = self.root / "manifest.json"
        self.lock_path = self.root / ".annotation-v2-write.lock"
        self.write_lock = Lock()
        if not self.manifest_path.is_file():
            raise ValueError(f"missing dataset manifest: {self.manifest_path}")
        manifest_bytes = self.manifest_path.read_bytes()
        self.manifest = json.loads(manifest_bytes)
        self.manifest_file_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        if self.manifest.get("schema_version") != 2:
            raise ValueError("Film Room Vision v2 requires a schema_version 2 manifest")
        if self.manifest.get("production_cutover_eligible") is not False:
            raise ValueError("annotation dataset may not claim production cutover")
        for path_key, hash_key in (
            ("ontology_path", "ontology_sha256"),
            ("iaa_policy_path", "iaa_policy_sha256"),
        ):
            policy_path = self.root / require_string(
                self.manifest.get(path_key),
                f"manifest.{path_key}",
            )
            if not policy_path.is_file() or not within(self.root, policy_path):
                raise ValueError(f"manifest {path_key} escapes or is missing")
            if sha256_file(policy_path) != self.manifest.get(hash_key):
                raise ValueError(f"manifest {hash_key} does not match policy bytes")
        schema_path = (
            ROOT / "research" / "vision-dataset" / "annotation-v2.schema.json"
        )
        tracked_schema_matches = (
            self.manifest.get("annotation_schema_sha256")
            == sha256_file(schema_path)
        )
        self.uses_pristine_embedded_schema = False
        if not tracked_schema_matches:
            embedded_schema = self.root / "annotation-v2.schema.json"
            if (
                not allow_pristine_embedded_schema
                or not embedded_schema.is_file()
                or sha256_file(embedded_schema)
                != self.manifest.get("annotation_schema_sha256")
            ):
                raise ValueError(
                    "manifest annotation_schema_sha256 does not match tracked schema"
                )
            self.uses_pristine_embedded_schema = True
        self.authorization_path = self.root / require_string(
            self.manifest.get("authorization_path"),
            "manifest.authorization_path",
        )
        if not within(self.root, self.authorization_path):
            raise ValueError("authorization path escapes dataset root")
        self.authorization = validate_authorization(read_json(self.authorization_path))
        expected_hash = self.manifest.get("authorization_sha256")
        self.authorization_sha256 = sha256_file(self.authorization_path)
        if self.authorization_sha256 != expected_hash:
            raise ValueError("authorization hash does not match the private manifest")
        if self.authorization.get("dataset_id") != self.manifest.get("dataset_id"):
            raise ValueError("authorization dataset_id does not match the manifest")
        scopes = self.authorization.get("scopes", {})
        for scope in ("local_analysis", "human_annotation"):
            if scopes.get(scope) != "allowed":
                raise ValueError(f"authorization scope {scope} is not allowed")

        self.frames = {}
        for frame in self.manifest.get("frames", []):
            frame_id = require_string(frame.get("frame_id"), "frame_id")
            if not FRAME_ID_PATTERN.fullmatch(frame_id):
                raise ValueError(f"manifest frame_id is invalid: {frame_id}")
            if frame_id in self.frames:
                raise ValueError(f"duplicate manifest frame: {frame_id}")
            for path_key in ("image_path", "annotation_path"):
                path = self.root / require_string(frame.get(path_key), path_key)
                if not within(self.root, path):
                    raise ValueError(f"manifest {path_key} escapes dataset root")
            if frame.get("split") not in {"train", "validation", "test"}:
                raise ValueError(f"manifest split is invalid for {frame_id}")
            if frame.get("phase") not in {"apex", "play-end", "post", "uniform"}:
                raise ValueError(f"manifest phase is invalid for {frame_id}")
            for field in ("width", "height"):
                if not isinstance(frame.get(field), int) or frame[field] < 1:
                    raise ValueError(f"manifest {field} is invalid for {frame_id}")
            if not isinstance(frame.get("blind_iaa_required"), bool):
                raise ValueError(
                    f"manifest blind_iaa_required is invalid for {frame_id}"
                )
            require_hash = frame.get("frame_sha256")
            if (
                not isinstance(require_hash, str)
                or len(require_hash) != 64
                or any(character not in "0123456789abcdef" for character in require_hash)
            ):
                raise ValueError(f"manifest frame_sha256 is invalid for {frame_id}")
            self.frames[frame_id] = frame
        if self.uses_pristine_embedded_schema:
            for frame_id in self.frames:
                document = self.annotation(frame_id)
                if (
                    document["revision"] != 0
                    or document["workflow"]["state"] != "unreviewed"
                    or document["workflow"]["round"] != 1
                    or document["workflow"]["canonical_attempt_id"] is not None
                    or document["attempts"]
                    or document["comparisons"]
                    or document["resolutions"]
                    or document["audit"]
                ):
                    raise ValueError(
                        "embedded-schema compatibility requires a wholly "
                        "pristine unreviewed source pool"
                    )

    def refresh_authorization(self) -> None:
        current_hash = sha256_file(self.authorization_path)
        if current_hash != self.manifest.get("authorization_sha256"):
            raise ValueError("authorization changed or was revoked after server start")
        current = validate_authorization(read_json(self.authorization_path))
        if current != self.authorization:
            raise ValueError("authorization changed after server start")

    def frame(self, frame_id: str) -> dict:
        try:
            return self.frames[frame_id]
        except KeyError as error:
            raise KeyError(f"unknown frame: {frame_id}") from error

    def image_path(self, frame_id: str) -> Path:
        self.refresh_authorization()
        path = self.root / self.frame(frame_id)["image_path"]
        if not path.is_file() or not within(self.root, path):
            raise FileNotFoundError(frame_id)
        if sha256_file(path) != self.frame(frame_id)["frame_sha256"]:
            raise ValueError(f"frame bytes do not match the manifest: {frame_id}")
        return path

    def annotation_path(self, frame_id: str) -> Path:
        path = self.root / self.frame(frame_id)["annotation_path"]
        if not path.is_file() or not within(self.root, path):
            raise FileNotFoundError(frame_id)
        return path

    def annotation(self, frame_id: str) -> dict:
        self.refresh_authorization()
        frame = self.frame(frame_id)
        document = read_json(self.annotation_path(frame_id))
        return validate_annotation_document(
            document,
            self.manifest,
            frame,
            self.authorization,
            self.authorization_sha256,
        )

    def current_round_attempts(self, document: dict) -> list[dict]:
        round_number = document["workflow"]["round"]
        return [
            item for item in document["attempts"] if item["round"] == round_number
        ]

    def role_view(self, frame_id: str) -> dict:
        frame = self.frame(frame_id)
        document = self.annotation(frame_id)
        attempts = self.current_round_attempts(document)
        visible_attempts = attempts
        if document["workflow"]["state"] in RESOLVED_STATES:
            canonical_id = document["workflow"]["canonical_attempt_id"]
            if self.role != "adjudicate":
                visible_attempts = [
                    item for item in attempts if item["attempt_id"] == canonical_id
                ]
        elif self.role in {"blind-verify", "verify"}:
            visible_attempts = [
                item
                for item in attempts
                if item["actor"] == self.actor
                and item["kind"] == ROLE_KIND[self.role]
            ]
        elif self.role == "annotate":
            visible_attempts = [item for item in attempts if item["actor"] == self.actor]
        workflow_view = json.loads(json.dumps(document["workflow"]))
        if self.role == "annotate" and not attempts:
            workflow_view["blind_iaa_required"] = None
        return {
            "schema_version": 2,
            "document_revision": document["revision"],
            "frame": {
                "frame_id": frame["frame_id"],
                "split": frame["split"],
                "event_alias": frame["event_alias"],
                "clip_id": frame["clip_id"],
                "phase": frame["phase"],
                "time_s": frame["time_s"],
                "width": frame["width"],
                "height": frame["height"],
                "image_url": f"/api/frame/{frame_id}",
            },
            "role": self.role,
            "actor": self.actor,
            "workflow": workflow_view,
            "attempts": visible_attempts,
            "comparisons": (
                document["comparisons"] if self.role == "adjudicate" else []
            ),
            "authorization": {
                "authorization_id": self.authorization["authorization_id"],
                "scopes": self.authorization["scopes"],
            },
        }

    def dataset_payload(self) -> dict:
        rows = []
        counts = Counter()
        split_counts = Counter()
        for frame in self.manifest["frames"]:
            document = self.annotation(frame["frame_id"])
            state = document["workflow"]["state"]
            counts[state] += 1
            split_counts[frame["split"]] += 1
            eligible = state in SUBMITTABLE_STATES[self.role]
            rows.append(
                {
                    "frame_id": frame["frame_id"],
                    "split": frame["split"],
                    "event_alias": frame["event_alias"],
                    "clip_id": frame["clip_id"],
                    "phase": frame["phase"],
                    "time_s": frame["time_s"],
                    "width": frame["width"],
                    "height": frame["height"],
                    "state": state,
                    "eligible": eligible,
                    "blind_iaa_required": (
                        frame["blind_iaa_required"]
                        if self.role in {"blind-verify", "adjudicate"}
                        else False
                    ),
                    "image_url": f"/api/frame/{frame['frame_id']}",
                }
            )
        return {
            "dataset_id": self.manifest["dataset_id"],
            "production_cutover_eligible": False,
            "role": self.role,
            "actor": self.actor,
            "counts": dict(counts),
            "split_counts": dict(split_counts),
            "frames": rows,
        }

    def existing_round_actors(self, document: dict) -> set[str]:
        return {
            actor_identity(item["actor"])
            for item in self.current_round_attempts(document)
        }

    @contextmanager
    def write_transaction(self):
        with self.write_lock:
            with self.lock_path.open("a+", encoding="utf-8") as lock:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    @contextmanager
    def read_transaction(self):
        with self.lock_path.open("a+", encoding="utf-8") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_SH)
            try:
                self.refresh_authorization()
                if sha256_file(self.manifest_path) != self.manifest_file_sha256:
                    raise ValueError(
                        "private manifest changed after this snapshot was opened"
                    )
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def submit_attempt(self, frame_id: str, payload: object) -> dict:
        if self.uses_pristine_embedded_schema:
            raise ValueError(
                "pristine embedded-schema compatibility is read-only"
            )
        with self.write_transaction():
            return self._submit_attempt_unlocked(frame_id, payload)

    def _submit_attempt_unlocked(self, frame_id: str, payload: object) -> dict:
        payload = validate_exact_keys(
            payload,
            {"revision", "attempt"},
            "submission",
        )
        frame = self.frame(frame_id)
        annotation_path = self.annotation_path(frame_id)
        document = self.annotation(frame_id)
        if payload["revision"] != document["revision"]:
            raise ValueError("annotation revision is stale; reload before saving")
        state = document["workflow"]["state"]
        if state not in SUBMITTABLE_STATES[self.role]:
            raise ValueError(f"role {self.role} cannot submit from state {state}")
        prior_actors = self.existing_round_actors(document)
        if (
            self.role != "annotate"
            and actor_identity(self.actor) in prior_actors
        ):
            raise ValueError("review and adjudication actors must be distinct")
        attempt_payload = validate_attempt_payload(
            payload["attempt"],
            document["source"],
        )
        revision = document["revision"] + 1
        attempt = {
            "attempt_id": f"attempt-{uuid4().hex}",
            "kind": ROLE_KIND[self.role],
            "round": document["workflow"]["round"],
            "actor": self.actor,
            "submitted_at": now_iso(),
            **attempt_payload,
            "sealed": True,
        }
        document["attempts"].append(attempt)
        document["audit"].append(
            audit_event("attempt-submitted", self.actor, revision)
        )

        if self.role == "annotate":
            document["workflow"]["state"] = (
                "awaiting-blind-verification"
                if frame["blind_iaa_required"]
                else "awaiting-visible-verification"
            )
        elif self.role in {"blind-verify", "verify"}:
            attempts = self.current_round_attempts(document)
            primary = next(item for item in attempts if item["kind"] == "annotation")
            comparison = compare_attempts(primary, attempt, document["source"])
            document["comparisons"].append(comparison)
            document["audit"].append(
                audit_event("comparison-computed", "system-comparison", revision)
            )
            if comparison["agreement"]:
                document["workflow"]["state"] = "independently-verified"
                document["workflow"]["canonical_attempt_id"] = primary["attempt_id"]
                document["resolutions"].append(
                    {
                        "attempt_id": primary["attempt_id"],
                        "resolved_at": now_iso(),
                        "resolved_by": "system-comparison",
                        "reason": "attempts met frozen per-frame agreement policy",
                        "round": document["workflow"]["round"],
                    }
                )
            else:
                document["workflow"]["state"] = "needs-adjudication"
        else:
            document["workflow"]["state"] = "adjudicated"
            document["workflow"]["canonical_attempt_id"] = attempt["attempt_id"]
            document["resolutions"].append(
                {
                    "attempt_id": attempt["attempt_id"],
                    "resolved_at": now_iso(),
                    "resolved_by": self.actor,
                    "reason": (
                        "separate adjudication attempt sealed for this "
                        "disagreement"
                    ),
                    "round": document["workflow"]["round"],
                }
            )
            document["audit"].append(
                audit_event("resolution-submitted", self.actor, revision)
            )

        document["revision"] = revision
        atomic_json(annotation_path, document)
        return self.role_view(frame_id)

    def reopen(self, frame_id: str, payload: object) -> dict:
        if self.uses_pristine_embedded_schema:
            raise ValueError(
                "pristine embedded-schema compatibility is read-only"
            )
        with self.write_transaction():
            return self._reopen_unlocked(frame_id, payload)

    def _reopen_unlocked(self, frame_id: str, payload: object) -> dict:
        if self.role != "adjudicate":
            raise ValueError("only the adjudication role may reopen a frame")
        payload = validate_exact_keys(payload, {"revision", "reason"}, "reopen")
        reason = require_string(payload["reason"], "reopen.reason")
        document = self.annotation(frame_id)
        if payload["revision"] != document["revision"]:
            raise ValueError("annotation revision is stale; reload before reopening")
        if document["workflow"]["state"] not in {
            "independently-verified",
            "adjudicated",
        }:
            raise ValueError("only a resolved frame may be reopened")
        revision = document["revision"] + 1
        document["workflow"]["state"] = "reopened"
        document["workflow"]["round"] += 1
        document["workflow"]["canonical_attempt_id"] = None
        document["revision"] = revision
        document["audit"].append(
            audit_event("reopened", self.actor, revision, reason)
        )
        atomic_json(self.annotation_path(frame_id), document)
        return self.role_view(frame_id)


class AnnotationV2Handler(BaseHTTPRequestHandler):
    server_version = "FilmRoomVisionLabV2/1"

    @property
    def store(self) -> DatasetStoreV2:
        return self.server.store  # type: ignore[attr-defined]

    @property
    def trusted_origin(self) -> str | None:
        return getattr(self.server, "trusted_origin", None)

    def log_message(self, format: str, *args) -> None:
        print(f"[vision-lab-v2] {self.address_string()} {format % args}", flush=True)

    def send_security_headers(self) -> None:
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; base-uri 'none'; "
            "frame-ancestors 'none'",
        )

    def send_json(self, document: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = (json.dumps(document, indent=2) + "\n").encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path, content_type: str | None = None) -> None:
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header(
            "Content-Type",
            content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def send_problem(self, status: HTTPStatus, message: str) -> None:
        self.send_json({"error": message}, status)

    def require_local_request(self, mutation: bool = False) -> bool:
        host = self.headers.get("Host", "")
        parsed_host = urlparse(f"//{host}")
        loopback = parsed_host.hostname in LOOPBACK_HOSTS
        trusted_host = (
            urlparse(self.trusted_origin).netloc
            if self.trusted_origin is not None
            else None
        )
        trusted = trusted_host is not None and host.casefold() == trusted_host
        if not loopback and not trusted:
            self.send_problem(
                HTTPStatus.MISDIRECTED_REQUEST,
                "loopback or exact trusted Host required",
            )
            return False
        if mutation:
            origin = self.headers.get("Origin")
            if loopback and not same_loopback_origin(host, origin):
                self.send_problem(
                    HTTPStatus.FORBIDDEN,
                    "exact same-origin Origin required",
                )
                return False
            if trusted and origin != self.trusted_origin:
                self.send_problem(
                    HTTPStatus.FORBIDDEN,
                    "exact trusted HTTPS Origin required",
                )
                return False
        return True

    def do_GET(self) -> None:
        if not self.require_local_request():
            return
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/dataset":
                with self.store.read_transaction():
                    self.send_json(self.store.dataset_payload())
                return
            if parsed.path.startswith("/api/frame/"):
                frame_id = parsed.path.removeprefix("/api/frame/")
                with self.store.read_transaction():
                    self.send_file(self.store.image_path(frame_id), "image/jpeg")
                return
            if parsed.path.startswith("/api/annotation/"):
                frame_id = parsed.path.removeprefix("/api/annotation/")
                with self.store.read_transaction():
                    self.send_json(self.store.role_view(frame_id))
                return
            if parsed.path in {"/", "/index.html"}:
                self.send_file(STATIC_ROOT / "index.html", "text/html; charset=utf-8")
                return
            relative = posixpath.normpath(parsed.path.lstrip("/"))
            static_path = STATIC_ROOT / relative
            if not within(STATIC_ROOT, static_path) or not static_path.is_file():
                raise FileNotFoundError(parsed.path)
            self.send_file(static_path)
        except (KeyError, FileNotFoundError) as error:
            self.send_problem(HTTPStatus.NOT_FOUND, str(error))
        except ValueError as error:
            self.send_problem(HTTPStatus.BAD_REQUEST, str(error))

    def read_json_body(self) -> object:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY_BYTES:
            raise ValueError("request body size is invalid")
        return json.loads(self.rfile.read(length))

    def do_PUT(self) -> None:
        if not self.require_local_request(mutation=True):
            return
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/attempt/"):
            self.send_problem(HTTPStatus.NOT_FOUND, "unknown endpoint")
            return
        frame_id = parsed.path.removeprefix("/api/attempt/")
        try:
            self.send_json(self.store.submit_attempt(frame_id, self.read_json_body()))
        except KeyError as error:
            self.send_problem(HTTPStatus.NOT_FOUND, str(error))
        except (ValueError, json.JSONDecodeError) as error:
            self.send_problem(HTTPStatus.BAD_REQUEST, str(error))

    def do_POST(self) -> None:
        if not self.require_local_request(mutation=True):
            return
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/reopen/"):
            self.send_problem(HTTPStatus.NOT_FOUND, "unknown endpoint")
            return
        frame_id = parsed.path.removeprefix("/api/reopen/")
        try:
            self.send_json(self.store.reopen(frame_id, self.read_json_body()))
        except KeyError as error:
            self.send_problem(HTTPStatus.NOT_FOUND, str(error))
        except (ValueError, json.JSONDecodeError) as error:
            self.send_problem(HTTPStatus.BAD_REQUEST, str(error))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--role", choices=sorted(VALID_ROLES), required=True)
    parser.add_argument("--actor", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument(
        "--trusted-origin",
        help="one exact HTTPS tunnel origin authorized to reach the loopback service",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.host not in LOOPBACK_HOSTS:
        raise SystemExit("Film Room Vision Lab v2 may bind only to loopback")
    store = DatasetStoreV2(args.dataset_root, args.role, args.actor)
    server = ThreadingHTTPServer((args.host, args.port), AnnotationV2Handler)
    server.store = store  # type: ignore[attr-defined]
    try:
        server.trusted_origin = authorized_trusted_origin(  # type: ignore[attr-defined]
            store,
            args.trusted_origin,
        )
    except ValueError as error:
        server.server_close()
        raise SystemExit(str(error)) from error
    host, port = server.server_address[:2]
    remote = (
        f"; trusted origin {server.trusted_origin}"
        if server.trusted_origin is not None  # type: ignore[attr-defined]
        else ""
    )
    print(
        f"Film Room Vision Lab v2: http://{host}:{port}/ "
        f"({args.role} as {store.actor}; {len(store.frames)} frames{remote})",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
