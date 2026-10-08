"""What one invocation of the command line works with, and how it reports errors."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import tzinfo
from pathlib import Path

import click
from rich.console import Console

from ebbinghaus_reviewer.config import default_db_path
from ebbinghaus_reviewer.service import Clock, ItemNotFoundError, Reviewer, system_clock
from ebbinghaus_reviewer.storage import DatabaseError, Repository

__all__ = ["AppContext", "pass_app"]


@dataclass
class AppContext:
    """Settings for one invocation.

    The ``ebbinghaus`` group fills in ``db_path`` from ``--db``. Tests pass a
    whole context through Click's ``obj`` to inject a clock, a time zone and a
    console of fixed width.
    """

    db_path: Path | None = None
    clock: Clock = system_clock
    tz: tzinfo | None = None
    console: Console = field(default_factory=lambda: Console(highlight=False))

    @property
    def collection_path(self) -> Path:
        """The database to open: ``--db``, else ``$EBBINGHAUS_DB``, else the per-user default."""
        return self.db_path or default_db_path()

    @contextmanager
    def reviewer(self) -> Iterator[Reviewer]:
        """Open the collection and report domain errors as command-line errors."""
        try:
            repository = Repository(self.collection_path)
        except DatabaseError as exc:
            raise click.ClickException(str(exc)) from None
        try:
            yield Reviewer(repository, clock=self.clock, tz=self.tz)
        except ItemNotFoundError as exc:
            raise click.ClickException(f"There is no item #{exc.item_id}.") from None
        except ValueError as exc:
            raise click.ClickException(str(exc)) from None
        finally:
            repository.close()


pass_app = click.make_pass_decorator(AppContext, ensure=True)
"""Decorator that passes the invocation's :class:`AppContext` to a command."""
