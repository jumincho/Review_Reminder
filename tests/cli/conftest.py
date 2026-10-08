"""Fixtures for the command-line tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.support import CliHarness, FakeClock


@pytest.fixture
def run(tmp_path: Path, clock: FakeClock) -> CliHarness:
    """The ``ebbinghaus`` command, run against a fresh database file."""
    return CliHarness(tmp_path / "cli.sqlite3", clock)
