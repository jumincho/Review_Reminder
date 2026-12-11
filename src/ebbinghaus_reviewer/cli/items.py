"""Commands that manage single items: add, list, show, edit, restart and delete."""

from __future__ import annotations

from datetime import datetime

import click
from rich.text import Text

from ebbinghaus_reviewer.cli import render
from ebbinghaus_reviewer.cli.context import AppContext, pass_app
from ebbinghaus_reviewer.durations import parse_duration
from ebbinghaus_reviewer.presentation import due_label, schedule_label
from ebbinghaus_reviewer.scheduling import Strategy
from ebbinghaus_reviewer.service import Reviewer

__all__ = ["COMMANDS", "add", "delete", "edit", "list_items", "restart", "show"]

_STRATEGIES = click.Choice([strategy.value for strategy in Strategy])
_STRATEGY_HELP = (
    "ladder reviews after 10 min, 1 day, 1 week and 1 month. "
    "fsrs fits each interval to the item's memory with FSRS-6. "
    "sm2 grows intervals with SuperMemo-2."
)
_WHEN_HINT = "use 'now', '<duration> ago' such as '2h ago', or an ISO time like 2026-09-23T14:00"


def _parse_when(text: str, reviewer: Reviewer) -> datetime:
    """Parse ``now``, ``<duration> ago`` (such as ``2h ago``) or an ISO local date and time."""
    value = text.strip().lower()
    if value == "now":
        return reviewer.now()
    try:
        if value.endswith(" ago"):
            return reviewer.now() - parse_duration(value.removesuffix(" ago"))
        moment = datetime.fromisoformat(text.strip())
    except ValueError:
        raise click.BadParameter(_WHEN_HINT, param_hint="'--studied'") from None
    return moment if moment.tzinfo else reviewer.localize(moment)


@click.command()
@click.argument("title")
@click.option("-n", "--notes", default="", help="Notes or the answer, revealed during review.")
@click.option("-s", "--subject", help="Group items, for example by course.")
@click.option(
    "--strategy",
    type=_STRATEGIES,
    default=Strategy.LADDER.value,
    show_default=True,
    help=_STRATEGY_HELP,
)
@click.option(
    "--studied",
    metavar="WHEN",
    help="When you studied it: 'now' (default), '<duration> ago' such as '2h ago', "
    "or an ISO time like 2026-09-23T14:00.",
)
@pass_app
def add(
    app: AppContext,
    title: str,
    notes: str,
    subject: str | None,
    strategy: str,
    studied: str | None,
) -> None:
    """Log something you just studied."""
    with app.reviewer() as reviewer:
        studied_at = _parse_when(studied, reviewer) if studied else None
        item = reviewer.add(
            title, notes=notes, subject=subject, strategy=Strategy(strategy), studied_at=studied_at
        )
        now = reviewer.now()
        first = "is due now" if item.is_due(now) else due_label(item, now).removeprefix("due ")
        message = f" {item.title}. First review {first}."
        app.console.print(Text.assemble("Added ", (f"#{item.id}", "cyan"), message))


@click.command(name="list")
@click.option("-s", "--subject", help="Only this subject.")
@click.option("--active", is_flag=True, help="Hide mastered items.")
@pass_app
def list_items(app: AppContext, subject: str | None, active: bool) -> None:
    """List your items and their schedules."""
    with app.reviewer() as reviewer:
        items = reviewer.items(subject=subject, include_mastered=not active)
        if not items:
            app.console.print("No items yet. Log what you study with [bold]ebbinghaus add[/bold].")
            return
        app.console.print(render.items_table(items, reviewer.now(), title=f"Items ({len(items)})"))


@click.command()
@click.argument("item_id", type=int)
@pass_app
def show(app: AppContext, item_id: int) -> None:
    """Show one item with its review history."""
    with app.reviewer() as reviewer:
        item = reviewer.get(item_id)
        app.console.print(render.item_panel(item, reviewer.now(), reviewer.local))
        history = reviewer.history(item_id)
        if history:
            app.console.print(render.history_table(history, reviewer.local))


@click.command()
@click.argument("item_id", type=int)
@click.option("--title", help="New title.")
@click.option("-n", "--notes", help="New notes.")
@click.option("-s", "--subject", help="New subject.")
@click.option("--clear-subject", is_flag=True, help="Remove the subject.")
@pass_app
def edit(
    app: AppContext,
    item_id: int,
    title: str | None,
    notes: str | None,
    subject: str | None,
    clear_subject: bool,
) -> None:
    """Change the text of ITEM_ID. Its schedule is kept."""
    if subject is not None and clear_subject:
        raise click.UsageError("--subject and --clear-subject are mutually exclusive.")
    if title is None and notes is None and subject is None and not clear_subject:
        raise click.UsageError("Nothing to change. Pass --title, --notes or --subject.")
    with app.reviewer() as reviewer:
        if subject is not None or clear_subject:
            item = reviewer.edit(item_id, title=title, notes=notes, subject=subject)
        else:
            item = reviewer.edit(item_id, title=title, notes=notes)
        app.console.print(Text.assemble("Updated ", (f"#{item.id}", "cyan"), f" {item.title}."))


@click.command()
@click.argument("item_id", type=int)
@click.option("--strategy", type=_STRATEGIES, help="Switch to this strategy as well.")
@pass_app
def restart(app: AppContext, item_id: int, strategy: str | None) -> None:
    """Start the schedule of ITEM_ID over, as if you had just studied it."""
    with app.reviewer() as reviewer:
        item = reviewer.restart(item_id, strategy=Strategy(strategy) if strategy else None)
        app.console.print(
            Text.assemble(
                "Restarted ",
                (f"#{item.id}", "cyan"),
                f". {schedule_label(item)}, {due_label(item, reviewer.now())}.",
            )
        )


@click.command()
@click.argument("item_id", type=int)
@click.option("-y", "--yes", is_flag=True, help="Do not ask for confirmation.")
@pass_app
def delete(app: AppContext, item_id: int, yes: bool) -> None:
    """Delete ITEM_ID and its review history."""
    with app.reviewer() as reviewer:
        item = reviewer.get(item_id)
        if not yes:
            click.confirm(f"Delete #{item.id} '{item.title}' and its history?", abort=True)
        reviewer.delete(item_id)
        app.console.print(Text.assemble("Deleted ", (f"#{item_id}", "cyan"), "."))


COMMANDS = (add, list_items, show, edit, restart, delete)
