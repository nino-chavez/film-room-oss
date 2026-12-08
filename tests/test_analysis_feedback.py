from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid
import zipfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import analysis_feedback  # noqa: E402
import filmroom  # noqa: E402
import lifecycle  # noqa: E402


EVENT = "Generated Feedback Audit"
CLIP = "GENERATED-001"
FRAME = b"\x89PNG\r\n\x1a\nfilm-room-generated-feedback-frame-v1"
FRAME_SHA = hashlib.sha256(FRAME).hexdigest()
SOURCE = b"generated-source-placeholder-v1"
SOURCE_SHA = hashlib.sha256(SOURCE).hexdigest()
IDENTITY = {
    "format": analysis_feedback.ANALYSIS_IDENTITY_FORMAT,
    "engine": {
        "name": "tests/generated-observer.py",
        "version": "generated-observer@1",
        "sha256": "1" * 64,
    },
    "models": [{
        "role": "generated-person-volleyball-pose",
        "name": "generated-model.bin",
        "sha256": "2" * 64,
    }],
    "runtime": {"python": "generated", "device": "synthetic"},
    "sampling": {"proxy_fps": 30, "sample_fps": 10},
    "input": {
        "source_sha256": SOURCE_SHA,
        "proxy_sha256": SOURCE_SHA,
        "proxy_name": "generated-source.mp4",
        "clip_start_s": 0,
        "clip_end_s": 8,
        "proxy_generation": {
            "name": "tests/generated-proxy-v1",
            "sha256": "3" * 64,
        },
    },
}

PACKAGE_CHILD = r"""
import json
import os
import sys
import time
import uuid
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(root / "pipeline"))
import analysis_feedback
import filmroom

mode = sys.argv[2]
db = Path(sys.argv[3])
destination = Path(sys.argv[4])
event = sys.argv[5]
correction_id = int(sys.argv[6])
submitted = sys.argv[7]
request_id = str(uuid.uuid4()) if submitted == "NEW" else submitted
stamp = None if sys.argv[8] == "-" else sys.argv[8]
marker = Path(sys.argv[9]) if sys.argv[9] != "-" else None
gate = Path(sys.argv[10]) if sys.argv[10] != "-" else None

if mode == "race":
    marker.write_text(str(os.getpid()))
    deadline = time.monotonic() + 15
    while not gate.exists():
        if time.monotonic() >= deadline:
            raise SystemExit("race gate timed out")
        time.sleep(0.01)

con = filmroom.open_database(db)
try:
    after_publish = None
    if mode == "crash":
        def crash(path):
            marker.write_text(json.dumps({"pid": os.getpid(), "path": str(path)}))
            os._exit(87)
        after_publish = crash
    result = analysis_feedback.create_package(
        con,
        event_name=event,
        correction_ids=[correction_id],
        request_id=request_id,
        destination=destination,
        created_at=stamp,
        after_publish=after_publish,
    )
    print(json.dumps({
        "pid": os.getpid(),
        "submitted_request_id": request_id,
        "result": result,
    }, sort_keys=True))
finally:
    con.close()
"""


def package_process_args(
    mode: str, db: Path, destination: Path, correction_id: int,
    request_id: str, stamp: str | None, marker: Path | None = None,
    gate: Path | None = None,
) -> list[str]:
    return [
        sys.executable, "-c", PACKAGE_CHILD, str(ROOT), mode, str(db),
        str(destination), EVENT, str(correction_id), request_id, stamp or "-",
        str(marker) if marker else "-", str(gate) if gate else "-",
    ]


def fake_frame(_row: sqlite3.Row, clip_time_s: float) -> dict:
    return {
        "png": FRAME,
        "frame_sha256": FRAME_SHA,
        "source_sha256": SOURCE_SHA,
        "clip_time_s": clip_time_s,
        "source_time_s": clip_time_s,
        "frame_time_s": clip_time_s,
        "frame_index": round(clip_time_s * 30),
        "width": 960,
        "height": 540,
    }


def seed_database(path: Path) -> sqlite3.Connection:
    source = path.parent / "generated-source.mp4"
    source.write_bytes(SOURCE)
    con = filmroom.open_database(path)
    source_id = con.execute(
        """INSERT INTO sources
             (path, content_hash, mode, duration_s, width, height, fps, event_name)
           VALUES (?, ?, 'per-play', 8, 960, 540, 30, ?)""",
        (str(source), SOURCE_SHA, EVENT),
    ).lastrowid
    clip_id = con.execute(
        """INSERT INTO clips
             (source_id, label, start_s, end_s, origin, proxy_path)
           VALUES (?, ?, 0, 8, 'operator-trigger', ?)""",
        (source_id, CLIP, str(source)),
    ).lastrowid
    analysis_feedback.record_analysis_identity(con, clip_id, IDENTITY)
    con.executemany(
        "INSERT INTO features (clip_id, name, value, provenance) VALUES (?, ?, ?, ?)",
        [
            (clip_id, "rank", 1, analysis_feedback.ORDER_SCORE_PROVENANCE),
            (clip_id, "score_story", 0.5,
             analysis_feedback.ORDER_SCORE_PROVENANCE),
        ],
    )
    con.commit()
    return con


def correction_payload(attempt: str, preview: dict) -> dict:
    return {
        "attempt_id": attempt,
        "label": CLIP,
        "clip_time_s": 2.4,
        "preview_frame_sha256": preview["frame_sha256"],
        "preview_analysis_sha256": preview["analysis_sha256"],
        "corrections": ["person-missed", "pose-not-usable"],
        "note": "Generated fixture only",
    }


def save_correction(con: sqlite3.Connection, attempt: str | None = None) -> dict:
    preview = analysis_feedback.prepare_frame(
        con, CLIP, 2.4, frame_provider=fake_frame
    )
    return analysis_feedback.record_correction(
        con,
        correction_payload(attempt or str(uuid.uuid4()), preview),
        frame_provider=fake_frame,
    )


def test_order_feedback_and_corrections_are_separate_append_only_records(
    tmp_path: Path,
) -> None:
    con = seed_database(tmp_path / "feedback.db")
    try:
        order = analysis_feedback.record_order_feedback(con, {
            "attempt_id": str(uuid.uuid4()),
            "label": CLIP,
            "reason": "too-early",
            "note": "Generated ordering case",
            "ordering_mode": "suggested",
            "grouping_mode": "none",
            "displayed_labels": [CLIP],
            "observed_position": 1,
        })
        assert order["reason"] == "too-early"
        assert con.execute("SELECT COUNT(*) FROM analysis_corrections").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0

        saved = save_correction(con)
        assert saved["review_status"] == "pending-local-review"
        assert saved["corrections"] == ["person-missed", "pose-not-usable"]
        assert con.execute("SELECT COUNT(*) FROM analysis_order_feedback").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0
        state = analysis_feedback.feedback_state(con, EVENT)
        assert state["order_feedback_count"] == 1
        assert state["ready_count"] == 1
        assert state["automatic_transfer"] is False

        portable = filmroom.export_document(con)
        exported = portable["tables"]["analysis_corrections"][0]
        assert exported["frame_png"] == {
            "stored_in_database": True,
            "bytes": len(FRAME),
            "sha256": FRAME_SHA,
        }
        json.dumps(portable)
    finally:
        con.close()


def test_analysis_identity_binds_inputs_and_refuses_rebinding_old_observations(
    tmp_path: Path,
) -> None:
    first = json.loads(json.dumps(IDENTITY))
    second = json.loads(json.dumps(IDENTITY))
    second["input"]["proxy_sha256"] = "4" * 64
    first_canonical, first_sha = analysis_feedback.validate_analysis_identity(first)
    second_canonical, second_sha = analysis_feedback.validate_analysis_identity(second)
    assert first_canonical != second_canonical
    assert first_sha != second_sha

    con = seed_database(tmp_path / "feedback.db")
    try:
        clip_id = con.execute(
            "SELECT id FROM clips WHERE label=?", (CLIP,)
        ).fetchone()[0]
        before_features = [tuple(row) for row in con.execute(
            "SELECT name, value, provenance FROM features WHERE clip_id=? ORDER BY id",
            (clip_id,),
        )]
        changed = json.loads(json.dumps(IDENTITY))
        changed["engine"]["sha256"] = "5" * 64
        with pytest.raises(
            analysis_feedback.FeedbackError, match="different exact analysis identity"
        ):
            analysis_feedback.record_analysis_identity(con, clip_id, changed)
        assert con.execute(
            "SELECT COUNT(*) FROM analysis_identities WHERE clip_id=?", (clip_id,)
        ).fetchone()[0] == 1
        assert [tuple(row) for row in con.execute(
            "SELECT name, value, provenance FROM features WHERE clip_id=? ORDER BY id",
            (clip_id,),
        )] == before_features

        source = tmp_path / "unbound-source.mp4"
        source.write_bytes(b"generated-unbound-source")
        source_id = con.execute(
            """INSERT INTO sources
                 (path, content_hash, mode, duration_s, event_name)
               VALUES (?, ?, 'per-play', 3, ?)""",
            (str(source), hashlib.sha256(source.read_bytes()).hexdigest(), EVENT),
        ).lastrowid
        unbound_id = con.execute(
            """INSERT INTO clips
                 (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, 'UNBOUND-001', 0, 3, 'operator-trigger', ?)""",
            (source_id, str(source)),
        ).lastrowid
        con.execute(
            "INSERT INTO features (clip_id,name,value,provenance) VALUES (?,?,?,?)",
            (unbound_id, "rank", 7, analysis_feedback.ORDER_SCORE_PROVENANCE),
        )
        with pytest.raises(
            analysis_feedback.FeedbackError, match="without an exact identity"
        ):
            analysis_feedback.record_analysis_identity(con, unbound_id, IDENTITY)
        assert con.execute(
            "SELECT COUNT(*) FROM analysis_identities WHERE clip_id=?", (unbound_id,)
        ).fetchone()[0] == 0
    finally:
        con.close()


def test_ordering_snapshot_binds_values_derank_state_membership_and_position(
    tmp_path: Path,
) -> None:
    con = seed_database(tmp_path / "feedback.db")
    try:
        selected = con.execute(
            "SELECT id FROM clips WHERE label=?", (CLIP,)
        ).fetchone()[0]
        other_source = tmp_path / "generated-source-2.mp4"
        other_source.write_bytes(b"generated-source-two")
        other_source_id = con.execute(
            """INSERT INTO sources
                 (path, content_hash, mode, duration_s, event_name)
               VALUES (?, ?, 'per-play', 8, ?)""",
            (str(other_source), hashlib.sha256(other_source.read_bytes()).hexdigest(), EVENT),
        ).lastrowid
        other = con.execute(
            """INSERT INTO clips
                 (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, 'GENERATED-002', 0, 8, 'operator-trigger', ?)""",
            (other_source_id, str(other_source)),
        ).lastrowid
        con.execute(
            "INSERT INTO features (clip_id,name,value,provenance) VALUES (?,?,?,?)",
            (other, "rank", 2, analysis_feedback.ORDER_SCORE_PROVENANCE),
        )
        con.commit()

        base_json, base_sha, base_position = analysis_feedback._ordering_identity(
            con, selected
        )
        assert base_position == 1
        base = json.loads(base_json)
        assert base["ordered_clip_ids"] == [selected, other]
        assert base["inputs"][0]["rank_inputs"][0]["value"] == 1

        con.execute(
            """UPDATE features SET value=3
               WHERE clip_id=? AND name='rank' AND provenance=?""",
            (selected, analysis_feedback.ORDER_SCORE_PROVENANCE),
        )
        rank_json, rank_sha, rank_position = analysis_feedback._ordering_identity(
            con, selected
        )
        assert rank_sha != base_sha and rank_position == 2
        assert json.loads(rank_json)["ordered_clip_ids"] == [other, selected]

        con.execute(
            """INSERT INTO events
                 (source_id, clip_id, type, start_s, payload, provenance)
               VALUES (?, ?, 'action_tag', 0, ?, 'generated-detector@1')""",
            (other_source_id, other, '{"tag":"service_error"}'),
        )
        _, tag_sha, _ = analysis_feedback._ordering_identity(con, selected)
        assert tag_sha != rank_sha

        con.execute(
            """INSERT INTO reviews (clip_id, queue, decision, rationale)
               VALUES (?, 'reel', 'pick', 'generated highlight state')""",
            (other,),
        )
        _, review_sha, _ = analysis_feedback._ordering_identity(con, selected)
        assert review_sha != tag_sha

        third_source = tmp_path / "generated-source-3.mp4"
        third_source.write_bytes(b"generated-source-three")
        third_source_id = con.execute(
            """INSERT INTO sources
                 (path, content_hash, mode, duration_s, event_name)
               VALUES (?, ?, 'per-play', 8, ?)""",
            (str(third_source), hashlib.sha256(third_source.read_bytes()).hexdigest(), EVENT),
        ).lastrowid
        third = con.execute(
            """INSERT INTO clips
                 (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, 'AAA-GENERATED', 0, 8, 'operator-trigger', ?)""",
            (third_source_id, str(third_source)),
        ).lastrowid
        con.execute(
            "INSERT INTO features (clip_id,name,value,provenance) VALUES (?,?,?,?)",
            (third, "rank", 3, analysis_feedback.ORDER_SCORE_PROVENANCE),
        )
        membership_json, membership_sha, _ = analysis_feedback._ordering_identity(
            con, selected
        )
        assert membership_sha != review_sha
        membership = json.loads(membership_json)
        assert membership["ordered_clip_ids"].index(third) < (
            membership["ordered_clip_ids"].index(selected)
        ), "equal-rank clips must use the recorded label tie-break"

        with pytest.raises(analysis_feedback.FeedbackError, match="requires Suggested"):
            analysis_feedback.record_order_feedback(con, {
                "attempt_id": str(uuid.uuid4()), "label": CLIP,
                "reason": "too-late", "note": "generated capture-mode refusal",
                "ordering_mode": "capture", "grouping_mode": "none",
            })
    finally:
        con.close()


def test_capture_order_and_historical_feedback_identity_keep_utf8_label_ties(
    tmp_path: Path,
) -> None:
    labels = [CLIP, "a", "á", "B", "Z"]
    expected = sorted(labels, key=lambda value: value.encode("utf-8"))
    app = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    start = app.index("const reviewLabelKey =")
    end = app.index("const captureClips =", start)
    comparator = app[start:end]
    node = subprocess.run(
        [
            "node", "-e",
            f"{comparator}\nconsole.log(JSON.stringify("
            f"{json.dumps(labels, ensure_ascii=False)}.sort(compareReviewLabels)));",
        ],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    assert json.loads(node.stdout) == expected

    con = seed_database(tmp_path / "feedback.db")
    try:
        selected = con.execute(
            "SELECT id FROM clips WHERE label=?", (CLIP,)
        ).fetchone()[0]
        con.execute(
            """UPDATE features SET value=5
               WHERE clip_id=? AND name='rank' AND provenance=?""",
            (selected, analysis_feedback.ORDER_SCORE_PROVENANCE),
        )
        for index, label in enumerate(labels[1:], start=1):
            source = tmp_path / f"unicode-{index}.mp4"
            source.write_bytes(f"generated-unicode-{index}".encode())
            source_id = con.execute(
                """INSERT INTO sources
                     (path, content_hash, mode, duration_s, event_name)
                   VALUES (?, ?, 'per-play', 8, ?)""",
                (str(source), hashlib.sha256(source.read_bytes()).hexdigest(), EVENT),
            ).lastrowid
            clip_id = con.execute(
                """INSERT INTO clips
                     (source_id, label, start_s, end_s, origin, proxy_path)
                   VALUES (?, ?, 0, 8, 'operator-trigger', ?)""",
                (source_id, label, str(source)),
            ).lastrowid
            con.execute(
                "INSERT INTO features (clip_id,name,value,provenance) VALUES (?,?,?,?)",
                (clip_id, "rank", 5, analysis_feedback.ORDER_SCORE_PROVENANCE),
            )
        identity_json, _, _ = analysis_feedback._ordering_identity(con, selected)
        identity = json.loads(identity_json)
        by_id = {item["clip_id"]: item["label"] for item in identity["inputs"]}
        actual = [by_id[item] for item in identity["ordered_clip_ids"]]
        assert actual == expected
        for item in identity["inputs"]:
            assert item["label_utf8_key"] == item["label"].encode("utf-8").hex()
    finally:
        con.close()


def test_failed_save_adds_no_record_and_exact_retry_is_idempotent(tmp_path: Path) -> None:
    con = seed_database(tmp_path / "feedback.db")
    attempt = str(uuid.uuid4())
    preview = analysis_feedback.prepare_frame(con, CLIP, 2.4, frame_provider=fake_frame)
    payload = correction_payload(attempt, preview)

    def fail_frame(_row: sqlite3.Row, _time: float) -> dict:
        raise analysis_feedback.FeedbackError("generated save failure", status=503)

    try:
        with pytest.raises(analysis_feedback.FeedbackError, match="generated save failure"):
            analysis_feedback.record_correction(
                con, payload, frame_provider=fail_frame
            )
        assert con.execute("SELECT COUNT(*) FROM analysis_corrections").fetchone()[0] == 0

        first = analysis_feedback.record_correction(
            con, payload, frame_provider=fake_frame
        )
        replay = analysis_feedback.record_correction(
            con, payload, frame_provider=fail_frame
        )
        assert replay == first
        assert con.execute("SELECT COUNT(*) FROM analysis_corrections").fetchone()[0] == 1

        changed = dict(payload, note="Different retry content")
        with pytest.raises(analysis_feedback.FeedbackError, match="different content"):
            analysis_feedback.record_correction(
                con, changed, frame_provider=fake_frame
            )
        assert con.execute("SELECT COUNT(*) FROM analysis_corrections").fetchone()[0] == 1
    finally:
        con.close()


def test_stale_preview_and_missing_analysis_identity_fail_closed(tmp_path: Path) -> None:
    con = seed_database(tmp_path / "feedback.db")
    try:
        preview = analysis_feedback.prepare_frame(con, CLIP, 2.4, frame_provider=fake_frame)
        stale = correction_payload(str(uuid.uuid4()), preview)
        stale["preview_frame_sha256"] = "3" * 64
        with pytest.raises(analysis_feedback.FeedbackError, match="changed after preview"):
            analysis_feedback.record_correction(con, stale, frame_provider=fake_frame)
        assert con.execute("SELECT COUNT(*) FROM analysis_corrections").fetchone()[0] == 0

        con.execute("DELETE FROM analysis_identities")
        con.commit()
        with pytest.raises(analysis_feedback.FeedbackError, match="predates exact") as error:
            analysis_feedback.prepare_frame(con, CLIP, 2.4, frame_provider=fake_frame)
        assert str(error.value) == (
            "this clip predates exact analysis-version records; frame reports remain "
            "unavailable until a future versioned reanalysis path can bind new "
            "observations without replacing the existing ones"
        )
    finally:
        con.close()


def test_unscoreable_analysis_still_persists_exact_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "camera"
    proxies = tmp_path / "proxies"
    source.mkdir()
    proxies.mkdir()
    clip = source / "UNSCOREABLE-001.mp4"
    clip.write_bytes(SOURCE)
    proxy = proxies / "UNSCOREABLE-001.mp4"
    proxy.write_bytes(SOURCE)
    identity = json.loads(json.dumps(IDENTITY))
    identity["input"].update({
        "proxy_name": proxy.name,
        "clip_end_s": 4,
    })
    records = tmp_path / "features.json"
    records.write_text(json.dumps([{
        "clip": "UNSCOREABLE-001",
        "duration_s": 4,
        "features": {"subject_size_at_apex": None},
        "analysis_identity": identity,
        "unscoreable": True,
    }]))
    monkeypatch.setattr(filmroom, "ffprobe", lambda _path: {
        "duration_s": 4, "width": 960, "height": 540, "fps": 30,
    })
    con = filmroom.open_database(tmp_path / "unscoreable.db")
    try:
        filmroom.ingest_clips(
            con, source, records, proxies, None,
            event_name="Generated Unscoreable Audit", raw_globs=["*.mp4"],
        )
        clip_id = con.execute(
            "SELECT id FROM clips WHERE label='UNSCOREABLE-001'"
        ).fetchone()["id"]
        assert con.execute(
            "SELECT COUNT(*) FROM analysis_identities WHERE clip_id=?", (clip_id,)
        ).fetchone()[0] == 1
        assert con.execute(
            "SELECT COUNT(*) FROM features WHERE clip_id=?", (clip_id,)
        ).fetchone()[0] == 0
    finally:
        con.close()


def test_ingest_refuses_mismatched_analyzed_proxy_without_binding_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "camera"
    proxies = tmp_path / "proxies"
    source.mkdir()
    proxies.mkdir()
    clip = source / "MISMATCH-001.mp4"
    clip.write_bytes(SOURCE)
    proxy = proxies / "MISMATCH-001.mp4"
    proxy.write_bytes(b"different-generated-proxy")
    identity = json.loads(json.dumps(IDENTITY))
    identity["input"].update({
        "proxy_name": proxy.name,
        "clip_end_s": 4,
    })
    records = tmp_path / "features.json"
    records.write_text(json.dumps([{
        "clip": "MISMATCH-001",
        "duration_s": 4,
        "features": {"subject_size_at_apex": None},
        "analysis_identity": identity,
        "unscoreable": True,
    }]))
    monkeypatch.setattr(filmroom, "ffprobe", lambda _path: {
        "duration_s": 4, "width": 960, "height": 540, "fps": 30,
    })
    con = filmroom.open_database(tmp_path / "mismatch.db")
    try:
        with pytest.raises(SystemExit, match="analyzed proxy does not match"):
            filmroom.ingest_clips(
                con, source, records, proxies, None,
                event_name="Generated Mismatch Audit", raw_globs=["*.mp4"],
            )
        con.rollback()
        assert con.execute("SELECT COUNT(*) FROM analysis_identities").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM features").fetchone()[0] == 0
    finally:
        con.close()


def test_package_is_bounded_hash_verified_and_does_not_mutate_correction(
    tmp_path: Path,
) -> None:
    con = seed_database(tmp_path / "feedback.db")
    try:
        analysis_feedback.record_order_feedback(con, {
            "attempt_id": str(uuid.uuid4()), "label": CLIP,
            "reason": "explanation-mismatch", "note": "Generated order note",
            "ordering_mode": "suggested", "grouping_mode": "none",
            "displayed_labels": [CLIP], "observed_position": 1,
        })
        correction = save_correction(con)
        before = bytes(con.execute(
            "SELECT frame_png FROM analysis_corrections WHERE id = ?",
            (correction["id"],),
        ).fetchone()[0])
        result = analysis_feedback.create_package(
            con,
            event_name=EVENT,
            correction_ids=[correction["id"]],
            request_id=str(uuid.uuid4()),
            destination=tmp_path / "finished",
            created_at="2026-08-02T12:00:00+00:00",
        )
        package = Path(result["package_path"])
        assert package.is_file()
        assert hashlib.sha256(package.read_bytes()).hexdigest() == result["package_sha256"]
        with zipfile.ZipFile(package) as archive:
            assert set(archive.namelist()) == {
                "corrections.json", f"frames/{FRAME_SHA}.png", "manifest.json",
            }
            manifest = json.loads(archive.read("manifest.json"))
            records = json.loads(archive.read("corrections.json"))["records"]
            assert archive.read(f"frames/{FRAME_SHA}.png") == FRAME
        assert manifest["source_video_included"] is False
        assert manifest["review_decisions_included"] is False
        assert manifest["review_rationales_included"] is False
        assert manifest["order_feedback_included"] is False
        assert manifest["validation_or_locked_test_included"] is False
        assert manifest["automatic_transfer"] is False
        assert records[0]["review_status"] == "pending-local-review"
        assert "frame_png" not in records[0]
        assert bytes(con.execute(
            "SELECT frame_png FROM analysis_corrections WHERE id = ?",
            (correction["id"],),
        ).fetchone()[0]) == before
        state = analysis_feedback.feedback_state(con, EVENT)
        assert state["ready_count"] == 0
        assert state["total_corrections"] == 1
        assert state["order_feedback_count"] == 1
    finally:
        con.close()


def test_lifecycle_backup_retains_exact_still_inside_database(tmp_path: Path) -> None:
    db = tmp_path / "feedback.db"
    con = seed_database(db)
    correction = save_correction(con)
    con.close()
    backup = lifecycle.create_backup(
        db, tmp_path / "operator.json", tmp_path / "brand.json"
    )
    manifest, payloads = lifecycle.validate_backup(backup)
    restored = tmp_path / "restored.db"
    restored.write_bytes(payloads[lifecycle.DB_NAME])
    check = sqlite3.connect(restored)
    try:
        row = check.execute(
            "SELECT frame_png, frame_sha256 FROM analysis_corrections WHERE id=?",
            (correction["id"],),
        ).fetchone()
        assert bytes(row[0]) == FRAME
        assert row[1] == FRAME_SHA
        assert manifest["table_counts"]["analysis_corrections"] == 1
    finally:
        check.close()


def _prepared_database(root: Path, correction_attempt: str) -> tuple[Path, int]:
    db = root / "feedback.db"
    con = seed_database(db)
    correction = save_correction(con, correction_attempt)
    correction_id = correction["id"]
    con.close()
    return db, correction_id


def test_fresh_process_split_run_matches_uninterrupted_package_bytes(
    tmp_path: Path,
) -> None:
    correction_attempt = str(uuid.uuid4())
    package_request = str(uuid.uuid4())
    stamp = "2026-08-02T12:00:00+00:00"
    base_root = tmp_path / "base"
    full_root = tmp_path / "full"
    split_root = tmp_path / "split"
    base_root.mkdir()
    full_root.mkdir()
    split_root.mkdir()
    base_db, correction_id = _prepared_database(base_root, correction_attempt)
    full_db = full_root / "feedback.db"
    split_db = split_root / "feedback.db"
    shutil.copy2(base_db, full_db)
    shutil.copy2(base_db, split_db)

    full_run = subprocess.run(
        package_process_args(
            "run", full_db, full_root / "finished", correction_id,
            package_request, stamp,
        ),
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    full_doc = json.loads(full_run.stdout.strip().splitlines()[-1])

    crash_marker = split_root / "published.json"
    crashed = subprocess.run(
        package_process_args(
            "crash", split_db, split_root / "finished", correction_id,
            package_request, stamp, crash_marker,
        ),
        cwd=ROOT, text=True, capture_output=True,
    )
    assert crashed.returncode == 87, crashed.stderr
    crash_doc = json.loads(crash_marker.read_text())
    package_root = split_root / "finished" / f"{filmroom.APP_NAME} Analysis Feedback"
    interrupted_zips = list(package_root.glob("*.zip"))
    interrupted_pending = list(package_root.glob(".*.pending"))
    assert len(interrupted_zips) == 1
    assert len(interrupted_pending) == 1
    assert interrupted_zips[0].stat().st_ino == interrupted_pending[0].stat().st_ino

    resumed_run = subprocess.run(
        package_process_args(
            "run", split_db, split_root / "finished", correction_id,
            "NEW", None,
        ),
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    resumed_doc = json.loads(resumed_run.stdout.strip().splitlines()[-1])
    full_result = full_doc["result"]
    split_result = resumed_doc["result"]
    assert len({full_doc["pid"], crash_doc["pid"], resumed_doc["pid"]}) == 3
    assert resumed_doc["submitted_request_id"] != package_request
    assert split_result["request_id"] == package_request
    assert Path(full_result["package_path"]).read_bytes() == Path(
        split_result["package_path"]
    ).read_bytes()
    assert full_result["package_sha256"] == split_result["package_sha256"]
    assert full_result["manifest_sha256"] == split_result["manifest_sha256"]
    assert len(list(package_root.glob("*.zip"))) == 1
    assert list(package_root.glob(".*.pending")) == []

    resumed = filmroom.open_database(split_db)
    try:
        assert resumed.execute(
            "SELECT COUNT(*) FROM analysis_feedback_package_intents"
        ).fetchone()[0] == 1
        assert resumed.execute(
            "SELECT COUNT(*) FROM analysis_feedback_packages"
        ).fetchone()[0] == 1
        assert resumed.execute(
            "SELECT COUNT(*) FROM analysis_feedback_package_items"
        ).fetchone()[0] == 1
    finally:
        resumed.close()


def test_two_fresh_processes_converge_on_one_package_intent_and_artifact(
    tmp_path: Path,
) -> None:
    db, correction_id = _prepared_database(tmp_path, str(uuid.uuid4()))
    destination = tmp_path / "finished"
    gate = tmp_path / "race-go"
    ready_one = tmp_path / "ready-one"
    ready_two = tmp_path / "ready-two"
    stamp = "2026-08-02T12:30:00+00:00"
    processes = [
        subprocess.Popen(
            package_process_args(
                "race", db, destination, correction_id, "NEW", stamp,
                ready, gate,
            ),
            cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        for ready in (ready_one, ready_two)
    ]
    deadline = time.monotonic() + 15
    while not (ready_one.exists() and ready_two.exists()):
        if time.monotonic() >= deadline:
            for process in processes:
                process.kill()
            raise AssertionError("fresh-process package race did not reach the gate")
        time.sleep(0.01)
    gate.write_text("go")
    outputs = [process.communicate(timeout=30) for process in processes]
    for process, (_stdout, stderr) in zip(processes, outputs):
        assert process.returncode == 0, stderr
    documents = [json.loads(stdout.strip().splitlines()[-1]) for stdout, _ in outputs]
    assert documents[0]["submitted_request_id"] != documents[1]["submitted_request_id"]
    assert documents[0]["result"]["request_id"] == documents[1]["result"]["request_id"]
    assert documents[0]["result"]["package_sha256"] == documents[1]["result"]["package_sha256"]
    assert documents[0]["result"]["package_path"] == documents[1]["result"]["package_path"]
    package_root = destination / f"{filmroom.APP_NAME} Analysis Feedback"
    assert len(list(package_root.glob("*.zip"))) == 1
    assert list(package_root.glob(".*.pending")) == []
    con = filmroom.open_database(db)
    try:
        for table in (
            "analysis_feedback_package_intents",
            "analysis_feedback_packages",
            "analysis_feedback_package_items",
        ):
            assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 1
    finally:
        con.close()


def test_recovery_refuses_self_consistent_but_noncanonical_zip(
    tmp_path: Path,
) -> None:
    con = seed_database(tmp_path / "feedback.db")
    correction = save_correction(con)
    request_id = str(uuid.uuid4())
    published: list[Path] = []

    def interrupt(path: Path) -> None:
        published.append(path)
        raise RuntimeError("generated interruption after publication")

    try:
        with pytest.raises(RuntimeError, match="generated interruption"):
            analysis_feedback.create_package(
                con, event_name=EVENT, correction_ids=[correction["id"]],
                request_id=request_id, destination=tmp_path / "finished",
                created_at="2026-08-02T13:00:00+00:00",
                after_publish=interrupt,
            )
        target = published[0]
        with zipfile.ZipFile(target) as archive:
            entries = {
                name: archive.read(name)
                for name in archive.namelist()
                if name != "manifest.json"
            }
            forged_manifest = json.loads(archive.read("manifest.json"))
        entries["secret.mp4"] = b"generated-disallowed-member"
        forged_manifest["source_video_included"] = True
        forged_manifest["files"] = [
            {
                "path": name,
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
            for name, payload in sorted(entries.items())
        ]
        entries["manifest.json"] = analysis_feedback._json_bytes(forged_manifest)
        target.write_bytes(analysis_feedback._zip_bytes(entries))
        with zipfile.ZipFile(target) as archive:
            declared = json.loads(archive.read("manifest.json"))
            actual = {
                name: archive.read(name)
                for name in archive.namelist()
                if name != "manifest.json"
            }
        assert declared["source_video_included"] is True
        assert [item["path"] for item in declared["files"]] == sorted(actual)
        assert all(
            item["bytes"] == len(actual[item["path"]])
            and item["sha256"] == hashlib.sha256(actual[item["path"]]).hexdigest()
            for item in declared["files"]
        )
        crafted = target.read_bytes()
        with pytest.raises(analysis_feedback.FeedbackError, match="does not match"):
            analysis_feedback.create_package(
                con, event_name=EVENT, correction_ids=[correction["id"]],
                request_id=str(uuid.uuid4()), destination=tmp_path / "finished",
            )
        assert target.read_bytes() == crafted
        assert con.execute(
            "SELECT COUNT(*) FROM analysis_feedback_packages"
        ).fetchone()[0] == 0
        assert con.execute(
            "SELECT COUNT(*) FROM analysis_feedback_package_items"
        ).fetchone()[0] == 0
        assert analysis_feedback.feedback_state(con, EVENT)["ready_count"] == 1
    finally:
        con.close()


def test_package_publication_never_overwrites_conflicting_destination(
    tmp_path: Path,
) -> None:
    con = seed_database(tmp_path / "feedback.db")
    correction = save_correction(con)
    request_id = str(uuid.uuid4())
    root = tmp_path / "finished" / f"{filmroom.APP_NAME} Analysis Feedback"
    root.mkdir(parents=True)
    target = root / (
        f"film-room-analysis-feedback-generated-feedback-audit-{request_id[:8]}.zip"
    )
    original = b"generated-conflicting-package"
    target.write_bytes(original)
    try:
        with pytest.raises(analysis_feedback.FeedbackError, match="does not match"):
            analysis_feedback.create_package(
                con, event_name=EVENT, correction_ids=[correction["id"]],
                request_id=request_id, destination=tmp_path / "finished",
            )
        assert target.read_bytes() == original
        assert con.execute(
            "SELECT COUNT(*) FROM analysis_feedback_packages"
        ).fetchone()[0] == 0
    finally:
        con.close()
