#!/usr/bin/env python3
"""Run the deterministic Desktop Deliver encounter on the release stage."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from run_native_editor_workspace import (
    PIPELINE,
    ROOT,
    STAGE_SCRIPT,
    free_port,
    seed,
    wait_ready,
)


def main() -> None:
    subprocess.run([sys.executable, str(STAGE_SCRIPT)], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="filmroom-native-deliver-browser-") as td:
        temp = Path(td)
        db = temp / "filmroom.db"
        seed(db)
        port = free_port()
        env = dict(os.environ)
        env.update({
            "FILMROOM_AUDIT_URL": f"http://127.0.0.1:{port}",
            "FILMROOM_APP_DATA_ROOT": str(temp),
            "FILMROOM_CONFIG_DIR": str(temp / "config"),
            "NODE_PATH": str(ROOT / "node_modules"),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        proc = subprocess.Popen(
            [sys.executable, "-B", str(PIPELINE / "serve.py"),
             "--port", str(port), "--db", str(db)],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_ready(port, proc)
            subprocess.run(
                ["node", str(ROOT / "tests/capture_native_deliver_workspace.cjs")],
                cwd=ROOT,
                env=env,
                check=True,
            )
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        if proc.stderr:
            stderr = proc.stderr.read()
            if stderr.strip():
                print(stderr, file=sys.stderr)


if __name__ == "__main__":
    main()
