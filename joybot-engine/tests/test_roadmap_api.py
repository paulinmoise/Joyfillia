"""The Roadmap's doors, which the Owner's page uses, against a real store."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part
from test_mission_api import load_api, serve

store_part = part("store")


@pytest.fixture
def home(root: Path, monkeypatch) -> Path:
    """Bakery (1) with frank and shema as Members; Lending (2) with teta."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    store = store_part.BrainStore(root / "joybot")
    bakery = store.create_workspace("Bakery")
    lending = store.create_workspace("Lending")
    store.set_members(bakery.id, ["frank", "shema"])
    store.set_members(lending.id, ["teta"])
    store.close()
    return root


@pytest.fixture
def client(home):
    with serve(load_api("roadmap_api_under_test")) as started:
        yield started


def test_a_workspace_with_no_cards_has_none(client):
    answer = client.get("/roadmap/1")
    assert answer.status_code == 200 and answer.json() == {"cards": []}


def test_the_owner_adds_changes_and_deletes_a_card(client):
    made = client.post("/roadmap/1/cards", json={"title": "Gift cards", "priority": "must", "area": "sales"})
    assert made.status_code == 200
    card = made.json()["card"]
    assert (card["title"], card["column"], card["priority"], card["area"]) == ("Gift cards", "idea", "must", "sales")

    changed = client.patch(f"/roadmap/cards/{card['id']}", json={"column": "testing", "agent": "frank"})
    assert changed.json()["card"]["column"] == "testing" and changed.json()["card"]["agent"] == "frank"

    assert client.delete(f"/roadmap/cards/{card['id']}").json() == {"ok": True}
    assert client.get("/roadmap/1").json() == {"cards": []}


def test_one_workspaces_cards_are_not_seen_from_another(client):
    client.post("/roadmap/1/cards", json={"title": "Gift cards"})
    client.post("/roadmap/2/cards", json={"title": "Loan form"})
    assert [card["title"] for card in client.get("/roadmap/1").json()["cards"]] == ["Gift cards"]
    assert [card["title"] for card in client.get("/roadmap/2").json()["cards"]] == ["Loan form"]


def test_handing_a_card_marks_it_in_progress_with_the_agent(client):
    card = client.post("/roadmap/1/cards", json={"title": "Landing page"}).json()["card"]
    handed = client.post(f"/roadmap/cards/{card['id']}/handed", json={"agent": "shema", "session_id": "s-9"})
    assert handed.status_code == 200
    kept = handed.json()["card"]
    assert (kept["column"], kept["agent"], kept["session_id"]) == ("progress", "shema", "s-9")


@pytest.mark.parametrize(
    ("method", "path", "body", "status"),
    [
        ("get", "/roadmap/9", None, 404),
        ("post", "/roadmap/9/cards", {"title": "x"}, 404),
        ("post", "/roadmap/1/cards", {"title": ""}, 422),
        ("post", "/roadmap/1/cards", {"title": "x", "column": "doing"}, 422),
        ("post", "/roadmap/1/cards", {"title": "x", "workspace_id": 2}, 422),
        ("post", "/roadmap/1/cards", {"title": "x", "agent": "teta"}, 422),
        ("post", "/roadmap/1/cards", {"title": "x", "agent": {"a": 1}}, 422),
        ("patch", "/roadmap/cards/77", {"title": "x"}, 404),
        ("patch", "/roadmap/cards/1", {}, 422),
        ("delete", "/roadmap/cards/77", None, 404),
        ("post", "/roadmap/cards/1/handed", {"agent": ""}, 422),
        ("post", "/roadmap/cards/1/handed", {"agent": "teta"}, 422),
    ],
)
def test_what_cannot_be_done_is_refused_in_words(client, method, path, body, status):
    client.post("/roadmap/1/cards", json={"title": "Card one"})
    answer = getattr(client, method)(path, **({"json": body} if body is not None else {}))
    assert answer.status_code == status and answer.json()["detail"]
