from __future__ import annotations

import copy
import json
import sqlite3
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import filmroom  # noqa: E402
import serve  # noqa: E402


def currency_results(cases: list[dict]) -> list[bool]:
    program = r"""
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(process.argv[1], "utf8");
const sandbox = {
  window: { __FILMROOM_TEST__: {} },
  document: { addEventListener() {} },
  sessionStorage: { getItem() { return null; } },
};
vm.runInNewContext(source, sandbox, { filename: process.argv[1] });
const currency = sandbox.window.__FILMROOM_TEST__.deliverManifestCurrency;
const cases = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(({ snapshot, clip }) =>
  currency.clipSnapshotMatchesCurrentRevision(snapshot, clip))));
"""
    completed = subprocess.run(
        ["node", "-e", program, str(ROOT / "pipeline" / "deliver-v2.js")],
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(completed.stdout)


def current_clip() -> dict:
    return {
        "id": 11,
        "label": "CURRENCY-001",
        "proxy_path": "proxies/CURRENCY-001.mp4",
        "start_s": 0,
        "end_s": 12,
        "review": {
            "id": 41,
            "decision": "keep",
            "decided_at": "2026-07-28 12:00:00",
            "rationale": "Clean action",
            "adjusted_start_s": None,
            "adjusted_end_s": None,
        },
        "adjustment": None,
    }


def completed_snapshot(clip: dict) -> dict:
    return {
        "clip_id": clip["id"],
        "label": clip["label"],
        "proxy_path": clip["proxy_path"],
        "decision_revision": {
            "id": clip["review"]["id"],
            "decision": clip["review"]["decision"],
            "decided_at": clip["review"]["decided_at"],
            "rationale": clip["review"]["rationale"],
        },
        "trim_start_s": clip["start_s"],
        "trim_end_s": clip["end_s"],
        "adjustment_revision": None,
    }


def test_completed_output_currency_tracks_exact_decision_revision() -> None:
    clip = current_clip()
    snapshot = completed_snapshot(clip)
    changed_id = copy.deepcopy(clip)
    changed_id["review"]["id"] += 1
    changed_rationale = copy.deepcopy(clip)
    changed_rationale["review"]["rationale"] = "Revised operator rationale"

    assert currency_results([
        {"snapshot": snapshot, "clip": clip},
        {"snapshot": snapshot, "clip": changed_id},
        {"snapshot": snapshot, "clip": changed_rationale},
    ]) == [True, False, False]


def test_completed_output_currency_tracks_trim_and_adjustment_revision() -> None:
    clip = current_clip()
    adjustment = {
        "trim_start_s": 1.25,
        "trim_end_s": 10.5,
        "exposure": 0.2,
        "temperature": 6200,
        "saturation": 1.1,
        "contrast": 0.95,
        "updated_at": "2026-07-28 12:05:00",
    }
    clip["adjustment"] = adjustment
    snapshot = completed_snapshot(clip)
    snapshot["trim_start_s"] = adjustment["trim_start_s"]
    snapshot["trim_end_s"] = adjustment["trim_end_s"]
    snapshot["adjustment_revision"] = copy.deepcopy(adjustment)

    changed_value = copy.deepcopy(clip)
    changed_value["adjustment"]["exposure"] = 0.4
    changed_revision = copy.deepcopy(clip)
    changed_revision["adjustment"]["updated_at"] = "2026-07-28 12:06:00"
    removed_adjustment = copy.deepcopy(clip)
    removed_adjustment["adjustment"] = None

    assert currency_results([
        {"snapshot": snapshot, "clip": clip},
        {"snapshot": snapshot, "clip": changed_value},
        {"snapshot": snapshot, "clip": changed_revision},
        {"snapshot": snapshot, "clip": removed_adjustment},
    ]) == [True, False, False, False]


def test_queue_payload_exposes_canonical_review_revision_id(tmp_path: Path) -> None:
    db_path = tmp_path / "filmroom.db"
    con = filmroom.connect(db_path)
    filmroom.init_db(con)
    try:
        source_id = con.execute(
            """INSERT INTO sources
                 (path, content_hash, mode, duration_s, event_name)
               VALUES (?, 'currency-source', 'per-play', 12, 'Currency Event')""",
            (str(tmp_path / "source.mp4"),),
        ).lastrowid
        clip_id = con.execute(
            """INSERT INTO clips
                 (source_id, label, start_s, end_s, origin, proxy_path)
               VALUES (?, 'CURRENCY-001', 0, 12, 'operator-trigger', ?)""",
            (source_id, str(tmp_path / "proxy.mp4")),
        ).lastrowid
        review_id = con.execute(
            """INSERT INTO reviews
                 (clip_id, queue, decision, rationale)
               VALUES (?, 'reel', 'keep', 'Clean action')""",
            (clip_id,),
        ).lastrowid
        con.commit()

        payload = next(
            clip for clip in serve.queue_reel(con)
            if clip["label"] == "CURRENCY-001"
        )
        assert payload["review"]["id"] == review_id
    finally:
        con.close()


def test_completed_state_uses_manifest_settings_and_clip_revision_snapshot() -> None:
    script = (ROOT / "pipeline" / "deliver-v2.js").read_text(encoding="utf-8")
    function = script[
        script.index("function jobMatchesCurrentManifest"):
        script.index("function renderStateBanner")
    ]

    assert "manifestSettingsMatch(manifest)" in function
    assert "manifest.clips.length !== candidates.length" in function
    assert "clipSnapshotMatchesCurrentRevision(manifest.clips[index], clip)" in function
