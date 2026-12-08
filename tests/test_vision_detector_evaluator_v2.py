#!/usr/bin/env python3
"""Provenance, metrics, uniform-control, and locked-test checks for evaluator v2."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import evaluate_detector_v2 as evaluator  # noqa: E402


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def predictions(root: Path, dataset_root: Path, split: str) -> Path:
    manifest = json.loads((dataset_root / "manifest.json").read_text())
    frames = []
    for frame in manifest["frames"]:
        if frame["split"] != split:
            continue
        index = int(frame["frame_id"].split("-")[1], 16)
        frames.append(
            {
                "frame_id": frame["frame_id"],
                "persons": [
                    {
                        "bbox": {
                            "x": 0.1,
                            "y": 0.1,
                            "width": 0.2,
                            "height": 0.4,
                        },
                        "confidence": 0.95,
                    }
                ],
                "volleyballs": (
                    [
                        {
                            "bbox": {
                                "x": 0.6,
                                "y": 0.2,
                                "width": 0.08,
                                "height": 0.08,
                            },
                            "confidence": 0.9,
                        }
                    ]
                    if index % 2 == 0
                    else []
                ),
            }
        )
    document = {
        "schema_version": 2,
        "dataset_id": fixture.DATASET_ID,
        "dataset_definition_sha256": (
            fixture.server.dataset_definition_sha256(manifest)
        ),
        "split": split,
        "engine": {
            "id": "candidate-a",
            "version": "run-001",
            "model_sha256": "a" * 64,
            "checkpoint_license": "test-only",
        },
        "inference": {
            "config_sha256": "b" * 64,
            "score_policy_id": evaluator.SCORE_POLICY["score_policy_id"],
            "score_policy_sha256": evaluator.SCORE_POLICY_SHA256,
            "minimum_emitted_score": evaluator.SCORE_POLICY[
                "minimum_emitted_score"
            ],
            "selected_operating_thresholds": {
                "person": 0.5,
                "volleyball": 0.5,
            },
        },
        "frames": frames,
    }
    path = root / f"{split}-predictions.json"
    write_json(path, document)
    return path


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected ValueError containing {message!r}")


def refresh_ball_density(dataset_root: Path) -> None:
    density_path = (
        dataset_root / "evidence" / "validation-ball-density.json"
    )
    fixture.write_json(
        density_path,
        fixture.ball_density.summarize(dataset_root),
    )
    manifest_path = dataset_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["ball_density_receipt_sha256"] = fixture.sha256(density_path)
    fixture.write_json(manifest_path, manifest)


def main() -> None:
    assert evaluator.interpolated_ap([(0.8, 0.5), (0.5, 0.9)]) == 0.60297
    sparse = evaluator.cluster_bootstrap(
        {
            **{
                f"negative-{index}": {"tp": 0, "fp": 0, "fn": 0}
                for index in range(21)
            },
            **{
                f"positive-{index}": {"tp": 1, "fp": 0, "fn": 0}
                for index in range(3)
            },
        }
    )
    assert sparse["dropped_zero_truth_repetitions"] > 0
    assert sparse["recall_95"] == [1.0, 1.0]
    assert sparse["interval_informative"] is True
    assert evaluator.exact_ap50(
        [],
        {},
        {},
        "volleyball",
    )["value"] is None
    oversized, _ = evaluator.match_frame(
        [{"bbox": {"x": 0.47, "y": 0.47, "width": 0.06, "height": 0.06}}],
        [
            {
                "bbox": {"x": 0.05, "y": 0.05, "width": 0.9, "height": 0.9},
                "confidence": 0.9,
            }
        ],
        {"width": 100, "height": 100},
        "volleyball",
        [],
        0.5,
    )
    assert oversized["tp"] == 0
    assert oversized["fp"] == 1

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        dataset_root = root / "dataset"
        fixture.build_campaign(dataset_root, include_uniform=True)
        validation_predictions = predictions(root, dataset_root, "validation")
        validation_report = evaluator.evaluate(
            dataset_root,
            validation_predictions,
        )
        assert validation_report["split"] == "validation"
        assert validation_report["locked_test"] is False
        assert validation_report["selected_operating_point"]["person"]["f1"] == 1
        assert validation_report["selected_operating_point"]["volleyball"]["f1"] == 1
        assert validation_report["counts"]["frames"] == 162
        assert set(
            validation_report["selected_operating_point_by_sampling_source"]
        ) == {"synthetic-blind-challenge", "uniform-control"}
        assert set(validation_report["ap50_by_sampling_source"]) == {
            "synthetic-blind-challenge",
            "uniform-control",
        }
        assert len(validation_report["annotation_snapshot_sha256"]) == 64
        assert len(validation_report["predictions_sha256"]) == 64

        wrong_policy = json.loads(validation_predictions.read_text())
        wrong_policy["inference"]["score_policy_sha256"] = "0" * 64
        write_json(validation_predictions, wrong_policy)
        expect_error(
            lambda: evaluator.evaluate(dataset_root, validation_predictions),
            "score policy",
        )
        validation_predictions = predictions(root, dataset_root, "validation")

        incomplete = json.loads(validation_predictions.read_text())
        incomplete["frames"].pop()
        write_json(validation_predictions, incomplete)
        expect_error(
            lambda: evaluator.evaluate(dataset_root, validation_predictions),
            "exactly match",
        )
        validation_predictions = predictions(root, dataset_root, "validation")

        fixture.install_locked_test_selection(
            dataset_root,
            validation_report,
            validation_predictions,
        )
        fixture.install_locked_test_selection(
            dataset_root,
            validation_report,
            validation_predictions,
            slot="incumbent-comparator",
        )
        test_predictions = predictions(root, dataset_root, "test")
        locked_report_path = root / "locked-test-report.json"
        ledger_path = (
            dataset_root / "evidence" / "locked-test-use-ledger.json"
        )
        canonical_empty_ledger = ledger_path.read_bytes()
        ledger_path.write_text(
            '{"schema_version":1,"uses":[]}\n',
            encoding="utf-8",
        )
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            ),
            "ledger bytes are not canonical",
        )
        ledger_path.write_bytes(canonical_empty_ledger)
        selected_path = (
            dataset_root / "evidence" / "selected-candidate.json"
        )
        selected_receipt = json.loads(selected_path.read_text())
        prediction_document = evaluator.validate_predictions(
            json.loads(test_predictions.read_text())
        )
        reservation = evaluator.record_locked_test_use(
            ledger_path,
            prediction_document,
            "selected-candidate",
            fixture.sha256(selected_path),
            fixture.sha256(test_predictions),
            selected_receipt["locked_test_use_ledger_initial_sha256"],
            root / "concurrency-a.json",
        )
        incumbent_path = (
            dataset_root / "evidence" / "incumbent-comparator.json"
        )
        expect_error(
            lambda: evaluator.record_locked_test_use(
                ledger_path,
                prediction_document,
                "incumbent-comparator",
                fixture.sha256(incumbent_path),
                fixture.sha256(test_predictions),
                selected_receipt[
                    "locked_test_use_ledger_initial_sha256"
                ],
                root / "concurrency-b.json",
            ),
            "still in progress",
        )
        evaluator.fail_reserved_locked_test_use(
            ledger_path,
            reservation,
            RuntimeError("synthetic pre-publication failure"),
        )
        assert json.loads(ledger_path.read_text())["uses"][0]["state"] == (
            "failed-after-open"
        )
        ledger_path.write_bytes(canonical_empty_ledger)
        reserved_resume_path = root / "reserved-resume-report.json"
        reserved = evaluator.record_locked_test_use(
            ledger_path,
            prediction_document,
            "selected-candidate",
            fixture.sha256(selected_path),
            fixture.sha256(test_predictions),
            selected_receipt["locked_test_use_ledger_initial_sha256"],
            reserved_resume_path,
        )
        assert evaluator.resume_locked_test_use(
            ledger_path,
            prediction_document,
            "selected-candidate",
            "0" * 64,
            fixture.sha256(test_predictions),
            selected_receipt["locked_test_use_ledger_initial_sha256"],
            reserved_resume_path,
        ) is None
        assert evaluator.resume_locked_test_use(
            ledger_path,
            prediction_document,
            "selected-candidate",
            fixture.sha256(selected_path),
            "0" * 64,
            selected_receipt["locked_test_use_ledger_initial_sha256"],
            reserved_resume_path,
        ) is None
        assert evaluator.resume_locked_test_use(
            ledger_path,
            prediction_document,
            "selected-candidate",
            fixture.sha256(selected_path),
            fixture.sha256(test_predictions),
            selected_receipt["locked_test_use_ledger_initial_sha256"],
            root / "wrong-resume-path.json",
        ) is None
        before_exact_resume = ledger_path.read_bytes()
        expect_error(
            lambda: evaluator.record_locked_test_use(
                ledger_path,
                prediction_document,
                "selected-candidate",
                fixture.sha256(selected_path),
                fixture.sha256(test_predictions),
                selected_receipt[
                    "locked_test_use_ledger_initial_sha256"
                ],
                root / "wrong-resume-path.json",
            ),
            "already opened",
        )
        assert ledger_path.read_bytes() == before_exact_resume
        assert reserved["state"] == "reserved"
        reserved_resume_report = evaluator.evaluate(
            dataset_root,
            test_predictions,
            split="test",
            selection_slot="selected-candidate",
            report_output=reserved_resume_path,
        )
        assert reserved_resume_report["locked_test_use_identity"]
        reserved_resume_ledger = json.loads(ledger_path.read_text())
        assert len(reserved_resume_ledger["uses"]) == 1
        assert reserved_resume_ledger["uses"][0]["state"] == "completed"
        assert reserved_resume_ledger["uses"][0]["recovered_at"] is not None
        ledger_path.write_bytes(canonical_empty_ledger)
        publishing_resume_path = root / "publishing-resume-report.json"
        original_atomic_bytes = evaluator.atomic_bytes
        evaluator.atomic_bytes = (
            lambda *_args, **_kwargs: (_ for _ in ()).throw(
                OSError("synthetic publication failure")
            )
        )
        try:
            evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=publishing_resume_path,
            )
        except OSError as error:
            assert "synthetic publication failure" in str(error)
        else:
            raise AssertionError("expected synthetic publication failure")
        finally:
            evaluator.atomic_bytes = original_atomic_bytes
        publishing_resume_ledger = json.loads(ledger_path.read_text())
        assert publishing_resume_ledger["uses"][0]["state"] == "publishing"
        assert not publishing_resume_path.exists()
        publishing_resume_report = evaluator.evaluate(
            dataset_root,
            test_predictions,
            split="test",
            selection_slot="selected-candidate",
            report_output=publishing_resume_path,
        )
        assert publishing_resume_report["locked_test_use_identity"]
        publishing_resume_ledger = json.loads(ledger_path.read_text())
        assert len(publishing_resume_ledger["uses"]) == 1
        assert publishing_resume_ledger["uses"][0]["state"] == "completed"
        assert publishing_resume_ledger["uses"][0]["recovered_at"] is not None
        ledger_path.write_bytes(canonical_empty_ledger)
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                report_output=locked_report_path,
            ),
            "requires --selection-slot",
        )
        selection = json.loads(
            (
                dataset_root
                / "evidence"
                / "selected-candidate.json"
            ).read_text()
        )
        report_path = dataset_root / selection["validation_report_path"]
        report_bytes = report_path.read_bytes()
        report_path.write_bytes(report_bytes + b" ")
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            ),
            "validation report hash mismatch",
        )
        report_path.write_bytes(report_bytes)
        retained_predictions_path = (
            dataset_root / selection["validation_predictions_path"]
        )
        retained_prediction_bytes = retained_predictions_path.read_bytes()
        retained_predictions_path.write_bytes(retained_prediction_bytes + b" ")
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            ),
            "validation predictions hash mismatch",
        )
        retained_predictions_path.write_bytes(retained_prediction_bytes)
        selection_path = (
            dataset_root / "evidence" / "selected-candidate.json"
        )
        manifest_path = dataset_root / "manifest.json"
        selection_bytes = selection_path.read_bytes()
        manifest_bytes = manifest_path.read_bytes()
        fabricated_report = json.loads(report_bytes)
        fabricated_report["selected_operating_point"]["person"]["f1"] = 0.123
        write_json(report_path, fabricated_report)
        fabricated_selection = json.loads(selection_bytes)
        fabricated_selection["validation_report_sha256"] = fixture.sha256(
            report_path
        )
        write_json(selection_path, fabricated_selection)
        fabricated_manifest = json.loads(manifest_bytes)
        fabricated_manifest["locked_test_selection_receipts"][
            "selected-candidate"
        ]["sha256"] = fixture.sha256(selection_path)
        write_json(manifest_path, fabricated_manifest)
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            ),
            "does not reproduce from retained evidence",
        )
        report_path.write_bytes(report_bytes)
        selection_path.write_bytes(selection_bytes)
        manifest_path.write_bytes(manifest_bytes)
        manifest = json.loads((dataset_root / "manifest.json").read_text())
        nonblind_validation = next(
            frame
            for frame in manifest["frames"]
            if frame["split"] == "validation"
            and frame["blind_iaa_required"] is False
            and frame["sampling_source"] != "uniform-control"
        )
        annotation_path = dataset_root / nonblind_validation["annotation_path"]
        annotation_bytes = annotation_path.read_bytes()
        annotation_path.write_bytes(annotation_bytes + b" ")
        refresh_ball_density(dataset_root)
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            ),
            "validation annotations changed after locked-test selection",
        )
        annotation_path.write_bytes(annotation_bytes)
        refresh_ball_density(dataset_root)
        test_frame = next(
            frame for frame in manifest["frames"] if frame["split"] == "test"
        )
        test_annotation_path = dataset_root / test_frame["annotation_path"]
        test_annotation_bytes = test_annotation_path.read_bytes()
        test_annotation_path.write_bytes(test_annotation_bytes + b" ")
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            ),
            "readiness receipt is stale",
        )
        test_annotation_path.write_bytes(test_annotation_bytes)
        assert json.loads(ledger_path.read_text())["uses"] == []
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=dataset_root / "evidence" / "new-test-report.json",
            ),
            "outside the private dataset",
        )
        symlink_report_path = root / "symlink-test-report.json"
        symlink_report_path.symlink_to(root / "unused-target.json")
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=symlink_report_path,
            ),
            "may not be a symlink",
        )
        assert json.loads(ledger_path.read_text())["uses"] == []

        original_complete = evaluator.complete_locked_test_use
        evaluator.complete_locked_test_use = (
            lambda *_args, **_kwargs: (_ for _ in ()).throw(
                RuntimeError("synthetic completion crash")
            )
        )
        try:
            evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            )
        except RuntimeError as error:
            assert "synthetic completion crash" in str(error)
        else:
            raise AssertionError("expected synthetic completion crash")
        finally:
            evaluator.complete_locked_test_use = original_complete
        failed_ledger = json.loads(ledger_path.read_text())
        assert failed_ledger["uses"][0]["state"] == "publishing"
        assert failed_ledger["uses"][0]["expected_report_sha256"] == (
            fixture.sha256(locked_report_path)
        )
        assert locked_report_path.is_file()
        published_bytes = locked_report_path.read_bytes()
        fabricated = json.loads(published_bytes)
        fabricated["selected_operating_point"]["person"]["f1"] = 0.123
        write_json(locked_report_path, fabricated)
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=locked_report_path,
            ),
            "already exists and is not recoverable",
        )
        assert json.loads(ledger_path.read_text())["uses"][0]["state"] == (
            "publishing"
        )
        locked_report_path.write_bytes(published_bytes)
        test_report = evaluator.evaluate(
            dataset_root,
            test_predictions,
            split="test",
            selection_slot="selected-candidate",
            report_output=locked_report_path,
        )
        assert test_report["locked_test_use_identity"]
        ledger = json.loads(ledger_path.read_text())
        assert ledger["uses"][0]["state"] == "completed"
        assert ledger["uses"][0]["report_sha256"] == fixture.sha256(
            locked_report_path
        )
        expect_error(
            lambda: evaluator.evaluate(
                dataset_root,
                test_predictions,
                split="test",
                selection_slot="selected-candidate",
                report_output=root / "duplicate-selected-candidate-report.json",
            ),
            "already opened",
        )
        incumbent_report_path = root / "incumbent-locked-test-report.json"
        incumbent_report = evaluator.evaluate(
            dataset_root,
            test_predictions,
            split="test",
            selection_slot="incumbent-comparator",
            report_output=incumbent_report_path,
        )
        assert incumbent_report["locked_test_use_identity"]
        ledger = json.loads(
            (
                dataset_root
                / "evidence"
                / "locked-test-use-ledger.json"
            ).read_text()
        )
        assert [item["slot"] for item in ledger["uses"]] == [
            "selected-candidate",
            "incumbent-comparator",
        ]
        assert all(item["state"] == "completed" for item in ledger["uses"])
        assert ledger["uses"][1]["report_sha256"] == fixture.sha256(
            incumbent_report_path
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        dataset_root = root / "dataset"
        fixture.build_campaign(
            dataset_root,
            evaluation_scope="denied",
            include_uniform=True,
        )
        path = predictions(root, dataset_root, "validation")
        expect_error(
            lambda: evaluator.evaluate(dataset_root, path),
            "validation_test_evaluation is not allowed",
        )

    print("Film Room Vision detector evaluator v2: PASS")


if __name__ == "__main__":
    main()
