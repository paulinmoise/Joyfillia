"""The Inbox's doors: the three sections with their counts, and marking a note read.

Against the web API file imported by itself, the way Hermes imports it, and a real store in a
temporary data folder.
"""

from __future__ import annotations

import importlib.util
import sys

import pytest
from conftest import ADDON_DIR, part
from fastapi import FastAPI
from fastapi.testclient import TestClient

store_part = part("store")
books_part = part("books")
inbox_part = part("inbox")

DAY_FROM = "2026-11-15T15:00:00Z"
DETAIL = {"to": "anna@example.com", "subject": "Quote", "body": "Dear Anna", "command": "agentmail send"}


def load_api():
    """The web API file, imported by itself the way Hermes imports it."""
    spec = importlib.util.spec_from_file_location("inbox_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


api = load_api()


class At:
    """A clock the test sets."""

    def __init__(self, at: str = "2026-11-16T00:10:00Z") -> None:
        self.at = at

    def __call__(self) -> str:
        return self.at


@pytest.fixture
def at() -> At:
    return At()


@pytest.fixture(autouse=True)
def engine_started_long_ago(monkeypatch, at):
    """The engine has been running since before anything here was asked, and its clock is the test's."""
    monkeypatch.setattr(api._part("guard"), "STARTED_AT", "2026-11-01T00:00:00Z")
    monkeypatch.setattr(api, "_now", at)


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


@pytest.fixture
def store(root):
    opened = store_part.BrainStore(root / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def books(store, at):
    return books_part.Books(store, now=at)


@pytest.fixture
def inbox(store, at):
    return inbox_part.Inbox(store, now=at)


def look(client, **params):
    answer = client.get("/inbox", params={"today_from": DAY_FROM, **params})
    assert answer.status_code == 200, answer.text
    return answer.json()


def ask(books, call_id: str, agent: str = "frank"):
    return books.open_request(
        call_id=call_id, agent=agent, session_id="s1", tool="terminal", kind="email",
        summary="Email to anna@example.com: Quote", detail=DETAIL,
    )


def test_an_empty_inbox_has_three_empty_sections(client):
    assert look(client) == {
        "needs_you": {"count": 0, "items": []},
        "for_your_info": {"count": 0, "items": []},
        "done": {"count": 0, "items": []},
        "unreadable": [],
    }


def test_the_inbox_needs_the_day(client):
    assert client.get("/inbox").status_code == 422


def test_a_waiting_request_is_in_needs_you_and_moves_to_done_when_answered(client, books):
    ask(books, "c1")

    seen = look(client)
    assert (seen["needs_you"]["count"], seen["done"]["count"]) == (1, 0)
    [item] = seen["needs_you"]["items"]
    assert (item["kind"], item["agent"], item["line"]) == ("request", "frank", "Email to anna@example.com: Quote")

    books.close_request("c1", "approved")

    seen = look(client)
    assert (seen["needs_you"]["count"], seen["done"]["count"]) == (0, 1)
    assert seen["done"]["items"][0]["outcome"] == "approved"


def test_a_request_asked_before_the_engine_started_is_lost_and_not_shown_as_waiting(client, books, monkeypatch):
    ask(books, "old")
    monkeypatch.setattr(api._part("guard"), "STARTED_AT", "2026-11-16T00:20:00Z")
    seen = look(client)

    assert seen["needs_you"]["count"] == 0
    assert [item["outcome"] for item in seen["done"]["items"]] == ["lost"]


def test_a_note_is_in_for_your_info_until_the_owner_reads_it(client, inbox):
    note = inbox.add_note("loop_result", "The Monday sales summary is ready", link="/sessions/abc", agent="ganza")

    seen = look(client)
    assert seen["for_your_info"]["count"] == 1
    [item] = seen["for_your_info"]["items"]
    assert (item["id"], item["note"], item["link"], item["read"]) == (f"note:{note.id}", "loop_result", "/sessions/abc", False)

    read = client.post(f"/inbox/notes/{note.id}/read")

    assert read.status_code == 200
    assert read.json()["note"]["read_at"] == "2026-11-16T00:10:00Z"
    seen = look(client)
    assert (seen["for_your_info"]["count"], seen["done"]["count"]) == (0, 1)
    assert seen["done"]["items"][0]["read"] is True


def test_reading_a_note_that_is_not_there_is_a_404_and_a_wrong_number_a_422(client):
    assert client.post("/inbox/notes/404/read").status_code == 404
    assert client.post("/inbox/notes/abc/read").status_code == 422


def test_no_door_makes_a_note_and_reading_is_a_post(client, store):
    assert client.post("/inbox/notes", json={"kind": "key", "line": "forged"}).status_code in (404, 405)
    assert client.put("/inbox", json={"kind": "key", "line": "forged"}).status_code in (404, 405)
    assert client.get("/inbox/notes/1/read").status_code in (404, 405)
    assert store.read("SELECT count(*) FROM inbox_notes") == [(0,)]


def test_done_forgets_a_read_note_after_30_days_by_the_clock(client, inbox, at, store):
    note = inbox.add_note("app", "Mail signed out")
    client.post(f"/inbox/notes/{note.id}/read")

    at.at = "2026-12-15T00:10:00Z"           # 29 days
    assert look(client)["done"]["count"] == 1

    at.at = "2026-12-17T00:10:00Z"           # 31 days
    assert look(client)["done"]["count"] == 0
    assert store.read("SELECT count(*) FROM inbox_notes") == [(0,)]


def test_agents_the_engine_says_wait_are_in_needs_you_once(client, books):
    ask(books, "c1", agent="frank")

    seen = look(client, waiting_agent=["frank", "shema", "shema"])

    assert sorted(item["kind"] for item in seen["needs_you"]["items"]) == ["agent_waiting", "request"]
    assert [item["ref"] for item in seen["needs_you"]["items"] if item["kind"] == "agent_waiting"] == ["shema"]


@pytest.mark.parametrize("name", ["frank; drop", "a b", "x" * 65, "../x"])
def test_an_agent_that_is_not_named_by_its_id_is_a_422(client, name):
    assert client.get("/inbox", params={"today_from": DAY_FROM, "waiting_agent": name}).status_code == 422


def test_a_budget_used_up_is_in_needs_you_with_the_agents_own_name(client, root, books):
    import hermes_yaml as yaml

    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    (home / "config.yaml").write_text("")
    (home / "profile.yaml").write_text(yaml.safe_dump({"ui_meta": {"joybot": {"name": "Frank"}}}), encoding="utf-8")
    books.set_setting(part("budget").COMPANY_KEY, "")
    books.record_spend(call_id="r1", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=1.25)

    [item] = look(client)["needs_you"]["items"]

    assert (item["kind"], item["line"]) == ("budget", "Frank's Budget for today, $1.00, is used up.")


def test_an_unreadable_store_is_a_503(client, root):
    (root / "joybot").mkdir()
    (root / "joybot" / "brain.db").write_bytes(b"this is not a database at all " * 200)

    for call in (client.get("/inbox", params={"today_from": DAY_FROM}), client.post("/inbox/notes/1/read")):
        assert call.status_code == 503
        assert call.json()["detail"] == "The Brain could not be reached."


def test_a_card_holds_the_requests_line_and_not_its_body_or_command(client, books):
    # A line is what the Owner reads: the same text the Approvals door already gives. The raw detail
    # (a request's body, its command) is not part of an Inbox card.
    ask(books, "c1")

    answer = client.get("/inbox", params={"today_from": DAY_FROM}).text

    assert "Dear Anna" not in answer and "agentmail send" not in answer
