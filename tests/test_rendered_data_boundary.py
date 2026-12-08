#!/usr/bin/env python3
"""Contracts for treating filenames, paths, and local database text as untrusted."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "pipeline"))
import serve  # noqa: E402



def read(path: str) -> str:
    """Served text, not the raw file: pipeline/*.html carry {{APP_NAME}} tokens."""
    if path.startswith("pipeline/") and path.endswith(".html"):
        return serve.page_text(path.split("/", 1)[1])
    return (ROOT / path).read_text(encoding="utf-8")


def main() -> None:
    app = read("pipeline/app.html")
    setup = read("pipeline/setup.html")
    help_doc = read("pipeline/help.html")
    release_info = read("pipeline/release-info.html")
    server = read("pipeline/serve.py")
    tauri = json.loads(read("apps/shell/src-tauri/tauri.conf.json"))

    for source in (app, setup):
        assert "const h = value =>" in source
        assert "replace(/[&<>\"']/g" in source
    for unsafe in (
        '<span class="label">${c.label}</span>',
        '<div class="decided">${decisionLabel(rev.decision)} — ${rev.rationale}</div>',
        '<div class="lbl">${c.label}</div>',
        '<div class="caphd"><b>${r.label}</b>',
        '<span>analyze · ${e}</span>',
        '<option>${e}</option>',
        '${j.stage || ""}${n} — ${j.detail || ""}',
    ):
        assert unsafe not in app, f"unescaped rendered-data interpolation: {unsafe}"
    for safe in (
        "${h(c.label)}", "${h(rev.rationale)}", "${h(r.label)}",
        "${h(j.detail || '')}", "${h(e)}", "classToken(j.status)",
        "localHref(renderSt.last.url)",
    ):
        assert safe in app, f"missing rendered-data guard: {safe}"

    for source in (app, setup, help_doc, release_info):
        assert "onclick=" not in source.casefold(), "inline event handler bypasses CSP"
    assert "'unsafe-inline'" not in server.split("style-src", 1)[0]
    assert "INLINE_SCRIPT_CSP = _inline_script_csp()" in server
    assert "hashlib.sha256(script.encode())" in server
    assert "except (BrokenPipeError, ConnectionResetError):" in server
    assert tauri["app"]["security"]["csp"]
    assert "script-src 'none'" in tauri["app"]["security"]["csp"]
    print("rendered local-data boundary and script policy: PASS")


if __name__ == "__main__":
    main()
