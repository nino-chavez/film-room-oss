#!/usr/bin/env python3
"""Platform-policy freshness ledger (F16) — reads the dated-claims file and
says which claims are past their re-check window.

  python3 policy_ledger.py            # what the console shows, as text

WHY THIS EXISTS: the 2026-07-21 platform refresh found a claim being carried as
current that was nearly two years old. Nothing was wrong with the research; the
problem was that a fetched-once claim never announces its own age. This module
makes age visible where the operator already is (the Deliver surface), and
nothing more — no auto-refresh, no scraping, no "we checked for you." Re-checking
is a human fetch that ends in editing `fetched:` in the ledger.

The ledger is authored content, not operator config: it ships read-only with the
code and lives with the research it came from
(research/platform-publishing/policy-ledger.yml). The packaged app bundles that
ONE file by name (tauri.conf.json resources), not the research/ tree — the rest
of that tree is commercial and competitive working notes that have no business
inside a distributed app.
"""
import datetime
import sys
from pathlib import Path

import yaml

from filmroom import ROOT

LEDGER_PATH = ROOT / "research" / "platform-publishing" / "policy-ledger.yml"
FIELDS = ("id", "claim", "bears_on", "source", "source_type",
          "fetched", "recheck_months")


def _as_date(value) -> datetime.date:
    """YAML gives a date for an unquoted 2026-07-21; accept the string form too
    so a hand-quoted date doesn't silently read as never-fetched."""
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    return datetime.date.fromisoformat(str(value).strip())


def months_elapsed(fetched: datetime.date, today: datetime.date) -> int:
    """Whole calendar months between the two dates — month arithmetic only, so
    there is no day-of-month rollover to get wrong. A claim fetched on the 31st
    and checked on the 1st four months later reads as 4 months old, which is the
    answer a human wants."""
    return (today.year - fetched.year) * 12 + (today.month - fetched.month)


def load(path: Path = LEDGER_PATH) -> list[dict]:
    """Entries in file order. Raises ValueError naming the offending entry if a
    required field is missing — a half-filled ledger claims freshness it can't
    support, so it fails loudly rather than skipping the entry."""
    doc = yaml.safe_load(path.read_text()) or {}
    entries = doc.get("entries") or []
    for i, e in enumerate(entries, 1):
        missing = [f for f in FIELDS if not e.get(f)]
        if missing:
            raise ValueError(
                f"entry {e.get('id') or f'#{i}'} is missing: {', '.join(missing)}")
        e["fetched"] = _as_date(e["fetched"])
    return entries


def status(today: datetime.date | None = None,
           path: Path = LEDGER_PATH) -> dict:
    """What the console renders. `today` is a parameter so staleness is testable
    without touching the file."""
    today = today or datetime.date.today()
    out = {"path": str(path), "total": 0, "stale": [], "next": None,
           "error": None}
    try:
        entries = load(path)
    except FileNotFoundError:
        out["error"] = f"no policy ledger at {path}"
        return out
    except (ValueError, yaml.YAMLError) as exc:
        out["error"] = f"policy ledger unreadable: {exc}"
        return out

    out["total"] = len(entries)
    soonest = None
    for e in entries:
        age = months_elapsed(e["fetched"], today)
        due_in = int(e["recheck_months"]) - age
        row = {"id": e["id"], "claim": " ".join(str(e["claim"]).split()),
               "bears_on": " ".join(str(e["bears_on"]).split()),
               "source": e["source"], "source_type": e["source_type"],
               "fetched": e["fetched"].isoformat(), "months_old": age,
               "recheck_months": int(e["recheck_months"]),
               "recheck_for": e.get("recheck_for", "")}
        if due_in <= 0:
            out["stale"].append(row)
        elif soonest is None or due_in < soonest[0]:
            soonest = (due_in, row)
    out["stale"].sort(key=lambda r: r["months_old"] - r["recheck_months"],
                      reverse=True)
    if soonest:
        out["next"] = {**soonest[1], "due_in_months": soonest[0]}
    return out


def main() -> int:
    st = status()
    if st["error"]:
        print(st["error"])
        return 1
    print(f"{st['total']} claims in {st['path']}")
    for r in st["stale"]:
        print(f"  STALE  {r['id']} — fetched {r['fetched']}, "
              f"{r['months_old']} months old (re-check every "
              f"{r['recheck_months']})\n         re-check for: {r['recheck_for']}"
              f"\n         {r['source']}")
    if not st["stale"]:
        nxt = st["next"]
        print("  all claims inside their re-check window"
              + (f" — next up: {nxt['id']} in {nxt['due_in_months']} months"
                 if nxt else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
