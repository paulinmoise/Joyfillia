"""The rules of a team, what a worker is told, and how an Agent is taught to propose a split (brief 016)."""

from __future__ import annotations

import pytest
from conftest import part
from test_provider import provider

teams = part("teams")
BrainStore = part("store").BrainStore

AGENTS = {"frank", "shema", "teta", "zola"}
MEMBERS = {"frank", "shema", "teta"}


def checked(raw, boss="teta"):
    return teams.checked_workers(raw, agents=AGENTS, members=MEMBERS, boss=boss)


def test_the_workers_come_back_in_the_owners_order_with_their_jobs_in_one_line():
    workers = checked([
        {"agent": "frank", "job": "  The pricing\npage ", "effort": "through"},
        {"agent": "shema", "job": "The questions page", "effort": "hard"},
    ])

    assert [(w.agent, w.job, w.effort) for w in workers] == [
        ("frank", "The pricing page", "through"),
        ("shema", "The questions page", "hard"),
    ]


def test_the_dialogs_words_for_how_hard_map_to_the_boards_efforts():
    assert teams.EFFORTS == {"quickly": "low", "through": "medium", "hard": "high"}


def test_a_copy_is_named_from_its_mission_and_its_worker():
    assert teams.copy_name(12, 3) == "mission-12-3"


@pytest.mark.parametrize("raw", [None, [], {}, "frank", [None], [{"agent": ""}]])
def test_a_team_without_workers_from_the_dialog_is_refused(raw):
    with pytest.raises(ValueError):
        checked(raw)


def test_a_worker_is_told_its_copy_to_stay_in_it_and_not_to_run_git():
    body = teams.worker_body(job="The pricing page", sentence="Launch week", boss="Teta", number=1, total=3,
                             copy_path=r"C:\Cakes\.worktrees\mission-4-1")

    lines = body.split("\n")
    assert lines[0] == "The pricing page"
    assert 'This is your part of "Launch week": worker 1 of 3 of a team whose Boss is Teta.' in lines
    assert r"You work in your own copy of the Workspace's folder: C:\Cakes\.worktrees\mission-4-1" in lines
    assert any(line.startswith("Do not run git.") for line in lines)
    assert any("kanban_complete" in line for line in lines)


@pytest.fixture
def bakery(root):
    store = BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema"])
    store.close()
    return workspace


def test_an_agent_is_taught_the_layout_of_a_split_and_that_nothing_starts_from_it(root, bakery):
    told = provider(root, "frank").system_prompt_block()

    assert teams.SPLIT_BRIEFING in told
    assert "WORKERS:" in teams.SPLIT_BRIEFING and "WORKER:" in teams.SPLIT_BRIEFING
    assert "Nothing starts" in teams.SPLIT_BRIEFING


def test_a_helper_of_an_agent_is_not_taught_to_split(root, bakery):
    assert teams.SPLIT_BRIEFING not in provider(root, "frank", context="subagent").system_prompt_block()


def test_the_team_columns_survive_a_store_put_back_a_step_and_come_to_an_older_one(tmp_path):
    import sqlite3

    store_part = part("store")
    for kept_columns in (True, False):
        where = tmp_path / f"store-{kept_columns}"
        store_part.BrainStore(where).close()
        db = sqlite3.connect(where / "brain.db")
        if not kept_columns:
            db.execute("ALTER TABLE mission_tasks DROP COLUMN copy_ended")
            db.execute("ALTER TABLE mission_tasks DROP COLUMN copy")
        db.execute("PRAGMA user_version = 12")
        db.commit()
        db.close()

        store_part.BrainStore(where).close()

        db = sqlite3.connect(where / "brain.db")
        columns = {row[1] for row in db.execute("PRAGMA table_info(mission_tasks)")}
        db.close()
        assert {"copy", "copy_ended"} <= columns
