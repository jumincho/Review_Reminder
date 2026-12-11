"""Commands for the whole collection: stats, export, import, demo and serve."""

from __future__ import annotations

import ipaddress
import json
from typing import IO

import click
from rich.text import Text

from ebbinghaus_reviewer.cli import render
from ebbinghaus_reviewer.cli.context import AppContext, pass_app, reported_errors
from ebbinghaus_reviewer.demo import seed_demo
from ebbinghaus_reviewer.plumbob import collection_mood

__all__ = ["COMMANDS", "demo", "export", "import_items", "serve", "stats"]


@click.command()
@pass_app
def stats(app: AppContext) -> None:
    """Summarise your collection and recent reviews."""
    with app.reviewer() as reviewer:
        mood = collection_mood(reviewer.due(), reviewer.now())
        app.console.print(render.stats_table(reviewer.stats(), mood))


@click.command()
@click.option(
    "-o",
    "--output",
    type=click.File("w", encoding="utf-8"),
    default="-",
    help="Write to this file instead of standard output.",
)
@pass_app
def export(app: AppContext, output: IO[str]) -> None:
    """Export the whole collection, with history, as JSON."""
    with app.reviewer() as reviewer:
        json.dump(reviewer.export_data(), output, ensure_ascii=False, indent=2)
        output.write("\n")


@click.command(name="import")
@click.argument("source", type=click.File("r", encoding="utf-8"))
@pass_app
def import_items(app: AppContext, source: IO[str]) -> None:
    """Add every item from a JSON export. SOURCE may be '-' for standard input."""
    try:
        document = json.load(source)
    except json.JSONDecodeError as exc:
        raise click.ClickException(f"Not valid JSON: {exc}") from None
    with app.reviewer() as reviewer:
        count = reviewer.import_data(document)
        app.console.print(f"Imported {count} item{'s' if count != 1 else ''}.")


@click.command()
@click.option("--force", is_flag=True, help="Add the samples even if the collection is not empty.")
@pass_app
def demo(app: AppContext, force: bool) -> None:
    """Fill the collection with sample items and review history."""
    with app.reviewer() as reviewer:
        if reviewer.items() and not force:
            raise click.ClickException(
                "The collection is not empty. Use --db to pick another file, or --force."
            )
        count = seed_demo(reviewer.repository, now=reviewer.now())
        app.console.print(f"Added {count} sample items. Try [bold]ebbinghaus due[/bold].")


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:  # a host name
        return False


@click.command()
@click.option("--host", default="127.0.0.1", show_default=True, help="Interface to bind.")
@click.option("--port", type=click.IntRange(1, 65535), default=8000, show_default=True)
@pass_app
def serve(app: AppContext, host: str, port: int) -> None:
    """Run the web app. Needs the 'web' extra."""
    try:
        import uvicorn

        from ebbinghaus_reviewer.web import create_app
    except ImportError:
        raise click.ClickException(
            "The web app needs extra packages: pip install 'ebbinghaus-reviewer[web]'"
        ) from None
    path = app.collection_path
    with reported_errors():
        web_app = create_app(path, clock=app.clock, tz=app.tz)
    url = f"http://[{host}]:{port}" if ":" in host else f"http://{host}:{port}"
    app.console.print(Text.assemble(f"Serving {path} at ", (url, "bold"), " (Ctrl+C to stop)"))
    if not _is_loopback(host):
        app.console.print(
            "[yellow]Warning:[/yellow] the web app has no accounts. Anyone who can reach "
            "this address can read and change your collection."
        )
    uvicorn.run(web_app, host=host, port=port)


COMMANDS = (stats, export, import_items, demo, serve)
