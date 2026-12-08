#!/bin/bash
# One front door for the isolated Film Room Vision v2 evidence pilot.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Retained historical mechanism contracts still guard the exact archived
# boundary that Decision 0050 preserved. Running them does not make their
# archived decisions current authority.
python3 "$ROOT/tests/test_vision_dataset_pilot.py"
python3 "$ROOT/tests/test_vision_annotation_server.py"
python3 "$ROOT/tests/test_vision_training_exports.py"
python3 "$ROOT/tests/test_vision_detector_evaluator.py"
python3 "$ROOT/tests/test_vision_engine_boundary.py"

python3 "$ROOT/tests/test_vision_dataset_pilot_v2.py"
python3 "$ROOT/tests/test_vision_source_event_inventory_v2.py"
python3 "$ROOT/tests/test_vision_training_event_expansion_v2.py"
python3 "$ROOT/tests/test_vision_annotation_server_v2.py"
python3 "$ROOT/tests/test_vision_campaign_promotion_v2.py"
python3 "$ROOT/tests/test_vision_iaa_v2.py"
python3 "$ROOT/tests/test_vision_training_exports_v2.py"
python3 "$ROOT/tests/test_vision_detector_arm_v2.py"
python3 "$ROOT/tests/test_vision_checkpoint_assets_v2.py"
python3 "$ROOT/tests/test_vision_trainer_preflight_v2.py"
python3 "$ROOT/tests/test_vision_dfine_synthetic_smoke_v2.py"
python3 "$ROOT/tests/test_vision_dfine_coreml_probe_v2.py"
python3 "$ROOT/tests/test_vision_yolox_coreml_probe_v2.py"
python3 "$ROOT/tests/test_vision_yolox_local_backward_v2.py"
python3 "$ROOT/tests/test_vision_yolox_mps_model_port_v2.py"
python3 "$ROOT/tests/test_vision_yolox_mps_assignment_loss_port_v2.py"
python3 "$ROOT/tests/test_vision_yolox_mps_trainer_loop_v2.py"
python3 "$ROOT/tests/test_vision_yolox_synthetic_coco_trainer_v2.py"
python3 "$ROOT/tests/test_vision_safe_checkpoint_v2.py"
python3 "$ROOT/tests/test_vision_yolox_safe_checkpoint_recovery_v2.py"
python3 "$ROOT/tests/test_vision_yolox_lifecycle_transitions_v2.py"
python3 "$ROOT/tests/test_vision_yolox_ema_recovery_v2.py"
python3 "$ROOT/tests/test_vision_yolox_evaluator_conformance_v2.py"
python3 "$ROOT/tests/test_vision_yolox_pretraining_freeze_v2.py"
python3 "$ROOT/tests/test_vision_yolox_training_environment_v2.py"
python3 "$ROOT/tests/test_vision_detector_evaluator_v2.py"
python3 "$ROOT/tests/test_vision_v2_boundary.py"
node --check "$ROOT/research/vision-annotation-v2/lab.js"
node "$ROOT/tests/test_vision_annotation_ui_v2.cjs"

echo "Film Room Vision v2 check: PASS"
