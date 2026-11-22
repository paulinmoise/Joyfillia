"""The doors of a team's own Budget (brief 027): set when the team starts, raised by the Owner, and shown
with the workers that failed twice, for the Chief of Staff's line in Needs you.

Against a real store, a real (temporary) task board and real git, on temporary folders."""

from __future__ import annotations

import pytest
from conftest import part
from test_board import run_dies
from test_team_api import (  # fixtures, by name
    asked,
    cakes,
    client,
    conn,
    home,
    in_store,
    kb,
    kept_tasks,
    own_git_settings,
    started,
)

books_part = part("books")
MissionBooks = part("mission_books").MissionBooks


def spend(home, task: str, cost: float) -> None:
    in_store(home, lambda store: books_part.Books(store).record_spend(
        call_id=f"c-{task}-{cost}", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=cost,
        task=task,
    ))


def test_a_team_starts_with_the_budget_chosen_in_the_dialog(client, home):
    answer = started(client, budget=0.10)

    assert answer["team"]["budget"] == {"limit": 0.10, "spent": 0.0, "runs": 0, "reached": False}
    assert in_store(home, lambda store: MissionBooks(store).budget(1)) == 0.10


def test_a_team_started_without_a_budget_gets_two_dollars(client):
    assert started(client)["team"]["budget"]["limit"] == 2.00


@pytest.mark.parametrize("wrong", [None, "", "lots", 0, -1, 20000, True, [2]])
def test_a_budget_that_is_not_an_amount_starts_no_team(client, home, cakes, wrong):
    refused = client.post("/teams", json=asked(budget=wrong))

    assert refused.status_code == 422, refused.text
    assert in_store(home, lambda store: MissionBooks(store).list()) == []


def test_the_owner_raises_a_teams_budget_and_its_line_says_whether_it_is_reached(client, home):
    started(client, budget=0.10)
    spend(home, kept_tasks(home)[0].board_id, 0.11)

    line = client.get("/missions", params={"today_from": "2000-01-01T00:00:00Z"}).json()["missions"][0]
    assert line["team"]["budget"]["reached"] is True and line["team"]["budget"]["spent"] == pytest.approx(0.11)

    raised = client.put("/missions/1/budget", json={"budget": 0.25})
    assert raised.status_code == 200, raised.text
    assert raised.json()["team"]["budget"] == {"limit": 0.25, "spent": pytest.approx(0.11), "runs": 0, "reached": False}
    assert client.get("/missions/1").json()["team"]["budget"]["limit"] == 0.25


@pytest.mark.parametrize("wrong", [None, "", "lots", 0, True])
def test_a_raise_that_is_not_an_amount_changes_nothing(client, home, wrong):
    started(client, budget=0.10)

    assert client.put("/missions/1/budget", json={"budget": wrong}).status_code == 422
    assert in_store(home, lambda store: MissionBooks(store).budget(1)) == 0.10


def test_only_a_team_that_exists_has_a_budget_to_raise(client, home):
    assert client.put("/missions/9/budget", json={"budget": 1}).status_code == 404

    def planned(store):
        return MissionBooks(store).open("Compare two suppliers", 1, "teta").id

    number = in_store(home, planned)
    assert client.put(f"/missions/{number}/budget", json={"budget": 1}).status_code == 409
    assert in_store(home, lambda store: MissionBooks(store).budget(number)) is None


def test_a_team_made_before_budgets_shows_none(client, home):
    started(client)
    in_store(home, lambda store: books_part.Books(store).set_setting(part("mission_books").budget_key(1), None))
    in_store(home, lambda store: store.write(lambda db: db.execute("UPDATE missions SET has_budget = 0 WHERE id = 1")))

    assert client.get("/missions/1").json()["team"]["budget"] is None


def test_a_team_whose_budget_is_gone_or_garbled_shows_it_cannot_be_read(client, home):
    started(client)
    unread = {"limit": None, "spent": None, "runs": None, "reached": True}
    in_store(home, lambda store: books_part.Books(store).set_setting(part("mission_books").budget_key(1), None))
    assert client.get("/missions/1").json()["team"]["budget"] == unread

    in_store(home, lambda store: books_part.Books(store).set_setting(part("mission_books").budget_key(1), "oops"))
    assert client.get("/missions/1").json()["team"]["budget"] == unread


def test_a_worker_that_failed_twice_is_one_problem_on_the_line_and_the_page(client, home, kb, conn):
    started(client)
    first = kept_tasks(home)[0].board_id

    run_dies(kb, conn, first)
    line = client.get("/missions", params={"today_from": "2000-01-01T00:00:00Z"}).json()["missions"][0]
    assert line["team"]["problems"] == []

    run_dies(kb, conn, first)
    expected = [{"position": 1, "agent": "frank", "title": "The pricing page", "reason": "crashed", "owner_only": False}]
    line = client.get("/missions", params={"today_from": "2000-01-01T00:00:00Z"}).json()["missions"][0]
    assert line["team"]["problems"] == expected
    assert client.get("/missions/1").json()["team"]["problems"] == expected
