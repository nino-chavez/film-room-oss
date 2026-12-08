from __future__ import annotations

import argparse
import csv
import http.client
import json
import os
import shutil
import sqlite3
import threading
import time
from pathlib import Path

import pytest

import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import export_clipmap  # noqa: E402
import handoff_package  # noqa: E402
import jobs  # noqa: E402
import serve  # noqa: E402


def read_members(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def seed_package(tmp_path: Path) -> tuple[Path, dict[str, Path]]:
    db = tmp_path / "filmroom.db"
    con = sqlite3.connect(db)
    con.executescript((ROOT / "pipeline/schema.sql").read_text(encoding="utf-8"))
    sources = {}
    for index, (label, decision) in enumerate(
        (("KEEP-001", "keep"), ("HIGH-001", "pick"),
         ("REJECT-001", "reject"), ("UNDECIDED-001", "undecided")),
        1,
    ):
        source = tmp_path / "sources" / f"{label}.MP4"
        source.parent.mkdir(exist_ok=True)
        source.write_bytes((label.encode("ascii") + b"\0") * 64)
        sources[label] = source
        source_id = con.execute(
            """INSERT INTO sources
               (path, content_hash, mode, duration_s, width, height, fps,
                shot_date, captured_at, event_name)
               VALUES (?, ?, 'per-play', 6, 1080, 1920, 30,
                       '2026-07-28', ?, 'Package Audit')""",
            (str(source), f"hash-{index}", f"2026-07-28T10:0{index}:00-05:00"),
        ).lastrowid
        clip_id = con.execute(
            """INSERT INTO clips
               (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, ?, 0, 6, 'operator-trigger', ?)""",
            (source_id, label, str(source)),
        ).lastrowid
        con.execute(
            """INSERT INTO reviews (clip_id, queue, decision, rationale)
               VALUES (?, 'reel', ?, ?)""",
            (clip_id, decision, f"{decision} rationale"),
        )
        if label == "KEEP-001":
            con.execute(
                """INSERT INTO events
                   (source_id, clip_id, type, start_s, payload, provenance)
                   VALUES (?, ?, 'action_tag', 0, '{"tag":"detector-only"}',
                           'exp4_detectors.py@v1')""",
                (source_id, clip_id),
            )
        if label == "HIGH-001":
            con.execute(
                """INSERT INTO events
                   (source_id, clip_id, type, start_s, payload, provenance)
                   VALUES (?, ?, 'action_tag', 0, '{"tag":"rally"}',
                           'mine_rationales@contract')""",
                (source_id, clip_id),
            )
    con.commit()
    con.close()
    return db, sources


def args(db: Path, destination: Path, mode: str) -> argparse.Namespace:
    return argparse.Namespace(
        db=db,
        event="Package Audit",
        mode=mode,
        dest=destination,
        package_name="Package Audit — editor handoff",
        include_highlights=True,
        include_matches=True,
        include_tags=True,
    )


def manifest_args(db: Path, manifest: dict) -> argparse.Namespace:
    return argparse.Namespace(
        db=db,
        job_manifest=json.dumps(manifest),
        job_id=None,
        manifest_digest=None,
    )


def test_local_and_portable_packages_preserve_membership_and_authority(
    tmp_path: Path,
) -> None:
    db, sources = seed_package(tmp_path)

    local_root = handoff_package.build(args(db, tmp_path / "local", "local"))
    media = sorted((local_root / "Media").iterdir())
    assert len(media) == 2
    assert all(item.is_symlink() for item in media)
    assert {item.resolve() for item in media} == {
        sources["KEEP-001"], sources["HIGH-001"]
    }
    assert not (local_root / "Selections/Confirmed tags/detector-only").exists()
    confirmed = (
        local_root / "Selections/Confirmed tags/rally/members.csv"
    )
    assert confirmed.is_file()
    columns, confirmed_rows = read_members(confirmed)
    assert columns == ["clip_id", "media_path"]
    expected_highlight_id = sqlite3.connect(db).execute(
        "SELECT id FROM clips WHERE label = 'HIGH-001'"
    ).fetchone()[0]
    assert confirmed_rows == [{
        "clip_id": str(expected_highlight_id),
        "media_path": "Media/HIGH-001.MP4",
    }]

    highlights = local_root / "Selections/Highlights/members.csv"
    highlight_columns, highlight_rows = read_members(highlights)
    assert highlight_columns == ["clip_id", "media_path"]
    assert highlight_rows == confirmed_rows

    manifest = json.loads((local_root / "handoff-manifest.json").read_text())
    assert manifest["media"] == {
        "total": 2,
        "unique_files": 2,
        "keep": 1,
        "highlight": 1,
        "verified": False,
    }
    assert manifest["decision_rows"] == 3
    assert manifest["reject_rows"] == 1
    assert manifest["organization"]["detector_only_excluded"] is True

    csv_text = (local_root / f"Package Audit-clip-map-v{export_clipmap.CONTRACT_VERSION}.csv").read_text()
    assert "UNDECIDED-001" not in csv_text
    assert "detector-only" not in csv_text
    assert "rally" in csv_text

    portable_root = handoff_package.build(
        args(db, tmp_path / "portable", "portable")
    )
    portable_media = sorted((portable_root / "Media").iterdir())
    assert len(portable_media) == 2
    assert all(item.is_file() and not item.is_symlink() for item in portable_media)
    assert portable_media[0].read_bytes() in {
        sources["KEEP-001"].read_bytes(),
        sources["HIGH-001"].read_bytes(),
    }
    portable_manifest = json.loads(
        (portable_root / "handoff-manifest.json").read_text()
    )
    assert portable_manifest["media"]["verified"] is True


def test_match_organization_uses_between_matches_before_first_active_boundary(
    tmp_path: Path,
) -> None:
    db, _sources = seed_package(tmp_path)
    con = sqlite3.connect(db)
    high = con.execute(
        """SELECT c.id, c.source_id FROM clips c
           WHERE c.label = 'HIGH-001'"""
    ).fetchone()
    con.execute(
        """INSERT INTO events
           (source_id, clip_id, type, start_s, payload, provenance)
           VALUES (?, ?, 'match_boundary', 0,
                   '{"on":true,"match":2}', 'operator@review')""",
        high,
    )
    con.commit()
    con.close()

    root = handoff_package.build(args(db, tmp_path / "matches", "local"))
    between_columns, between = read_members(
        root / "Selections/By match/Between matches/members.csv"
    )
    match_columns, match = read_members(
        root / "Selections/By match/Match 02/members.csv"
    )
    assert between_columns == match_columns == ["clip_id", "media_path"]
    assert [row["media_path"] for row in between] == ["Media/KEEP-001.MP4"]
    assert [row["media_path"] for row in match] == ["Media/HIGH-001.MP4"]


def test_match_organization_is_omitted_without_an_active_boundary(
    tmp_path: Path,
) -> None:
    db, _sources = seed_package(tmp_path)
    con = sqlite3.connect(db)
    keep = con.execute(
        """SELECT c.id, c.source_id FROM clips c
           WHERE c.label = 'KEEP-001'"""
    ).fetchone()
    con.execute(
        """INSERT INTO events
           (source_id, clip_id, type, start_s, payload, provenance)
           VALUES (?, ?, 'match_boundary', 0,
                   '{"on":true,"match":1}', 'operator@review')""",
        keep,
    )
    con.execute(
        """INSERT INTO events
           (source_id, clip_id, type, start_s, payload, provenance)
           VALUES (?, ?, 'match_boundary', 0,
                   '{"on":false,"match":1}', 'operator@review')""",
        keep,
    )
    con.commit()
    con.close()

    root = handoff_package.build(args(db, tmp_path / "no-match", "local"))
    assert not (root / "Selections/By match").exists()


def test_completed_packages_use_collision_free_versioned_roots(
    tmp_path: Path,
) -> None:
    db, _sources = seed_package(tmp_path)
    destination = tmp_path / "versions"
    destination.mkdir()
    occupied = destination / "Package Audit — editor handoff"
    occupied.mkdir()
    sentinel = occupied / "belongs-to-another-package.txt"
    sentinel.write_text("preserve me", encoding="utf-8")

    package_args = args(db, destination, "local")
    first = handoff_package.build(package_args)
    first_manifest = (first / "handoff-manifest.json").read_bytes()
    second = handoff_package.build(package_args)

    assert first != second
    assert first.is_dir() and second.is_dir()
    assert (first / "handoff-manifest.json").read_bytes() == first_manifest
    assert sentinel.read_text(encoding="utf-8") == "preserve me"


def seed_basename_collision(tmp_path: Path) -> tuple[Path, dict[str, Path]]:
    db = tmp_path / "collision.db"
    con = sqlite3.connect(db)
    con.executescript((ROOT / "pipeline/schema.sql").read_text(encoding="utf-8"))
    sources: dict[str, Path] = {}
    for index, label in enumerate(("ANGLE-A", "ANGLE-B"), 1):
        source = tmp_path / f"camera-{index}" / "CLIP0001.MP4"
        source.parent.mkdir()
        source.write_bytes(bytes([index]) * 128)
        sources[label] = source
        source_id = con.execute(
            """INSERT INTO sources
               (path, content_hash, mode, duration_s, width, height, fps,
                shot_date, captured_at, event_name)
               VALUES (?, ?, 'per-play', 6, 1080, 1920, 30,
                       '2026-07-28', ?, 'Collision Audit')""",
            (str(source), f"collision-{index}", f"2026-07-28T11:0{index}:00-05:00"),
        ).lastrowid
        clip_id = con.execute(
            """INSERT INTO clips
               (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, ?, 0, 6, 'operator-trigger', ?)""",
            (source_id, label, str(source)),
        ).lastrowid
        con.execute(
            """INSERT INTO reviews (clip_id, queue, decision, rationale)
               VALUES (?, 'reel', 'keep', 'second angle')""",
            (clip_id,),
        )
    con.commit()
    con.close()
    return db, sources


def test_portable_package_preserves_colliding_source_basenames_without_overwrite(
    tmp_path: Path,
) -> None:
    db, sources = seed_basename_collision(tmp_path)
    package_args = args(db, tmp_path / "collision-output", "portable")
    package_args.event = "Collision Audit"
    root = handoff_package.build(package_args)

    packaged = sorted(path for path in (root / "Media").rglob("*") if path.is_file())
    assert len(packaged) == 2
    assert {path.name for path in packaged} == {"CLIP0001.MP4"}
    assert len({path.relative_to(root / "Media").as_posix() for path in packaged}) == 2
    assert {path.read_bytes() for path in packaged} == {
        source.read_bytes() for source in sources.values()
    }


def test_portable_preflight_rejects_source_destination_and_insufficient_space(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, sources = seed_package(tmp_path)
    source_parent = next(iter(sources.values())).parent
    unsafe = {
        "event": "Package Audit",
        "mode": "portable",
        "destination": str(source_parent),
        "package_name": "Package Audit — editor handoff",
    }
    unsafe_errors = jobs._handoff_package_pre(unsafe, db)
    assert any("source" in error.lower() for error in unsafe_errors)

    usage = shutil.disk_usage(tmp_path)
    monkeypatch.setattr(
        jobs.shutil,
        "disk_usage",
        lambda _path: type(usage)(usage.total, usage.total, 0),
    )
    no_space = {
        "event": "Package Audit",
        "mode": "portable",
        "destination": str(tmp_path / "portable-destination"),
        "package_name": "Package Audit — editor handoff",
    }
    space_errors = jobs._handoff_package_pre(no_space, db)
    assert any("space" in error.lower() for error in space_errors)


def test_handoff_job_binds_immutable_worker_input_before_queueing(
    tmp_path: Path,
) -> None:
    db, _sources = seed_package(tmp_path)
    job_args = {
        "event": "Package Audit",
        "mode": "portable",
        "destination": str(tmp_path / "portable-job"),
        "package_name": "Package Audit — editor handoff",
        "include_highlights": True,
        "include_matches": True,
        "include_tags": True,
    }

    assert jobs._handoff_package_pre(job_args, db) == []
    snapshot = json.loads(json.dumps(job_args["manifest"]))
    assert snapshot["event"] == "Package Audit"
    assert snapshot["mode"] == "portable"
    assert snapshot["manifest_digest"]
    assert Path(snapshot["final_path"]).is_absolute()
    serialized_snapshot = json.dumps(snapshot, sort_keys=True)
    assert "KEEP-001" in serialized_snapshot
    assert "HIGH-001" in serialized_snapshot
    assert "REJECT-001" in serialized_snapshot

    con = sqlite3.connect(db)
    keep_id = con.execute(
        "SELECT id FROM clips WHERE label = 'KEEP-001'"
    ).fetchone()[0]
    con.execute(
        """INSERT INTO reviews (clip_id, queue, decision, rationale)
           VALUES (?, 'reel', 'reject', 'changed after queue preparation')""",
        (keep_id,),
    )
    con.commit()
    con.close()

    argv = jobs._handoff_package_argv(job_args, db)
    assert "--job-manifest" in argv
    assert "--db" not in argv
    assert "--event" not in argv
    manifest_token = argv[argv.index("--job-manifest") + 1]
    try:
        worker_snapshot = json.loads(manifest_token)
    except json.JSONDecodeError:
        manifest_path = Path(manifest_token)
        assert manifest_path.is_file()
        worker_snapshot = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert "--manifest-digest" in argv
        assert (
            argv[argv.index("--manifest-digest") + 1]
            == snapshot["manifest_digest"]
        )
    assert worker_snapshot == snapshot
    assert job_args["manifest"] == snapshot


def test_supervised_handoff_job_consumes_only_the_bound_job_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, sources = seed_package(tmp_path)
    monkeypatch.setattr(jobs, "LOG_DIR", tmp_path / "job-logs")
    jobs.ensure(db)
    job_args = {
        "event": "Package Audit",
        "mode": "portable",
        "destination": str(tmp_path / "supervised-output"),
        "package_name": "Package Audit — editor handoff",
        "include_highlights": True,
        "include_matches": True,
        "include_tags": True,
    }
    launched = jobs.launch(db, "handoff_package", job_args)
    assert launched.get("id")

    deadline = time.monotonic() + 10
    row = None
    while time.monotonic() < deadline:
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT * FROM jobs WHERE id = ?", (launched["id"],)
        ).fetchone()
        con.close()
        if row and row["status"] not in {"queued", "running"}:
            break
        time.sleep(0.05)
    assert row and row["status"] == "done", dict(row or {})

    stored = json.loads(row["args"])
    final_path = Path(stored["manifest"]["final_path"])
    assert final_path.is_dir()
    assert (
        json.loads((final_path / "handoff-manifest.json").read_text())
        ["manifest_digest"]
        == stored["manifest"]["manifest_digest"]
    )
    # The supervised command names only the job row and digest. It does not
    # duplicate a real event's full manifest or local source paths into argv.
    log = Path(row["log_path"]).read_text(encoding="utf-8")
    assert "--job-id" in log and "--manifest-digest" in log
    assert str(next(iter(sources.values()))) not in log


def test_portable_retry_reuses_only_digest_verified_staging(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, _sources = seed_package(tmp_path)
    destination = tmp_path / "resumable"
    destination.mkdir()
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=destination,
        package_name="Resumable handoff",
    )
    real_copy = handoff_package._copy_verified
    initial_calls: list[str] = []

    def stop_on_second(source: Path, target: Path, digest: str) -> None:
        initial_calls.append(source.name)
        if len(initial_calls) == 2:
            raise OSError("synthetic disconnect after one verified source")
        real_copy(source, target, digest)

    monkeypatch.setattr(handoff_package, "_copy_verified", stop_on_second)
    with pytest.raises(OSError, match="synthetic disconnect"):
        handoff_package.build(manifest_args(db, manifest))

    staging = Path(manifest["staging_path"])
    ledger_path = staging / ".handoff-progress.json"
    assert staging.is_dir() and ledger_path.is_file()
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    verified = [
        entry for entry in ledger["sources"].values()
        if entry["state"] == "verified"
    ]
    assert len(verified) == 1
    assert (staging / verified[0]["media_path"]).is_file()
    assert not Path(manifest["final_path"]).exists()
    unfinished = next(
        entry for entry in manifest["unique_sources"]
        if Path(entry["resolved_path"]).name == initial_calls[1]
    )
    unfinished_target = staging / unfinished["media_path"]
    partial = unfinished_target.with_name(f".{unfinished_target.name}.partial")
    partial.parent.mkdir(parents=True, exist_ok=True)
    partial.write_bytes(b"unverified partial bytes")

    resumed_calls: list[str] = []

    def record_copy(source: Path, target: Path, digest: str) -> None:
        resumed_calls.append(source.name)
        real_copy(source, target, digest)

    monkeypatch.setattr(handoff_package, "_copy_verified", record_copy)
    completed = handoff_package.build(manifest_args(db, manifest))
    assert resumed_calls == [initial_calls[1]]
    assert completed == Path(manifest["final_path"])
    assert completed.is_dir()
    assert not staging.exists()
    assert not (completed / ".handoff-progress.json").exists()
    assert not any(
        path.name.endswith(".partial") for path in completed.rglob("*")
    )


def test_portable_retry_recopies_tampered_verified_staging(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, _sources = seed_package(tmp_path)
    destination = tmp_path / "tampered-resume"
    destination.mkdir()
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=destination,
        package_name="Tampered staging handoff",
    )
    real_copy = handoff_package._copy_verified
    calls = 0

    def stop_on_second(source: Path, target: Path, digest: str) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("synthetic disconnect")
        real_copy(source, target, digest)

    monkeypatch.setattr(handoff_package, "_copy_verified", stop_on_second)
    with pytest.raises(OSError, match="synthetic disconnect"):
        handoff_package.build(manifest_args(db, manifest))

    staging = Path(manifest["staging_path"])
    ledger = json.loads(
        (staging / ".handoff-progress.json").read_text(encoding="utf-8")
    )
    verified = next(iter(ledger["sources"].values()))
    staged_file = staging / verified["media_path"]
    staged_file.write_bytes(b"x" * verified["size_bytes"])

    resumed_calls: list[str] = []

    def record_copy(source: Path, target: Path, digest: str) -> None:
        resumed_calls.append(source.name)
        real_copy(source, target, digest)

    monkeypatch.setattr(handoff_package, "_copy_verified", record_copy)
    handoff_package.build(manifest_args(db, manifest))
    assert set(resumed_calls) == {
        Path(entry["resolved_path"]).name
        for entry in manifest["unique_sources"]
    }


@pytest.mark.parametrize("status", ["failed", "partial", "cancelled", "orphaned"])
def test_recoverable_handoff_statuses_bind_the_exact_prior_manifest(
    tmp_path: Path,
    status: str,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    destination = tmp_path / status
    destination.mkdir()
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=destination,
        package_name=f"{status} package",
    )
    Path(manifest["staging_path"]).mkdir()
    con = sqlite3.connect(db)
    prior_id = con.execute(
        """INSERT INTO jobs (type, event, args, status)
           VALUES ('handoff_package', 'Package Audit', ?, ?)""",
        (json.dumps({"manifest": manifest}), status),
    ).lastrowid
    con.commit()
    con.close()

    retry_args = {"retry_of": prior_id}
    assert jobs._handoff_package_pre(retry_args, db) == []
    assert retry_args["retry_of"] == prior_id
    assert retry_args["manifest"] == manifest


def test_handoff_retry_creates_a_linked_job_and_preserves_prior_row(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    monkeypatch.setattr(jobs, "LOG_DIR", tmp_path / "retry-logs")
    destination = tmp_path / "linked-retry"
    destination.mkdir()
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=destination,
        package_name="Linked retry package",
    )
    Path(manifest["staging_path"]).mkdir()
    con = sqlite3.connect(db)
    prior_id = con.execute(
        """INSERT INTO jobs (type, event, args, status, detail)
           VALUES ('handoff_package', 'Package Audit', ?, 'failed',
                   'portable source disconnected')""",
        (json.dumps({"manifest": manifest}),),
    ).lastrowid
    con.commit()
    con.close()

    result = jobs.retry(db, prior_id)
    assert result.get("id")
    deadline = time.monotonic() + 10
    retry_row = None
    while time.monotonic() < deadline:
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        retry_row = con.execute(
            "SELECT * FROM jobs WHERE id = ?", (result["id"],)
        ).fetchone()
        con.close()
        if retry_row and retry_row["status"] not in {"queued", "running"}:
            break
        time.sleep(0.05)

    assert retry_row and retry_row["status"] == "done", dict(retry_row or {})
    assert retry_row["retry_of"] == prior_id
    retry_args = json.loads(retry_row["args"])
    assert retry_args["retry_of"] == prior_id
    assert retry_args["manifest"] == manifest
    con = sqlite3.connect(db)
    prior_status = con.execute(
        "SELECT status FROM jobs WHERE id = ?", (prior_id,)
    ).fetchone()[0]
    con.close()
    assert prior_status == "failed"
    assert Path(manifest["final_path"]).is_dir()


@pytest.mark.parametrize("status", ["failed", "partial", "cancelled", "orphaned"])
def test_recoverable_job_retry_reuses_verified_staging_and_clears_partial(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    status: str,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    monkeypatch.setattr(jobs, "LOG_DIR", tmp_path / f"{status}-retry-logs")
    destination = tmp_path / f"{status}-integrated-retry"
    destination.mkdir()
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=destination,
        package_name=f"{status} integrated retry",
    )
    staging = Path(manifest["staging_path"])
    staging.mkdir()
    verified = manifest["unique_sources"][0]
    verified_target = staging / verified["media_path"]
    verified_target.parent.mkdir(parents=True, exist_ok=True)
    source = Path(verified["resolved_path"])
    shutil.copyfile(source, verified_target)
    sentinel_mtime_ns = 946684800_000_000_000
    verified_target.touch()
    verified_target.chmod(source.stat().st_mode)
    os.utime(
        verified_target,
        ns=(sentinel_mtime_ns, sentinel_mtime_ns),
    )
    stale_partial = verified_target.with_name(
        f".{verified_target.name}.partial"
    )
    stale_partial.write_bytes(b"stale interrupted bytes")
    ledger = handoff_package._progress_ledger(
        manifest,
        {
            str(verified["source_id"]): {
                "source_id": verified["source_id"],
                "recorded_path": verified["recorded_path"],
                "resolved_path": verified["resolved_path"],
                "media_path": verified["media_path"],
                "size_bytes": verified["size_bytes"],
                "source_sha256": verified["sha256"],
                "destination_sha256": verified["sha256"],
                "state": "verified",
            }
        },
        [{"job_id": 1000, "retry_of": None}],
    )
    handoff_package._write_json(staging / ".handoff-progress.json", ledger)

    con = sqlite3.connect(db)
    prior_id = con.execute(
        """INSERT INTO jobs (type, event, args, status, detail)
           VALUES ('handoff_package', 'Package Audit', ?, ?, ?)""",
        (
            json.dumps({"manifest": manifest}),
            status,
            f"synthetic {status} after one verified source",
        ),
    ).lastrowid
    prior_before = con.execute(
        "SELECT status, args, detail FROM jobs WHERE id = ?", (prior_id,)
    ).fetchone()
    con.commit()
    con.close()

    result = jobs.retry(db, prior_id)
    assert result.get("id")
    deadline = time.monotonic() + 10
    retry_row = None
    while time.monotonic() < deadline:
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        retry_row = con.execute(
            "SELECT * FROM jobs WHERE id = ?", (result["id"],)
        ).fetchone()
        con.close()
        if retry_row and retry_row["status"] not in {"queued", "running"}:
            break
        time.sleep(0.05)

    assert retry_row and retry_row["status"] == "done", dict(retry_row or {})
    assert retry_row["retry_of"] == prior_id
    retry_args = json.loads(retry_row["args"])
    assert retry_args["manifest"] == manifest
    assert retry_args["retry_of"] == prior_id
    con = sqlite3.connect(db)
    assert con.execute(
        "SELECT status, args, detail FROM jobs WHERE id = ?", (prior_id,)
    ).fetchone() == prior_before
    con.close()

    completed = Path(manifest["final_path"])
    completed_verified = completed / verified["media_path"]
    assert completed_verified.stat().st_mtime_ns == sentinel_mtime_ns
    assert not staging.exists()
    assert not (completed / ".handoff-progress.json").exists()
    assert not any(path.name.endswith(".partial") for path in completed.rglob("*"))
    handoff_package.validate_completed_package(completed, manifest)


def test_retry_refuses_to_overwrite_a_completed_package(
    tmp_path: Path,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    destination = tmp_path / "completed-before-retry"
    destination.mkdir()
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=destination,
        package_name="Completed package",
    )
    completed = handoff_package.build(manifest_args(db, manifest))
    completed_manifest = (completed / "handoff-manifest.json").read_bytes()
    con = sqlite3.connect(db)
    prior_id = con.execute(
        """INSERT INTO jobs (type, event, args, status)
           VALUES ('handoff_package', 'Package Audit', ?, 'failed')""",
        (json.dumps({"manifest": manifest}),),
    ).lastrowid
    count_before = con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    con.commit()
    con.close()

    result = jobs.retry(db, prior_id)
    assert any(
        "already complete" in error for error in result["preconditions"]
    )
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == count_before
    con.close()
    assert (completed / "handoff-manifest.json").read_bytes() == completed_manifest


def test_failed_rebuild_preserves_previous_complete_package(tmp_path: Path) -> None:
    db, sources = seed_package(tmp_path)
    destination = tmp_path / "local"
    package_args = args(db, destination, "local")
    root = handoff_package.build(package_args)
    manifest_before = (root / "handoff-manifest.json").read_bytes()

    sources["HIGH-001"].unlink()
    try:
        handoff_package.build(package_args)
    except FileNotFoundError as error:
        assert "HIGH-001.MP4" in str(error)
    else:
        raise AssertionError("missing source should fail the rebuild")

    assert root.is_dir()
    assert (root / "handoff-manifest.json").read_bytes() == manifest_before
    # Preparation refuses before activation when a source is unavailable, so
    # the prior complete package remains and no staging directory is created.
    assert not list(destination.glob(".Package Audit — editor handoff.incomplete-*"))


def test_unknown_event_and_missing_bound_manifest_are_refused(tmp_path: Path) -> None:
    db, _sources = seed_package(tmp_path)
    with pytest.raises(ValueError, match="unknown event"):
        handoff_package.prepare_manifest(
            db,
            event="Missing",
            mode="local",
            destination=tmp_path / "missing",
            package_name="Missing",
        )

    jobs.ensure(db)
    con = sqlite3.connect(db)
    job_id = con.execute(
        """INSERT INTO jobs (type, event, args, status)
           VALUES ('handoff_package', 'Package Audit', '{}', 'queued')"""
    ).lastrowid
    con.commit()
    con.close()
    with pytest.raises(ValueError, match="digest"):
        handoff_package._job_manifest(db, job_id, "missing")


def test_same_basename_tag_membership_uses_clip_identity_and_safe_tokens(
    tmp_path: Path,
) -> None:
    db, _sources = seed_basename_collision(tmp_path)
    con = sqlite3.connect(db)
    rows = con.execute(
        "SELECT id, source_id, label FROM clips ORDER BY label"
    ).fetchall()
    for clip_id, source_id, label in rows:
        tag = "rally" if label == "ANGLE-A" else "rally/../../escape"
        con.execute(
            """INSERT INTO events
               (source_id, clip_id, type, start_s, payload, provenance)
               VALUES (?, ?, 'action_tag', 0, ?, 'mine_rationales@contract')""",
            (source_id, clip_id, json.dumps({"tag": tag})),
        )
    con.commit()
    con.close()

    package_args = args(db, tmp_path / "tag-collision", "local")
    package_args.event = "Collision Audit"
    root = handoff_package.build(package_args)
    _columns, members = read_members(
        root / "Selections/Confirmed tags/rally/members.csv"
    )
    assert members == [{
        "clip_id": str(rows[0][0]),
        "media_path": next(
            entry["media_path"]
            for entry in json.loads(
                (root / "handoff-manifest.json").read_text()
            )["input_manifest"]["media_entries"]
            if entry["clip_id"] == rows[0][0]
        ),
    }]
    assert not (root / "escape").exists()
    assert "rally/../../escape" in (
        root / f"Collision Audit-clip-map-v{export_clipmap.CONTRACT_VERSION}.csv"
    ).read_text()


def test_shared_source_is_packaged_once_with_both_clip_members(tmp_path: Path) -> None:
    db, _sources = seed_package(tmp_path)
    con = sqlite3.connect(db)
    source_id = con.execute(
        "SELECT source_id FROM clips WHERE label = 'KEEP-001'"
    ).fetchone()[0]
    clip_id = con.execute(
        """INSERT INTO clips
           (source_id, label, start_s, end_s, origin, proxy_path)
           VALUES (?, 'KEEP-002', 1, 5, 'operator-trigger', '')""",
        (source_id,),
    ).lastrowid
    con.execute(
        """INSERT INTO reviews (clip_id, queue, decision, rationale)
           VALUES (?, 'reel', 'keep', 'same source second interval')""",
        (clip_id,),
    )
    con.commit()
    con.close()

    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=tmp_path / "shared",
        package_name="Shared source",
    )
    assert manifest["counts"]["media_entries"] == 3
    assert manifest["counts"]["unique_sources"] == 2
    shared = next(
        entry for entry in manifest["unique_sources"] if source_id == entry["source_id"]
    )
    assert len(shared["clip_ids"]) == 2
    root = handoff_package.build(manifest_args(db, manifest))
    assert len([p for p in (root / "Media").rglob("*") if p.is_file()]) == 2


def test_snapshot_ignores_detector_tags_but_tracks_operator_tags(
    tmp_path: Path,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=tmp_path / "snapshot",
        package_name="Snapshot",
    )
    root = handoff_package.build(manifest_args(db, manifest))
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.execute(
        """INSERT INTO jobs (type, event, args, status, finished_at)
           VALUES ('handoff_package', 'Package Audit', ?, 'done', datetime('now'))""",
        (json.dumps({"manifest": manifest}),),
    )
    keep = con.execute(
        "SELECT id, source_id FROM clips WHERE label = 'KEEP-001'"
    ).fetchone()
    con.commit()
    assert serve.handoff_state(con, "Package Audit")["state"] == "complete"
    con.execute(
        """INSERT INTO events
           (source_id, clip_id, type, start_s, payload, provenance)
           VALUES (?, ?, 'action_tag', 0, '{"tag":"ace_serve"}', 'detector@v1')""",
        (keep["source_id"], keep["id"]),
    )
    con.commit()
    assert serve.handoff_state(con, "Package Audit")["state"] == "complete"
    con.execute(
        """INSERT INTO events
           (source_id, clip_id, type, start_s, payload, provenance)
           VALUES (?, ?, 'action_tag', 0, '{"tag":"ace_serve"}',
                   'mine_rationales@contract')""",
        (keep["source_id"], keep["id"]),
    )
    con.commit()
    assert serve.handoff_state(con, "Package Audit")["state"] == "stale"
    assert serve._completed_handoff(
        con,
        "Package Audit",
        package_id=manifest["package_id"],
        mode=manifest["mode"],
        manifest_digest=manifest["manifest_digest"],
    )
    assert serve._completed_handoff(
        con,
        "Package Audit",
        package_id="wrong",
        mode=manifest["mode"],
        manifest_digest=manifest["manifest_digest"],
    ) is None
    (root / "README.txt").write_text("tampered", encoding="utf-8")
    assert serve._completed_handoff(
        con,
        "Package Audit",
        package_id=manifest["package_id"],
        mode=manifest["mode"],
        manifest_digest=manifest["manifest_digest"],
    ) is None
    con.close()


def test_handoff_launch_snapshots_and_inserts_in_one_transaction(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    observed: list[bool] = []
    original = jobs._handoff_package_pre

    def checked(prepared: dict, connection) -> list[str]:
        observed.append(
            isinstance(connection, sqlite3.Connection) and connection.in_transaction
        )
        return original(prepared, connection)

    class DormantThread:
        def __init__(self, **_kwargs):
            pass

        def start(self) -> None:
            pass

    monkeypatch.setitem(jobs.JOB_TYPES["handoff_package"], "pre", checked)
    monkeypatch.setattr(jobs.threading, "Thread", DormantThread)
    result = jobs.launch(
        db,
        "handoff_package",
        {
            "event": "Package Audit",
            "mode": "local",
            "destination": str(tmp_path / "atomic"),
            "package_name": "Atomic",
        },
    )
    assert result.get("id") and observed == [True]
    con = sqlite3.connect(db)
    stored = json.loads(
        con.execute("SELECT args FROM jobs WHERE id = ?", (result["id"],)).fetchone()[0]
    )
    con.close()
    assert stored["manifest"]["manifest_digest"]


def test_destination_bundle_and_changed_source_are_refused(tmp_path: Path) -> None:
    db, sources = seed_package(tmp_path)
    unsafe = {
        "event": "Package Audit",
        "mode": "local",
        "destination": str(tmp_path / "Film Room.app" / "Exports"),
        "package_name": "Unsafe",
    }
    assert any(
        "application bundle" in error
        for error in jobs._handoff_package_pre(unsafe, db)
    )

    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=tmp_path / "changed",
        package_name="Changed source",
    )
    source = sources["KEEP-001"]
    original = source.read_bytes()
    source.write_bytes(b"x" * len(original))
    with pytest.raises(OSError, match="source changed"):
        handoff_package.build(manifest_args(db, manifest))
    assert source.read_bytes() == b"x" * len(original)


def test_handoff_http_reveal_requires_exact_identity_and_strong_media_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=tmp_path / "http-reveal",
        package_name="HTTP reveal",
    )
    root = handoff_package.build(manifest_args(db, manifest))
    con = sqlite3.connect(db)
    con.execute(
        """INSERT INTO jobs (type, event, args, status, finished_at)
           VALUES ('handoff_package', 'Package Audit', ?, 'done', datetime('now'))""",
        (json.dumps({"manifest": manifest}),),
    )
    con.commit()
    con.close()

    revealed: list[Path] = []
    monkeypatch.setattr(
        serve,
        "reveal_in_file_manager",
        lambda target: (revealed.append(Path(target)) or True, None),
    )
    monkeypatch.setattr(serve.Handler, "db_path", db)
    server = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]

    def post(payload: dict) -> tuple[int, dict]:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        body = json.dumps(payload).encode()
        connection.request(
            "POST",
            "/api/reveal",
            body=body,
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        document = json.loads(response.read())
        status = response.status
        connection.close()
        return status, document

    exact = {
        "handoff_package": True,
        "event": manifest["event"],
        "package_id": manifest["package_id"],
        "mode": manifest["mode"],
        "manifest_digest": manifest["manifest_digest"],
    }
    try:
        assert post({"handoff_package": True, "event": manifest["event"]})[0] == 400
        assert post({**exact, "manifest_digest": "wrong"})[0] == 404
        assert post(exact)[0] == 200
        assert revealed == [root]

        media = next(
            path for path in (root / "Media").rglob("*") if path.is_file()
        )
        media.write_bytes(b"x" * media.stat().st_size)
        assert post(exact)[0] == 404
        assert revealed == [root]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_handoff_state_polling_does_not_hash_completed_media(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, _sources = seed_package(tmp_path)
    jobs.ensure(db)
    manifest = handoff_package.prepare_manifest(
        db,
        event="Package Audit",
        mode="portable",
        destination=tmp_path / "cheap-state",
        package_name="Cheap state",
    )
    root = handoff_package.build(manifest_args(db, manifest))
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.execute(
        """INSERT INTO jobs (type, event, args, status, finished_at)
           VALUES ('handoff_package', 'Package Audit', ?, 'done', datetime('now'))""",
        (json.dumps({"manifest": manifest}),),
    )
    con.commit()
    real_sha256 = handoff_package._sha256

    def reject_media_hash(path: Path) -> str:
        if Path(path).resolve(strict=False).is_relative_to(
            (root / "Media").resolve()
        ):
            raise AssertionError("state polling hashed completed media")
        return real_sha256(path)

    monkeypatch.setattr(handoff_package, "_sha256", reject_media_hash)
    assert serve.handoff_state(con, "Package Audit")["state"] == "complete"
    con.close()
