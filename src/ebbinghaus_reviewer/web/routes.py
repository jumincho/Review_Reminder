"""The pages of the web app.

Every page is server-rendered and works without JavaScript: navigation is
plain links, and every action is an HTML form that redirects back
(POST/redirect/GET). Each request opens its own connection to the collection
through :func:`get_reviewer`, configured by the :class:`Settings` that
:func:`~ebbinghaus_reviewer.web.app.create_app` stores on the application.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta, tzinfo
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from ebbinghaus_reviewer import __version__
from ebbinghaus_reviewer.errors import InvalidInputError, ItemNotFoundError
from ebbinghaus_reviewer.plumbob import Mood, collection_mood, mood_of
from ebbinghaus_reviewer.scheduling import Grade, Strategy
from ebbinghaus_reviewer.service import Clock, Reviewer
from ebbinghaus_reviewer.storage import Repository
from ebbinghaus_reviewer.web.chart import curve_chart

__all__ = ["Settings", "get_reviewer", "item_not_found", "render", "router"]


@dataclass(frozen=True)
class Settings:
    """What the app serves; kept on ``app.state.settings``."""

    db_path: Path
    clock: Clock
    tz: tzinfo | None


def get_reviewer(request: Request) -> Iterator[Reviewer]:
    """A reviewer over its own connection, closed when the request is done."""
    settings: Settings = request.app.state.settings
    with Repository(settings.db_path) as repository:
        yield Reviewer(repository, clock=settings.clock, tz=settings.tz)


ReviewerDep = Annotated[Reviewer, Depends(get_reviewer)]


def render(
    request: Request, template: str, context: dict[str, Any], *, status_code: int = 200
) -> HTMLResponse:
    """Render a page with the app's templates (kept on ``app.state.templates``)."""
    templates: Jinja2Templates = request.app.state.templates
    return templates.TemplateResponse(request, template, context, status_code=status_code)


def _redirect(url: str) -> RedirectResponse:
    """Redirect after a successful form post (303 See Other: follow with a GET)."""
    return RedirectResponse(url, status_code=303)


def _safe_next(target: str | None, default: str) -> str:
    """Only allow redirects to local paths (no scheme, host or protocol-relative URLs)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return default


def _items_context(reviewer: Reviewer, subject: str | None, **extra: Any) -> dict[str, Any]:
    return {
        "now": reviewer.now(),
        "items": reviewer.items(subject=subject),
        "subject": subject,
        "subjects": reviewer.subjects(),
        **extra,
    }


def _item_context(reviewer: Reviewer, item_id: int, **extra: Any) -> dict[str, Any]:
    item = reviewer.get(item_id)
    now = reviewer.now()
    return {
        "now": now,
        "item": item,
        "history": list(reversed(reviewer.history(item_id))),
        "chart": curve_chart(item, now),
        "subjects": reviewer.subjects(),
        **extra,
    }


async def item_not_found(request: Request, exc: ItemNotFoundError) -> HTMLResponse:
    """Exception handler: a 404 page for an unknown item id."""
    message = f"There is no item #{exc.item_id}."
    context = {"title": "Not found", "message": message}
    return render(request, "error.html", context, status_code=404)


router = APIRouter()


@router.get("/healthz")
def healthz() -> JSONResponse:
    return JSONResponse({"status": "ok", "version": __version__})


@router.get("/", response_class=HTMLResponse)
def today(request: Request, reviewer: ReviewerDep) -> HTMLResponse:
    due = reviewer.due()
    now = reviewer.now()
    return render(
        request,
        "today.html",
        {
            "now": now,
            "stats": reviewer.stats(),
            "due": due,
            "mood": collection_mood(due, now),
            "fading": sum(mood_of(item, now) is Mood.FADING for item in due),
            "next_up": None if due else reviewer.next_scheduled(),
            "subjects": reviewer.subjects(),
        },
    )


@router.get("/review", response_class=HTMLResponse)
def review(
    request: Request, reviewer: ReviewerDep, subject: Annotated[str | None, Query()] = None
) -> HTMLResponse:
    subject = subject or None
    due = reviewer.due(subject=subject)
    return render(
        request,
        "review.html",
        {
            "now": reviewer.now(),
            "item": due[0] if due else None,
            "remaining": len(due),
            "subject": subject,
            "next_up": None if due else reviewer.next_scheduled(subject=subject),
        },
    )


@router.post("/items/{item_id}/grade")
def grade_item(
    item_id: int,
    reviewer: ReviewerDep,
    grade: Annotated[Grade, Form()],
    next_url: Annotated[str | None, Form(alias="next")] = None,
) -> RedirectResponse:
    reviewer.grade(item_id, grade)
    return _redirect(_safe_next(next_url, "/review"))


@router.get("/items", response_class=HTMLResponse)
def items(
    request: Request, reviewer: ReviewerDep, subject: Annotated[str | None, Query()] = None
) -> HTMLResponse:
    return render(request, "items.html", _items_context(reviewer, subject or None))


@router.post("/items", response_model=None)
def add_item(
    request: Request,
    reviewer: ReviewerDep,
    title: Annotated[str, Form()],
    notes: Annotated[str, Form()] = "",
    subject: Annotated[str, Form()] = "",
    strategy: Annotated[Strategy, Form()] = Strategy.LADDER,
    next_url: Annotated[str | None, Form(alias="next")] = None,
) -> HTMLResponse | RedirectResponse:
    try:
        reviewer.add(title, notes=notes, subject=subject or None, strategy=strategy)
    except InvalidInputError as exc:
        draft = {"title": title, "notes": notes, "subject": subject, "strategy": strategy}
        context = _items_context(reviewer, None, error=str(exc), draft=draft)
        return render(request, "items.html", context, status_code=400)
    return _redirect(_safe_next(next_url, "/items"))


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail(request: Request, item_id: int, reviewer: ReviewerDep) -> HTMLResponse:
    return render(request, "item.html", _item_context(reviewer, item_id))


@router.post("/items/{item_id}", response_model=None)
def edit_item(
    request: Request,
    item_id: int,
    reviewer: ReviewerDep,
    title: Annotated[str, Form()],
    notes: Annotated[str, Form()] = "",
    subject: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    try:
        reviewer.edit(item_id, title=title, notes=notes, subject=subject or None)
    except InvalidInputError as exc:
        context = _item_context(reviewer, item_id, error=str(exc))
        return render(request, "item.html", context, status_code=400)
    return _redirect(f"/items/{item_id}")


@router.post("/items/{item_id}/restart")
def restart_item(
    item_id: int, reviewer: ReviewerDep, strategy: Annotated[str, Form()] = ""
) -> RedirectResponse:
    # An empty choice keeps the current strategy; anything unknown is ignored too.
    chosen = Strategy(strategy) if strategy in {member.value for member in Strategy} else None
    reviewer.restart(item_id, strategy=chosen)
    return _redirect(f"/items/{item_id}")


@router.post("/items/{item_id}/delete")
def delete_item(item_id: int, reviewer: ReviewerDep) -> RedirectResponse:
    reviewer.delete(item_id)
    return _redirect("/items")


@router.get("/agenda", response_class=HTMLResponse)
def agenda(
    request: Request, reviewer: ReviewerDep, days: Annotated[int, Query(ge=1, le=366)] = 14
) -> HTMLResponse:
    today = reviewer.today()
    return render(
        request,
        "agenda.html",
        {
            "now": reviewer.now(),
            "today": today,
            "tomorrow": today + timedelta(days=1),
            "days": days,
            "agenda": reviewer.agenda(days=days),
        },
    )
