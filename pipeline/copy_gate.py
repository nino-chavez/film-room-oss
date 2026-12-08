#!/usr/bin/env python3
"""Caption copy gate (F13, ADR-0008 graft g3) — deterministic blocked-phrase
lint over caption text. The reference copy-lint shape, ported: editorial
values judgments a human made once (COPY-AUDIT.md) enforced mechanically ever
after.

The gate FLAGS, the operator FIXES — nothing here rewrites text, and a flagged
caption can still be approved, but only with a recorded override rationale
(serve.py enforces that; export_clipmap.py re-lints at export so a blocklist
entry added after an approval demotes the caption out of the artifact).

Blocklist: config/copy-blocklist.txt (honors FILMROOM_CONFIG_DIR), one
"phrase | reason" per line, # comments. Re-read on every lint call so an edit
applies to the next save with no restart.
"""
from __future__ import annotations

import re

from filmroom import CONFIG_DIR

BLOCKLIST_PATH = CONFIG_DIR / "copy-blocklist.txt"


def load_blocklist() -> list[dict]:
    """[{phrase, reason}] from the blocklist file; missing file = empty gate
    (an unconfigured install lints nothing rather than failing saves)."""
    if not BLOCKLIST_PATH.exists():
        return []
    entries = []
    for line in BLOCKLIST_PATH.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        phrase, _, reason = (p.strip() for p in line.partition("|"))
        if phrase:
            entries.append({"phrase": phrase, "reason": reason})
    return entries


def lint(text: str) -> list[dict]:
    """Blocked phrases present in text, with their recorded reasons.

    Match shape mirrors the reference lint: case-insensitive, non-word
    characters (or string edges) on both sides — 'choke' fires standalone,
    not inside 'chokehold'.
    """
    matches = []
    for e in load_blocklist():
        pat = re.compile(r"(?:^|\W)" + re.escape(e["phrase"]) + r"(?:$|\W)",
                         re.IGNORECASE)
        if pat.search(text or ""):
            matches.append(e)
    return matches
