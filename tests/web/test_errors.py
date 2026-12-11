"""Errors are shown as pages of the app, never as JSON or a bare server error."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


def is_page(response: object) -> bool:
    headers = getattr(response, "headers", {})
    return str(headers.get("content-type", "")).startswith("text/html")


def test_unknown_pages(client: TestClient) -> None:
    for url in ("/nowhere", "/static/missing.css", "/docs", "/openapi.json"):
        response = client.get(url)
        assert response.status_code == 404
        assert is_page(response)
    assert "There is no page at this address." in client.get("/nowhere").text


def test_unknown_items_link_back_to_the_list(client: TestClient) -> None:
    response = client.get("/items/99")
    assert response.status_code == 404
    assert "There is no item #99." in response.text
    assert '<a class="button" href="/items">Back to items</a>' in response.text


def test_wrong_method(client: TestClient) -> None:
    response = client.get("/items/1/grade")
    assert response.status_code == 405
    assert is_page(response)
    assert response.headers["allow"] == "POST"


def test_invalid_values_are_named(client: TestClient) -> None:
    response = client.get("/agenda", params={"days": 0})
    assert response.status_code == 422
    assert is_page(response)
    assert "The request could not be used. days: " in response.text


def test_a_database_that_breaks_while_serving(client: TestClient, db: Path) -> None:
    db.write_bytes(b"not a database" * 100)
    response = client.get("/")
    assert response.status_code == 500
    assert is_page(response)
    assert "is not an Ebbinghaus Reviewer database" in response.text
