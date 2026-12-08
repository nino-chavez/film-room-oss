#!/usr/bin/env python3
"""Dynamic job-state contracts using only disposable synthetic workers."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT / "pipeline"


def wait_for(db: Path, job_id: int, statuses: set[str], timeout: float = 8.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        try:
            row = con.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        finally:
            con.close()
        if row and row["status"] in statuses:
            return dict(row)
        time.sleep(0.02)
    raise AssertionError(f"job {job_id} did not reach {sorted(statuses)}")


def synthetic_type(duration: float = 0.8) -> dict:
    code = (
        "import time\n"
        "print('stage: prepare', flush=True)\n"
        f"time.sleep({duration / 2})\n"
        "print('stage: finish', flush=True)\n"
        f"time.sleep({duration / 2})\n"
    )

    def parse(line: str, _state: dict) -> dict:
        if line.startswith("stage: "):
            return {"stage": line.removeprefix("stage: "), "detail": line}
        return {"detail": line}

    return {
        "argv": lambda _args, _db: [sys.executable, "-u", "-c", code],
        "cwd": ROOT,
        "stages": ["prepare", "finish"],
        "parse": parse,
        "pre": lambda _args, _db: [],
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-dynamic-jobs-") as td:
        disposable = Path(td)
        os.environ.update({
            "FILMROOM_APP_DATA_ROOT": str(disposable / "app-data"),
            "FILMROOM_DATA_DIR": str(disposable / "app-data" / "data"),
            "FILMROOM_CONFIG_DIR": str(disposable / "app-data" / "config"),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        sys.path.insert(0, str(PIPELINE))
        import jobs  # noqa: PLC0415

        db = disposable / "app-data" / "data" / "filmroom.db"
        jobs.LOG_DIR = disposable / "logs"
        jobs.ensure(db)
        jobs.JOB_TYPES["synthetic_dynamic"] = synthetic_type()

        # The real runner must expose a live transition and preserve a readable
        # terminal record after its child process exits.
        first = jobs.launch(db, "synthetic_dynamic", {"event": "Synthetic Event"})
        assert set(first) == {"id"}, first
        running = wait_for(db, first["id"], {"running"})
        assert running["stage"] in {"prepare", "finish"}
        done = wait_for(db, first["id"], {"done"})
        assert done["started_at"] and done["finished_at"]
        assert Path(done["log_path"]).read_text().startswith("$ ")

        # Running cancellation terminates the supervised process group and the
        # final state remains explicitly operator-caused.
        jobs.JOB_TYPES["synthetic_dynamic"] = synthetic_type(3.0)
        second = jobs.launch(db, "synthetic_dynamic", {"event": "Cancel Event"})
        wait_for(db, second["id"], {"running"})
        assert jobs.cancel(db, second["id"]) == {"ok": True}
        cancelled = wait_for(db, second["id"], {"cancelled"})
        assert cancelled["finished_at"]

        # Queued cancellation is deterministic and does not pretend a process
        # existed. The eventual worker consumes the marker without starting.
        con = sqlite3.connect(db)
        try:
            queued_id = con.execute(
                """INSERT INTO jobs (type,event,args,status)
                   VALUES ('synthetic_dynamic','Queued Event',?,'queued')""",
                (json.dumps({"event": "Queued Event"}),),
            ).lastrowid
            con.commit()
        finally:
            con.close()
        with jobs._lock:
            jobs._starting.add(queued_id)
        assert jobs.cancel(db, queued_id) == {"ok": True}
        queued_cancelled = wait_for(db, queued_id, {"cancelled"})
        assert queued_cancelled["detail"] == "cancelled before start — no work began"
        jobs._run(
            db, queued_id, "synthetic_dynamic",
            jobs.JOB_TYPES["synthetic_dynamic"]["argv"]({}, db),
            jobs.JOB_TYPES["synthetic_dynamic"],
        )
        assert wait_for(db, queued_id, {"cancelled"})["started_at"] is None

        # A restart never launders unknown work into success: both active
        # database states become orphaned, while earlier terminal rows survive.
        con = sqlite3.connect(db)
        try:
            restart_ids = []
            for status in ("queued", "running"):
                restart_ids.append(con.execute(
                    """INSERT INTO jobs (type,event,args,status)
                       VALUES ('synthetic_dynamic',?,?,?)""",
                    (f"Restart {status}", "{}", status),
                ).lastrowid)
            con.commit()
        finally:
            con.close()
        jobs.ensure(db)
        for job_id in restart_ids:
            orphaned = wait_for(db, job_id, {"orphaned"})
            assert "server restarted" in orphaned["detail"]
        assert wait_for(db, first["id"], {"done"})["status"] == "done"
        assert wait_for(db, second["id"], {"cancelled"})["status"] == "cancelled"

        # A retry creates a new auditable row; it never rewrites the orphan.
        jobs.JOB_TYPES["synthetic_dynamic"] = synthetic_type(0.2)
        retried = jobs.launch(db, "synthetic_dynamic", {"event": "Restart running"})
        assert retried["id"] not in restart_ids
        wait_for(db, retried["id"], {"done"})
        assert wait_for(db, restart_ids[-1], {"orphaned"})["status"] == "orphaned"

        assert "error" in jobs.cancel(db, first["id"])
        assert "error" in jobs.cancel(db, 999_999)

    app = (PIPELINE / "app.html").read_text(encoding="utf-8")
    server = (PIPELINE / "serve.py").read_text(encoding="utf-8")
    for contract in (
        "ACTIVE_JOB_STATUSES = new Set(['queued', 'running'])",
        "RECOVERABLE_JOB_STATUSES",
        "Completed stages and event details are preserved.",
        "Resume preparation",
        "Clip-map download started",
        "Retry folder build",
        "The clip-map CSV already reflects current saved decisions.",
        "jobsList.some(j => jobActive(j))",
        "if (view === 'ingest') drawIngest();",
        "editingWithin('#deliver-utility')",
    ):
        assert contract in app, f"missing dynamic UI contract: {contract}"
    assert '409 if "error" in result else 200' in server
    print("dynamic job-state contracts: PASS")


if __name__ == "__main__":
    main()
