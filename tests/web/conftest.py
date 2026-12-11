"""Fixtures for the web tests.

Only the tests that use ``client`` need FastAPI. Without the ``web`` extra
they are skipped and the rest still run.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from ebbinghaus_reviewer import Repository, Reviewer
from tests.support import KST, FakeClock

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


@pytest.fixture
def db(tmp_path: Path) -> Path:
    return tmp_path / "web.sqlite3"


@pytest.fixture
def client(db: Path, clock: FakeClock) -> TestClient:
    """The web app over ``db``, with the test clock and time zone."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from ebbinghaus_reviewer.web import create_app

    return TestClient(create_app(db, clock=clock, tz=KST))


@pytest.fixture
def reviewer(db: Path, clock: FakeClock) -> Iterator[Reviewer]:
    """A second connection to the served database, for arranging and asserting."""
    with Repository(db) as repository:
        yield Reviewer(repository, clock=clock, tz=KST)
