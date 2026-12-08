#!/usr/bin/env python3
"""Keep the recipient report's delivery status consistent with its substrate."""

from __future__ import annotations

import sqlite3
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "tests"))

import report  # noqa: E402
from seed_visual_state import seed  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-report-contract-") as temp:
        root = Path(temp)
        db = root / "filmroom.db"
        seed(db, root / "media")
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        document = report.render(
            report.gather(con, "Audit Event"),
            "",
            "Synthetic practice event",
        )
        con.close()

    assert "same day" in document
    assert "Private event report" in document
    assert "generated locally for recipient review" in document
    assert "Delivery in progress" not in document, (
        "a completed delivery_report job must not render as delivery in progress"
    )
    print("recipient report delivery contract: PASS")


if __name__ == "__main__":
    main()
