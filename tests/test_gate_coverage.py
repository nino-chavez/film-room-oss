#!/usr/bin/env python3
"""Every test file must be reachable from a gate that actually runs it.

Film Room's tests come in two shapes. Some are pytest functions, collected by
`pytest tests/`. Most are standalone scripts with a `main()` and a `__main__`
block, invisible to pytest and reachable only when an explicit gate script
names them. Nothing previously connected the two, so a test file could belong
to neither and no one would notice.

Twelve did. They all passed when finally run by hand on 2026-07-27, so nothing
was broken — but nothing was watching either, and a green `pytest tests/` run
reported "29 passed" while covering five of twenty-eight files. A receipt that
cites a passing suite as evidence is only as honest as the suite's reach.

This contract closes that: a new `tests/test_*.py` either becomes pytest-
collectible or gets named in `release-check.sh` or `vision-v2-check.sh`.
Landing one that does neither fails here, at the time it is added, instead of
sitting unexecuted for weeks.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
RELEASE_CHECK = ROOT / "scripts/release-check.sh"
VISION_CHECK = ROOT / "scripts/vision-v2-check.sh"
PACKAGE_JSON = ROOT / "package.json"

# This file is the coverage contract itself; release-check.sh invokes it by name
# from contracts(), so it is covered, but listing it as its own dependency reads
# as a puzzle. Excluded deliberately rather than silently.
SELF = "test_gate_coverage.py"


def pytest_collectible() -> set[str]:
    """Test files pytest can actually collect at least one test from."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", str(TESTS), "--collect-only", "-q"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    # Without this, a machine missing pytest gets an empty collection and then a
    # confident "5 test files have no runner" — the wrong cause, naming exactly
    # the files that are fine. Fail on the real reason instead.
    #
    # Exit 5 is "collected nothing", which is a legitimate state here: the repo
    # has two test shapes, and converting the last pytest-style file to a script
    # would produce it. That is an empty set, not a broken pytest.
    if result.returncode not in (0, 5):
        raise AssertionError(
            "pytest could not collect. release-check.sh runs the pytest-style "
            "test files through `python3 -m pytest`, so the gate needs it on the "
            "system interpreter (declared under [dependency-groups] dev in "
            f"pyproject.toml).\nexit {result.returncode}\n"
            f"{(result.stderr or result.stdout).strip()[:800]}"
        )
    return {
        line.split("::")[0].rsplit("/", 1)[-1]
        for line in result.stdout.splitlines()
        if "::" in line
    }


def main() -> None:
    assert RELEASE_CHECK.exists(), "release-check.sh is the front door and must exist"
    assert VISION_CHECK.exists(), "vision-v2-check.sh is a front door and must exist"
    assert PACKAGE_JSON.exists(), "package.json must dispatch the Vision front door"
    release_source = RELEASE_CHECK.read_text(encoding="utf-8")
    vision_source = VISION_CHECK.read_text(encoding="utf-8")
    package = json.loads(PACKAGE_JSON.read_text(encoding="utf-8"))
    assert package["scripts"]["vision:v2:check"] == (
        "bash scripts/vision-v2-check.sh"
    ), "package.json no longer dispatches the exact Vision v2 gate"
    # Comments are stripped before the membership test. A comment that happens to
    # mention a filename ("# test_foo.py is covered by the smoke spec") would
    # otherwise make that file read as gated — a test silently counted as covered,
    # which is the exact direction this contract exists to catch.
    gate_sources = {
        RELEASE_CHECK: "\n".join(
            line
            for line in release_source.splitlines()
            if not line.strip().startswith("#")
        ),
        VISION_CHECK: "\n".join(
            line
            for line in vision_source.splitlines()
            if not line.strip().startswith("#")
        ),
    }
    named_by_gate = "\n".join(gate_sources.values())
    collectible = pytest_collectible()

    files = sorted(p.name for p in TESTS.glob("test_*.py") if p.name != SELF)
    assert files, "no test files found — the glob or the layout changed"

    orphans = [
        name
        for name in files
        if name not in collectible and name not in named_by_gate
    ]
    if orphans:
        listing = "\n  ".join(orphans)
        raise AssertionError(
            f"{len(orphans)} test files have no runner — neither pytest-collectible "
            "nor named in scripts/release-check.sh or "
            f"scripts/vision-v2-check.sh:\n  {listing}\n"
            "Give each one a gate: add pytest-style test functions, or name the "
            "file in an executable gate. A test nothing runs is not coverage."
        )

    # The reverse direction: a gate naming a file that no longer exists fails
    # closed at run time with a bare Python "No such file" and no hint that the
    # gate list is the thing that drifted.
    existing = {p.name for p in TESTS.glob("test_*.py")}
    for gate_path, source in gate_sources.items():
        for line in source.splitlines():
            stripped = line.strip()
            if "tests/test_" not in stripped:
                continue
            for token in stripped.replace('"', " ").replace("'", " ").split():
                if "tests/test_" in token and token.endswith(".py"):
                    name = token.rsplit("/", 1)[-1]
                    assert name in existing, (
                        f"{gate_path.name} runs tests/{name}, which does not exist"
                    )

    # Being named in the script is not the same as being run by it. A gate whose
    # function no `case` branch dispatches is unreachable, and the tests it names
    # would still read as covered above.
    #
    # Both checks below tokenize before comparing, and both drop the `*)` usage
    # fallback first. Substring matching over the raw text was wrong twice: the
    # usage echo lists every command name, so eight gates were satisfied by an
    # error message; and `contract` is a substring of `contracts`, so removing
    # the `contract` gate from both the dispatch and `all` would have passed
    # every check while validate-launch-contract.py stopped running.
    defined = {
        line.split("(")[0].strip()
        for line in release_source.splitlines()
        if line.rstrip().endswith("() {") and not line.startswith(" ")
    }
    case_block = release_source.split('case "$COMMAND" in', 1)[-1].split(
        "\n  *)", 1
    )[0]

    def invoked(block: str) -> set[str]:
        """Function names a block actually calls, not names that appear in it."""
        names: set[str] = set()
        for line in block.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            # On a branch line the label precedes ')'; only what follows is code.
            if ")" in stripped and not stripped.startswith(")"):
                stripped = stripped.split(")", 1)[1]
            names.update(stripped.replace(";;", " ").split())
        return names

    # Every gate has its own command, not merely a ride inside `all`. Checking
    # only "reachable somehow" would let `paths) paths ;;` be deleted while the
    # `all` body still calls paths: the command breaks, the tests keep running,
    # and nothing reports either. Excluding the `all` branch makes the check say
    # what the script's design already assumes — each gate is runnable alone.
    individually = invoked(case_block.split("  all)", 1)[0])
    for func in sorted(defined - {"pending"}):
        assert func in individually, (
            f"release-check.sh defines {func}() but no command dispatches it — "
            f"`release-check.sh <cmd>` cannot reach it"
        )

    # Which dispatchable commands `all` skips. Enumerated rather than discovered,
    # so removing something from the full run is a deliberate edit here and not a
    # silent narrowing of what "all" means.
    all_block = case_block.split("  all)", 1)[-1].split(";;", 1)[0]
    in_all = invoked(all_block)
    skipped = sorted(f for f in defined - {"pending"} if f not in in_all)
    assert skipped == ["package_readiness", "signed_artifact", "upgrade_rollback"], (
        f"`all` now skips a different set of gates: {skipped}.\n"
        "package_readiness runs inside visual_system; signed_artifact needs a "
        "signed release that no local run produces. upgrade_rollback has no such "
        "excuse and is a real gap in the full run — it is pinned here so it stays "
        "visible rather than forgotten."
    )

    print(
        f"gate coverage: {len(files)} test files, "
        f"{len(collectible)} pytest-collectible, 0 orphaned; "
        f"{len(defined) - 1} gates, all dispatched: PASS"
    )


if __name__ == "__main__":
    main()
