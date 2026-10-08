"""Commands for the whole collection: stats, export, import, demo and serve."""

from __future__ import annotations

import builtins
import json
from pathlib import Path

import pytest

from tests.support import CliHarness, FakeClock


def test_stats(run: CliHarness) -> None:
    run("add", "overdue", "--studied", "1d ago")
    assert "◆ fading" in run("stats").output
    run("grade", "1", "again")
    stats = run("stats").output
    assert "◆ fresh" in stats
    assert "Reviews today" in stats
    assert "0%" in stats  # the only review was "again"
    assert "1 day" in stats  # streak


def test_export_and_import(run: CliHarness, tmp_path: Path, clock: FakeClock) -> None:
    run("add", "exported", "--subject", "S")
    out = tmp_path / "export.json"
    run("export", "--output", str(out))
    document = json.loads(out.read_text(encoding="utf-8"))
    assert document["items"][0]["title"] == "exported"
    assert json.loads(run("export").output)["format"] == "ebbinghaus-reviewer"

    other = CliHarness(tmp_path / "other.sqlite3", clock)
    assert "Imported 1 item." in other("import", str(out)).output
    assert "exported" in other("list").output

    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert "Not valid JSON" in other("import", str(bad), ok=False).output
    bad.write_text('{"format": "x"}', encoding="utf-8")
    assert "not an ebbinghaus-reviewer export" in other("import", str(bad), ok=False).output


def test_demo(run: CliHarness) -> None:
    assert "Added 8 sample items." in run("demo").output
    assert "not empty" in run("demo", ok=False).output
    assert "Added 8 sample items." in run("demo", "--force").output


def test_serve_explains_missing_extra(run: CliHarness, monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = builtins.__import__

    def fake_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "uvicorn":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(builtins, "__import__", fake_import)
    result = run("serve", ok=False)
    assert "pip install 'ebbinghaus-reviewer[web]'" in result.output


def test_serve_runs_uvicorn(run: CliHarness, monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("fastapi")
    import uvicorn

    calls: list[tuple[object, str, int]] = []
    monkeypatch.setattr(uvicorn, "run", lambda app, host, port: calls.append((app, host, port)))
    output = run("serve", "--port", "8123").output
    assert "http://127.0.0.1:8123" in output
    assert "Warning" not in output
    [(app, host, port)] = calls
    assert (host, port) == ("127.0.0.1", 8123)
    assert type(app).__name__ == "FastAPI"


@pytest.mark.parametrize(
    ("host", "url", "warned"),
    [
        ("localhost", "http://localhost:8000", False),
        ("::1", "http://[::1]:8000", False),
        ("0.0.0.0", "http://0.0.0.0:8000", True),
        ("example.local", "http://example.local:8000", True),
    ],
)
def test_serve_on_other_interfaces(
    run: CliHarness, monkeypatch: pytest.MonkeyPatch, host: str, url: str, warned: bool
) -> None:
    pytest.importorskip("fastapi")
    import uvicorn

    monkeypatch.setattr(uvicorn, "run", lambda app, host, port: None)
    output = run("serve", "--host", host).output
    assert url in output
    assert ("anyone who can reach this address" in output) is warned
