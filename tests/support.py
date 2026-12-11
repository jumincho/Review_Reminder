"""Helpers shared by the test modules. The fixtures built on them live in conftest.py."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from click.testing import CliRunner, Result
from rich.console import Console

from ebbinghaus_reviewer.cli import AppContext, cli

KST = timezone(timedelta(hours=9), "KST")
"""A fixed-offset zone (no DST) so "today" is deterministic in every test."""

START = datetime(2026, 3, 2, 9, 0, tzinfo=KST)
"""Monday 2 March 2026, 09:00 in Seoul."""


class FakeClock:
    """A clock that only moves when told to."""

    def __init__(self, moment: datetime = START) -> None:
        self.moment = moment

    def __call__(self) -> datetime:
        return self.moment

    def advance(self, delta: timedelta) -> None:
        self.moment += delta

    def set(self, moment: datetime) -> None:
        self.moment = moment


class CliHarness:
    """Runs the command line against one database with a controllable clock.

    The console has a fixed width and no colours, so the output does not depend
    on the terminal (or ``COLUMNS``/``FORCE_COLOR``) of whoever runs the tests.
    """

    def __init__(self, db: Path, clock: FakeClock) -> None:
        self.db = db
        self.clock = clock
        self.runner = CliRunner()

    def __call__(self, *args: str, stdin: str | None = None, ok: bool = True) -> Result:
        app = AppContext(
            clock=self.clock,
            tz=KST,
            console=Console(width=100, color_system=None, highlight=False),
        )
        result = self.runner.invoke(
            cli, ["--db", str(self.db), *args], input=stdin, obj=app, catch_exceptions=False
        )
        if ok:
            assert result.exit_code == 0, result.output
        return result
