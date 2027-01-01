"""A team's copies and the Library's skills (brief 400): each worker's copy is trusted from its start, and no list names
one that Merge what is done, Save, merge and close all, Throw this away or a start that failed took away.

Against a real store, a real (temporary) task board and real git, as `test_team_api.py`, whose helpers these are.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from conftest import HELD, part
from test_board import finish
from test_library import as_trusted, start_session, trusted
from test_team_api import (  # noqa: F401 - fixtures, and how a team is started and ended through its doors
    asked,
    cakes,
    client,
    closing,
    conn,
    doors,
    home,
    in_copy,
    in_store,
    kb,
    kept_tasks,
    merged,
    own_git_settings,
    started,
)

library = part("library")
library_trust = part("library_trust")

SHELF = Path(__file__).resolve().parents[1] / "library"


@pytest.fixture
def team(client, home, cakes, kb, conn, monkeypatch) -> list[str]:
    """Two workers in copies of a folder with a Library skill, both done, and a Session started since: the copies, as a
    trust list names them."""
    for loaded in (library_trust, doors("library_trust")):  # the doors load the add-on under a name of their own
        monkeypatch.setattr(loaded, "COPIES_WITHIN", HELD)
    in_store(home, lambda store: library.Library(store, library.read_shelf(SHELF)).add(1, "plain-words"))
    started(client, line="Saved before the workers started")
    for position, task in enumerate(kept_tasks(home), 1):
        (in_copy(cakes, position) / f"page-{position}.html").write_text("Prices\n", encoding="utf-8")
        finish(kb, conn, task.board_id)
    start_session(home, "frank").shutdown()
    return [as_trusted(in_copy(cakes, position)) for position in (1, 2)]


def test_every_workers_copy_is_trusted_for_the_folders_members(team, home, cakes):
    for agent in ("frank", "shema", "teta"):
        assert trusted(home, agent) == [as_trusted(cakes), *team]
    assert trusted(home, "zola") == []


def test_merge_what_is_done_leaves_no_trust_for_the_copies_it_took_away(team, client, home, cakes):
    assert merged(client)["result"]["merged"] == [1, 2]
    for agent in ("frank", "shema", "teta"):
        assert trusted(home, agent) == [as_trusted(cakes)]


def test_save_merge_and_close_all_leaves_no_trust_for_the_copies_it_took_away(team, client, home, cakes):
    (cakes / "notes.md").write_text("mine\n", encoding="utf-8")
    closing(client)
    assert not in_copy(cakes, 1).exists() and not in_copy(cakes, 2).exists()
    assert trusted(home, "frank") == [as_trusted(cakes)]


def test_a_worker_thrown_away_leaves_no_trust_and_the_others_copy_keeps_its_own(team, client, home, cakes):
    thrown = client.post("/teams/1/throw-away", json={"position": 1, "yes": True})
    assert thrown.status_code == 200, thrown.text
    assert trusted(home, "frank") == [as_trusted(cakes), team[1]]


def test_a_team_that_could_not_start_leaves_no_trust_for_the_copies_it_took_back(client, home, cakes, kb, conn, monkeypatch):
    """Another Agent started while the copies stood, so they were on the lists."""
    for loaded in (library_trust, doors("library_trust")):
        monkeypatch.setattr(loaded, "COPIES_WITHIN", HELD)
    in_store(home, lambda store: library.Library(store, library.read_shelf(SHELF)).add(1, "plain-words"))
    seen = []

    def no_tasks(*_args, **_more):
        start_session(home, "frank").shutdown()
        seen.extend(trusted(home, "frank"))

    monkeypatch.setattr(doors("board"), "create_team", no_tasks)
    assert client.post("/teams", json=asked(line="Saved before the workers started")).status_code in (409, 503)
    assert seen == [as_trusted(cakes), *(as_trusted(cakes) + os.sep + os.path.join(".worktrees", f"mission-1-{n}") for n in (1, 2))]
    assert not in_copy(cakes, 1).exists() and trusted(home, "frank") == [as_trusted(cakes)]
