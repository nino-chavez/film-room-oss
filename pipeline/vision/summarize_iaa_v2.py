#!/usr/bin/env python3
"""Compute the frozen Film Room Vision v2 blind-IAA policy.

This produces a metric receipt. It deliberately cannot attest that the actor
names in the annotation documents identify independent humans.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

from annotation_server import atomic_json
from annotation_server_v2 import (
    DatasetStoreV2,
    compare_attempts,
    dataset_definition_sha256,
    sha256_file,
)
from prepare_annotation_pilot import require_ignored_output
from prepare_annotation_pilot_v2 import IAA_PATH


def ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def gwet_ac1(pairs: list[tuple[str, str]]) -> float:
    if not pairs:
        return 0.0
    observed = ratio(sum(left == right for left, right in pairs), len(pairs))
    categories = sorted({value for pair in pairs for value in pair})
    if len(categories) <= 1:
        return 1.0
    proportions = {}
    observations = 2 * len(pairs)
    for category in categories:
        proportions[category] = sum(
            value == category for pair in pairs for value in pair
        ) / observations
    chance = sum(
        proportion * (1 - proportion) for proportion in proportions.values()
    ) / (len(categories) - 1)
    if chance == 1:
        return 1.0 if observed == 1 else 0.0
    return (observed - chance) / (1 - chance)


def metric(value: float, gate: float) -> dict:
    return {
        "value": round(value, 6),
        "gate": gate,
        "passed": value >= gate,
    }


def attempt_pair(document: dict) -> tuple[dict, dict]:
    round_number = document["workflow"]["round"]
    attempts = [
        item for item in document["attempts"] if item["round"] == round_number
    ]
    primary = next(
        (item for item in attempts if item["kind"] == "annotation"),
        None,
    )
    verifier = next(
        (
            item
            for item in attempts
            if item["kind"] in {"blind-verification", "visible-verification"}
        ),
        None,
    )
    if not primary or not verifier or verifier["kind"] != "blind-verification":
        raise ValueError(
            f"{document['frame_id']} lacks a sealed blind same-round attempt pair"
        )
    return primary, verifier


def summarize(dataset_root: Path, policy_path: Path) -> dict:
    store = DatasetStoreV2(dataset_root, "adjudicate", "iaa-metric-compiler-v2")
    with store.read_transaction():
        return _summarize_locked(store, policy_path)


def _summarize_locked(store: DatasetStoreV2, policy_path: Path) -> dict:
    policy_path = policy_path.resolve()
    if policy_path != IAA_PATH.resolve():
        raise ValueError("IAA metrics require the tracked frozen v2 policy")
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    if policy.get("policy_id") != "frv-iaa/2":
        raise ValueError("IAA policy_id must be frv-iaa/2")
    gates = policy["provisional_agreement_gates"]
    included_splits = policy["blind_subset"].get("included_splits")
    if included_splits != ["train", "validation"]:
        raise ValueError(
            "pre-selection IAA must include only train and validation"
        )
    blind_frames = [
        frame
        for frame in store.manifest["frames"]
        if frame["blind_iaa_required"]
        and frame["split"] in included_splits
    ]
    target = policy["blind_subset"]["target_frames"]
    if len(blind_frames) != target:
        raise ValueError(
            f"blind IAA frame count must be exactly {target}; got {len(blind_frames)}"
        )

    phase_counts = Counter()
    split_counts = Counter()
    split_phase_counts = Counter()
    scene_pairs: list[tuple[str, str]] = []
    ball_pairs: list[tuple[str, str]] = []
    context_pairs: list[tuple[str, str]] = []
    ignore_agreements: list[bool] = []
    pose_evaluable_pairs: list[tuple[str, str]] = []
    wrist_pairs: list[tuple[str, str]] = []
    object_counts = {
        "person": Counter(),
        "volleyball": Counter(),
    }
    matched_ious = {"person": [], "volleyball": []}
    annotation_hashes = {}
    attempt_ids = []

    for frame in blind_frames:
        document = store.annotation(frame["frame_id"])
        primary, verifier = attempt_pair(document)
        comparison = compare_attempts(primary, verifier, document["source"])
        phase_counts[frame["phase"]] += 1
        split_counts[frame["split"]] += 1
        split_phase_counts[(frame["split"], frame["phase"])] += 1
        scene_pairs.append((primary["scene_state"], verifier["scene_state"]))
        ball_pairs.append((primary["ball_state"], verifier["ball_state"]))
        attempt_ids.extend((primary["attempt_id"], verifier["attempt_id"]))
        annotation_hashes[frame["frame_id"]] = sha256_file(
            store.annotation_path(frame["frame_id"])
        )

        by_id = {
            "left": {item["id"]: item for item in primary["objects"]},
            "right": {item["id"]: item for item in verifier["objects"]},
        }
        for label in object_counts:
            pairs = [
                pair
                for pair in comparison["details"]["object_pairs"]
                if pair["label"] == label
            ]
            left_total = sum(item["label"] == label for item in primary["objects"])
            right_total = sum(item["label"] == label for item in verifier["objects"])
            object_counts[label]["tp"] += len(pairs)
            object_counts[label]["fp"] += right_total - len(pairs)
            object_counts[label]["fn"] += left_total - len(pairs)
            matched_ious[label].extend(pair["iou"] for pair in pairs)
            if label == "person":
                for pair in pairs:
                    left = by_id["left"][pair["left_id"]]["person_context"]
                    right = by_id["right"][pair["right_id"]]["person_context"]
                    context_pairs.append((left, right))

        ignore_agreements.append(
            comparison["details"]["ignore_regions_equal"]
        )
        if (
            primary["scene_state"] == "post-play"
            and verifier["scene_state"] == "post-play"
        ):
            for pair in comparison["details"]["raised_wrist_pairs"]:
                left_evaluable = pair["left_state"] != "not-assessable"
                right_evaluable = pair["right_state"] != "not-assessable"
                pose_evaluable_pairs.append(
                    (
                        "evaluable" if left_evaluable else "not-assessable",
                        "evaluable" if right_evaluable else "not-assessable",
                    )
                )
                if left_evaluable and right_evaluable:
                    wrist_pairs.append(
                        (pair["left_state"], pair["right_state"])
                    )

    expected_per_split = policy["blind_subset"]["frames_per_split"]
    expected_per_phase_split = policy["blind_subset"]["frames_per_phase_per_split"]
    for split in included_splits:
        if split_counts[split] != expected_per_split:
            raise ValueError(
                f"blind IAA split {split} must contain {expected_per_split} frames"
            )
        for phase in ("apex", "play-end", "post"):
            if split_phase_counts[(split, phase)] != expected_per_phase_split:
                raise ValueError(
                    f"blind IAA {split}/{phase} must contain "
                    f"{expected_per_phase_split} frames"
                )

    ball_raw = ratio(
        sum(left == right for left, right in ball_pairs),
        len(ball_pairs),
    )
    metrics = {
        "scene_state_raw_agreement": metric(
            ratio(
                sum(left == right for left, right in scene_pairs),
                len(scene_pairs),
            ),
            gates["scene_state_raw_agreement"],
        ),
        "ball_state_raw_agreement": metric(
            ball_raw,
            gates["ball_state_raw_agreement"],
        ),
        "ball_state_gwet_ac1": metric(
            gwet_ac1(ball_pairs),
            gates["ball_state_gwet_ac1"],
        ),
        "person_context_gwet_ac1": metric(
            gwet_ac1(context_pairs),
            gates["person_context_gwet_ac1"],
        ),
        "ignore_region_raw_agreement": metric(
            ratio(
                sum(ignore_agreements),
                len(ignore_agreements),
            ),
            gates["ignore_region_raw_agreement"],
        ),
        "pose_evaluable_gwet_ac1": metric(
            gwet_ac1(pose_evaluable_pairs),
            gates["pose_evaluable_gwet_ac1"],
        ),
        "joint_pose_evaluable_coverage": metric(
            ratio(len(wrist_pairs), len(pose_evaluable_pairs)),
            gates["joint_pose_evaluable_coverage"],
        ),
        "raised_wrist_signal_agreement": metric(
            ratio(
                sum(left == right for left, right in wrist_pairs),
                len(wrist_pairs),
            ),
            gates["raised_wrist_signal_agreement"],
        ),
    }
    for label in ("person", "volleyball"):
        counts = object_counts[label]
        precision = ratio(counts["tp"], counts["tp"] + counts["fp"])
        recall = ratio(counts["tp"], counts["tp"] + counts["fn"])
        f1 = ratio(2 * precision * recall, precision + recall)
        metrics[f"{label}_box_f1"] = metric(
            f1,
            gates[f"{label}_box_f1"],
        )
        median = (
            statistics.median(matched_ious[label])
            if matched_ious[label]
            else 0.0
        )
        metrics[f"{label}_median_matched_iou"] = metric(
            median,
            gates[f"{label}_median_matched_iou"],
        )

    annotation_snapshot = hashlib.sha256(
        json.dumps(annotation_hashes, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    metric_gate_passed = all(item["passed"] for item in metrics.values())
    return {
        "schema_version": 1,
        "evidence_kind": "computed-blind-iaa-metrics-not-human-identity-proof",
        "dataset_id": store.manifest["dataset_id"],
        "dataset_manifest_sha256": sha256_file(store.manifest_path),
        "dataset_definition_sha256": dataset_definition_sha256(store.manifest),
        "policy_id": policy["policy_id"],
        "policy_sha256": sha256_file(policy_path),
        "annotation_snapshot_sha256": annotation_snapshot,
        "annotation_sha256_by_frame": dict(sorted(annotation_hashes.items())),
        "attempt_ids_sha256": hashlib.sha256(
            "\n".join(sorted(attempt_ids)).encode()
        ).hexdigest(),
        "frame_count": len(blind_frames),
        "split_counts": dict(sorted(split_counts.items())),
        "phase_counts": dict(sorted(phase_counts.items())),
        "split_phase_counts": {
            f"{split}/{phase}": split_phase_counts[(split, phase)]
            for split in included_splits
            for phase in ("apex", "play-end", "post")
        },
        "metric_sample_counts": {
            "scene_state_pairs": len(scene_pairs),
            "ball_state_pairs": len(ball_pairs),
            "person_context_pairs": len(context_pairs),
            "ignore_region_pairs": len(ignore_agreements),
            "post_person_pose_pairs": len(pose_evaluable_pairs),
            "jointly_evaluable_wrist_pairs": len(wrist_pairs),
        },
        "metrics": metrics,
        "metric_gate_passed": metric_gate_passed,
        "human_independence_attested": False,
        "human_independence_attested_by": None,
        "training_gate_passed": False,
        "production_cutover_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require_ignored_output(args.out)
    receipt = summarize(args.dataset_root, args.policy)
    atomic_json(args.out, receipt, overwrite=False)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
