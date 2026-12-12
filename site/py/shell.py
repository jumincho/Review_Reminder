"""Run the real ``ebbinghaus`` command line inside the demo site's terminal.

The site loads Pyodide, unpacks the package's wheel and its dependencies, and
calls :func:`run` for every line typed into the terminal. Output streams to the
page through ``write``. Interactive prompts, as in ``ebbinghaus review``, wait
for the next line typed into the terminal when the browser can suspend
WebAssembly (JavaScript Promise Integration), and otherwise explain how to use
``ebbinghaus grade`` instead.

The collection is a SQLite file in Pyodide's in-memory file system, so it
lasts until the page is reloaded.
"""

from __future__ import annotations

import os
import shlex
from collections.abc import Awaitable, Callable
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import TextIO

import click
import click.termui
from rich.console import Console

from ebbinghaus_reviewer.cli import AppContext, cli

DB_PATH = Path("/home/pyodide/ebbinghaus.sqlite3")
NO_PROMPTS = (
    "This browser cannot pause Python for your answer, so the interactive review is off here.\n"
    "Grade an item directly instead, for example: ebbinghaus grade 7 good"
)


class Stream:
    """A text stream that hands everything written to it to the page."""

    def __init__(self, write: Callable[[str], object]) -> None:
        self._write = write

    def write(self, text: str | bytes) -> int:
        # Click hands over bytes when it writes to a stream it does not know.
        chunk = text.decode() if isinstance(text, bytes) else text
        if chunk:
            self._write(chunk)
        return len(text)

    def flush(self) -> None:
        """Nothing is buffered."""

    def isatty(self) -> bool:
        return True


class NoPrompts(Exception):  # noqa: N818
    """Raised when a command asks a question the browser cannot wait for."""


def prompter(
    read_line: Callable[[], Awaitable[str]], write: Callable[[str], object]
) -> Callable[[str], str]:
    """Click's line reader, answered by the next line typed into the terminal.

    Click hands the question to the reader instead of printing it, the way
    :func:`input` does, so the reader prints it first.
    """
    try:
        from pyodide.ffi import can_run_sync, run_sync
    except ImportError:  # pragma: no cover - outside Pyodide
        can_run_sync = None

    def ask(prompt: str = "") -> str:
        if can_run_sync is None or not can_run_sync():
            raise NoPrompts
        write(prompt)
        return str(run_sync(read_line()))

    return ask


def run(
    line: str,
    *,
    write: Callable[[str], object],
    read_line: Callable[[], Awaitable[str]],
    width: int = 80,
) -> int:
    """Run one command line and return its exit status."""
    try:
        argv = shlex.split(line)
    except ValueError as exc:
        write(f"{exc}\n")
        return 2
    if argv[:1] == ["ebbinghaus"]:
        argv = argv[1:]
    stream: TextIO = Stream(write)  # type: ignore[assignment]
    console = Console(
        file=stream,
        force_terminal=True,
        color_system="truecolor",
        width=max(40, width),
        highlight=False,
        legacy_windows=False,
    )
    app = AppContext(db_path=DB_PATH, console=console)
    click.termui.visible_prompt_func = prompter(read_line, stream.write)
    os.environ["COLUMNS"] = str(width)
    with redirect_stdout(stream), redirect_stderr(stream):
        try:
            result = cli.main(
                args=argv,
                prog_name="ebbinghaus",
                obj=app,
                standalone_mode=False,
                color=True,
            )
        except NoPrompts:
            write(f"\n{NO_PROMPTS}\n")
            return 1
        except click.exceptions.Abort:
            write("\nAborted.\n")
            return 1
        except click.ClickException as exc:
            exc.show()
            return exc.exit_code
        except SystemExit as exc:
            return int(exc.code or 0)
    return result if isinstance(result, int) else 0
