"""The generated artwork is up to date with the sprites and scripts/art.py."""

from __future__ import annotations

import runpy
from pathlib import Path

ART = Path(__file__).resolve().parent.parent / "scripts" / "art.py"


def test_generated_art_is_up_to_date() -> None:
    main = runpy.run_path(str(ART))["main"]
    assert main(["--check"]) == 0, "run python scripts/art.py and commit the result"
