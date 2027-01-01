"""A Session on its own copy of the Workspace's folder (brief 040).

The Session is a second caller of the copies of a team's workers (`history_copies`): the same copy, the
same merge and clash, the same "Throw it away" with the Owner's yes. What is the Session's own: its
copy's name is made by the add-on (`session-<8 hex>`), and merging or throwing away is refused while
its Agent has a call running in the copy.

Against real git, on temporary folders, with git's settings for the whole computer pointed at a
temporary file, so the real ones are never read or changed.
"""

from __future__ import annotations

import importlib
import os
import re
import subprocess
import threading
import time
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies = part("history_copies")
sessions = part("session_copies")
wall = part("worker_wall")
books_part = part("books")
BrainStore = part("store").BrainStore


def git(folder, *args) -> str:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=30, check=True).stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def cakes(tmp_path) -> Path:
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>\n", encoding="utf-8")
    (made / "prices.md").write_text("Sponge 10\nCarrot 12\nLemon 14\n", encoding="utf-8")
    history.ensure_history(str(made))
    return made


@pytest.fixture
def books(tmp_path):
    store = BrainStore(tmp_path / "home" / "joybot")
    try:
        yield books_part.Books(store)
    finally:
        store.close()


def everything(folder) -> dict:
    found = {}
    for here, folders, files in os.walk(folder):
        folders[:] = [name for name in folders if name not in (".git", ".worktrees")]
        for name in files:
            whole = os.path.join(here, name)
            with open(whole, "rb") as opened:
                found[os.path.relpath(whole, folder).replace(os.sep, "/")] = opened.read()
    return found


def saved_in_copy(cakes: Path, one: dict, line: str) -> None:
    """A save in a copy, as the add-on makes one: with the copy's place in the folder's history (review 286)."""
    history.save(one["path"], line, admin=copies._copy(str(cakes), one["name"])["admin"])


def made(cakes: Path, books) -> dict:
    return sessions.make(str(cakes), books=books, look=lambda: None, taken_in=lambda _made: None)


# ── making ────────────────────────────────────────────────────────────────────


def test_the_add_on_names_the_copy_and_makes_it_inside_the_folder(cakes, books):
    one = made(cakes, books)
    assert re.fullmatch(r"session-[0-9a-f]{8}", one["name"])
    assert Path(one["path"]) == cakes / ".worktrees" / one["name"]
    assert sessions.is_session_copy(one["name"])
    assert not sessions.is_session_copy("mission-1-1")
    assert made(cakes, books)["name"] != one["name"]


def test_the_history_check_looks_first_and_takes_in_only_what_the_copy_made(cakes, books):
    told: list = []
    one = sessions.make(str(cakes), books=books, look=lambda: told.append("look"), taken_in=lambda made: told.append(made))
    assert told[0] == "look"
    assert sorted(told[1]) == sorted([
        os.path.join(str(cakes), ".git", "worktrees", one["name"]), os.path.join(str(cakes), ".worktrees", one["name"]),
    ])


def test_unsaved_changes_are_saved_first_so_the_copy_starts_from_them(cakes, books):
    (cakes / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    one = made(cakes, books)
    assert (Path(one["path"]) / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert git(cakes, "log", "-1", "--format=%s").strip() == sessions.SAVED_FIRST


def test_a_folder_with_no_history_is_given_one_first(tmp_path, books):
    bare = tmp_path / "Bare"
    bare.mkdir()
    (bare / "a.txt").write_text("a\n", encoding="utf-8")
    one = made(bare, books)
    assert one["history_started"] is True
    assert (Path(one["path"]) / "a.txt").read_text(encoding="utf-8") == "a\n"
    assert made(bare, books)["history_started"] is False


# ── the folder is untouched until merged ─────────────────────────────────────


def test_a_change_on_the_copy_leaves_the_folder_byte_for_byte_until_merged(cakes, books):
    before = everything(cakes)
    one = made(cakes, books)
    (Path(one["path"]) / "prices.md").write_text("Sponge 11\nCarrot 12\nLemon 14\n", encoding="utf-8")
    (Path(one["path"]) / "new.md").write_text("new\n", encoding="utf-8")
    assert everything(cakes) == before
    assert git(cakes, "status", "--porcelain") == ""

    answer = sessions.merge(str(cakes), one["name"], "Work of Frank: prices", books=books)
    assert answer["merged"] is True and answer["removed"] is True
    assert (cakes / "prices.md").read_text(encoding="utf-8") == "Sponge 11\nCarrot 12\nLemon 14\n"
    assert (cakes / "new.md").read_text(encoding="utf-8") == "new\n"
    assert copies.copies(str(cakes))["copies"] == []


def test_a_clash_changes_nothing_in_the_folder_and_keeping_the_folders_version_then_merges(cakes, books):
    one = made(cakes, books)
    (Path(one["path"]) / "prices.md").write_text("Sponge 11\nCarrot 12\nLemon 14\n", encoding="utf-8")
    (cakes / "prices.md").write_text("Sponge 9\nCarrot 12\nLemon 14\n", encoding="utf-8")
    history.save(str(cakes), "The Owner's price")
    before, status = everything(cakes), git(cakes, "status", "--porcelain")

    answer = sessions.merge(str(cakes), one["name"], "Work of Frank: prices", books=books)
    assert answer["merged"] is False
    assert [clash["path"] for clash in answer["clash"]] == ["prices.md"]
    assert everything(cakes) == before and git(cakes, "status", "--porcelain") == status

    assert sessions.keep_folders(str(cakes), one["name"], ["prices.md"], books=books) == {"kept": ["prices.md"]}
    assert sessions.merge(str(cakes), one["name"], "Work of Frank: prices", books=books)["merged"] is True
    assert (cakes / "prices.md").read_text(encoding="utf-8") == "Sponge 9\nCarrot 12\nLemon 14\n"


# ── throwing away ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("yes", [None, False, "yes", 1, "true"])
def test_throwing_it_away_without_the_owners_yes_is_refused(cakes, books, yes):
    one = made(cakes, books)
    (Path(one["path"]) / "prices.md").write_text("mine\n", encoding="utf-8")
    with pytest.raises(ValueError, match="yes"):
        sessions.throw_away(str(cakes), one["name"], yes, books=books)
    assert (Path(one["path"]) / "prices.md").read_text(encoding="utf-8") == "mine\n"


def test_throwing_it_away_with_the_yes_removes_it_with_its_work(cakes, books):
    one = made(cakes, books)
    (Path(one["path"]) / "prices.md").write_text("mine\n", encoding="utf-8")
    before = everything(cakes)
    assert sessions.throw_away(str(cakes), one["name"], True, books=books) == {"thrown_away": one["name"]}
    assert not Path(one["path"]).exists()
    assert everything(cakes) == before


# ── never while the Agent works, never a team's copy ─────────────────────────


def test_merge_keep_and_throw_away_are_refused_while_a_call_runs_in_the_copy(cakes, books):
    one = made(cakes, books)
    (Path(one["path"]) / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    assert wall.before_call(books, "s1:call-1", str(cakes), one["path"])
    for refused in (
        lambda: sessions.merge(str(cakes), one["name"], "line", books=books),
        lambda: sessions.keep_folders(str(cakes), one["name"], ["prices.md"], books=books),
        lambda: sessions.throw_away(str(cakes), one["name"], True, books=books),
    ):
        with pytest.raises(ValueError, match="still working"):
            refused()
    assert Path(one["path"]).exists()
    wall.after_call(books, "s1:call-1", worker="Frank", agent="frank", tool="terminal", unwatched=False, redact=lambda t: t)
    assert sessions.merge(str(cakes), one["name"], "line", books=books)["merged"] is True


@pytest.mark.parametrize("name", ["mission-1-1", "pricing", "session-", "session-XYZ", "../session-abcd1234", 5, None])
def test_only_a_sessions_copy_is_reached_here(cakes, books, name):
    copies.make_copy(str(cakes), "mission-1-1")
    for refused in (
        lambda: sessions.merge(str(cakes), name, "line", books=books),
        lambda: sessions.keep_folders(str(cakes), name, ["prices.md"], books=books),
        lambda: sessions.throw_away(str(cakes), name, True, books=books),
    ):
        with pytest.raises(ValueError, match="Session"):
            refused()
    assert [one["name"] for one in copies.copies(str(cakes))["copies"]] == ["mission-1-1"]


def test_an_unmerged_copy_survives_the_add_on_being_loaded_again(cakes, books):
    one = made(cakes, books)
    (Path(one["path"]) / "prices.md").write_text("mine\n", encoding="utf-8")
    saved_in_copy(cakes, one, "mine")
    import importlib

    importlib.reload(sessions)
    assert [(c["name"], c["unmerged"]) for c in copies.copies(str(cakes))["copies"]] == [(one["name"], 1)]


# ── back to "In the folder" before the first message ────────────────────────


def test_an_unused_copy_is_dropped_without_a_yes(cakes, books):
    one = made(cakes, books)
    assert sessions.drop_unused(str(cakes), one["name"], books=books) == {"dropped": True}
    assert not Path(one["path"]).exists()
    assert copies.copies(str(cakes))["copies"] == []


def test_a_copy_with_anything_in_it_or_bound_to_a_session_is_not_dropped(cakes, books):
    changed = made(cakes, books)
    (Path(changed["path"]) / "prices.md").write_text("mine\n", encoding="utf-8")
    saved = made(cakes, books)
    (Path(saved["path"]) / "new.md").write_text("new\n", encoding="utf-8")
    saved_in_copy(cakes, saved, "mine")
    bound = made(cakes, books)
    sessions.held_copy(books, "s1", bound["path"], [("Cakes", str(cakes))], may_bind=True)
    for one in (changed, saved, bound):
        assert sessions.drop_unused(str(cakes), one["name"], books=books) == {"dropped": False}
        assert Path(one["path"]).exists()
    with pytest.raises(ValueError, match="Session"):
        sessions.drop_unused(str(cakes), "mission-1-1", books=books)


# ── the doors ─────────────────────────────────────────────────────────────────


@pytest.fixture
def client(root, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from test_history_copies import load_api

    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(load_api().router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def bind(root, one: dict, cakes, session_id: str) -> None:
    store = BrainStore(root / "joybot")
    try:
        sessions.held_copy(books_part.Books(store), session_id, one["path"], [("Kigali Cakes", str(cakes))], may_bind=True)
    finally:
        store.close()


def merge_ended(client, ask: dict) -> dict:
    """The end of a merge, as the strip reads it: asked again until it no longer goes on."""
    for _ in range(600):
        act = client.post("/sessions/copies/merge/state", json=ask).json()["merge"]
        if not act["going"]:
            return act
        time.sleep(0.05)
    raise AssertionError("the merge did not end")


def test_the_session_copy_doors_make_merge_and_throw_away(client, cakes, root):
    workspace = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    ask = {"workspace_id": workspace["id"]}

    one = client.post("/sessions/copies/make", json=ask).json()["copy"]
    assert sessions.is_session_copy(one["name"]) and Path(one["path"]).is_dir()
    (Path(one["path"]) / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    assert (cakes / "prices.md").read_text(encoding="utf-8") == "Sponge 10\nCarrot 12\nLemon 14\n"
    bind(root, one, cakes, "s1")
    begun = client.post("/sessions/copies/merge", json={**ask, "name": one["name"], "line": "Work of Frank"}).json()
    ended = merge_ended(client, {**ask, "name": one["name"], "session_ids": ["s1"]})
    assert ended["run"] == begun["run"] and ended["result"]["merged"] is True
    assert (cakes / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"

    other = client.post("/sessions/copies/make", json=ask).json()["copy"]
    refused = client.post("/sessions/copies/throw-away", json={**ask, "name": other["name"], "yes": "yes"})
    assert refused.status_code == 422 and "yes" in refused.json()["detail"]
    thrown = client.post("/sessions/copies/throw-away", json={**ask, "name": other["name"], "yes": True})
    assert thrown.json() == {"thrown_away": other["name"]}


# ── a long merge is waited for (brief 386) ────────────────────────────────────


@pytest.fixture
def on_a_copy(client, cakes, root):
    """A Session "s1" on a copy with a changed price, and what the merge doors are asked with."""
    workspace = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    one = client.post("/sessions/copies/make", json={"workspace_id": workspace["id"]}).json()["copy"]
    (Path(one["path"]) / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    bind(root, one, cakes, "s1")
    return {"workspace_id": workspace["id"], "name": one["name"], "session_ids": ["s1"]}


def test_a_merge_answers_at_once_goes_on_alone_and_a_second_press_starts_nothing(client, cakes, on_a_copy, monkeypatch):
    doors = importlib.import_module("copies_api_under_test")._part("history_copies")
    real, go, calls = doors.merge_copy, threading.Event(), []

    def slow(*args):
        calls.append(args)
        assert go.wait(30)
        return real(*args)

    monkeypatch.setattr(doors, "merge_copy", slow)
    try:
        begun = client.post("/sessions/copies/merge", json=on_a_copy)
        assert begun.status_code == 200 and begun.json()["going"] is True
        state = client.post("/sessions/copies/merge/state", json=on_a_copy).json()["merge"]
        assert (state["run"], state["going"], state["result"]) == (begun.json()["run"], True, None)
        again = client.post("/sessions/copies/merge", json=on_a_copy)
        assert again.status_code == 422 and "being merged" in again.json()["detail"]
    finally:
        go.set()

    assert merge_ended(client, on_a_copy)["result"]["merged"] is True
    assert len(calls) == 1 and (cakes / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"


def test_a_clash_and_a_refusal_come_back_as_the_end_of_the_merge(client, cakes, on_a_copy):
    (cakes / "prices.md").write_text("Sponge 9\n", encoding="utf-8")
    client.post("/sessions/copies/merge", json=on_a_copy)
    assert "unsaved changes" in merge_ended(client, on_a_copy)["refused"]

    history.save(str(cakes), "Cheaper")
    client.post("/sessions/copies/merge", json=on_a_copy)
    result = merge_ended(client, on_a_copy)["result"]
    assert result["merged"] is False and [one["path"] for one in result["clash"]] == ["prices.md"]


def test_the_state_of_a_merge_is_given_only_to_the_session_the_copy_belongs_to(client, cakes, root, on_a_copy):
    other = client.post("/sessions/copies/make", json={"workspace_id": on_a_copy["workspace_id"]}).json()["copy"]
    bind(root, other, cakes, "s2")
    client.post("/sessions/copies/merge", json=on_a_copy)
    merge_ended(client, on_a_copy)

    for ids in (["s2"], ["s9"], [], None, "s1"):
        refused = client.post("/sessions/copies/merge/state", json={**on_a_copy, "session_ids": ids})
        assert refused.status_code == 404, ids
    assert client.post("/sessions/copies/merge/state", json={**on_a_copy, "workspace_id": 99}).status_code == 404
    # Its own copy was never merged: nothing to tell, and nothing of the other's.
    mine = {**on_a_copy, "name": other["name"], "session_ids": ["s2"]}
    assert client.post("/sessions/copies/merge/state", json=mine).json() == {"merge": None}


def test_a_copy_made_in_a_folder_with_no_history_leaves_the_notes_out_of_its_first_save(client, tmp_path):
    plain = tmp_path / "Plain"
    (plain / "brain").mkdir(parents=True)
    (plain / "brain" / ".joyfillia-notes").write_text("", encoding="utf-8")
    (plain / "brain" / "page.md").write_text("x", encoding="utf-8")
    (plain / "a.md").write_text("x", encoding="utf-8")
    client.post("/workspaces", json={"name": "Plain", "folder": str(plain)})

    assert client.post("/sessions/copies/make", json={"folder": str(plain)}).json()["copy"]["history_started"] is True
    assert git(plain, "ls-files").split() == ["a.md"]


def test_a_copy_is_made_for_the_new_sessions_folder_only_when_it_is_a_workspaces_folder(client, cakes, tmp_path):
    client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)})
    one = client.post("/sessions/copies/make", json={"folder": str(cakes)}).json()["copy"]
    assert Path(one["path"]).parent.parent == cakes
    (cakes / "site").mkdir(exist_ok=True)
    for wrong in (str(cakes / "site"), str(tmp_path), one["path"], "", 5):
        assert client.post("/sessions/copies/make", json={"folder": wrong}).status_code == 404, wrong


def test_the_drop_door_takes_the_copys_own_folder_and_drops_only_an_unused_one(client, cakes, tmp_path):
    client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)})
    one = client.post("/sessions/copies/make", json={"folder": str(cakes)}).json()["copy"]
    used = client.post("/sessions/copies/make", json={"folder": str(cakes)}).json()["copy"]
    (Path(used["path"]) / "prices.md").write_text("mine\n", encoding="utf-8")
    assert client.post("/sessions/copies/drop-unused", json={"copy": one["path"]}).json() == {"dropped": True}
    assert client.post("/sessions/copies/drop-unused", json={"copy": used["path"]}).json() == {"dropped": False}
    assert Path(used["path"]).exists() and not Path(one["path"]).exists()
    for wrong in (str(cakes), str(tmp_path / "x" / ".worktrees" / "session-0123abcd"), 5):
        assert client.post("/sessions/copies/drop-unused", json={"copy": wrong}).status_code in (404, 422), wrong


def test_the_bound_door_says_which_copy_a_session_is_held_to_wherever_it_works_now(client, cakes, root):
    """The strip follows the add-on's binding, not the Session's folder (review 077, finding 4)."""
    workspace = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    one = client.post("/sessions/copies/make", json={"folder": str(cakes)}).json()["copy"]
    store = BrainStore(root / "joybot")
    try:
        sessions.held_copy(books_part.Books(store), "s1", one["path"], [("Kigali Cakes", str(cakes))], may_bind=True)
    finally:
        store.close()

    bound = client.post("/sessions/copies/bound", json={"session_ids": ["not-this-one", "s1"]}).json()["copy"]
    assert bound["name"] == one["name"] and bound["workspace_id"] == workspace["id"]
    assert Path(bound["path"]).resolve() == Path(one["path"]).resolve()
    assert client.post("/sessions/copies/bound", json={"session_ids": ["s9"]}).json() == {"copy": None}
    for wrong in ([], "s1", [5], None):
        assert client.post("/sessions/copies/bound", json={"session_ids": wrong}).json() == {"copy": None}


def test_the_session_copy_doors_never_reach_a_teams_copy(client, cakes):
    workspace = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    copies.make_copy(str(cakes), "mission-1-1")
    ask = {"workspace_id": workspace["id"], "name": "mission-1-1"}
    for door in ("merge", "keep-folders", "throw-away"):
        answer = client.post(f"/sessions/copies/{door}", json={**ask, "yes": True, "paths": ["prices.md"]})
        assert answer.status_code == 422, door
    assert [one["name"] for one in copies.copies(str(cakes))["copies"]] == ["mission-1-1"]
    assert client.post("/sessions/copies/make", json={"workspace_id": 999}).status_code == 404


# ── nobody's copies: the door that takes any name (brief 365) ─────────────────

NOBODYS = "/folders/history/copies/throw-away"


def a_workspace(client, folder) -> dict:
    return {"workspace_id": client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(folder)}).json()["workspace"]["id"]}


def in_the_store(root, work):
    store = BrainStore(root / "joybot")
    try:
        return work(books_part.Books(store))
    finally:
        store.close()


def test_the_door_for_nobodys_copies_refuses_a_copy_that_is_a_sessions(client, cakes, root):
    ask = a_workspace(client, cakes)
    one = client.post("/sessions/copies/make", json=ask).json()["copy"]
    spaces = [("Kigali Cakes", str(cakes))]
    in_the_store(root, lambda books: sessions.held_copy(books, "s1", one["path"], spaces, may_bind=True))

    refused = client.post(NOBODYS, json={**ask, "name": one["name"], "yes": True})
    assert refused.status_code == 422 and "belongs to a Session" in refused.json()["detail"]
    assert Path(one["path"]).is_dir()
    assert client.post("/sessions/copies/throw-away", json={**ask, "name": one["name"], "yes": True}).status_code == 200


def test_the_door_for_nobodys_copies_refuses_one_with_a_call_running_in_it(client, cakes, root):
    ask = a_workspace(client, cakes)
    one = client.post("/folders/history/copies/make", json={**ask, "name": "spare"}).json()["copy"]
    in_the_store(root, lambda books: wall.before_call(books, "k1", str(cakes), one["path"]))

    refused = client.post(NOBODYS, json={**ask, "name": "spare", "yes": True})
    assert refused.status_code == 422 and "still working" in refused.json()["detail"]
    assert Path(one["path"]).is_dir()

    in_the_store(root, lambda books: wall.after_call(
        books, "k1", worker="Frank", agent="frank", tool="terminal", unwatched=False, redact=lambda text: text))
    assert client.post(NOBODYS, json={**ask, "name": "spare", "yes": True}).json() == {"thrown_away": "spare"}


def test_a_copy_is_not_thrown_away_when_whose_it_is_cannot_be_read(cakes, books, monkeypatch):
    one = copies.make_copy(str(cakes), "spare")

    def unreadable(*_args, **_kwargs):
        raise OSError("the disk")

    monkeypatch.setattr(books.store, "read", unreadable)
    with pytest.raises(ValueError, match="cannot tell whose"):
        sessions.throw_away_nobodys(str(cakes), "spare", True, workspace_id=1, books=books)
    assert Path(one["path"]).is_dir()


# ── the list in Save and share (brief 365) ────────────────────────────────────

LIST = "/folders/history/copies/list"


def swept_by_the_engine(cakes, one: dict, tmp_path, monkeypatch) -> None:
    """The copy as the engine's own tidy-up archives one from before brief 365, left untouched for 100 hours."""
    from test_history_copies import OLD_LOCK, left_untouched, lock_of

    lock_of(cakes, one["name"]).write_text(OLD_LOCK, encoding="utf-8")
    left_untouched(cakes, one["name"])
    with monkeypatch.context() as engine:
        engine.setenv("HERMES_HOME", str(tmp_path / "engine-home"))
        from hermes_cli.worktree_ops import _prune_stale_worktrees

        _prune_stale_worktrees(str(cakes))
    assert not Path(one["path"]).exists()


def test_the_list_says_whose_each_copy_is_what_work_it_holds_its_age_and_its_size(client, cakes, root):
    ask = a_workspace(client, cakes)
    one = client.post("/sessions/copies/make", json=ask).json()["copy"]
    in_the_store(root, lambda books: sessions.held_copy(books, "s1", one["path"], [("Kigali Cakes", str(cakes))], may_bind=True))
    (Path(one["path"]) / "new.md").write_text("not saved yet\n", encoding="utf-8")
    client.post("/folders/history/copies/make", json={**ask, "name": "spare"})

    listed = {found["name"]: found for found in client.post(LIST, json=ask).json()["copies"]}
    held, spare = listed[one["name"]], listed["spare"]
    assert held["whose"] == {"kind": "session", "session_id": "s1"} and spare["whose"] is None
    assert (held["unsaved"], spare["unsaved"], spare["unmerged"], spare["left_out"]) == (True, False, 0, False)
    assert held["made_at"] and held["size"]["bytes"] > spare["size"]["bytes"] > 0


def test_an_archived_copy_is_listed_with_its_session_and_the_door_brings_it_back_to_it(client, cakes, root, tmp_path, monkeypatch):
    ask, spaces = a_workspace(client, cakes), [("Kigali Cakes", str(cakes))]
    one = client.post("/sessions/copies/make", json=ask).json()["copy"]
    in_the_store(root, lambda books: sessions.held_copy(books, "s1", one["path"], spaces, may_bind=True))
    (Path(one["path"]) / "new.md").write_text("not saved yet\n", encoding="utf-8")
    swept_by_the_engine(cakes, one, tmp_path, monkeypatch)

    listed = client.post(LIST, json=ask).json()
    assert listed["copies"] == []
    [found] = listed["archived"]
    assert (found["name"], found["whose"], found["unsaved"]) == (one["name"], {"kind": "session", "session_id": "s1"}, True)

    back = client.post("/folders/history/copies/bring-back", json={**ask, "id": found["id"]})
    assert back.status_code == 200, back.text
    assert (Path(one["path"]) / "new.md").read_text(encoding="utf-8") == "not saved yet\n"
    now = client.post(LIST, json=ask).json()
    assert [copy["name"] for copy in now["copies"]] == [one["name"]] and "archived" not in now
    bound = client.post("/sessions/copies/bound", json={"session_ids": ["s1"]}).json()["copy"]
    assert bound["name"] == one["name"]
    in_the_store(root, lambda books: part("history_watch").before(
        books, agent="", tool="a look", unwatched=False, redact=str, note=lambda *_: None))
    assert client.get("/approvals", params={"today_from": "2026-01-01T00:00:00Z"}).json()["waiting"] == []


@pytest.mark.parametrize("asked", ["session-0a1b2c3d", "../up", None, 5, "b" * 40])
def test_the_bring_back_door_takes_only_what_the_list_gave(client, cakes, asked):
    ask = a_workspace(client, cakes)
    refused = client.post("/folders/history/copies/bring-back", json={**ask, "id": asked})
    assert refused.status_code == 404 and refused.json()["detail"] == "There is no such copy to bring back."
    assert client.post("/folders/history/copies/bring-back", json={"workspace_id": 999, "id": asked}).status_code == 404


# ── what no save keeps is never lost with a Session's copy (brief 384) ────────


def a_sub_project(copy: str) -> Path:
    place = Path(copy) / "app"
    place.mkdir()
    git(place, "init", "-q")
    (place / "work.txt").write_text("the work\n", encoding="utf-8")
    return place / "work.txt"


def test_a_sessions_merge_keeps_a_copy_that_holds_a_sub_project(cakes, books):
    one = made(cakes, books)
    work = a_sub_project(one["path"])
    (Path(one["path"]) / "prices.md").write_text("Sponge 11\n", encoding="utf-8")

    done = sessions.merge(str(cakes), one["name"], books=books)

    assert done["merged"] is True and done["removed"] is False and "app has a history of its own" in done["note"]
    assert work.read_text(encoding="utf-8") == "the work\n"


def test_a_copy_with_only_a_sub_project_in_it_is_not_dropped_as_unused(cakes, books):
    one = made(cakes, books)
    work = a_sub_project(one["path"])
    assert sessions.drop_unused(str(cakes), one["name"], books=books) == {"dropped": False}
    assert work.exists()


def left_behind(copy: str) -> None:
    """Its Agent saves one file, then goes on from the start on a branch of its own and saves another."""
    (Path(copy) / "idea.md").write_text("an idea\n", encoding="utf-8")
    git(copy, "add", "-A")
    git(copy, "-c", "user.name=Frank", "-c", "user.email=frank@example.com", "commit", "-q", "-m", "an idea")
    git(copy, "switch", "-q", "-c", "other", "HEAD~1")
    (Path(copy) / "prices.md").write_text("Sponge 11\n", encoding="utf-8")


def test_a_session_whose_agent_switched_branch_keeps_its_copy_and_merges_it(cakes, books):
    one = made(cakes, books)
    git(one["path"], "switch", "-q", "-c", "other")
    assert sessions.own_copy(one["path"], [("1", str(cakes))]) == one["path"]  # still held to it
    (Path(one["path"]) / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    assert sessions.merge(str(cakes), one["name"], books=books)["removed"] is True
    assert (cakes / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"


def test_a_session_copy_with_a_save_left_behind_is_kept_by_a_merge_and_not_dropped(cakes, books):
    one = made(cakes, books)
    left_behind(one["path"])
    done = sessions.merge(str(cakes), one["name"], books=books)
    assert done["removed"] is False and done["why"] == "1 of its saves is not in the folder"
    assert sessions.drop_unused(str(cakes), one["name"], books=books) == {"dropped": False}
    assert Path(one["path"]).exists()
