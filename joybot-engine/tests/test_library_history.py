"""Adding a skill from the Library to a folder that keeps no history (brief 400): the engine looks for a folder's
skills only beside a `.git`, so the press asks, and with a yes it starts the history and adds the skill.

Against real git, on temporary folders, with git's settings for the whole computer in a temporary file.
"""

from __future__ import annotations

import importlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import part
from test_history import everything, git, own_git_settings  # the second is a fixture every test here has
from test_library import (  # fixtures; `workspace_folder` is this file's own
    BAKERY,
    SKILL_TEXT,
    client,
    home,
    lib,
    make_item,
    shelf_folder,
    store,
)

books = part("books")
history = part("history")
history_watch = part("history_watch")
library = part("library")
prompts_part = part("prompts")
teams = part("teams")


@pytest.fixture
def workspace_folder(tmp_path: Path) -> Path:
    """The Bakery's folder, with the person's files in it and no history."""
    folder = tmp_path / "Bakery"
    (folder / "site").mkdir(parents=True)
    (folder / "prices.md").write_text("Sponge 10\n", encoding="utf-8")
    (folder / "site" / "index.html").write_text("<h1>Bakery</h1>\n", encoding="utf-8")
    return folder


@pytest.fixture
def first_save(workspace_folder):
    """What the door hands in with the person's yes, and how often it was called."""
    def start() -> bool:
        start.calls += 1
        return history.ensure_history(str(workspace_folder))

    start.calls = 0
    return start


def nothing_was_added(lib, store, folder: Path, before: dict) -> None:
    assert everything(folder) == before
    assert lib.added(BAKERY) == [] and lib._skills(BAKERY) == {}
    assert prompts_part.Prompts(store).prompts(BAKERY) == []


# ── the question ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("item", ["plain", "warm", "shop"], ids=["a skill", "a design pack", "a kit with a skill"])
def test_an_item_that_brings_a_skill_asks_before_anything_is_written(lib, store, workspace_folder, item):
    before = everything(workspace_folder)
    with pytest.raises(library.NoHistory) as asked:
        lib.add(BAKERY, item)
    assert asked.value.asks == "history" and "says first that Joyfillia starts one" in str(asked.value)
    nothing_was_added(lib, store, workspace_folder, before)
    assert not (workspace_folder / ".git").exists()


def test_an_item_that_brings_no_skill_is_added_with_no_question(lib, shelf_folder, workspace_folder):
    make_item(shelf_folder, "starter-kit", "stall", {"stall/prices.md": "# Prices\n"})
    lib.shelf = library.read_shelf(shelf_folder)
    lib.add(BAKERY, "stall")
    lib.add(BAKERY, "shorter")
    assert lib.added(BAKERY) == ["shorter", "stall"] and not (workspace_folder / ".git").exists()


def test_a_kit_whose_skill_the_person_has_already_asks_nothing(lib, workspace_folder):
    """That skill is left as it is, like the page the folder has, so nothing here would use a history."""
    (workspace_folder / ".agents" / "skills" / "plain").mkdir(parents=True)
    (workspace_folder / ".agents" / "skills" / "plain" / "SKILL.md").write_text("mine\n", encoding="utf-8")
    assert lib.add(BAKERY, "shop").skipped == [".agents/skills/plain", "site/index.html"]
    assert not (workspace_folder / ".git").exists()


def test_a_folder_inside_a_larger_history_is_asked_nothing_and_given_none(lib, workspace_folder, first_save):
    """Joyfillia cannot keep one there (`history.py`), so no question may promise it."""
    (workspace_folder.parent / ".git").mkdir()
    added = lib.add(BAKERY, "plain", first_save=first_save)
    assert added.history is False and first_save.calls == 0 and not (workspace_folder / ".git").exists()
    assert lib.states(BAKERY)["plain"]["why"] == "inside-history"


def test_a_second_design_pack_asks_about_the_first_one_and_then_about_the_history(lib, workspace_folder, first_save):
    lib.add(BAKERY, "warm", first_save=first_save)
    shutil.move(workspace_folder / ".git", workspace_folder.parent / "history-moved-away")
    with pytest.raises(library.AskFirst) as asked:
        lib.add(BAKERY, "calm")
    assert asked.value.asks is None
    with pytest.raises(library.NoHistory):
        lib.add(BAKERY, "calm", replace=True)
    assert lib.added(BAKERY) == ["warm"]
    assert lib.add(BAKERY, "calm", replace=True, first_save=first_save).replaced == "warm"
    assert lib.added(BAKERY) == ["calm"] and (workspace_folder / ".git").is_dir()


# ── the yes ──────────────────────────────────────────────────────────────────


def test_with_a_yes_the_files_are_saved_first_and_the_skill_is_used(lib, workspace_folder, first_save):
    added = lib.add(BAKERY, "plain", first_save=first_save)
    assert added.history is True and added.as_dict()["history"] is True
    assert git(workspace_folder, "log", "--format=%s").splitlines() == [history.FIRST_LINE]
    assert git(workspace_folder, "ls-files").split() == ["prices.md", "site/index.html"]
    assert lib.states(BAKERY)["plain"]["used_by"] == ["frank", "shema"]


def test_a_folder_that_keeps_one_is_neither_asked_nor_saved(lib, workspace_folder, first_save):
    history.ensure_history(str(workspace_folder))
    (workspace_folder / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    added = lib.add(BAKERY, "plain", first_save=first_save)
    assert added.history is False and first_save.calls == 0
    assert len(git(workspace_folder, "log", "--format=%s").splitlines()) == 1


# ── refused ──────────────────────────────────────────────────────────────────


def test_what_can_be_told_before_is_refused_before_the_first_save(lib, store, workspace_folder, first_save):
    own = workspace_folder / ".agents" / "skills" / "plain"
    own.mkdir(parents=True)
    (own / "SKILL.md").write_text(SKILL_TEXT.format("mine"), encoding="utf-8")
    with pytest.raises(ValueError, match="already a skill called"):
        lib.add(BAKERY, "plain", first_save=first_save)
    saved = prompts_part.Prompts(store)
    for at in range(library.MAX_PROMPTS):
        saved.save(BAKERY, f"Prompt {at}", f"Words {at}.")
    with pytest.raises(ValueError, match="keeps at most"):
        lib.add(BAKERY, "shop", first_save=first_save)
    assert first_save.calls == 0 and not (workspace_folder / ".git").exists()


def test_a_first_save_that_fails_leaves_the_folder_as_it_was_and_says_why(lib, store, workspace_folder, first_save, monkeypatch):
    real = history._start_and_wait  # git's own answer stands in for a file another program holds
    monkeypatch.setattr(history, "_start_and_wait", lambda command, *args, **more: subprocess.CompletedProcess(
        command, 128, b"", b"fatal: adding files failed") if "add" in command else real(command, *args, **more))
    before = everything(workspace_folder)
    with pytest.raises(ValueError) as refused:
        lib.add(BAKERY, "plain", first_save=first_save)
    assert "could not be saved" in str(refused.value) and str(refused.value).endswith("Nothing was added.")
    nothing_was_added(lib, store, workspace_folder, before)
    assert sorted(os.listdir(workspace_folder)) == ["prices.md", "site"]


@pytest.mark.parametrize("fault", ["refused", "the disk"])
def test_a_refusal_after_the_first_save_tells_both_and_the_next_press_asks_nothing(
        lib, workspace_folder, first_save, monkeypatch, fault):
    def cannot(self, base, name, files):
        if fault == "the disk":
            raise OSError("no space")
        return False

    with monkeypatch.context() as held:
        held.setattr(library.Library, "_write_skill", cannot)
        with pytest.raises(ValueError) as refused:
            lib.add(BAKERY, "plain", first_save=first_save)
    said = str(refused.value)
    assert said.endswith(teams.HISTORY_STAYS) and ("Nothing was added" in said or "didn't work" in said)
    assert "no space" not in said and lib.added(BAKERY) == []
    assert lib.add(BAKERY, "plain").skills == ["plain"]


@pytest.mark.parametrize("saved", [True, False])
def test_a_first_save_that_ends_badly_says_whether_the_history_stays(lib, workspace_folder, first_save, saved):
    """The save is made, and what follows it in the same act fails: the watch's own record, say (review 401, F5)."""
    def ends_badly() -> bool:
        if saved:
            first_save()
        raise OSError("no space")

    with pytest.raises(ValueError) as refused:
        lib.add(BAKERY, "plain", first_save=ends_badly)
    tail = teams.HISTORY_STAYS if saved else "Nothing was added."
    assert str(refused.value) == f"That didn't work. Try again. {tail}"
    assert lib.added(BAKERY) == [] and (workspace_folder / ".git").exists() is saved


def test_a_question_that_comes_after_the_first_save_tells_that_too(lib, workspace_folder, first_save, monkeypatch):
    """The first pack's skill is changed between the yes and its removal."""
    lib.add(BAKERY, "warm", first_save=first_save)
    shutil.move(workspace_folder / ".git", workspace_folder.parent / "history-moved-away")
    skill = workspace_folder / ".agents" / "skills" / "follow-the-design-pack" / "SKILL.md"

    def saves_while_an_agent_writes() -> bool:
        skill.write_text("changed\n", encoding="utf-8")
        return first_save()

    with pytest.raises(library.AskFirst) as asked:
        lib.add(BAKERY, "calm", replace=True, first_save=saves_while_an_agent_writes)
    assert str(asked.value).endswith(teams.HISTORY_STAYS) and asked.value.seen and asked.value.asks is None
    assert lib.add(BAKERY, "calm", replace=asked.value.seen).replaced == "warm"


# ── the door ─────────────────────────────────────────────────────────────────

BODY = {"workspace_id": BAKERY, "item_id": "plain"}


def the_engine_finds(monkeypatch, home: Path, agent: str, folder: Path) -> list[str]:
    """The skills the engine finds for that Agent in a Session standing in `folder`, by its own function."""
    from agent.skill_utils import get_project_skills_dirs

    with monkeypatch.context() as there:
        there.setenv("HERMES_HOME", str(home / "profiles" / agent))
        there.setenv("TERMINAL_CWD", str(folder))
        return sorted(skill.name for place in get_project_skills_dirs() for skill in place.iterdir())


def why(client) -> str | None:
    return client.get("/library", params={"workspace_id": BAKERY}).json()["history"]


@pytest.mark.parametrize("said", [{}, {"first_save": False}, {"first_save": 1}, {"first_save": "true"}, {"replace": True}])
def test_the_door_saves_nothing_without_the_yes_itself(client, store, lib, workspace_folder, said):
    before = everything(workspace_folder)
    asked = client.post("/library/add", json={**BODY, **said})
    assert asked.status_code == 409 and asked.json()["asks"] == "history"
    nothing_was_added(lib, store, workspace_folder, before)
    assert why(client) == "no-history"


def test_one_yes_gives_the_folder_its_history_and_the_members_the_skill(client, home, workspace_folder, monkeypatch):
    assert the_engine_finds(monkeypatch, home, "frank", workspace_folder) == []
    added = client.post("/library/add", json={**BODY, "first_save": True})
    assert added.status_code == 200, added.text
    assert added.json()["added"]["history"] is True and added.json()["added"]["skills"] == ["plain"]
    assert added.json()["state"]["used_by"] == ["frank", "shema"] and why(client) is None
    assert [the_engine_finds(monkeypatch, home, agent, workspace_folder) for agent in ("frank", "shema", "teta")] == [
        ["plain"], ["plain"], []]


def test_the_history_it_starts_is_joyfillias_own_and_holds_nothing(client, store, tmp_path, workspace_folder, monkeypatch):
    template = tmp_path / "template"
    (template / "hooks").mkdir(parents=True)
    (template / "hooks" / "post-commit").write_bytes(b"#!/bin/sh\nexit 0\n")
    monkeypatch.setenv("GIT_TEMPLATE_DIR", str(template))

    def held() -> list[int]:
        return history_watch.before(books.Books(store), agent="frank", tool="terminal", unwatched=False,
                                    redact=lambda text: text, note=lambda *_: None)

    assert held() == []
    assert client.post("/library/add", json={**BODY, "first_save": True}).status_code == 200
    assert held() == [] and (workspace_folder / ".git" / "hooks" / "post-commit").exists()


@pytest.mark.parametrize("door", ["/library/add", "/folders/history/start"])
def test_a_press_while_another_call_changes_the_folder_is_refused_and_saves_nothing(client, workspace_folder, door):
    copies = importlib.import_module("joybot_owner_api.history_copies")
    with copies.one_at_a_time(str(workspace_folder)):
        refused = client.post(door, json={**BODY, "first_save": True})
    assert refused.status_code == 422 and copies._BUSY in refused.json()["detail"]
    assert not (workspace_folder / ".git").exists() and not (workspace_folder / ".agents").exists()


def test_the_shelf_says_why_a_folder_keeps_no_history(client, workspace_folder):
    assert client.get("/library").json()["history"] is None
    (workspace_folder.parent / ".git").mkdir()
    assert why(client) == "inside-history"
