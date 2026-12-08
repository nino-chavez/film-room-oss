#!/usr/bin/env python3
"""Static guardrails for the clean Film Room Vision migration boundary."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DECISION = (
    ROOT
    / "docs/provenance/archive/vision-program-2026-07-25/decisions"
    / "0042-film-room-vision-engine.md"
)
PROBE = ROOT / "pipeline/vision/film_room_vision.m"
SHADOW = ROOT / "pipeline/vision/shadow_probe.py"
PILOT = ROOT / "research/vision-dataset/pilot-v1.json"
SCHEMA = ROOT / "research/vision-dataset/annotation.schema.json"
PREPARE = ROOT / "pipeline/vision/prepare_annotation_pilot.py"
ANNOTATION_SERVER = ROOT / "pipeline/vision/annotation_server.py"
VERIFY_DATASET = ROOT / "pipeline/vision/verify_annotation_dataset.py"
EXPORT_DATASET = ROOT / "pipeline/vision/export_training_dataset.py"
EVALUATE_DETECTOR = ROOT / "pipeline/vision/evaluate_detector.py"
BAKEOFF = ROOT / "research/vision-models/bakeoff-v1.json"


def main() -> None:
    decision = DECISION.read_text(encoding="utf-8")
    probe = PROBE.read_text(encoding="utf-8")
    shadow = SHADOW.read_text(encoding="utf-8")
    pilot = PILOT.read_text(encoding="utf-8")
    schema = SCHEMA.read_text(encoding="utf-8")
    prepare = PREPARE.read_text(encoding="utf-8")
    annotation_server = ANNOTATION_SERVER.read_text(encoding="utf-8")
    verify_dataset = VERIFY_DATASET.read_text(encoding="utf-8")
    export_dataset = EXPORT_DATASET.read_text(encoding="utf-8")
    evaluate_detector = EVALUATE_DETECTOR.read_text(encoding="utf-8")
    bakeoff = BAKEOFF.read_text(encoding="utf-8")

    for requirement in (
        "Film Room-owned annotations",
        "Film Room-owned trained weights",
        "must not copy or convert",
        "event-separated",
        "human verification step",
        "Cutover is prohibited",
        "Removing it earlier would turn Analyze into a broken",
    ):
        assert requirement in decision, f"migration decision lost: {requirement}"

    for contract in (
        '"schema_version"',
        '"film-room-vision"',
        '"VNDetectHumanRectanglesRequest"',
        '"VNDetectHumanBodyPoseRequest"',
        '"unimplemented"',
        "top-left origin",
    ):
        assert contract in probe, f"native prototype lost: {contract}"

    for prohibited in ("import Ultralytics", "import torch", "yolo11n.pt"):
        assert prohibited not in probe, f"native prototype crossed clean boundary: {prohibited}"

    for boundary in (
        "legacy_mean_persons_per_frame",
        '"evidence_kind": "synthetic-shadow-probe"',
        '"cutover_eligible": False',
        '"volleyball_provider": "unimplemented"',
    ):
        assert boundary in shadow, f"shadow evidence lost boundary: {boundary}"

    for dataset_boundary in (
        '"target_frames": 432',
        '"target_frames": 216',
        '"normal_approximation_positive_examples": 139',
        '"production_cutover_eligible": false',
        '"test_labels_hidden_during_model_iteration": true',
    ):
        assert dataset_boundary in pilot, f"dataset plan lost boundary: {dataset_boundary}"

    for annotation_boundary in (
        '"person"',
        '"volleyball"',
        '"machine-suggestion"',
        '"small_background_people_checked"',
        '"ball_lookalikes_checked"',
    ):
        assert annotation_boundary in schema, (
            f"annotation schema lost boundary: {annotation_boundary}"
        )

    for preparation_boundary in (
        "coverage-stratification-only",
        '"never_ground_truth": True',
        "one source event cannot cross dataset splits",
        "output root is not empty",
        '"check-ignore"',
    ):
        assert preparation_boundary in prepare, (
            f"dataset preparation lost boundary: {preparation_boundary}"
        )

    for server_boundary in (
        "LOOPBACK_HOSTS",
        "independent verifier must differ from the annotator",
        "unreviewed machine suggestions cannot be saved as labels",
        "annotation revision is stale",
        "loopback Host required",
        "exact same-origin Origin required",
        "verified annotations are read-only",
        "self.write_lock",
        "fcntl.LOCK_EX",
        "Content-Security-Policy",
        "bbox extends beyond",
        "manifest identity",
        "atomic_json",
    ):
        assert server_boundary in annotation_server, (
            f"annotation server lost boundary: {server_boundary}"
        )

    prototype = (
        ROOT / "research/vision-annotation-prototype/prototype.js"
    ).read_text(encoding="utf-8")
    for ui_boundary in (
        "desiredStatuses.includes(frame.status)",
        "Math.floor(value / 60)",
        "min-width: 1051px",
        "independently verified",
        "QUEUE_PAGE_SIZE = 60",
    ):
        assert ui_boundary in prototype, (
            f"annotation UI lost workflow boundary: {ui_boundary}"
        )

    for integrity_boundary in (
        "independent verifier provenance is invalid",
        "duplicate frame bytes cross event/split boundary",
        '"production_cutover_eligible": False',
        "evaluation_instance_gate",
    ):
        assert integrity_boundary in verify_dataset, (
            f"dataset verifier lost boundary: {integrity_boundary}"
        )

    for export_boundary in (
        'TRAINING_SPLITS = ("train", "validation")',
        "test_split_included",
        "ultralytics_labels_included",
        "not independently verified",
        "pixel centers from top-left image origin",
    ):
        assert export_boundary in export_dataset, (
            f"training export lost boundary: {export_boundary}"
        )

    for bakeoff_boundary in (
        '"historical_ultralytics_labels_allowed": false',
        '"test_labels_available_to_training": false',
        '"create-ml-object-detector"',
        '"d-fine-n"',
        '"yolox-tiny"',
        '"threshold_status": "open',
        "Do not select on test results",
    ):
        assert bakeoff_boundary in bakeoff, (
            f"bakeoff plan lost boundary: {bakeoff_boundary}"
        )

    for evaluator_boundary in (
        "synthetic-model-evaluation-on-human-verified-labels",
        "not independently verified",
        "recall_by_size",
        "volleyball_false_positives_on_no_ball_frames",
        '"model_selected": False',
        '"production_cutover_eligible": False',
    ):
        assert evaluator_boundary in evaluate_detector, (
            f"detector evaluator lost boundary: {evaluator_boundary}"
        )

    print("Film Room Vision clean migration boundary: PASS")


if __name__ == "__main__":
    main()
