"""Commands that manage single items: add, list, show, edit, restart and delete."""

from __future__ import annotations

from datetime import timedelta

from tests.support import CliHarness, FakeClock


def test_add_and_list(run: CliHarness) -> None:
    output = run("add", "Krebs cycle", "--notes", "eight steps", "--subject", "Biology").output
    assert "Added #1 Krebs cycle. First review in 10 min." in output
    listing = run("list").output
    assert "Krebs cycle" in listing
    assert "Biology" in listing
    assert "ladder 1/4" in listing


def test_add_with_a_past_study_time(run: CliHarness) -> None:
    assert "First review is due now" in run("add", "x", "--studied", "2h ago").output
    run("add", "y", "--studied", "2026-03-01T20:00")
    run("add", "z", "--studied", "now", "--strategy", "sm2")
    assert "Items (3)" in run("list").output


def test_add_rejects_bad_input(run: CliHarness) -> None:
    for when in ("yesterday-ish", "soon ago"):
        result = run("add", "x", "--studied", when, ok=False)
        assert result.exit_code == 2
        assert "Invalid value for '--studied'" in result.output
    result = run("add", "   ", ok=False)
    assert result.exit_code == 1
    assert "title must not be empty" in result.output
    result = run("add", "x", "--studied", "2030-01-01T00:00", ok=False)
    assert "cannot be in the future" in result.output


def test_list_filters(run: CliHarness) -> None:
    assert "No items yet." in run("list").output
    run("add", "biology", "--subject", "Biology")
    run("add", "history", "--subject", "History")
    filtered = run("list", "--subject", "History").output
    assert "history" in filtered
    assert "biology" not in filtered
    run("grade", "1", "easy")
    run("grade", "1", "easy")  # past the top rung: mastered
    listing = run("list").output
    assert "Items (2)" in listing
    assert "ladder done" in listing
    assert "mastered" in listing
    active = run("list", "--active").output
    assert "Items (1)" in active
    assert "biology" not in active


def test_show_edit_restart_delete(run: CliHarness, clock: FakeClock) -> None:
    run("add", "Treaty", "--subject", "History", "--strategy", "sm2")
    clock.advance(timedelta(days=1))
    run("grade", "1", "hard")
    shown = run("show", "1").output
    assert "SM-2, review 1, ease 2.36" in shown
    assert "on time" in shown
    assert "◆ Fresh: nothing to review yet." in shown

    run("edit", "1", "--title", "Treaty of Westphalia", "--notes", "1648")
    assert "Treaty of Westphalia" in run("show", "1").output
    run("edit", "1", "--clear-subject")
    assert "History" not in run("list").output
    assert run("edit", "1", ok=False).exit_code == 2
    assert run("edit", "1", "-s", "A", "--clear-subject", ok=False).exit_code == 2

    restarted = run("restart", "1", "--strategy", "ladder").output
    assert "Restarted #1. Ladder, step 1 of 4" in restarted

    assert run("delete", "1", stdin="n\n", ok=False).exit_code == 1  # aborted
    assert "Deleted #1." in run("delete", "1", "--yes").output
    assert "No items yet." in run("list").output


def test_unknown_items_are_reported(run: CliHarness) -> None:
    for args in (("show", "7"), ("edit", "7", "--title", "x"), ("restart", "7"), ("delete", "7")):
        result = run(*args, ok=False)
        assert result.exit_code == 1
        assert "There is no item #7." in result.output


def test_user_text_is_printed_verbatim(run: CliHarness, clock: FakeClock) -> None:
    """Square brackets in titles and subjects are text, not console markup."""
    run("add", "Arrays [index] and [/]", "--subject", "[/oops]", "--notes", "[red]n")
    clock.advance(timedelta(minutes=10))
    for command in ("list", "due", "agenda", "show"):
        output = run(command, *(["1"] if command == "show" else [])).output
        assert "Arrays [index] and [/]" in output
        assert "[/oops]" in output
    assert "[red]n" in run("show", "1").output
