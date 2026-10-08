"""Shared fixtures: a controllable clock and a fresh in-memory collection."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from ebbinghaus_reviewer import Repository, Reviewer
from tests.support import KST, FakeClock


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def repository() -> Iterator[Repository]:
    with Repository() as repo:
        yield repo


@pytest.fixture
def reviewer(repository: Repository, clock: FakeClock) -> Reviewer:
    return Reviewer(repository, clock=clock, tz=KST)
