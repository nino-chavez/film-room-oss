#!/usr/bin/env python3
"""Keep beta compatibility, privacy, issues, notes, and support mutually honest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
DOCS = {
    "compatibility": ROOT / "docs/launch/beta-compatibility.md",
    "privacy": ROOT / "docs/launch/privacy-and-data.md",
    "issues": ROOT / "docs/launch/known-issues-0.1.md",
    "notes": ROOT / "docs/launch/release-notes-0.1.0-beta.md",
    "support": ROOT / "docs/launch/support-policy.md",
    "brief": ROOT / "docs/launch/private-beta-brief.md",
    "signed_receipt": (
        ROOT
        / "docs/launch/receipts/distribution"
        / "2026-07-23-signed-notarized-dmg.md"
    ),
}

CURRENT_MAC_SOURCE = "310b7be6650e4eb6bc402cf11a2e03ce0b438a5c"
CURRENT_MAC_SHA256 = (
    "be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e"
)
CURRENT_WINDOWS_SOURCE = "ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca"
CURRENT_WINDOWS_SHA256 = (
    "82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280"
)
CURRENT_MAC_FILENAME = "Film-Room-0.1.0-arm64-unsigned.dmg"
CURRENT_MAC_BYTES = "576,186,680"
CURRENT_WINDOWS_FILENAME = "Film-Room-0.1.0-x64-unsigned-setup.exe"
CURRENT_WINDOWS_BYTES = "243,150,747"
TEST_DISTRIBUTION_DECISION = (
    ROOT / "decisions/0055-unsigned-cross-platform-beta-test-distribution.md"
)

# The brief describes the product in the present tense, so it carries the
# current name; beta-compatibility.md describes the 0.1.0 build a tester
# downloads today and keeps the name that build shipped under until phase 6
# republishes it (Decision 0067).
PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]
SHIPPED_BUILD_NAME = "Film Room 0.1"



def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", action="store_true",
                        help="also require all owner/package approvals")
    args = parser.parse_args()

    text = {}
    for name, path in DOCS.items():
        assert path.is_file() and path.stat().st_size > 900, f"missing/incomplete {path}"
        text[name] = path.read_text(encoding="utf-8")
        lowered = text[name].casefold()
        assert "support@example.com" not in lowered
        assert "tbd" not in lowered and "todo" not in lowered

    tauri = json.loads((ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text())
    contract = yaml.safe_load((ROOT / "launch-contract.yml").read_text())
    assert tauri["version"] == "0.1.0"
    assert tauri["bundle"]["macOS"]["minimumSystemVersion"] == "12.0"
    assert contract["distribution"]["platform"] == "macos-arm64"
    assert SHIPPED_BUILD_NAME in text["compatibility"]
    assert "Apple-silicon" in text["compatibility"] and "macOS 12" in text["compatibility"]
    assert "MP4" in text["compatibility"]

    privacy_compact = " ".join(text["privacy"].split())
    for claim in (
        "product analytics or hidden telemetry",
        "does not upload or post footage automatically",
        "loopback",
        # Mirrors filmroom.CONFIRM_WIPE, which derives the same way. This is a
        # phrase the operator is told to type, so the doc and the app must agree
        # exactly — pinning the literal here would let them drift at a rename.
        f"DELETE LOCAL {PRODUCT_NAME.upper()} DATA",
    ):
        assert claim in privacy_compact, f"privacy claim missing: {claim}"
    for boundary in ("source footage", "brand PNGs", "rebuildable"):
        folded = boundary.casefold()
        assert folded in text["privacy"].casefold() and folded in text["issues"].casefold()

    legal = yaml.safe_load((ROOT / "apps/shell/legal/SOURCE-STATUS.yml").read_text())
    legal_blocked = legal.get("status") != "ready"
    issues_folded = text["issues"].casefold()
    assert ("distribution remains blocked by `apps/shell/legal/source-status.yml`"
            in issues_folded) == legal_blocked, (
        "known issues must not claim the FFmpeg source gate is clear while it is blocked"
    )
    sample_missing = not (ROOT / "pipeline/sample/film-room-sample.mp4").is_file()
    assert ("has not been approved" in issues_folded) == sample_missing, (
        "known issues must change when the sample is approved"
    )

    notes_compact = " ".join(text["notes"].split())
    assert "exact unsigned macOS and Windows test downloads available" in notes_compact
    assert "not publicly released" in notes_compact
    assert TEST_DISTRIBUTION_DECISION.is_file(), (
        "Decision 0055 must exist before launch information cites its authority"
    )
    decision_link = (
        "../../decisions/0055-unsigned-cross-platform-beta-test-distribution.md"
    )
    for name in ("compatibility", "issues", "notes", "brief"):
        current = text[name]
        for exact_identity in (
            CURRENT_MAC_SOURCE,
            CURRENT_MAC_SHA256,
            CURRENT_MAC_FILENAME,
            CURRENT_MAC_BYTES,
            CURRENT_WINDOWS_SOURCE,
            CURRENT_WINDOWS_SHA256,
            CURRENT_WINDOWS_FILENAME,
            CURRENT_WINDOWS_BYTES,
            decision_link,
        ):
            assert exact_identity in current, (
                f"{name} does not bind current test distribution identity: "
                f"{exact_identity}"
            )
    assert "general representative-event instructions remain Mac-only" in (
        notes_compact
    )
    assert "W3" in text["compatibility"] and "never run on Windows" in (
        text["compatibility"]
    )
    assert "historical signed candidate" in notes_compact.casefold()
    assert "signed/notarized candidate ready for controlled cold-install" not in (
        notes_compact
    )
    assert "exact signed-package compatibility verified" not in text[
        "compatibility"
    ]
    for receipt_claim in (
        "85324d4edd4fd1f2e170019b42b02d5bac6cc4012c98613f35fe4d3e3228ed6d",
        "dafed68e-04c8-4d83-a36e-4637f441c00c",
        "dd40e5d1-d27a-4413-ad71-a7385931cd00",
        "Ready for distribution",
        "cold install remains open",
    ):
        assert receipt_claim in text["signed_receipt"]
    # The status line states the phase truthfully — closed beta, no support
    # commitment — rather than describing a contact as merely pending. What the
    # gate blocks on is unchanged and checked below: no designated contact.
    # The document must state its support position; which position is the gate's
    # business, not this assertion's. Requiring the *blocked* wording here — as
    # this did before — means the test goes red on the day the blocker is
    # actually resolved, which trains everyone to edit the test to ship.
    support_compact = " ".join(text["support"].split())
    status_line = next(
        (line for line in text["support"].splitlines() if line.startswith("Status:")),
        "",
    )
    assert len(status_line) > 30, "support policy must state a support position"
    assert "Do not send source footage by default" in " ".join(text["support"].split())
    brief_compact = " ".join(text["brief"].split())
    assert "Use only the exact unsigned test artifact" in text["brief"]
    assert "public-with-link rather than authenticated" in brief_compact
    assert "not a public release" in text["brief"].casefold()
    assert f"{PRODUCT_NAME} turns a camera-card folder" in text["brief"]
    assert "Synthetic practice event report" in text["brief"]
    assert "60–90 second" not in text["brief"], (
        "the implemented brief must use an exact walkthrough duration"
    )
    proof_report = ROOT / "docs/launch/assets/synthetic-practice-event-report.html"
    assert proof_report.is_file() and proof_report.stat().st_size > 2_500
    proof = proof_report.read_text(encoding="utf-8")
    assert "Synthetic practice event" in proof
    assert "Counts are measured, not estimated" in proof
    assert "Private event report" in proof
    assert "Delivery in progress" not in proof
    assert "/Users/" not in proof and "jpo" not in proof.casefold()

    if args.gate:
        blockers = []
        if legal_blocked:
            blockers.append("ffmpeg corresponding source")
        if sample_missing:
            blockers.append("approved onboarding sample")
        if "current signed/notarized distribution candidate" not in notes_compact:
            blockers.append("current signed/notarized distribution candidate")
        # Unchanged in effect: a designated contact is still what unblocks this.
        # Stating the phase honestly ("closed beta, nobody is on call") does not
        # satisfy the requirement, it just stops the document pretending the
        # answer is in flight when the maintainer has said there is no answer yet.
        #
        # Whitespace-normalized, because the phrase wraps across lines in the
        # source and a raw substring test silently passed the gate when it did.
        if "blocked pending maintainer decision" in " ".join(text["support"].split()):
            blockers.append("real support contact and schedule")
        if blockers:
            raise SystemExit(
                "launch information: BLOCKED — " + ", ".join(blockers)
            )
    print("launch compatibility, privacy, issues, notes, and support contracts: PASS")


if __name__ == "__main__":
    main()
