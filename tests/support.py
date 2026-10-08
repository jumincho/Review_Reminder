"""Helpers shared by the test modules; the fixtures built on them live in conftest.py."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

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
