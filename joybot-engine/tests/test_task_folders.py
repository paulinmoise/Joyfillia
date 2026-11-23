"""Joyfillia's own record of the folder it made for each Task of a Mission (brief 025).

A Task on the plan may write only its own folder. The board's card names that folder, but a card can be
made by hand (`kanban_create`) naming any folder, another Task's among them. So Joyfillia records, in its
own store, which folder it made for which Task when it makes it, and the guard lets a board Task's turn
on the plan start only in the folder recorded for that very Task.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part

board = part("board")
mission_books = part("mission_books")
store_part = part("store")
missions = part("missions")


@pytest.fixture
def home(root: Path, monkeypatch) -> Path:
    monkeypatch.setenv("HERMES_HOME", str(root))
    for name in ("HERMES_KANBAN_HOME", "HERMES_KANBAN_DB", "HERMES_KANBAN_BOARD", "HERMES_KANBAN_TASK"):
        monkeypatch.delenv(name, raising=False)
    for agent in ("frank", "shema", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    return root


def a_plan():
    plan = {
        "finish_line": "A one-page recommendation with sources.",
        "tasks": [
            {"title": "Find three suppliers", "what": "Search.", "agent": "frank", "finish_line": "Three suppliers."},
            {"title": "Compare the prices", "what": "Compare.", "agent": "shema", "finish_line": "A table.", "after": [1]},
        ],
        "reviewer": "teta",
    }
    return missions.checked_plan(plan, members={"frank", "shema", "teta"}, lead="default", workspace="Bakery")


def recorded(home: Path, task_id: str) -> str | None:
    store = store_part.BrainStore(home / "joybot")
    try:
        return mission_books.MissionBooks(store).task_folder(task_id)
    finally:
        store.close()


def cards(ids):
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    with connect_closing(board="joyfillia") as conn:
        return [kanban_db.get_task(conn, one) for one in ids]


# ── the store ────────────────────────────────────────────────────────────────


def test_a_fresh_store_has_the_record_of_task_folders(root):
    store = store_part.BrainStore(root / "joybot")
    try:
        assert store.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
        assert mission_books.MissionBooks(store).task_folder("t_none") is None
    finally:
        store.close()


def test_a_store_at_13_gains_the_record_and_keeps_what_it_held(root, monkeypatch):
    with monkeypatch.context() as earlier:
        earlier.setattr(store_part, "_SCHEMA", store_part._SCHEMA[:13])
        old = store_part.BrainStore(root / "joybot")
        workspace = old.create_workspace("Bakery")
        assert old.read("PRAGMA user_version") == [(13,)]
        assert old.read("SELECT name FROM sqlite_master WHERE name = 'task_folders'") == []
        old.close()

    store = store_part.BrainStore(root / "joybot")
    try:
        assert store.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
        assert [found.name for found in store.workspaces()] == ["Bakery"] and store.workspaces()[0].id == workspace.id
        assert mission_books.MissionBooks(store).task_folder("t_made_before") is None
    finally:
        store.close()


def test_a_store_already_at_14_opens_again_unchanged(root):
    store_part.BrainStore(root / "joybot").close()
    store = store_part.BrainStore(root / "joybot")
    try:
        assert store.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
    finally:
        store.close()


# ── a Plan's Tasks are recorded as they are made ─────────────────────────────

RAW = {
    "finish_line": "A one-page recommendation with sources.",
    "tasks": [
        {"title": "Find three suppliers", "what": "Search.", "agent": "frank", "finish_line": "Three suppliers."},
        {"title": "Compare the prices", "what": "Compare.", "agent": "shema", "finish_line": "A table.", "after": [1]},
    ],
    "reviewer": "teta",
}


@pytest.fixture
def books(home):
    store = store_part.BrainStore(home / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    yield mission_books.MissionBooks(store)
    store.close()


def test_the_board_gives_back_the_folder_it_made_for_each_task(home):
    ids = board.create(a_plan(), mission_id=1, lead="default", lead_session="s1", model="")

    assert ids is not None and len(ids) == 3
    assert ids.folders == {card.id: card.workspace_path for card in cards(ids)}
    assert len(set(ids.folders.values())) == 3


def test_a_handed_over_plan_records_each_tasks_folder_with_it(home, books):
    mission = books.open("Compare two cake-box suppliers", 1, "default", "")

    answer = books.hand_over(mission.id, RAW, agent="default", session="s1", board=board)

    assert answer.ok, answer.words
    ids = [task.board_id for task in books.tasks(mission.id)]
    folders = [books.task_folder(one) for one in ids]
    assert folders == [card.workspace_path for card in cards(ids)]
    assert all(Path(folder).parent == home / "kanban" / "joyfillia-tasks" for folder in folders)


def test_a_plan_whose_folders_cannot_be_recorded_leaves_no_task_that_could_run(home, books, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("the store cannot be written")

    monkeypatch.setattr(mission_books, "_record_folders", broken)
    mission = books.open("Compare two cake-box suppliers", 1, "default", "")

    answer = books.hand_over(mission.id, RAW, agent="default", session="s1", board=board)

    assert not answer.ok and books.tasks(mission.id) == []
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    with connect_closing(board="joyfillia") as conn:
        assert {task.status for task in kanban_db.list_tasks(conn, tenant="mission-1")} <= {"archived"}