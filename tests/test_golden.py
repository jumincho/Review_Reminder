"""The demo site's golden cases and samples are up to date with the package."""

from __future__ import annotations

import runpy
from pathlib import Path

GOLDEN = Path(__file__).resolve().parent.parent / "scripts" / "golden.py"


def test_golden_files_are_up_to_date() -> None:
    main = runpy.run_path(str(GOLDEN))["main"]
    assert main(["--check"]) == 0, "run python scripts/golden.py and commit the result"
