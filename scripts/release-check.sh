#!/bin/bash
# One front door for Film Room shipment evidence. Commands are implemented as
# their product contracts become real; an unimplemented gate fails closed.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
COMMAND="${1:-all}"

contract() {
  python3 "$ROOT/scripts/validate-launch-contract.py"
}

paths() {
  python3 "$ROOT/tests/test_runtime_paths.py"
}

# Source contracts that need no build, no package, and no capture. They ran
# nowhere before: not reachable from `pytest tests/`, not named by any gate
# here. Every one of them passed when finally run by hand, which is the whole
# problem — nothing would have said so if one had stopped passing.
#
# "Needs no build" is checked in a clean worktree, not in the main checkout.
# The main checkout carries an unsigned app and a vendored runtime that no
# clone has, so a test with a build dependency passes there and only fails for
# whoever runs it first somewhere else. test_unsigned_package_process.py was
# briefly listed here for exactly that reason; it lives in package_readiness().
contracts() {
  # The pytest-style files run here and only here. Nothing else in the repo
  # invokes pytest — no CI config, no Makefile — so before this line, treating
  # "pytest-collectible" as coverage certified five files that executed nowhere
  # under `release-check.sh all`. That is the same hole this gate was added to
  # close, one level up.
  #
  # Exit 5 is pytest's "collected nothing", which is fine: the repo has two test
  # shapes and the pytest-style set could legitimately empty out. Under
  # `set -e` an unhandled 5 would abort the gate and blame a dependency that is
  # installed.
  local pytest_code=0
  python3 -m pytest "$ROOT/tests" -q || pytest_code=$?
  if [ "$pytest_code" -ne 0 ] && [ "$pytest_code" -ne 5 ]; then
    return "$pytest_code"
  fi
  for name in \
    tests/test_audit_bundle_contract.py \
    tests/test_distribution_tooling.py \
    tests/test_desktop_ingest_contract.py \
    tests/test_dynamic_job_states.py \
    tests/test_ffmpeg_source_contract.py \
    tests/test_filename_pattern_analysis.py \
    tests/test_native_editor_contract.py \
    tests/test_native_visual_prototype.py \
    tests/test_operator_config_onboarding.py \
    tests/test_vendor_runtime_contract.py \
    tests/test_window_contract.py \
    tests/test_windows_port_contract.py
  do
    python3 "$ROOT/$name"
  done
  python3 "$ROOT/tests/test_gate_coverage.py"
}

profile() {
  python3 "$ROOT/tests/test_release_profile.py"
}

license() {
  python3 "$ROOT/apps/shell/scripts/verify-ffmpeg-compliance.py"
}

runtime() {
  bash "$ROOT/apps/shell/scripts/fetch-vendor.sh" verify
}

package() {
  bash "$ROOT/apps/shell/scripts/build-release.sh"
}

dmg_layout() {
  bash "$ROOT/apps/shell/scripts/build-dmg.sh"
  bash "$ROOT/apps/shell/scripts/verify-dmg-layout.sh" \
    "$ROOT/apps/shell/src-tauri/target/release/bundle/macos/Film-Room.dmg"
}

package_readiness() {
  python3 "$ROOT/tests/run_dynamic_state_visual.py" --package
  python3 "$ROOT/tests/test_packaged_lifecycle.py"
  python3 "$ROOT/tests/test_packaged_startup_diagnostics.py"
  python3 "$ROOT/tests/test_unsigned_package_process.py"
}

trust() {
  bash "$ROOT/apps/shell/scripts/sign-notarize.sh" preflight
}

signed_artifact() {
  bash "$ROOT/apps/shell/scripts/verify-signed-release.sh"
}

first_run() {
  python3 "$ROOT/tests/test_first_run.py"
}

sample_source() {
  python3 "$ROOT/tests/test_sample_contract.py"
}

sample_asset() {
  python3 "$ROOT/tests/test_sample_contract.py" --asset
}

launch_info() {
  python3 "$ROOT/tests/test_report_contract.py"
  python3 "$ROOT/tests/test_launch_information.py" --gate
}

visual_system() {
  python3 "$ROOT/tests/test_sample_contract.py" --asset
  python3 "$ROOT/tests/test_rendered_data_boundary.py"
  python3 "$ROOT/tests/test_shell_startup_contract.py"
  python3 "$ROOT/tests/test_visual_system.py"
  package_readiness
  pending "visual-system assistive-tech, founder, cold-operator, and signed-package receipts"
}

lifecycle_data() {
  python3 "$ROOT/tests/test_lifecycle.py"
}

upgrade_rollback() {
  python3 "$ROOT/tests/test_upgrade_rollback.py"
}

pending() {
  echo "release gate '$1': NOT IMPLEMENTED — shipment remains blocked" >&2
  exit 2
}

case "$COMMAND" in
  contract) contract ;;
  contracts) contracts ;;
  paths) paths ;;
  profile) profile ;;
  license) license ;;
  runtime) runtime ;;
  package) package ;;
  trust) trust ;;
  sample-source) sample_source ;;
  sample) sample_asset ;;
  first-run) first_run ;;
  dmg-layout) dmg_layout ;;
  package-readiness) package_readiness ;;
  visual-system) visual_system ;;
  signed-artifact) signed_artifact ;;
  launch-info) launch_info ;;
  backup-restore|export-delete-confirm) lifecycle_data ;;
  upgrade-rollback) upgrade_rollback ;;
  cold-walk|season-report)
    pending "$COMMAND"
    ;;
  all)
    contract
    contracts
    paths
    sample_source
    sample_asset
    profile
    license
    runtime
    package
    dmg_layout
    trust
    first_run
    launch_info
    visual_system
    lifecycle_data
    pending cold-walk
    ;;
  *)
    echo "usage: $0 {contract|contracts|paths|profile|license|runtime|sample-source|sample|package|dmg-layout|package-readiness|trust|signed-artifact|first-run|launch-info|visual-system|cold-walk|backup-restore|upgrade-rollback|season-report|export-delete-confirm|all}" >&2
    exit 64
    ;;
esac
