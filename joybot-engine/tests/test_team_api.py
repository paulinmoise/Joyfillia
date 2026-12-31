"""A Session becomes a Boss (brief 016): a team of workers started from the Owner's press, each in its
own copy of the Workspace's folder, and their work merged back one copy at a time.

Against a real store, a real (temporary) task board and real git, on temporary folders.
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import threading
import time
from pathlib import Path

import pytest
from conftest import part
from test_board import admitted, finish, start
from test_mission_api import load_api, serve

store_part = part("store")
books_part = part("books")
history = part("history")
copies = part("history_copies")
watch = part("history_watch")
board = part("board")
guard = part("guard")
MissionBooks = part("mission_books").MissionBooks
teams = part("teams")
plan_part = part("plan")

BOSS = "teta"
WORKERS = [
    {"agent": "frank", "job": "The pricing page", "effort": "through"},
    {"agent": "shema", "job": "The questions page", "effort": "quickly"},
]


def git(folder, *args) -> str:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=30, check=True).stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    """git's settings for the whole computer, in a temporary file, so the real ones are never read."""
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def cakes(tmp_path) -> Path:
    """The Workspace's folder, with its history kept and a first save."""
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>\n", encoding="utf-8")
    (made / "prices.md").write_text("Sponge 10\nCarrot 12\nLemon 14\n", encoding="utf-8")
    history.ensure_history(str(made))
    return made


def setup_home(root: Path, monkeypatch, folder: Path) -> Path:
    monkeypatch.setenv("HERMES_HOME", str(root))
    for name in ("HERMES_KANBAN_HOME", "HERMES_KANBAN_DB", "HERMES_KANBAN_BOARD", "HERMES_KANBAN_TASK",
                 "HERMES_KANBAN_ATTACHMENTS_ROOT", "HERMES_KANBAN_WORKSPACES_ROOT"):
        monkeypatch.delenv(name, raising=False)
    for agent in ("frank", "shema", "teta", "zola"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    store = store_part.BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery", folder=str(folder))
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    store.close()
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_STOPPED", set())
    return root


@pytest.fixture
def home(root: Path, monkeypatch, cakes) -> Path:
    return setup_home(root, monkeypatch, cakes)


@pytest.fixture
def client(home):
    with serve(load_api("team_api_under_test")) as started:
        yield started


def doors_board():
    """The task board the doors use: the add-on loaded under their own name, loaded now when no door
    has run yet, so a test that patches it passes when run alone too (review 018's re-check)."""
    return importlib.import_module("team_api_under_test")._part("board")


@pytest.fixture
def kb(home):
    from hermes_cli import kanban_db

    return kanban_db


@pytest.fixture
def conn(home, kb):
    from hermes_cli.kanban_db_connect import connect

    opened = connect(board=kb.create_board("joyfillia")["slug"])
    yield opened
    opened.close()


def in_store(home: Path, work):
    store = store_part.BrainStore(home / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def asked(**changed) -> dict:
    return {"workspace_id": 1, "session_id": "boss-session", "lead": BOSS, "sentence": "Launch week", "workers": WORKERS,
            **changed}


def started(client, **changed) -> dict:
    answer = client.post("/teams", json=asked(**changed))
    assert answer.status_code == 200, answer.text
    return answer.json()


def kept_tasks(home: Path, number: int = 1):
    return in_store(home, lambda store: MissionBooks(store).tasks(number))


def copy_names(folder: Path) -> list[str]:
    return [one["name"] for one in copies.copies(str(folder))["copies"]]


def board_tasks(kb, conn, label: str = "mission-1") -> list:
    return [task for task in kb.list_tasks(conn, tenant=label) if task.status != "archived"]


# ── starting a team ──────────────────────────────────────────────────────────


def test_a_team_starts_with_the_sessions_agent_as_boss_and_each_worker_in_its_own_copy(client, home, cakes, kb, conn):
    answer = started(client)

    mission = answer["mission"]
    assert (mission["id"], mission["lead"], mission["state"]) == (1, BOSS, "working")
    assert answer["team"]["boss_session"] == "boss-session"
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]

    tasks = kept_tasks(home)
    assert [(task.agent, task.title, task.kind, task.copy) for task in tasks] == [
        ("frank", "The pricing page", "task", "mission-1-1"),
        ("shema", "The questions page", "task", "mission-1-2"),
    ]
    # No Review: the Owner brings the work back with Merge what is done.
    assert {task.kind for task in tasks} == {"task"}
    on_board = {task.id: task for task in board_tasks(kb, conn)}
    assert set(on_board) == {task.board_id for task in tasks}
    for task, effort in zip(tasks, ("medium", "low"), strict=True):
        made = on_board[task.board_id]
        where = (cakes / ".worktrees" / task.copy).resolve()
        assert made.workspace_kind == "dir"
        assert Path(made.workspace_path).resolve() == where
        assert made.reasoning_effort == effort
        assert made.assignee == task.agent
        assert str(where) in made.body and "git" in made.body


def test_the_engine_runs_each_workers_task_in_its_copy_inside_the_folder(client, home, cakes, kb, conn):
    started(client)
    folders = []
    for task in kept_tasks(home):
        _, folder = start(kb, conn, task.board_id)
        folders.append(folder.resolve())

    assert folders == [(cakes / ".worktrees" / "mission-1-1").resolve(), (cakes / ".worktrees" / "mission-1-2").resolve()]
    assert len(set(folders)) == 2
    for folder in folders:
        assert folder.is_relative_to(cakes.resolve()) and folder != cakes.resolve()


def test_a_team_needs_the_owners_workers_and_nothing_is_made_without_them(client, home, cakes, kb, conn):
    for workers in (None, [], "frank", [{}]):
        refused = client.post("/teams", json=asked(workers=workers))
        assert refused.status_code == 422, refused.text

    assert in_store(home, lambda store: MissionBooks(store).list()) == []
    assert copy_names(cakes) == []
    assert board_tasks(kb, conn) == []


@pytest.mark.parametrize(
    ("workers", "words"),
    [
        ([{"agent": BOSS, "job": "Do it all", "effort": "hard"}], "Boss"),
        ([WORKERS[0], {**WORKERS[0], "job": "Again"}], "once"),
        ([{"agent": "zola", "job": "Help", "effort": "hard"}], "Member"),
        ([{"agent": "nobody", "job": "Help", "effort": "hard"}], "Agent"),
        ([{**WORKERS[0], "effort": "furiously"}], "thinks"),
        ([{**WORKERS[0], "job": " "}], "job"),
        ([{**WORKERS[0], "job": "x" * 121}], "job"),
        ([{**WORKERS[0], "agent": f"a{n}"} for n in range(7)], "6"),
    ],
)
def test_a_team_that_breaks_a_rule_is_refused_in_words_and_nothing_is_made(client, home, cakes, workers, words):
    refused = client.post("/teams", json=asked(workers=workers))

    assert refused.status_code == 422 and words in refused.json()["detail"]
    assert in_store(home, lambda store: MissionBooks(store).list()) == []
    assert copy_names(cakes) == []


def test_a_boss_that_is_no_agent_or_a_session_that_is_not_named_is_refused(client, cakes):
    assert client.post("/teams", json=asked(lead="nobody")).status_code == 422
    assert client.post("/teams", json=asked(session_id="")).status_code == 422
    assert copy_names(cakes) == []


def test_a_folder_with_no_history_is_told_to_start_one_and_nothing_is_made(root, monkeypatch, tmp_path):
    plain = tmp_path / "Plain"
    plain.mkdir()
    (plain / "notes.md").write_text("hello\n", encoding="utf-8")
    setup_home(root, monkeypatch, plain)

    with serve(load_api("team_api_no_history")) as client:
        refused = client.post("/teams", json=asked())

    assert refused.status_code == 422
    assert "This folder has no history yet." in refused.json()["detail"]
    assert not (plain / ".git").exists() and not (plain / ".worktrees").exists()


def test_unsaved_changes_refuse_a_team_unless_the_owner_starts_it_with_a_line(client, home, cakes):
    (cakes / "prices.md").write_text("Sponge 11\nCarrot 12\nLemon 14\n", encoding="utf-8")

    refused = client.post("/teams", json=asked())
    assert refused.status_code == 422 and "unsaved" in refused.json()["detail"]
    assert copy_names(cakes) == []

    started(client, line="Saved before the workers started")
    assert history.changes(str(cakes))["changes"] == []
    assert git(cakes, "log", "-1", "--format=%s").strip() == "Saved before the workers started"
    for name in ("mission-1-1", "mission-1-2"):
        assert (cakes / ".worktrees" / name / "prices.md").read_text(encoding="utf-8").startswith("Sponge 11")


def test_when_the_board_makes_no_tasks_the_copies_are_removed_and_nothing_runs(client, home, cakes, kb, conn, monkeypatch):
    # The doors load the add-on under a name of their own: the board they use is that one.
    monkeypatch.setattr(doors_board(), "create_team", lambda *args, **kwargs: None)

    refused = client.post("/teams", json=asked())

    assert refused.status_code in (409, 503) and "board" in refused.json()["detail"]
    assert copy_names(cakes) == []
    assert not [b for b in git(cakes, "branch", "--list", "joyfillia/*").split() if b != "*"]
    [mission] = in_store(home, lambda store: MissionBooks(store).list(finished_since="2000-01-01T00:00:00Z"))
    assert mission.state == "stopped"
    assert board_tasks(kb, conn) == []


def test_making_the_copies_and_a_worker_changing_its_files_raise_no_history_card(client, home, cakes):
    def look(store):
        return watch.before(books_part.Books(store), agent="frank", tool="terminal", unwatched=False,
                            redact=str, note=lambda *_: None)

    assert in_store(home, look) == []  # the first look records what is there
    started(client)
    assert in_store(home, look) == []
    (cakes / ".worktrees" / "mission-1-1" / "prices.md").write_text("Sponge 12\n", encoding="utf-8")
    (cakes / ".worktrees" / "mission-1-2" / "faq.md").write_text("Q? A.\n", encoding="utf-8")

    def look_after(store):
        return watch.after(books_part.Books(store), agent="frank", tool="terminal", unwatched=False,
                           redact=str, note=lambda *_: None)

    assert in_store(home, look_after) == []
    assert in_store(home, lambda store: books_part.Books(store).requests(waiting=True)) == []


def test_a_team_shows_its_boss_session_and_workers_on_the_list_of_missions(client, home):
    started(client)

    [line] = client.get("/missions", params={"today_from": "2000-01-01T00:00:00Z"}).json()["missions"]
    team = line["team"]
    assert team["boss_session"] == "boss-session"
    assert [(w["position"], w["agent"], w["title"], w["copy"], w["copy_ended"]) for w in team["workers"]] == [
        (1, "frank", "The pricing page", "mission-1-1", None),
        (2, "shema", "The questions page", "mission-1-2", None),
    ]
    assert {w["status"] for w in team["workers"]} <= {"ready", "waiting", "running"}


def test_a_mission_planned_by_a_boss_is_no_team(client, home):
    client.post("/missions", json={"sentence": "Compare suppliers", "workspace_id": 1, "lead": BOSS})

    [line] = client.get("/missions", params={"today_from": "2000-01-01T00:00:00Z"}).json()["missions"]
    assert line["team"] is None


def test_stopping_a_team_keeps_every_copy(client, home, cakes):
    started(client)
    (cakes / ".worktrees" / "mission-1-1" / "prices.md").write_text("Sponge 12\n", encoding="utf-8")

    assert client.post("/missions/1/stop").status_code == 200
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]


def test_a_team_is_not_accepted_or_sent_back_like_a_planned_mission(client, home, kb, conn):
    started(client)
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)

    assert client.get("/missions/1").json()["mission"]["state"] == "for_owner"
    for call in ("accept", "send-back"):
        refused = client.post(f"/missions/1/{call}")
        assert refused.status_code == 409 and "Merge what is done" in refused.json()["detail"]


def test_copies_lie_inside_the_folder_and_are_named_from_the_mission_and_the_worker(client, cakes):
    started(client)

    for one in copies.copies(str(cakes))["copies"]:
        assert Path(one["path"]).resolve().parent == (cakes / ".worktrees").resolve()
    assert os.path.isdir(cakes / ".worktrees" / "mission-1-2")


# ── Merge what is done ───────────────────────────────────────────────────────


def in_copy(cakes: Path, position: int) -> Path:
    return cakes / ".worktrees" / f"mission-1-{position}"


def team_of(client) -> dict:
    return client.get("/missions/1").json()["team"]


def merge_ended(client, run: str) -> dict:
    """The end of that run of Merge what is done, as the team's state reads it (brief 330)."""
    until = time.monotonic() + 120
    while time.monotonic() < until:
        merge = team_of(client)["merge"]
        if merge["run"] == run and not merge["going"]:
            return merge
        time.sleep(0.05)
    raise AssertionError("the merge was still going after 120 seconds")


def merged(client) -> dict:
    """Merge what is done: the start answers at once, and its end is read from the team's state (brief 330).
    What a merge gives (merged, clash, notes) is its `result`; a refusal before anything was merged, its `refused`."""
    answer = client.post("/teams/1/merge")
    assert answer.status_code == 200, answer.text
    return merge_ended(client, answer.json()["run"])


def test_merge_brings_in_each_finished_worker_and_leaves_the_unfinished_at_work(client, home, cakes, kb, conn):
    started(client)
    first, second = kept_tasks(home)
    (in_copy(cakes, 1) / "pricing.html").write_text("<h1>Prices</h1>\n", encoding="utf-8")
    finish(kb, conn, first.board_id)
    start(kb, conn, second.board_id)
    (in_copy(cakes, 2) / "faq.html").write_text("<h1>Questions</h1>\n", encoding="utf-8")

    answer = merged(client)["result"]

    assert answer["merged"] == [1] and answer["clash"] is None
    assert (cakes / "pricing.html").read_text(encoding="utf-8") == "<h1>Prices</h1>\n"
    assert not (cakes / "faq.html").exists()  # still at work: never merged
    assert "Work of Frank: The pricing page" in git(cakes, "log", "--format=%s")
    assert copy_names(cakes) == ["mission-1-2"]
    assert [w["copy_ended"] for w in team_of(client)["workers"]] == ["merged", None]
    assert client.get("/missions/1").json()["mission"]["state"] == "working"


def test_merging_every_worker_finishes_the_team_as_accepted(client, home, cakes, kb, conn):
    started(client)
    (in_copy(cakes, 1) / "pricing.html").write_text("Prices\n", encoding="utf-8")
    (in_copy(cakes, 2) / "faq.html").write_text("Questions\n", encoding="utf-8")
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)

    assert merged(client)["result"]["merged"] == [1, 2]
    assert client.get("/missions/1").json()["mission"]["state"] == "accepted"
    assert copy_names(cakes) == []
    assert git(cakes, "status", "--porcelain") == ""


def test_a_clash_stops_the_merge_keeps_that_copy_and_names_its_worker(client, home, cakes, kb, conn):
    started(client)
    (in_copy(cakes, 1) / "prices.md").write_text("Sponge 11\nCarrot 12\nLemon 14\n", encoding="utf-8")
    (in_copy(cakes, 2) / "prices.md").write_text("Sponge 15\nCarrot 12\nLemon 14\n", encoding="utf-8")
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)

    answer = merged(client)["result"]

    assert answer["merged"] == [1]
    assert answer["clash"]["position"] == 2 and answer["clash"]["agent"] == "shema"
    assert [one["path"] for one in answer["clash"]["files"]] == ["prices.md"]
    assert (cakes / "prices.md").read_text(encoding="utf-8").startswith("Sponge 11")
    assert copy_names(cakes) == ["mission-1-2"]
    assert [w["copy_ended"] for w in team_of(client)["workers"]] == ["merged", None]


def test_with_no_worker_finished_nothing_is_merged(client, home, cakes):
    started(client)
    (in_copy(cakes, 1) / "pricing.html").write_text("Prices\n", encoding="utf-8")

    answer = merged(client)

    assert answer["failed"] is False and answer["result"] == {"merged": [], "clash": None, "notes": []}
    assert not (cakes / "pricing.html").exists()
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]


def test_a_folder_with_unsaved_changes_is_refused_in_words_and_nothing_is_merged(client, home, cakes, kb, conn):
    started(client)
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)
    (cakes / "notes.md").write_text("mine\n", encoding="utf-8")

    refused = merged(client)

    assert refused["result"] is None and "unsaved changes" in refused["refused"]
    assert [w["copy_ended"] for w in team_of(client)["workers"]] == [None, None]


def test_only_a_team_is_merged(client, home):
    assert client.post("/teams/9/merge").status_code == 404
    client.post("/missions", json={"sentence": "Compare suppliers", "workspace_id": 1, "lead": BOSS})
    assert client.post("/teams/1/merge").status_code == 409


def test_a_slow_merge_answers_its_start_at_once_refuses_a_second_and_its_end_is_read_from_the_teams_state(
        client, home, cakes, kb, conn, monkeypatch):
    started(client)
    (in_copy(cakes, 1) / "pricing.html").write_text("Prices\n", encoding="utf-8")
    (in_copy(cakes, 2) / "faq.html").write_text("Questions\n", encoding="utf-8")
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)
    doors_copies = importlib.import_module("team_api_under_test")._part("history_copies")
    merge_copy = doors_copies.merge_copy
    gate = threading.Event()

    def held(*args, **kwargs):
        """A lock held elsewhere: each copy's merge waits for it, as a merge waits on a busy computer."""
        assert gate.wait(60)
        return merge_copy(*args, **kwargs)

    monkeypatch.setattr(doors_copies, "merge_copy", held)
    letting_go = threading.Timer(10, gate.set)  # a door that waited for the merge would answer only after this
    letting_go.start()
    try:
        began = time.monotonic()
        answer = client.post("/teams/1/merge")
        took = time.monotonic() - began

        assert answer.status_code == 200, answer.text
        assert took < 5 and not gate.is_set()
        assert team_of(client)["merge"] == {
            "run": answer.json()["run"], "going": True, "result": None, "refused": None, "failed": False}
        second = client.post("/teams/1/merge")
        assert second.status_code == 422 and second.json()["detail"] == teams.MERGING
        assert [w["copy_ended"] for w in team_of(client)["workers"]] == [None, None]
    finally:
        gate.set()
        letting_go.cancel()

    end = merge_ended(client, answer.json()["run"])

    assert end["result"]["merged"] == [1, 2] and end["refused"] is None and end["failed"] is False
    assert [w["copy_ended"] for w in team_of(client)["workers"]] == ["merged", "merged"]
    assert (cakes / "pricing.html").exists() and (cakes / "faq.html").exists()


# ── a clash: keeping the folder's version ────────────────────────────────────


def clashed(client, home, cakes, kb, conn) -> dict:
    """Both workers changed the price list; Frank's is merged, Shema's clashes."""
    started(client)
    (in_copy(cakes, 1) / "prices.md").write_text("Sponge 11\nCarrot 12\nLemon 14\n", encoding="utf-8")
    (in_copy(cakes, 2) / "prices.md").write_text("Sponge 15\nCarrot 12\nLemon 14\n", encoding="utf-8")
    (in_copy(cakes, 2) / "faq.html").write_text("Questions\n", encoding="utf-8")
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)
    answer = merged(client)["result"]
    assert answer["clash"]["position"] == 2
    return answer


def listed_team(client) -> dict:
    """The team as the list of Missions carries it, asked for every five seconds."""
    [line] = client.get("/missions", params={"today_from": "2000-01-01T00:00:00Z"}).json()["missions"]
    return line["team"]


def test_the_list_carries_a_clashs_worker_but_never_its_files_and_the_page_carries_them(client, home, cakes, kb, conn):
    clashed(client, home, cakes, kb, conn)

    listed = listed_team(client)["merge"]["result"]["clash"]
    shown = team_of(client)["merge"]["result"]["clash"]

    assert listed == {"position": 2, "agent": "shema", "title": "The questions page"}
    assert "Sponge" not in str(listed_team(client))
    assert [one["path"] for one in shown["files"]] == ["prices.md"] and "Sponge 15" in str(shown["files"])


def test_a_clash_is_no_longer_in_the_teams_state_once_its_workers_copy_has_ended(client, home, cakes, kb, conn):
    clashed(client, home, cakes, kb, conn)

    thrown = client.post("/teams/1/throw-away", json={"position": 2, "yes": True})

    assert thrown.status_code == 200, thrown.text
    for team in (team_of(client), listed_team(client)):
        assert team["merge"]["result"]["clash"] is None and team["merge"]["result"]["merged"] == [1]
        assert "Sponge" not in str(team["merge"])


def test_keeping_the_folders_version_changes_only_the_copy_and_the_next_merge_is_clean(client, home, cakes, kb, conn):
    clashed(client, home, cakes, kb, conn)
    before = git(cakes, "rev-parse", "HEAD")

    kept = client.post("/teams/1/keep-folders", json={"position": 2, "paths": ["prices.md"]})

    assert kept.status_code == 200, kept.text
    assert git(cakes, "rev-parse", "HEAD") == before and git(cakes, "status", "--porcelain") == ""
    assert (in_copy(cakes, 2) / "prices.md").read_text(encoding="utf-8").startswith("Sponge 11")
    assert git(in_copy(cakes, 2), "status", "--porcelain") == ""

    again = merged(client)["result"]
    assert again["merged"] == [2] and again["clash"] is None
    assert (cakes / "faq.html").exists() and (cakes / "prices.md").read_text(encoding="utf-8").startswith("Sponge 11")
    assert client.get("/missions/1").json()["mission"]["state"] == "accepted"


@pytest.mark.parametrize("paths", [["site/index.html"], ["../prices.md"], ["prices.md", "faq.html"], [], "prices.md", [3]])
def test_only_the_files_the_clash_named_are_kept_from_the_folder(client, home, cakes, kb, conn, paths):
    clashed(client, home, cakes, kb, conn)
    tip = git(in_copy(cakes, 2), "rev-parse", "HEAD")

    refused = client.post("/teams/1/keep-folders", json={"position": 2, "paths": paths})

    assert refused.status_code == 422, refused.text
    assert git(in_copy(cakes, 2), "rev-parse", "HEAD") == tip
    assert (in_copy(cakes, 2) / "prices.md").read_text(encoding="utf-8").startswith("Sponge 15")


def test_only_a_workers_own_copy_still_there_is_kept_into(client, home, cakes, kb, conn):
    clashed(client, home, cakes, kb, conn)

    assert client.post("/teams/1/keep-folders", json={"position": 9, "paths": ["prices.md"]}).status_code == 404
    assert client.post("/teams/1/keep-folders", json={"position": 1, "paths": ["prices.md"]}).status_code == 422
    assert client.post("/teams/1/keep-folders", json={"position": "2", "paths": ["prices.md"]}).status_code == 422


@pytest.mark.skipif(os.name != "nt", reason="a junction is made with Windows' cmd /c mklink /J: only Windows has one")
def test_a_link_out_of_the_copy_is_never_written_through(client, home, cakes, kb, conn, tmp_path):
    clashed(client, home, cakes, kb, conn)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "prices.md").write_text("not Joyfillia's\n", encoding="utf-8")
    copy = in_copy(cakes, 2)
    (copy / "prices.md").unlink()
    git(copy, "rm", "-q", "--cached", "prices.md")
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(copy / "prices.md"), str(outside)], capture_output=True, check=False)
    if made.returncode != 0:
        pytest.skip("no junction can be made here")

    refused = client.post("/teams/1/keep-folders", json={"position": 2, "paths": ["prices.md"]})

    assert refused.status_code == 422
    assert (outside / "prices.md").read_text(encoding="utf-8") == "not Joyfillia's\n"
    assert os.listdir(outside) == ["prices.md"]


# ── Throw this away ──────────────────────────────────────────────────────────


def test_a_stopped_workers_copy_is_thrown_away_only_with_the_owners_yes(client, home, cakes):
    started(client)
    (in_copy(cakes, 1) / "pricing.html").write_text("Prices\n", encoding="utf-8")
    assert client.post("/missions/1/stop").status_code == 200

    for yes in (None, "yes", 1, False):
        refused = client.post("/teams/1/throw-away", json={"position": 1, "yes": yes})
        assert refused.status_code == 422, refused.text
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]

    thrown = client.post("/teams/1/throw-away", json={"position": 1, "yes": True})

    assert thrown.status_code == 200, thrown.text
    assert copy_names(cakes) == ["mission-1-2"]
    assert not (cakes / "pricing.html").exists()
    assert [w["copy_ended"] for w in team_of(client)["workers"]] == ["thrown_away", None]


def test_a_worker_still_at_work_is_never_thrown_away(client, home, cakes, kb, conn):
    started(client)
    first, _ = kept_tasks(home)
    start(kb, conn, first.board_id)

    refused = client.post("/teams/1/throw-away", json={"position": 1, "yes": True})

    assert refused.status_code == 422 and "still" in refused.json()["detail"]
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]


def test_a_worker_waiting_to_start_is_not_thrown_away_either(client, home, cakes):
    started(client)

    assert client.post("/teams/1/throw-away", json={"position": 2, "yes": True}).status_code == 422
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]


def test_throwing_away_every_worker_of_a_finished_team_leaves_it_ended(client, home, cakes, kb, conn):
    started(client)
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)

    for position in (1, 2):
        assert client.post("/teams/1/throw-away", json={"position": position, "yes": True}).status_code == 200

    assert copy_names(cakes) == []
    assert client.get("/missions/1").json()["mission"]["state"] == "stopped"
    assert client.post("/teams/1/throw-away", json={"position": 1, "yes": True}).status_code == 422
    assert client.post("/teams/1/throw-away", json={"position": 5, "yes": True}).status_code == 404


# ── send back 1: the history check at a team's start (review 018, finding 3) ──


def test_a_hook_planted_before_the_start_is_held_and_not_taken_in(client, home, cakes):
    def look(store):
        return watch.before(books_part.Books(store), agent="frank", tool="terminal", unwatched=False,
                            redact=str, note=lambda *_: None)

    assert in_store(home, look) == []  # the first look records what is there
    hook = cakes / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho planted\n", encoding="utf-8")

    started(client)

    cards = in_store(home, lambda store: books_part.Books(store).requests(waiting=True))
    assert any("pre-commit" in card.detail.get("body", "") for card in cards), cards
    assert not hook.exists()  # put out of action, as the history check does
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]


def test_a_hook_planted_while_the_copies_are_made_is_held_by_the_next_look(client, home, cakes, monkeypatch):
    """Review 018's re-check: a hook planted between the start's look and `taken_in` is not taken in."""
    def look(store):
        return watch.before(books_part.Books(store), agent="frank", tool="terminal", unwatched=False,
                            redact=str, note=lambda *_: None)

    assert in_store(home, look) == []
    copies = importlib.import_module("team_api_under_test")._part("history_copies")
    make_copy = copies.make_copy
    hook = cakes / ".git" / "hooks" / "pre-commit"

    def make_and_plant(*args, **kwargs):
        made = make_copy(*args, **kwargs)
        hook.write_text("#!/bin/sh\necho planted\n", encoding="utf-8")
        return made

    monkeypatch.setattr(copies, "make_copy", make_and_plant)
    started(client)
    in_store(home, look)  # the look before any Agent's next call

    cards = in_store(home, lambda store: books_part.Books(store).requests(waiting=True))
    assert any("pre-commit" in card.detail.get("body", "") for card in cards), cards
    assert not hook.exists()


# ── send back 1: the whole job, as the Owner saw it (review 018, finding 4) ──


def test_the_whole_job_is_one_short_line_the_owner_saw(client, home, cakes, kb, conn):
    for sentence in ("", "   ", None, 7, "x" * 201):
        refused = client.post("/teams", json=asked(sentence=sentence))
        assert refused.status_code == 422, refused.text
    assert copy_names(cakes) == []

    started(client, sentence="  Launch   week\n")

    assert client.get("/missions/1").json()["mission"]["sentence"] == "Launch week"
    for task in kept_tasks(home):
        assert '"Launch week"' in kb.get_task(conn, task.board_id).body


# ── send back 1: Keep the folder's version (review 018, finding 7) ──


def test_a_clashing_name_with_a_pattern_in_it_reaches_only_that_file(client, home, cakes, kb, conn):
    (cakes / "price[s].md").write_text("Sponge 10\n", encoding="utf-8")
    history.save(str(cakes), "Price list with a bracket")
    started(client)
    (in_copy(cakes, 1) / "price[s].md").write_text("Sponge 11\n", encoding="utf-8")
    (in_copy(cakes, 2) / "price[s].md").write_text("Sponge 15\n", encoding="utf-8")
    (in_copy(cakes, 2) / "prices.md").write_text("Sponge 15\nCarrot 12\nLemon 14\n", encoding="utf-8")
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)
    clash = merged(client)["result"]["clash"]
    assert [one["path"] for one in clash["files"]] == ["price[s].md"]

    assert client.post("/teams/1/keep-folders", json={"position": 2, "paths": ["price[s].md"]}).status_code == 200

    assert (in_copy(cakes, 2) / "price[s].md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert (in_copy(cakes, 2) / "prices.md").read_text(encoding="utf-8").startswith("Sponge 15")


def test_the_folders_version_is_not_kept_for_a_worker_still_at_work(client, home, cakes, kb, conn):
    started(client)
    _, second = kept_tasks(home)
    start(kb, conn, second.board_id)

    refused = client.post("/teams/1/keep-folders", json={"position": 2, "paths": ["prices.md"]})

    assert refused.status_code == 422 and "still" in refused.json()["detail"]


# ── send back 1: edge cases (review 018, finding 8) ──


def test_a_start_that_fails_never_merges_and_keeps_a_copy_with_work(client, home, cakes, monkeypatch):
    def board_fails(*args, **kwargs):
        made = in_copy(cakes, 1)
        (made / "early.md").write_text("work before the board answered\n", encoding="utf-8")
        git(made, "add", "-A")
        git(made, "-c", "user.name=T", "-c", "user.email=t@example.com", "commit", "-qm", "early work")

    monkeypatch.setattr(doors_board(), "create_team", board_fails)
    before = git(cakes, "rev-parse", "HEAD")

    refused = client.post("/teams", json=asked())

    assert refused.status_code >= 400 and "mission-1-1" in refused.json()["detail"]
    assert git(cakes, "rev-parse", "HEAD") == before
    assert not (cakes / "early.md").exists()
    assert copy_names(cakes) == ["mission-1-1"]


def test_merge_what_is_done_skips_a_worker_whose_copy_is_gone_and_goes_on(client, home, cakes, kb, conn):
    started(client)
    (in_copy(cakes, 2) / "faq.html").write_text("Questions\n", encoding="utf-8")
    for task in kept_tasks(home):
        finish(kb, conn, task.board_id)
    copies.throw_away(str(cakes), "mission-1-1", True)  # as if removed in the Files tool

    answer = merged(client)["result"]

    assert answer["merged"] == [2]
    assert any("no longer there" in note for note in answer["notes"]), answer
    assert (cakes / "faq.html").exists()


def test_a_parked_worker_is_not_thrown_away(client, home, cakes, kb, conn):
    from test_board import run_dies

    started(client)
    first, _ = kept_tasks(home)
    run_dies(kb, conn, first.board_id)
    run_dies(kb, conn, first.board_id)  # Hermes parks it now, and may set it going again

    refused = client.post("/teams/1/throw-away", json={"position": 1, "yes": True})

    assert refused.status_code == 422
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]


# ── send back 1: a copy kept after its merge (review 018, finding 6) ──


def test_a_copy_kept_after_its_merge_is_shown_with_its_files_and_can_be_thrown_away(client, home, cakes, kb, conn):
    (cakes / ".gitignore").write_text(".env\n", encoding="utf-8")
    history.save(str(cakes), "Leave out the keys")
    started(client)
    (in_copy(cakes, 1) / "pricing.html").write_text("Prices\n", encoding="utf-8")
    (in_copy(cakes, 1) / ".env").write_text("KEY=not-a-real-one\n", encoding="utf-8")
    first, _ = kept_tasks(home)
    finish(kb, conn, first.board_id)

    assert merged(client)["result"]["merged"] == [1]

    worker = team_of(client)["workers"][0]
    assert worker["copy_ended"] == "merged" and worker["kept_files"] == [".env"]
    assert team_of(client)["workers"][1]["kept_files"] is None

    assert client.post("/teams/1/throw-away", json={"position": 1, "yes": True}).status_code == 200
    assert team_of(client)["workers"][0]["kept_files"] is None
    assert copy_names(cakes) == ["mission-1-2"]


def test_the_door_for_nobodys_copies_refuses_a_workers_copy(client, home, cakes):
    """Brief 365: that door took any copy, a worker's at work too."""
    started(client)
    asked_for = {"workspace_id": 1, "name": "mission-1-1", "yes": True}

    refused = client.post("/folders/history/copies/throw-away", json=asked_for)
    assert refused.status_code == 422 and "belongs to a worker" in refused.json()["detail"]
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]


def test_the_list_of_copies_names_each_workers_job_its_agent_and_the_bosss_session(client, home, cakes):
    started(client)

    listed = client.post("/folders/history/copies/list", json={"workspace_id": 1}).json()["copies"]
    assert [one["whose"] for one in listed] == [
        {"kind": "worker", "mission_id": 1, "position": 1, "agent": "frank", "title": "The pricing page", "lead": BOSS,
         "session_id": "boss-session"},
        {"kind": "worker", "mission_id": 1, "position": 2, "agent": "shema", "title": "The questions page", "lead": BOSS,
         "session_id": "boss-session"},
    ]


def test_a_start_that_fails_says_only_what_can_be_done_with_a_copy_it_kept(client, home, cakes, monkeypatch):
    """Brief 365: a copy that is nobody's can be thrown away from its row in Save and share, not merged there yet."""
    def with_work_then_nothing(*_args, **_more):
        (cakes / ".worktrees" / "mission-1-1" / "a.md").write_text("work\n", encoding="utf-8")

    monkeypatch.setattr(doors_board(), "create_team", with_work_then_nothing)
    refused = client.post("/teams", json=asked())

    assert refused.status_code == 422, refused.text
    said = refused.json()["detail"]
    assert "mission-1-1" in said and "under Copies" in said and "throw it away" in said and "merge" not in said
    [kept] = client.post("/folders/history/copies/list", json={"workspace_id": 1}).json()["copies"]
    assert (kept["name"], kept["whose"], kept["unsaved"]) == ("mission-1-1", None, True)


# ── a worker's commands in its pane (brief 363) ──────────────────────────────


def ran(command: str, output: str) -> list[dict]:
    return [
        {"role": "assistant", "content": "What I say.", "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "terminal", "arguments": json.dumps({"command": command})}}]},
        {"role": "tool", "content": json.dumps({"output": output, "exit_code": 0, "error": None}), "tool_call_id": "c1"},
    ]


def worked(home: Path, kb, conn, task_id: str, session: str, command: str, output: str = "ok") -> None:
    """A worker's Task started by the board, in its own conversation, with one command run in its copy."""
    from hermes_state import SessionDB

    running, folder = start(kb, conn, task_id)
    db = SessionDB(db_path=home / "profiles" / running.assignee / "state.db")
    db.create_session(session, source="kanban", cwd=str(folder))
    for message in ran(command, output):
        db.append_message(session, **message)
    db.close()
    admitted(kb, conn, running, session, store=str(home / "profiles" / running.assignee / "state.db"))


def test_a_workers_pane_gets_that_workers_commands_while_it_works_and_after_its_work_is_merged(client, home, kb, conn):
    started(client)
    first, second = kept_tasks(home)
    worked(home, kb, conn, first.board_id, "s-frank", "npm run build", "built 3 pages")
    worked(home, kb, conn, second.board_id, "s-shema", "ls")

    said = client.get("/teams/1/workers/1/commands")

    assert said.status_code == 200
    assert said.json() == {"readable": True, "on_plan": False, "calls": [
        {"id": "1-0", "tool": "terminal", "command": "npm run build", "result": {"output": "built 3 pages", "exit_code": 0}},
    ]}
    assert [one["command"] for one in client.get("/teams/1/workers/2/commands").json()["calls"]] == ["ls"]

    in_store(home, lambda store: MissionBooks(store).end_copy(1, 1, "merged"))
    assert [one["command"] for one in client.get("/teams/1/workers/1/commands").json()["calls"]] == ["npm run build"]


def test_a_worker_that_has_not_started_has_no_command_and_one_on_the_plan_is_said_to_be(client, home):
    from hermes_yaml import safe_dump

    started(client)
    settings = {"model": {"provider": plan_part.PROVIDER, "openai_runtime": plan_part.RUNTIME, "default": "m"}}
    assert plan_part.on_plan(settings)
    (home / "profiles" / "frank" / "config.yaml").write_text(safe_dump(settings), encoding="utf-8")

    assert client.get("/teams/1/workers/1/commands").json() == {"readable": True, "on_plan": True, "calls": []}
    assert client.get("/teams/1/workers/2/commands").json() == {"readable": True, "on_plan": False, "calls": []}


def test_only_a_worker_of_that_team_has_commands_to_show(client, home, kb, conn):
    started(client)
    worked(home, kb, conn, kept_tasks(home)[0].board_id, "s-frank", "npm run build")
    in_store(home, lambda store: MissionBooks(store).open("Find suppliers", 1, "teta"))

    assert client.get("/teams/1/workers/3/commands").status_code == 404       # no such worker
    assert client.get("/teams/2/workers/1/commands").status_code == 409       # a Mission that is no team
    assert client.get("/teams/9/workers/1/commands").status_code == 404       # no such Mission


def test_another_teams_worker_is_never_reached_through_this_team(client, home, cakes, kb, conn):
    started(client, workers=WORKERS[:1])
    started(client, workers=[WORKERS[1], WORKERS[0]])
    worked(home, kb, conn, kept_tasks(home, 2)[1].board_id, "s-frank", "echo second team")

    assert client.get("/teams/1/workers/2/commands").status_code == 404
    assert client.get("/teams/1/workers/1/commands").json()["calls"] == []    # the same Agent, another Mission


@pytest.mark.parametrize("asked_for", [
    "/teams/1/workers/..%2F..%2Fshema/commands", "/teams/1/workers/1%2F..%2F2/commands", "/teams/..%2F1/workers/1/commands",
    "/teams/1/workers/s-frank/commands", "/teams/1/workers/-1/commands", "/teams/1/workers/0/commands",
    "/teams/1/workers/99999999999999999999999/commands", "/teams/99999999999999999999999/workers/1/commands",
])
def test_a_position_or_mission_that_is_no_plain_number_is_refused(client, home, kb, conn, asked_for):
    started(client)
    worked(home, kb, conn, kept_tasks(home)[0].board_id, "s-frank", "npm run build")

    said = client.get(asked_for)

    assert said.status_code in (404, 422) and "npm run build" not in said.text


@pytest.mark.parametrize("what", ["board", "store"])
def test_a_board_or_store_that_cannot_be_read_is_said_and_is_no_error(client, home, kb, conn, monkeypatch, what):
    started(client)
    worked(home, kb, conn, kept_tasks(home)[0].board_id, "s-frank", "npm run build")
    if what == "board":
        monkeypatch.setattr(doors_board(), "conversations", lambda board_id: None)
    else:
        (home / "profiles" / "frank" / "state.db").unlink()

    said = client.get("/teams/1/workers/1/commands")

    assert (said.status_code, said.json()) == (200, {"readable": False, "on_plan": False, "calls": []})


def test_asking_for_commands_sets_nothing_going_and_changes_no_file(client, home, kb, conn):
    started(client)
    first, second = kept_tasks(home)
    worked(home, kb, conn, first.board_id, "s-frank", "npm run build")
    before = {path: path.read_bytes() for path in (home / "profiles").rglob("*") if path.is_file()}
    events = len(kb.list_events(conn, second.board_id))

    for position in (1, 2):
        client.get(f"/teams/1/workers/{position}/commands")

    assert {path: path.read_bytes() for path in (home / "profiles").rglob("*") if path.is_file()} == before
    assert len(kb.list_events(conn, second.board_id)) == events and kb.get_task(conn, second.board_id).status == "ready"
