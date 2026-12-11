"""Commands for the review loop: due, review, grade and agenda."""

from __future__ import annotations

import click
from rich.text import Text

from ebbinghaus_reviewer.cli import render
from ebbinghaus_reviewer.cli.context import AppContext, pass_app
from ebbinghaus_reviewer.scheduling import Grade

__all__ = ["COMMANDS", "agenda", "due", "grade", "review"]


@click.command()
@click.option("-s", "--subject", help="Only this subject.")
@click.option("--limit", type=click.IntRange(min=1), help="Show at most this many items.")
@pass_app
def due(app: AppContext, subject: str | None, limit: int | None) -> None:
    """Show what is due for review now."""
    with app.reviewer() as reviewer:
        items = reviewer.due(subject=subject, limit=limit)
        if not items:
            upcoming = reviewer.next_scheduled(subject=subject)
            app.console.print(render.caught_up(upcoming, reviewer.now()))
            return
        table = render.items_table(items, reviewer.now(), title=f"Due now ({len(items)})")
        app.console.print(table)


@click.command()
@click.argument("item_id", type=int, required=False)
@click.option("-s", "--subject", help="Only review this subject.")
@click.option("--limit", type=click.IntRange(min=1), help="Stop after this many items.")
@pass_app
def review(app: AppContext, item_id: int | None, subject: str | None, limit: int | None) -> None:
    """Review due items one by one, or just ITEM_ID."""
    console = app.console
    with app.reviewer() as reviewer:
        if item_id is not None:
            queue = [reviewer.get(item_id)]
        else:
            queue = reviewer.due(subject=subject, limit=limit)
        if not queue:
            upcoming = reviewer.next_scheduled(subject=subject)
            console.print(render.caught_up(upcoming, reviewer.now()))
            return
        console.print(
            Text(
                f"{len(queue)} to review. Grade each with a, h, g or e. Press s to skip, q to quit."
            )
        )
        reviewed = 0
        for position, item in enumerate(queue, start=1):
            console.print(
                render.review_card(item, reviewer.now(), position=position, total=len(queue))
            )
            if item.notes:
                answer = click.prompt(
                    "Recall it, then press Enter to see your notes",
                    default="",
                    show_default=False,
                )
                if answer.strip().lower() == "q":
                    break
                console.print(render.notes_panel(item.notes))
            console.print(render.grade_choices(reviewer.preview(item)))
            choice = click.prompt(
                "Grade",
                type=click.Choice(["a", "h", "g", "e", "s", "q"], case_sensitive=False),
                show_choices=False,
            ).lower()
            if choice == "q":
                break
            if choice == "s":
                continue
            chosen = Grade.parse(choice)
            console.print(render.outcome(reviewer.grade(item.id, chosen), chosen, reviewer.local))
            reviewed += 1
        console.print(f"Reviewed {reviewed} item{'s' if reviewed != 1 else ''}.")


@click.command()
@click.argument("item_id", type=int)
@click.argument("grade", type=click.Choice([grade.value for grade in Grade], case_sensitive=False))
@pass_app
def grade(app: AppContext, item_id: int, grade: str) -> None:
    """Record a review of ITEM_ID without the interactive prompt.

    GRADE is again, hard, good or easy.
    """
    with app.reviewer() as reviewer:
        chosen = Grade.parse(grade)
        outcome = render.outcome(reviewer.grade(item_id, chosen), chosen, reviewer.local)
        app.console.print(Text.assemble((f"#{item_id}", "cyan"), " ", outcome))


@click.command()
@click.option(
    "--days",
    type=click.IntRange(min=1, max=366),
    default=14,
    show_default=True,
    help="How many days ahead.",
)
@click.option("-s", "--subject", help="Only this subject.")
@pass_app
def agenda(app: AppContext, days: int, subject: str | None) -> None:
    """Show upcoming reviews day by day. Overdue reviews count as today."""
    with app.reviewer() as reviewer:
        schedule = reviewer.agenda(days=days, subject=subject)
        if not schedule:
            app.console.print(f"Nothing scheduled in the next {days} days.")
            return
        today = reviewer.today()
        now = reviewer.now()
        for entry in schedule:
            app.console.print(render.agenda_heading(entry.day, today))
            for item in entry.items:
                app.console.print(render.agenda_line(item, now, reviewer.local))


COMMANDS = (due, review, grade, agenda)
