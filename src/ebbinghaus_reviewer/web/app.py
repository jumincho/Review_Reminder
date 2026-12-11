"""The application factory: wires settings, templates, routes and error pages together.

The app is meant to run on your own machine. It binds to localhost and has
no accounts.
"""

from __future__ import annotations

import os
from datetime import datetime, tzinfo
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from starlette.exceptions import HTTPException as StarletteHTTPException

from ebbinghaus_reviewer import __version__, sprites
from ebbinghaus_reviewer.config import default_db_path
from ebbinghaus_reviewer.durations import format_interval, format_relative
from ebbinghaus_reviewer.errors import ItemNotFoundError, ReviewerError
from ebbinghaus_reviewer.models import MAX_TITLE_LENGTH
from ebbinghaus_reviewer.plumbob import Mood, mood_of
from ebbinghaus_reviewer.presentation import (
    GRADE_HINTS,
    MOOD_DESCRIPTIONS,
    STRATEGY_LABELS,
    STRATEGY_NAMES,
    day_label,
    due_label,
    interval_label,
    next_review_label,
    percent_label,
    retention_label,
    schedule_label,
)
from ebbinghaus_reviewer.scheduling import Grade, Strategy
from ebbinghaus_reviewer.service import Clock, system_clock
from ebbinghaus_reviewer.storage import Repository
from ebbinghaus_reviewer.web import routes

__all__ = ["create_app"]

_HERE = Path(__file__).parent


def _templates(tz: tzinfo | None) -> Jinja2Templates:
    """The Jinja2 environment, with the display helpers the templates call."""
    templates = Jinja2Templates(directory=_HERE / "templates")

    def local(moment: datetime, fmt: str = "%Y-%m-%d %H:%M") -> str:
        return moment.astimezone(tz).strftime(fmt)

    def plumbob_svg(
        mood: Mood,
        scale: int = 2,
        label: str | None = None,
        title: str | None = None,
        css_class: str | None = None,
    ) -> Markup:
        # The sprite module escapes every value it puts into the markup.
        return Markup(sprites.svg(mood, scale, label=label, title=title, css_class=css_class))

    def plumbob_paths(mood: Mood) -> Markup:
        return Markup(sprites.paths(mood))

    templates.env.filters["local"] = local
    templates.env.globals.update(
        version=__version__,
        max_title_length=MAX_TITLE_LENGTH,
        grades=list(Grade),
        grade_hints=GRADE_HINTS,
        strategies=list(Strategy),
        strategy_labels=STRATEGY_LABELS,
        strategy_names=STRATEGY_NAMES,
        next_review_label=next_review_label,
        mood_of=mood_of,
        brand_mood=Mood.FRESH,
        plumbob_svg=plumbob_svg,
        plumbob_paths=plumbob_paths,
        mood_descriptions=MOOD_DESCRIPTIONS,
        day_label=day_label,
        due_label=due_label,
        interval_label=interval_label,
        percent_label=percent_label,
        retention_label=retention_label,
        schedule_label=schedule_label,
        format_interval=format_interval,
        format_relative=format_relative,
    )
    return templates


def create_app(
    db_path: str | os.PathLike[str] | None = None,
    *,
    clock: Clock = system_clock,
    tz: tzinfo | None = None,
) -> FastAPI:
    """Build the web app.

    Args:
        db_path: The collection to serve (default: the same one as the CLI).
        clock: Source of the current time (injectable for tests).
        tz: Time zone that defines "today" (default: the system's).

    Raises:
        DatabaseError: If the collection cannot be opened. It is opened (and
            created or migrated) once here, so a bad file fails at startup
            rather than on the first request.
    """
    path = Path(db_path) if db_path is not None else default_db_path()
    Repository(path).close()

    # An HTML app, so no generated API documentation or schema.
    app = FastAPI(
        title="Ebbinghaus Reviewer",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = routes.Settings(db_path=path, clock=clock, tz=tz)
    app.state.templates = _templates(tz)
    app.mount("/static", StaticFiles(directory=_HERE / "static"), name="static")
    app.include_router(routes.router)
    app.exception_handler(ItemNotFoundError)(routes.item_not_found)
    app.exception_handler(ReviewerError)(routes.reviewer_error)
    app.exception_handler(StarletteHTTPException)(routes.http_error)
    app.exception_handler(RequestValidationError)(routes.invalid_request)
    return app
