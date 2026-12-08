#!/usr/bin/env python3
"""Static cross-file guardrails for the v2 evidence workflow."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def main() -> None:
    archive = "docs/provenance/archive/vision-program-2026-07-25/decisions"
    decision = text(f"{archive}/0044-film-room-vision-annotation-v2.md")
    calibration_hardening_decision = text(
        f"{archive}/0062-synthetic-calibration-policy-hardening.md"
    )
    model_arm_decision = text(
        f"{archive}/0045-local-detector-model-arm.md"
    )
    checkpoint_decision = text(
        f"{archive}/0046-checkpoint-provenance-inspection.md"
    )
    trainer_preflight_decision = text(
        f"{archive}/0047-detector-trainer-preflight.md"
    )
    dfine_smoke_decision = text(
        f"{archive}/0048-dfine-synthetic-cpu-smoke.md"
    )
    dfine_coreml_decision = text(
        f"{archive}/0049-dfine-direct-coreml-compatibility.md"
    )
    yolox_coreml_decision = text(
        f"{archive}/0050-yolox-tiny-coreml-feasibility.md"
    )
    pretraining_freeze_decision = text(
        "decisions/0056-yolox-tiny-pretraining-freeze.md"
    )
    server = text("pipeline/vision/annotation_server_v2.py")
    preparer = text("pipeline/vision/prepare_annotation_pilot_v2.py")
    exporter = text("pipeline/vision/export_training_dataset_v2.py")
    evaluator = text("pipeline/vision/evaluate_detector_v2.py")
    iaa = text("pipeline/vision/summarize_iaa_v2.py")
    calibration = text("pipeline/vision/prepare_calibration_v2.py")
    calibration_summary = text("pipeline/vision/summarize_calibration_v2.py")
    density = text("pipeline/vision/summarize_ball_density_v2.py")
    detector_arm = text("pipeline/vision/prepare_detector_arm_v2.py")
    checkpoint_verifier = text(
        "pipeline/vision/verify_checkpoint_assets_v2.py"
    )
    trainer_source_verifier = text(
        "pipeline/vision/verify_trainer_sources_v2.py"
    )
    dfine_smoke = text("pipeline/vision/smoke_dfine_n_v2.py")
    dfine_coreml_probe = text(
        "pipeline/vision/probe_dfine_n_coreml_v2.py"
    )
    yolox_coreml_probe = text(
        "pipeline/vision/probe_yolox_tiny_coreml_v2.py"
    )
    pretraining_freezer = text(
        "pipeline/vision/freeze_yolox_training_run_v2.py"
    )
    pretraining_freeze_test = text(
        "tests/test_vision_yolox_pretraining_freeze_v2.py"
    )
    locked_readiness = text(
        "pipeline/vision/summarize_locked_test_readiness_v2.py"
    )
    controls = text("pipeline/vision/append_uniform_controls_v2.py")
    runner = text("scripts/vision-v2-check.sh")
    gate_coverage = text("tests/test_gate_coverage.py")
    ui = text("research/vision-annotation-v2/lab.js")
    markup = text("research/vision-annotation-v2/index.html")
    styles = text("research/vision-annotation-v2/lab.css")
    schema = json.loads(text("research/vision-dataset/annotation-v2.schema.json"))
    iaa_policy = json.loads(text("research/vision-dataset/iaa-v2.json"))
    authorization = json.loads(
        text("research/vision-dataset/authorization.schema.json")
    )
    bakeoff = json.loads(text("research/vision-models/bakeoff-v2.json"))
    candidate_sources_text = text(
        "research/vision-models/candidate-sources-v2.json"
    )
    candidate_sources = json.loads(candidate_sources_text)
    checkpoint_assets_text = text(
        "research/vision-models/checkpoint-assets-v2.json"
    )
    checkpoint_assets = json.loads(checkpoint_assets_text)
    trainer_preflight_text = text(
        "research/vision-models/trainer-preflight-v2.json"
    )
    trainer_preflight = json.loads(trainer_preflight_text)
    yolox_mechanism_index_text = text(
        "research/vision-models/yolox-training-mechanism-index-v2.json"
    )
    yolox_mechanism_index = json.loads(yolox_mechanism_index_text)
    pretraining_policy_text = text(
        "research/vision-models/yolox-pretraining-freeze-v2.json"
    )
    pretraining_policy = json.loads(pretraining_policy_text)
    yolox_training_input_text = text(
        "research/vision-models/environments/yolox-training.in"
    )
    yolox_training_lock_text = text(
        "research/vision-models/environments/yolox-training.lock"
    )
    dfine_source_provenance_text = text(
        "research/vision-models/dfine-source-provenance-v2.json"
    )
    dfine_source_provenance = json.loads(dfine_source_provenance_text)
    dfine_smoke_receipt_text = text(
        "research/vision-models/dfine-synthetic-smoke-v2.json"
    )
    dfine_smoke_receipt = json.loads(dfine_smoke_receipt_text)
    dfine_coreml_receipt_text = text(
        "research/vision-models/dfine-coreml-compatibility-v2.json"
    )
    dfine_coreml_receipt = json.loads(dfine_coreml_receipt_text)
    yolox_source_provenance_text = text(
        "research/vision-models/yolox-source-provenance-v2.json"
    )
    yolox_source_provenance = json.loads(yolox_source_provenance_text)
    yolox_coreml_receipt_text = text(
        "research/vision-models/yolox-coreml-feasibility-v2.json"
    )
    yolox_coreml_receipt = json.loads(yolox_coreml_receipt_text)
    score_policy = json.loads(
        text("research/vision-models/score-policy-v2.json")
    )

    for boundary in (
        "No agent may infer or grant the operator's rights",
        "No agent-generated",
        "count as a human attempt",
        "The independence-based `n=139` number is retired",
        "best legally deployable pipeline",
        "Evaluation defaults to validation",
    ):
        assert boundary in decision, f"Decision 0044 lost: {boundary}"

    for boundary in (
        "synthetic agent evidence",
        "27 of 30",
        "third-party",
        "observed scene",
        "non-game-volleyball",
        "frame-unreviewable",
        "real, distinct people",
        "compatibility view",
    ):
        assert boundary in calibration_hardening_decision, (
            f"Decision 0062 lost: {boundary}"
        )

    for boundary in (
        "blind-verify",
        "self.write_lock",
        "fcntl.LOCK_EX",
        "validate_annotation_document",
        "fresh attestation",
        "review and adjudication actors must be distinct",
        "exact same-origin Origin required",
        "exact trusted HTTPS Origin required",
        "third_party_transfer",
        "--trusted-origin",
        "dataset authorization has expired",
        "frame bytes do not match the manifest",
        'if self.role in {"blind-verify", "adjudicate"}',
    ):
        assert boundary in server, f"v2 server lost: {boundary}"

    for boundary in (
        "require_ignored_output",
        "comparator_labels_imported",
        '"campaign_ready": False',
        '"uniform_control_complete": False',
        "pristine_v1_annotation_snapshot_sha256",
        "source annotation is not a pristine v1 stub",
        "authorization scope",
    ):
        assert boundary in preparer, f"v2 preparation lost: {boundary}"

    for boundary in (
        "model_training",
        "campaign_ready",
        "calibration_complete",
        "computed_metrics_receipt_sha256",
        "calibration_receipt_sha256",
        "ball_density_receipt_sha256",
        "test_split_included",
        "resolution_ledger_sha256",
        "require_ignored_output",
    ):
        assert boundary in exporter, f"v2 export lost: {boundary}"

    for boundary in (
        'split: str = "validation"',
        "prediction frame set must exactly match",
        "validation_test_evaluation",
        "locked test already opened",
        "cluster_bootstrap",
        "selected_operating_point",
        "selection_slot",
        "annotation_snapshot_sha256",
        "dataset_definition_sha256",
        "score_policy_sha256",
        "state\": \"reserved",
        "state\"] = \"completed",
        "state\"] = \"publishing",
        "expected_report_sha256",
        "failed-after-open",
        "recover_published_locked_test_use",
        "exact_ap50",
        "production_cutover_eligible",
    ):
        assert boundary in evaluator, f"v2 evaluation lost: {boundary}"

    for boundary in (
        "Browse and triage only at this width",
        "Fresh checks for this attempt",
        "Seal attempt",
        "Observed scene",
        "Frame fully obstructed / unreviewable",
        "1:1",
        "Three steps per frame",
        "inspector-scroll",
        "completion-dock",
        "I completed all five checks",
    ):
        assert boundary in markup, f"v2 interface lost: {boundary}"
    for boundary in (
        "event.metaKey || event.ctrlKey",
        "Prior labels, counts, notes, and checks are hidden",
        "beforeunload",
        "clickAnchor",
        "HAS_POINTER_EVENTS",
        "window.confirm",
        "checked_small_background_people",
        "if (view.role === 'verify') return emptyDraft()",
        "seedAdjudication",
        "addCenteredMark",
        "placePointCenter",
        "configureAdjudicationWorkbench",
        "renderZoom",
        "revealSelectedMark",
        "previousFrameInspector",
        "completeAllChecks",
        "personNeedsPose",
        "frame-unreviewable",
    ):
        assert boundary in ui, f"v2 interaction lost: {boundary}"
    assert "[hidden] { display: none !important; }" in styles
    assert "@media (max-width: 599px)" in styles
    assert "pointer-events: none" in styles

    assert schema["required"] == [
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
    ]
    assert schema["properties"]["schema_version"]["const"] == 2
    assert "scene_state" in schema["$defs"]["attempt"]["required"]
    assert "non-game-volleyball" in (
        schema["$defs"]["non_target"]["properties"]["subtype"]["enum"]
    )
    assert "frame-unreviewable" in (
        schema["$defs"]["ignore_region"]["properties"]["reason"]["enum"]
    )
    assert iaa_policy["matching"]["non_target_iou"] == 0.5
    assert iaa_policy["matching"]["ignore_region_iou"] == 0.5
    assert (
        iaa_policy["provisional_agreement_gates"][
            "scene_state_raw_agreement"
        ]
        == 0.95
    )
    assert set(authorization["properties"]["scopes"]["required"]) == {
        "local_analysis",
        "human_annotation",
        "model_training",
        "validation_test_evaluation",
        "third_party_transfer",
        "derived_weight_distribution",
    }
    assert bakeoff["shared_inputs"]["independent_runs_per_candidate"] == 5
    assert bakeoff["candidate_eligibility"]["eligible_candidate_count"] == 0
    assert "generated-fixture CPU/MPS training" in (
        bakeoff["candidate_eligibility"]["current_state"]
    )
    assert "trainer remains CUDA-only" not in (
        bakeoff["candidate_eligibility"]["current_state"]
    )
    bakeoff_by_id = {
        candidate["id"]: candidate for candidate in bakeoff["candidates"]
    }
    assert bakeoff["runtime_budget"]["gate_active"] is False
    assert bakeoff["model_selected"] is False
    assert bakeoff["production_cutover_eligible"] is False
    assert candidate_sources["candidate_eligibility_count"] == 0
    assert candidate_sources["production_cutover_eligible"] is False
    assert checkpoint_assets["checkpoint_acceptance_count"] == 0
    assert checkpoint_assets["eligible_candidate_count"] == 0
    assert checkpoint_assets["production_cutover_eligible"] is False
    assert checkpoint_assets["github_asset_digest_count"] == 0
    assert all(asset["accepted"] is False for asset in checkpoint_assets["assets"])
    assert candidate_sources["checkpoint_asset_manifest"]["sha256"] == (
        hashlib.sha256(checkpoint_assets_text.encode()).hexdigest()
    )
    assert candidate_sources["trainer_preflight_manifest"]["sha256"] == (
        hashlib.sha256(trainer_preflight_text.encode()).hexdigest()
    )
    assert hashlib.sha256(trainer_preflight_text.encode()).hexdigest() == (
        "7316f5174cdc2c30fc6f1e9545d0556d01770c65a695db5c25475ef50f92ab86"
    )
    mechanism_index_sha256 = hashlib.sha256(
        yolox_mechanism_index_text.encode()
    ).hexdigest()
    assert mechanism_index_sha256 == (
        "423677ede7923561111d87061af62b595ac0665436159cca075a5a2cfe8ad02b"
    )
    assert candidate_sources["yolox_training_mechanism_index"][
        "sha256"
    ] == mechanism_index_sha256
    mechanism_evidence_revision = (
        "a2644bcd64fd3972ac759abc68a331ea00dc5519"
    )
    candidate_mechanism_index = candidate_sources[
        "yolox_training_mechanism_index"
    ]
    bakeoff_mechanism_evidence = bakeoff_by_id["yolox-tiny"][
        "mechanism_evidence"
    ]
    assert candidate_mechanism_index["evidence_revision"] == (
        mechanism_evidence_revision
    )
    assert bakeoff_mechanism_evidence["revision"] == (
        mechanism_evidence_revision
    )
    assert bakeoff_mechanism_evidence["index_sha256"] == (
        mechanism_index_sha256
    )
    assert bakeoff_mechanism_evidence["latest_receipt_path"] == (
        "research/vision-models/yolox-evaluator-conformance-v2.json"
    )
    assert bakeoff_mechanism_evidence["latest_receipt_sha256"] == (
        "ece9096441ea0ff289a23e90d9552c03f2c3a087b8bbe195c191fd64f8ec7b16"
    )
    assert yolox_mechanism_index["evidence_revision"] == (
        mechanism_evidence_revision
    )
    assert yolox_mechanism_index["historical_preflight"]["sha256"] == (
        hashlib.sha256(trainer_preflight_text.encode()).hexdigest()
    )
    assert {
        decision["path"]
        for decision in yolox_mechanism_index["decision_chain"]
    } == {
        "decisions/0050-film-room-vision-and-windows-rebaseline.md",
        "decisions/0051-yolox-tiny-safe-checkpoint-recovery.md",
        "decisions/0052-yolox-tiny-lifecycle-transitions.md",
        "decisions/0053-yolox-tiny-ema-recovery.md",
        "decisions/0054-yolox-tiny-evaluator-conformance.md",
    }
    for decision in yolox_mechanism_index["decision_chain"]:
        assert hashlib.sha256(
            (ROOT / decision["path"]).read_bytes()
        ).hexdigest() == decision["sha256"]
    assert {
        mechanism["id"] for mechanism in yolox_mechanism_index["mechanisms"]
    } == {
        "local-backward",
        "mps-model-loss-port",
        "mps-assignment-loss-port",
        "cpu-mps-single-device-trainer",
        "production-like-coco-loader-and-augmentation",
        "safe-epoch-boundary-checkpoint-recovery",
        "mosaic-l1-and-fixed-choice-resize-lifecycle",
        "ema-execution-and-recovery",
        "cpu-mps-coco-evaluator",
    }
    for mechanism in yolox_mechanism_index["mechanisms"]:
        receipt_bytes = (ROOT / mechanism["receipt_path"]).read_bytes()
        assert hashlib.sha256(receipt_bytes).hexdigest() == (
            mechanism["receipt_sha256"]
        )
        receipt = json.loads(receipt_bytes)
        if mechanism["id"] == "local-backward":
            assert mechanism["status"] == "cpu-supported-mps-contradicted"
            assert receipt["result"]["cpu_local_backward_boundary"] == (
                "supported"
            )
            assert receipt["result"]["mps_local_backward_boundary"] == (
                "contradicted"
            )
        if mechanism["id"] == "mps-model-loss-port":
            assert mechanism["status"] == (
                "contradicted-at-next-unported-assignment-loss-boundary"
            )
            assert receipt["result"]["mps_model_loss_port_boundary"] == (
                "contradicted"
            )
        if mechanism["id"] == "safe-epoch-boundary-checkpoint-recovery":
            assert receipt["result"]["cpu_safe_epoch_boundary_resume"] == (
                "supported"
            )
            assert receipt["result"]["mps_safe_epoch_boundary_resume"] == (
                "supported"
            )
            assert receipt["result"]["atomic_no_overwrite_publication"] == (
                "supported"
            )
        if (
            mechanism["id"]
            == "mosaic-l1-and-fixed-choice-resize-lifecycle"
        ):
            assert receipt["result"][
                "cpu_fresh_process_exact_result_match"
            ] is True
            assert receipt["result"]["no_mosaic_l1_control_transition"] == (
                "supported"
            )
            assert receipt["result"][
                "device_local_fixed_choice_random_resize"
            ] == "supported"
        if mechanism["id"] == "ema-execution-and-recovery":
            assert receipt["result"][
                "cpu_safe_ema_epoch_boundary_resume"
            ] == "supported"
            assert receipt["result"][
                "mps_safe_ema_epoch_boundary_resume"
            ] == "supported"
        if mechanism["id"] == "cpu-mps-coco-evaluator":
            assert receipt["result"][
                "synthetic_yolox_evaluator_conformance"
            ] == "supported"
            assert receipt["result"]["cpu_repeat_semantic_exact"] is True
            assert receipt["result"]["cpu_mps_semantic_exact"] is True
    assert yolox_mechanism_index["mechanism_summary"][
        "atomic_no_overwrite_checkpoint_publication"
    ] == "supported"
    for false_claim in (
        "real_footage_accessed",
        "real_labels_used",
        "real_data_trainer_configuration_emitted",
        "checkpoint_accepted",
        "real_training_performed",
        "model_quality_measured",
        "candidate_eligible",
        "candidate_selected",
        "production_cutover_eligible",
    ):
        assert yolox_mechanism_index[false_claim] is False
    pretraining_policy_sha256 = hashlib.sha256(
        pretraining_policy_text.encode()
    ).hexdigest()
    assert pretraining_policy_sha256 == (
        "b2bd9e11b06cd77866c144c70ece29370f4c64482907c1c9233781dfec6158bc"
    )
    freeze_reference = bakeoff_by_id["yolox-tiny"][
        "pretraining_freeze_contract"
    ]
    assert freeze_reference["policy_sha256"] == pretraining_policy_sha256
    assert freeze_reference["pretraining_freeze_receipt_emitted"] is False
    assert freeze_reference["real_training_authorized_by_this_policy"] is False
    assert freeze_reference["windows_native_recovery_supported"] is False
    assert pretraining_policy["candidate_provenance"]["mechanism_index"][
        "sha256"
    ] == mechanism_index_sha256
    assert pretraining_policy["candidate_provenance"]["source_registry"][
        "sha256"
    ] == hashlib.sha256(candidate_sources_text.encode()).hexdigest()
    for authority_key in ("decision", "parent_decision"):
        authority = pretraining_policy["authority"][authority_key]
        assert hashlib.sha256(
            (ROOT / authority["path"]).read_bytes()
        ).hexdigest() == authority["sha256"]
    assert pretraining_policy["configuration_boundary"]["architecture"][
        "mosaic_scale"
    ] == [0.5, 1.5]
    assert pretraining_policy["starting_checkpoint"] == {
        "mode": "unresolved-forbidden",
        "path": None,
        "sha256": None,
        "accepted": False,
        "pretrained_weight_loading_allowed": False,
        "random_initialization_decision": "open",
    }
    assert pretraining_policy["search_budget"]["status"] == (
        "numeric-budget-open"
    )
    assert pretraining_policy["product_runtime_budget"]["status"] == (
        "human-product-budget-open"
    )
    assert pretraining_policy["training_input_boundary"][
        "materialized_export_present"
    ] is False
    assert pretraining_policy["training_input_boundary"][
        "test_split_included"
    ] is False
    assert all(
        value is False
        for value in pretraining_policy["gate_ledger"].values()
    )
    assert pretraining_policy["model_export_boundary"][
        "windows_runtime_export_allowed"
    ] is False
    assert pretraining_policy["candidate_provenance"][
        "safe_checkpoint_implementation"
    ]["native_publication_scope"].endswith("Windows-unproven")
    assert hashlib.sha256(yolox_training_input_text.encode()).hexdigest() == (
        pretraining_policy["environment"]["input"]["sha256"]
    )
    assert hashlib.sha256(yolox_training_lock_text.encode()).hexdigest() == (
        pretraining_policy["environment"]["lock"]["sha256"]
    )
    for boundary in (
        "generated-data-only mechanical continuation",
        "does not close an actual training freeze",
        "expected hash proves byte identity",
        "must not import Torch or YOLOX",
        "concurrent two-publisher race",
        "only the exact purpose-built generated fixture",
        "bound plan receipt",
        "program's historical Decision 0056",
    ):
        assert boundary in pretraining_freeze_decision, (
            f"Decision 0056 lost: {boundary}"
        )
    for boundary in (
        "DEFAULT_POLICY_SHA256",
        "validate_detector_coco",
        "MAX_ARTIFACT_BYTES",
        "O_NOFOLLOW",
        "O_NONBLOCK",
        "human_product_budget_authenticated",
        "publish_atomic_json_no_overwrite",
        "dst_dir_fd=directory",
        "read_regular_bytes_at",
        "os.fwalk",
    ):
        assert boundary in pretraining_freezer, (
            f"pre-training freezer lost: {boundary}"
        )
    assert "import torch" not in pretraining_freezer
    assert "import yolox" not in pretraining_freezer
    assert "operator-supplied-yolox-pretraining-budget" not in (
        pretraining_freezer
    )
    assert "subprocess.Popen" in pretraining_freeze_test
    assert "process.communicate()" in pretraining_freeze_test
    assert candidate_sources["trainer_preflight_manifest"][
        "trainer_configuration_emitted"
    ] is False
    assert candidate_sources["dfine_source_provenance_manifest"][
        "sha256"
    ] == hashlib.sha256(dfine_source_provenance_text.encode()).hexdigest()
    assert dfine_source_provenance["source_git_tree_sha1"] == (
        "bbe955d3b73f7d8e4e0875571c0040788bd0a869"
    )
    assert dfine_source_provenance["verification"][
        "git_archive_file_content_map_sha256"
    ] == dfine_source_provenance["verification"][
        "github_archive_file_content_map_sha256"
    ]
    assert dfine_source_provenance["verification"]["result"] == (
        "all-paths-and-file-bytes-identical"
    )
    assert candidate_sources["dfine_synthetic_smoke_receipt"]["sha256"] == (
        hashlib.sha256(dfine_smoke_receipt_text.encode()).hexdigest()
    )
    assert candidate_sources["product_revision"] == (
        dfine_smoke_receipt["product_revision"]
    )
    assert candidate_sources["dfine_synthetic_smoke_receipt"][
        "product_revision"
    ] == dfine_smoke_receipt["product_revision"]
    assert candidate_sources["dfine_synthetic_smoke_receipt"][
        "harness_revision"
    ] == "661e380f602607b9f5c08133db10ab7f28d5af5a"
    assert candidate_sources["dfine_synthetic_smoke_receipt"][
        "source_provenance_sha256"
    ] == hashlib.sha256(dfine_source_provenance_text.encode()).hexdigest()
    assert candidate_sources["dfine_coreml_compatibility_receipt"][
        "sha256"
    ] == hashlib.sha256(dfine_coreml_receipt_text.encode()).hexdigest()
    assert candidate_sources["dfine_coreml_compatibility_receipt"][
        "harness_revision"
    ] == "e35f34477d29a411a6afbc524c60e9c98df705f2"
    assert candidate_sources["dfine_coreml_compatibility_receipt"][
        "source_provenance_sha256"
    ] == hashlib.sha256(dfine_source_provenance_text.encode()).hexdigest()
    assert candidate_sources["yolox_source_provenance_manifest"][
        "sha256"
    ] == hashlib.sha256(yolox_source_provenance_text.encode()).hexdigest()
    assert yolox_source_provenance["source_git_tree_sha1"] == (
        "af8a2d5d05d6989497f1eae2b4d4290eccbcc1db"
    )
    assert yolox_source_provenance["verification"][
        "git_archive_file_content_map_sha256"
    ] == yolox_source_provenance["verification"][
        "github_archive_file_content_map_sha256"
    ]
    assert candidate_sources["yolox_coreml_feasibility_receipt"][
        "sha256"
    ] == hashlib.sha256(yolox_coreml_receipt_text.encode()).hexdigest()
    assert candidate_sources["yolox_coreml_feasibility_receipt"][
        "path"
    ] == "research/vision-models/yolox-coreml-feasibility-v2.json"
    assert candidate_sources["yolox_coreml_feasibility_receipt"][
        "harness_revision"
    ] == "52f4b4c2e336102ae9a06a4b1e5fce88d2f9302f"
    assert candidate_sources["yolox_coreml_feasibility_receipt"][
        "source_provenance_sha256"
    ] == hashlib.sha256(yolox_source_provenance_text.encode()).hexdigest()
    assert yolox_coreml_receipt["candidate"] == "yolox-tiny"
    assert yolox_coreml_receipt["harness_revision"] == candidate_sources[
        "yolox_coreml_feasibility_receipt"
    ]["harness_revision"]
    assert yolox_coreml_receipt["product_revision"] == candidate_sources[
        "yolox_coreml_feasibility_receipt"
    ]["product_revision"] == candidate_sources["product_revision"]
    assert yolox_coreml_receipt["environment_input_sha256"] == (
        hashlib.sha256(
            (
                ROOT
                / "research"
                / "vision-models"
                / "environments"
                / "yolox-coreml-probe.in"
            ).read_bytes()
        ).hexdigest()
    )
    assert yolox_coreml_receipt["environment_lock_sha256"] == (
        hashlib.sha256(
            (
                ROOT
                / "research"
                / "vision-models"
                / "environments"
                / "yolox-coreml-probe.lock"
            ).read_bytes()
        ).hexdigest()
    )
    assert dfine_smoke_receipt["evidence_kind"].endswith(
        "compatibility-not-model-quality"
    )
    assert dfine_smoke_receipt["configuration"]["random_initialization"] is True
    assert dfine_smoke_receipt["configuration"]["trainer_invoked"] is False
    assert dfine_smoke_receipt["configuration"]["training_performed"] is False
    assert dfine_smoke_receipt["environment"][
        "all_locked_distribution_versions_matched"
    ] is True
    assert dfine_smoke_receipt["environment"][
        "locked_distribution_count"
    ] == 49
    assert dfine_smoke_receipt["environment"]["target_system_enforced"] == (
        "Darwin"
    )
    assert dfine_smoke_receipt["environment"]["target_machine_enforced"] == (
        "arm64"
    )
    assert dfine_smoke_receipt["source_file_count"] == 150
    assert dfine_smoke_receipt["source_file_content_map_sha256"] == (
        "9a5bd279fb6afedddbb1f5935f0b8835cac67a538bed3ea650182c93efaf93eb"
    )
    assert dfine_smoke_receipt["guards"]["full_source_tree_hash_passed"] is True
    assert dfine_smoke_receipt["guards"]["guarded_checkpoint_loaders"] == [
        "pickle.load",
        "pickle.loads",
        "safetensors.safe_open",
        "safetensors.torch.load",
        "safetensors.torch.load_file",
        "torch.jit.load",
        "torch.load",
        "torch.serialization.load",
    ]
    assert dfine_smoke_receipt["guards"]["network_attempt_count"] == 0
    assert dfine_smoke_receipt["guards"][
        "checkpoint_load_attempt_count"
    ] == 0
    assert dfine_smoke_receipt["result"]["finite_output"] is True
    assert dfine_smoke_receipt["model_quality_measured"] is False
    assert dfine_smoke_receipt["candidate_selected"] is False
    assert dfine_smoke_receipt["production_cutover_eligible"] is False
    assert dfine_coreml_receipt["configuration"][
        "upstream_deploy_transform_applied"
    ] is True
    assert dfine_coreml_receipt["configuration"][
        "output_boundary_adapter_used"
    ] is True
    assert dfine_coreml_receipt["configuration"][
        "film_room_custom_model_graph_rewrite_performed"
    ] is False
    assert dfine_coreml_receipt["result"]["tested_graph_boundary"] == (
        "exact-upstream-deploy-graph-with-output-tuple-adapter"
    )
    assert dfine_coreml_receipt["result"]["coreml_compatibility"] == (
        "contradicted-for-tested-graph-boundary"
    )
    assert dfine_coreml_receipt["result"][
        "torchscript_capture_succeeded"
    ] is True
    assert dfine_coreml_receipt["torchscript"][
        "eager_to_trace_max_abs"
    ] == [0.0, 0.0]
    assert dfine_coreml_receipt["coreml_conversion"][
        "artifact_emitted"
    ] is False
    assert dfine_coreml_receipt["coreml_conversion"][
        "parity_measured"
    ] is False
    assert dfine_coreml_receipt["torch_export_beta"][
        "export_succeeded"
    ] is False
    assert dfine_coreml_receipt["torch_export_beta"]["failure"][
        "convolution_weight_shape"
    ] == [21, 21, 1, 1]
    assert dfine_coreml_receipt["torch_export_beta"]["failure"][
        "input_shape"
    ] == [1, 128, 4, 4]
    assert dfine_coreml_receipt["torch_export_beta"]["failure"][
        "expected_input_channels"
    ] == 21
    assert dfine_coreml_receipt["torch_export_beta"]["failure"][
        "actual_input_channels"
    ] == 128
    assert dfine_coreml_receipt["model_quality_measured"] is False
    assert dfine_coreml_receipt["candidate_selected"] is False
    assert dfine_coreml_receipt["production_cutover_eligible"] is False
    assert yolox_coreml_receipt["configuration"][
        "upstream_torchscript_export_setting_applied"
    ] == "model.head.decode_in_inference=False"
    assert yolox_coreml_receipt["configuration"][
        "output_boundary_adapter_used"
    ] is False
    assert yolox_coreml_receipt["configuration"][
        "film_room_custom_model_graph_rewrite_performed"
    ] is False
    assert yolox_coreml_receipt["configuration"][
        "synthetic_input_distribution"
    ] == "torch.rand-uniform-[0,1)-not-production-preprocessing"
    assert yolox_coreml_receipt["torchscript"]["raw_output_shape"] == [
        1,
        3549,
        7,
    ]
    assert yolox_coreml_receipt["torchscript"][
        "eager_to_trace_exact_equal"
    ] is True
    assert yolox_coreml_receipt["coreml_conversion"]["succeeded"] is True
    assert yolox_coreml_receipt["coreml_conversion"][
        "repeated_predictions_byte_identical"
    ] is True
    assert yolox_coreml_receipt["coreml_conversion"]["parity"][
        "max_abs"
    ] <= 1e-5
    assert yolox_coreml_receipt["coreml_conversion"][
        "raw_model_spec_file_hash_excluded_from_reproducibility_claim"
    ] is True
    assert yolox_coreml_receipt["result"]["coreml_feasibility"] == (
        "supported-for-tested-random-init-raw-graph-boundary"
    )
    assert yolox_coreml_receipt["result"][
        "retained_coreml_artifact_emitted"
    ] is False
    assert yolox_coreml_receipt["guards"]["materialized_scope"] == (
        "complete-yolox-and-exps-trees-plus-audited-external-files"
    )
    assert yolox_coreml_receipt["guards"][
        "materialized_regular_file_count"
    ] == 70
    assert yolox_coreml_receipt["model_quality_measured"] is False
    assert yolox_coreml_receipt[
        "production_preprocessing_parity_measured"
    ] is False
    assert yolox_coreml_receipt[
        "film_room_application_packaging_performed"
    ] is False
    assert yolox_coreml_receipt["candidate_selected"] is False
    assert yolox_coreml_receipt["production_cutover_eligible"] is False
    assert trainer_preflight["selection_boundary"][
        "active_preflight_candidates"
    ] == ["d-fine-n", "yolox-tiny"]
    assert trainer_preflight["common_experiment_contract"][
        "fixed_run_seeds"
    ] == [1103, 2203, 3301, 4409, 5501]
    assert trainer_preflight["common_experiment_contract"][
        "trainer_invocation"
    ] is None
    assert trainer_preflight["dependency_installed"] is False
    assert trainer_preflight["trainer_configuration_emitted"] is False
    assert trainer_preflight["checkpoint_code_executed"] is False
    assert trainer_preflight["model_training_performed"] is False
    assert trainer_preflight["production_cutover_eligible"] is False
    for boundary in (
        "compatibility question",
        "not a model",
        "random initialization",
        "Fail on any network connection",
        "Do not invoke the trainer",
        "Keep YOLOX-Tiny out of executable proof",
    ):
        assert boundary in dfine_smoke_decision, (
            f"Decision 0048 lost: {boundary}"
        )
    for boundary in (
        "compatibility contradiction",
        "upstream transform",
        "output-boundary adapter",
        "No Film Room-authored model graph rewrite",
        "No Core ML package",
        "not a model-quality result",
        "candidate remains ineligible",
    ):
        assert boundary in dfine_coreml_decision, (
            f"Decision 0049 lost: {boundary}"
        )
    for boundary in (
        "synthetic mechanism proof",
        "upstream TorchScript export setting",
        "raw, undecoded tensor",
        "without a Film Room wrapper",
        "deterministic serialization hash",
        "does not prove",
        "remains ineligible",
        "pose-provider",
    ):
        assert boundary in yolox_coreml_decision, (
            f"Decision 0050 lost: {boundary}"
        )
    for boundary in (
        'HGNetv2={"pretrained": False}',
        "install_checkpoint_guards()",
        "verify_full_source_tree(source_root)",
        "socket.socket.connect = self.block_network",
        "require_clean_harness_revision()",
        "require_exact_locked_environment()",
        '"trainer_invoked": False',
        '"training_performed": False',
        '"model_quality_measured": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in dfine_smoke, f"D-FINE smoke lost: {boundary}"
    for boundary in (
        "torch.jit.trace(",
        "torch.export.export(",
        'convert_to="mlprogram"',
        "minimum_deployment_target=ct.target.macOS12",
        "compute_precision=ct.precision.FLOAT32",
        "compute_units=ct.ComputeUnit.CPU_ONLY",
        '"upstream_deploy_transform_applied": True',
        '"output_boundary_adapter_used": True',
        '"film_room_custom_model_graph_rewrite_performed": False',
        '"coreml_compatibility": "contradicted-for-tested-graph-boundary"',
        "torch_export_failure_details(export_text)",
        '"artifact_emitted": False',
        '"model_quality_measured": False',
        '"candidate_selected": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in dfine_coreml_probe, (
            f"D-FINE Core ML probe lost: {boundary}"
        )
    for boundary in (
        "model.head.decode_in_inference = False",
        "torch.jit.trace(",
        'convert_to="mlprogram"',
        "minimum_deployment_target=ct.target.macOS12",
        "compute_precision=ct.precision.FLOAT32",
        "compute_units=ct.ComputeUnit.CPU_ONLY",
        "converted.save(",
        "ct.models.MLModel(",
        "SerializeToString(deterministic=True)",
        "REPEATED_PREDICTION_COUNT = 3",
        "np.allclose(",
        '"output_boundary_adapter_used": False',
        '"film_room_custom_model_graph_rewrite_performed": False',
        '"production_preprocessing_parity_measured": False',
        '"film_room_application_packaging_performed": False',
        '"materialized_scope": (',
        '"model_quality_measured": False',
        '"candidate_selected": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in yolox_coreml_probe, (
            f"YOLOX Core ML probe lost: {boundary}"
        )
    dfine_environment_builder = text(
        "scripts/vision-dfine-smoke-env.sh"
    )
    for boundary in (
        "Darwin",
        "arm64",
        "uv 0.9.21",
        "--python 3.12.11",
        "--require-hashes",
        "--only-binary :all:",
    ):
        assert boundary in dfine_environment_builder, (
            f"D-FINE environment builder lost: {boundary}"
        )
    preflight_by_id = {
        candidate["id"]: candidate
        for candidate in trainer_preflight["candidates"]
    }
    assert preflight_by_id["d-fine-n"]["required_future_configuration"][
        "HGNetv2.pretrained"
    ] is False
    assert preflight_by_id["d-fine-n"]["required_future_configuration"][
        "tuning_checkpoint"
    ] is None
    assert preflight_by_id["yolox-tiny"]["required_future_configuration"][
        "checkpoint"
    ] is None
    assert preflight_by_id["yolox-tiny"]["required_future_configuration"][
        "dataset_name_arguments"
    ] == {"train": "images/train", "validation": "images/val"}
    assert preflight_by_id["yolox-tiny"]["required_future_configuration"][
        "train_annotation_argument"
    ] == "instances_train.json"
    assert preflight_by_id["yolox-tiny"]["required_future_configuration"][
        "validation_annotation_argument"
    ] == "instances_val.json"
    assert preflight_by_id["yolox-tiny"]["required_future_configuration"][
        "loader_internal_labels"
    ] == {"person": 0, "volleyball": 1}
    assert preflight_by_id["yolox-tiny"]["required_future_configuration"][
        "execution_backend_status"
    ] == "blocked-pinned-upstream-trainer-is-cuda-only"
    source_by_id = {
        candidate["id"]: candidate
        for candidate in candidate_sources["candidates"]
    }
    assert source_by_id["d-fine-n"]["source_revision"] == (
        "7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6"
    )
    assert source_by_id["d-fine-s"]["source_revision"] == (
        "7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6"
    )
    assert source_by_id["yolox-tiny"]["source_revision"] == (
        "6ddff4824372906469a7fae2dc3206c7aa4bbaee"
    )
    yolox_mechanisms = source_by_id["yolox-tiny"][
        "synthetic_training_mechanisms"
    ]
    assert yolox_mechanisms["evidence_index_sha256"] == (
        mechanism_index_sha256
    )
    assert yolox_mechanisms["real_training_performed"] is False
    assert yolox_mechanisms["model_quality_measured"] is False
    assert source_by_id["d-fine-n"]["official_model_record"][
        "coco_small_ap_50_95"
    ] == 22.9
    assert source_by_id["d-fine-n"]["synthetic_compatibility_smoke"][
        "status"
    ] == "passed-random-init-cpu-mechanism-only"
    assert source_by_id["d-fine-n"]["synthetic_compatibility_smoke"][
        "model_quality_measured"
    ] is False
    assert source_by_id["d-fine-n"]["conversion"]["status"] == (
        "contradicted-for-exact-upstream-deploy-graph-with-output-adapter-"
        "at-coremltools-9"
    )
    assert source_by_id["d-fine-n"]["conversion"][
        "compatibility_receipt_sha256"
    ] == hashlib.sha256(dfine_coreml_receipt_text.encode()).hexdigest()
    assert source_by_id["yolox-tiny"]["conversion"]["status"] == (
        "random-init-raw-undecoded-graph-coreml-save-reload-cpu-parity-passed"
    )
    assert source_by_id["yolox-tiny"]["conversion"][
        "feasibility_receipt"
    ] == candidate_sources["yolox_coreml_feasibility_receipt"]["path"]
    assert source_by_id["yolox-tiny"]["conversion"][
        "feasibility_receipt_sha256"
    ] == hashlib.sha256(yolox_coreml_receipt_text.encode()).hexdigest()
    assert candidate_sources["yolox_coreml_feasibility_receipt"][
        "result"
    ] == source_by_id["yolox-tiny"]["conversion"]["status"]
    assert source_by_id["yolox-tiny"][
        "synthetic_coreml_feasibility"
    ]["model_quality_measured"] is False
    assert "pretraining_datasets" not in source_by_id["d-fine-n"][
        "checkpoint"
    ]
    assert source_by_id["d-fine-s"]["official_model_record"][
        "objects365_head_mapping_status"
    ].startswith("not executable")
    assert source_by_id["d-fine-n"]["checkpoint"]["sha256"] == (
        "41973938d2784d38a9836990d805b8392855ebf611aba55f0f7add90e110744c"
    )
    assert source_by_id["d-fine-s"]["checkpoint"]["sha256"] == (
        "b96e35e5aef3dfe4853b76efa7ac8d02179fedcf60f6f3cfb0e69b29399b71a2"
    )
    assert source_by_id["yolox-tiny"]["checkpoint"]["sha256"] == (
        "9de513de589ac98bb92d3bca53b5af7b9acfa9b0bacb831f7999d0f7afaee8f0"
    )
    assert all(
        source_by_id[candidate_id]["checkpoint"]["accepted"] is False
        for candidate_id in ("d-fine-n", "d-fine-s", "yolox-tiny")
    )
    assert all(
        candidate["eligible"] is False
        for candidate in candidate_sources["candidates"]
    )
    assert score_policy["score_policy_id"] == "frv-detector-score-policy/2"
    assert score_policy["minimum_emitted_score"] == 0.01
    assert score_policy["ap_interpolation_points"] == 101
    assert "test_vision_annotation_ui_v2.cjs" in runner
    assert "test_vision_detector_arm_v2.py" in runner
    assert "test_vision_checkpoint_assets_v2.py" in runner
    assert "test_vision_trainer_preflight_v2.py" in runner
    assert "test_vision_dfine_synthetic_smoke_v2.py" in runner
    assert "test_vision_dfine_coreml_probe_v2.py" in runner
    assert "test_vision_yolox_coreml_probe_v2.py" in runner
    assert "test_vision_safe_checkpoint_v2.py" in runner
    assert "test_vision_yolox_safe_checkpoint_recovery_v2.py" in runner
    assert "test_vision_yolox_pretraining_freeze_v2.py" in runner
    for retained_historical_test in (
        "test_vision_dataset_pilot.py",
        "test_vision_annotation_server.py",
        "test_vision_training_exports.py",
        "test_vision_detector_evaluator.py",
        "test_vision_engine_boundary.py",
    ):
        assert retained_historical_test in runner
    assert "VISION_CHECK" in gate_coverage
    assert "vision:v2:check" in gate_coverage
    assert "human_independence_attested" in iaa
    assert '"training_gate_passed": False' in iaa
    assert "FRAMES_PER_PHASE = 10" in calibration
    assert "CALIBRATION_EVENT_COUNT = 3" in calibration
    assert 'frame["split"] == "train"' in calibration
    assert "human_reviewed\": False" in calibration_summary
    assert "annotation_snapshot_sha256" in calibration_summary
    assert 'frame["split"] == "validation"' in exporter
    assert '"split": "validation"' in exporter
    assert "validation_ball_density_summary(store)" in density
    assert "density != current_density" in exporter
    assert "artifact_sha256_by_path" in exporter
    assert "export_boundary_sha256" in exporter
    assert "relative_to(output_root).as_posix()" in exporter
    assert "exclude-any-image-containing-crowd-or-ignore-annotation" in (
        detector_arm
    )
    assert "expected_export_boundary_sha256" in detector_arm
    assert '"trainer_configuration_emitted": False' in detector_arm
    assert '"dataset_manifest_sha256": boundary[' in detector_arm
    assert '"included_splits": ["train", "validation"]' in detector_arm
    assert "relative_to(output_root).as_posix()" in detector_arm
    assert "pickle.load" not in checkpoint_verifier
    assert (
        "b00d809460ec0d0eb8aaab052a622999f47480323828c9b9cad046a6e4f4ee81"
        in checkpoint_verifier
    )
    assert "expected_manifest_sha256" in checkpoint_verifier
    assert 'parser.add_argument("--manifest"' not in checkpoint_verifier
    assert "dir_fd=asset_root_fd" in checkpoint_verifier
    assert "src_dir_fd=output_root_fd" in checkpoint_verifier
    assert '"checkpoint_code_executed": False' in checkpoint_verifier
    assert "import torch" not in trainer_source_verifier
    assert "subprocess" not in trainer_source_verifier
    assert "trainer_source_executed" in trainer_source_verifier
    assert "canonical_manifest_bound" in trainer_source_verifier
    assert "pretrained: True" in trainer_source_verifier
    assert "torch.cuda.set_device" in trainer_source_verifier
    assert '".cuda()"' in trainer_source_verifier
    assert "trainer config" in trainer_preflight_decision.lower()
    assert "exactly five candidate run seeds" in trainer_preflight_decision
    assert "exact bytes reduce uncertainty" in checkpoint_decision
    assert "No checkpoint has been downloaded or accepted" in (
        model_arm_decision
    )
    assert "all_frames_resolved\": True" in locked_readiness
    assert "model_evaluation_eligible\": False" in locked_readiness
    assert "DEFAULT_FRAMES_PER_EVENT = 72" in controls
    assert (
        ROOT
        / "research"
        / "vision-dataset"
        / "blind-iaa-approval.schema.json"
    ).is_file()
    assert (
        ROOT
        / "research"
        / "vision-models"
        / "locked-test-selection.schema.json"
    ).is_file()

    combined = "\n".join(
        (
            server,
            preparer,
            exporter,
            evaluator,
            iaa,
            calibration,
            density,
            locked_readiness,
            controls,
            ui,
            pretraining_freezer,
        )
    )
    for prohibited in (
        "from ultralytics",
        "import ultralytics",
        "yolo11n.pt",
        "yolo11n-pose.pt",
    ):
        assert prohibited not in combined.lower(), (
            f"v2 clean-room tooling crossed the comparator boundary: {prohibited}"
        )

    print("Film Room Vision v2 boundary: PASS")


if __name__ == "__main__":
    main()
