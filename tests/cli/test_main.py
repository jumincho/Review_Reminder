"""The ``ebbinghaus`` group itself: help, version, database selection and entry points."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from ebbinghaus_reviewer import Reviewer, __version__
from ebbinghaus_reviewer.cli import AppContext, cli
from tests.support import CliHarness, FakeClock


def test_version_and_help(run: CliHarness) -> None:
    assert __version__ in run("--version").output
    output = run("--help").output
    commands = "add agenda delete demo due edit export grade import list restart review serve"
    for command in [*commands.split(), "show", "stats"]:
        assert f"  {command} " in output


def test_default_database_comes_from_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, clock: FakeClock
) -> None:
    db = tmp_path / "env.sqlite3"
    monkeypatch.setenv("EBBINGHAUS_DB", str(db))
    result = CliRunner().invoke(cli, ["add", "from env"], obj=AppContext(clock=clock))
    assert result.exit_code == 0, result.output
    assert db.exists()


def test_incompatible_database_is_reported(tmp_path: Path, clock: FakeClock) -> None:
    db = tmp_path / "text.sqlite3"
    db.write_text("not sqlite " * 100)
    run = CliHarness(db, clock)
    result = run("list", ok=False)
    assert result.exit_code == 1
    assert "is not an Ebbinghaus Reviewer database" in result.output
    if importlib.util.find_spec("fastapi") is not None:
        assert "is not an Ebbinghaus Reviewer database" in run("serve", ok=False).output


def test_python_dash_m(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "ebbinghaus_reviewer", "--db", str(tmp_path / "m.sqlite3"), "list"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "No items yet." in result.stdout


def test_bugs_are_not_disguised_as_user_errors(
    run: CliHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(_self: Reviewer) -> None:
        raise ValueError("a bug, not a user error")

    monkeypatch.setattr(Reviewer, "stats", broken)
    with pytest.raises(ValueError, match="a bug"):
        run("stats")
