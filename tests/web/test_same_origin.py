"""Forms that another website submits to the local app are refused (CSRF)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ebbinghaus_reviewer import Reviewer

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


@pytest.mark.parametrize("origin", ["https://evil.example", "http://testserver:8000", "null"])
def test_form_posts_from_other_sites_are_refused(
    client: TestClient, reviewer: Reviewer, origin: str
) -> None:
    item = reviewer.add("x")
    for url, data in ((f"/items/{item.id}/grade", {"grade": "good"}), ("/items", {"title": "y"})):
        response = client.post(url, data=data, headers={"Origin": origin})
        assert response.status_code == 403
        assert "Forms on other websites cannot change your collection." in response.text
    response = client.post(f"/items/{item.id}/delete", headers={"Origin": origin})
    assert response.status_code == 403
    assert [i.title for i in reviewer.items()] == ["x"]
    assert reviewer.history(item.id) == []


def test_the_apps_own_forms_are_accepted(client: TestClient, reviewer: Reviewer) -> None:
    item = reviewer.add("x")
    response = client.post(
        f"/items/{item.id}/grade",
        data={"grade": "good"},
        headers={"Origin": "http://testserver"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert len(reviewer.history(item.id)) == 1


def test_pages_can_be_opened_from_anywhere(client: TestClient) -> None:
    assert client.get("/", headers={"Origin": "https://elsewhere.example"}).status_code == 200
