"""The ``ebbinghaus`` command line, a thin layer of click and rich over the service.

* :mod:`.context` opens the collection for a command and turns domain errors
  into command-line errors.
* :mod:`.render` turns items, reviews and statistics into Rich renderables.
* :mod:`.items`, :mod:`.reviewing` and :mod:`.collection` hold the commands,
  one module per group.
"""

from __future__ import annotations

from pathlib import Path

import click

from ebbinghaus_reviewer import __version__
from ebbinghaus_reviewer.cli import collection, items, reviewing
from ebbinghaus_reviewer.cli.context import AppContext, pass_app
from ebbinghaus_reviewer.config import DB_ENV_VAR

__all__ = ["AppContext", "cli", "main"]


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, "-V", "--version", prog_name="ebbinghaus")
@click.option(
    "--db",
    "db_path",
    type=click.Path(dir_okay=False, path_type=Path),
    envvar=DB_ENV_VAR,
    show_envvar=True,
    help="SQLite file holding your collection (default: the per-user data directory).",
)
@pass_app
def cli(app: AppContext, db_path: Path | None) -> None:
    """Review what you study right before you would forget it.

    Log an item right after you study it. It comes back for review at growing
    intervals, set by the Ebbinghaus ladder, FSRS or SM-2, and you grade each
    review again, hard, good or easy.
    """
    if db_path is not None:
        app.db_path = db_path


for _command in (*items.COMMANDS, *reviewing.COMMANDS, *collection.COMMANDS):
    cli.add_command(_command)


def main() -> None:
    """Console script entry point."""
    cli()
