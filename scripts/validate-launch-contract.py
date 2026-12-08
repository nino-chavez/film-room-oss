#!/usr/bin/env python3
"""Validate the launch lifecycle before distributable work can claim ready."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent
CONTRACT = ROOT / "launch-contract.yml"
LIFECYCLE = (
    "discover",
    "evaluate",
    "install",
    "configure",
    "activate",
    "operate",
    "recover",
    "update",
    "renew",
    "exit",
)
FIELDS = ("owner", "outcome", "evidence", "gate", "disposition")


def fail(message: str) -> None:
    raise SystemExit(f"launch contract: FAIL — {message}")


def main() -> None:
    if not CONTRACT.is_file():
        fail(f"missing {CONTRACT.relative_to(ROOT)}")
    doc = yaml.safe_load(CONTRACT.read_text())
    if not isinstance(doc, dict):
        fail("root must be a mapping")

    states = doc.get("lifecycle")
    if not isinstance(states, dict):
        fail("lifecycle must be a mapping")
    missing_states = [state for state in LIFECYCLE if state not in states]
    extra_states = [state for state in states if state not in LIFECYCLE]
    if missing_states or extra_states:
        fail(f"lifecycle mismatch; missing={missing_states}, extra={extra_states}")

    problems: list[str] = []
    for state in LIFECYCLE:
        entry = states[state]
        if not isinstance(entry, dict):
            problems.append(f"{state}: must be a mapping")
            continue
        for field in FIELDS:
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                problems.append(f"{state}: missing {field}")
        evidence = entry.get("evidence")
        if isinstance(evidence, str) and not (ROOT / evidence).exists():
            problems.append(f"{state}: evidence does not exist: {evidence}")
        disposition = entry.get("disposition", "")
        if isinstance(disposition, str) and not (
            disposition.startswith("required") or disposition.startswith("deferred")
        ):
            problems.append(
                f"{state}: disposition must start with required or deferred"
            )

    required_gates = doc.get("release", {}).get("required_gates", [])
    if not isinstance(required_gates, list) or not required_gates:
        problems.append("release.required_gates must be a non-empty list")
    if "contract" not in required_gates:
        problems.append("release.required_gates must include contract")

    if problems:
        fail("; ".join(problems))
    print("launch contract: PASS — 10 lifecycle states are owned and gated")


if __name__ == "__main__":
    main()
