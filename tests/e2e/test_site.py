"""The demo site in a real browser: the curve, the playground and the terminal."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, ConsoleMessage, Page, expect, sync_playwright


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    with sync_playwright() as driver:
        launched = driver.chromium.launch()
        yield launched
        launched.close()


@pytest.fixture(params=["light", "dark"])
def page(request: pytest.FixtureRequest, browser: Browser, base_url: str) -> Iterator[Page]:
    context = browser.new_context(
        color_scheme=request.param, viewport={"width": 1280, "height": 900}
    )
    tab = context.new_page()
    errors: list[str] = []

    def console(message: ConsoleMessage) -> None:
        if message.type == "error":
            errors.append(message.text)

    tab.on("pageerror", lambda error: errors.append(str(error)))
    tab.on("console", console)
    tab.goto(base_url)
    yield tab
    folder = os.environ.get("SCREENSHOTS")
    if folder:
        Path(folder).mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^\w-]+", "-", request.node.name).strip("-")
        tab.screenshot(path=str(Path(folder) / f"{name}.png"), full_page=True)
    context.close()
    assert errors == []


def test_curve_draws_and_follows_the_slider(page: Page) -> None:
    expect(page.locator("#chart .reviewed")).to_have_count(1)
    expect(page.locator("#chart .review-dot")).to_have_count(4)
    page.locator("#scrub").fill("1000")
    expect(page.locator("#readout")).to_contain_text("4 reviews")
    page.get_by_role("radio", name="FSRS-6").check()
    expect(page.locator("#chart .review-dot")).to_have_count(3)


def test_review_in_the_playground(page: Page) -> None:
    page.locator("#try").scroll_into_view_if_needed()
    due = page.locator("#due-list li")
    before = due.count()
    assert before >= 3
    page.get_by_role("button", name="Show notes").click()
    page.locator('#review .grade[data-grade="good"]').click()
    expect(page.locator("#review .toast")).to_contain_text("Next review in")
    expect(due).to_have_count(before - 1)
    page.get_by_role("button", name="+1 week").click()
    expect(due).not_to_have_count(before - 1)


def test_add_an_item(page: Page) -> None:
    page.get_by_text("Log something you just studied").click()
    page.get_by_label("Title").fill("Pythagorean theorem")
    page.get_by_label("Subject").fill("Math")
    page.get_by_role("button", name="Add", exact=True).click()
    expect(page.locator("#review .toast")).to_contain_text("First review in 10 min")
    page.get_by_role("button", name="+1 hour").click()
    expect(page.locator("#due-list")).to_contain_text("Pythagorean theorem")


def test_the_real_cli_runs_in_the_terminal(page: Page) -> None:
    page.locator("#terminal").scroll_into_view_if_needed()
    page.get_by_role("button", name="Start the terminal").click()
    output = page.locator("#term-output")
    expect(output).to_contain_text("Due now", timeout=90_000)
    expect(page.locator("#term-start")).to_be_hidden()
    line = page.locator("#term-line")
    line.fill("ebbinghaus review --limit 1")
    line.press("Enter")
    expect(output).to_contain_text("Recall it, then press Enter")
    line.press("Enter")
    expect(output).to_contain_text("Grade:")
    line.fill("g")
    line.press("Enter")
    expect(output).to_contain_text("Reviewed 1 item.")
    line.fill("ebbinghaus stats")
    line.press("Enter")
    expect(output).to_contain_text("Recall rate, last 30 days")
