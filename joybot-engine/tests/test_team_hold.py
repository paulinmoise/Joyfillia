"""The hold on a Workspace's folder, for a worker that runs in its own copy of it (brief 016).

A worker reads and changes only its copy, `<folder>/.worktrees/<name>`: a change to the folder
itself, or to another worker's copy, is outside its hold and waits for the Owner, as a change
outside the folder does.
"""

from __future__ import annotations

import os

import pytest
from conftest import part

folder = part("folder")
guard = part("guard")
BrainStore = part("store").BrainStore


def whole(base):
    """A stand-in for Hermes's own reading of a path: relative ones from the folder the work runs in."""

    def resolve(path: str) -> str:
        return os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))

    return resolve


@pytest.fixture
def cakes(tmp_path):
    """A Workspace's folder with two workers' copies in it."""
    made = tmp_path / "Kigali Cakes"
    for copy in ("mission-1-1", "mission-1-2"):
        (made / ".worktrees" / copy / "site").mkdir(parents=True)
    (made / "site").mkdir()
    return made


def outside(tool_name, args, base, cakes):
    return folder.outside(tool_name, args, base=str(base), resolve=whole(str(base)), workspaces=[("Cakes", str(cakes))])


def test_a_worker_changes_files_in_its_own_copy_freely(cakes):
    mine = cakes / ".worktrees" / "mission-1-1"

    assert outside("write_file", {"path": "site/index.html"}, mine, cakes) is None
    assert outside("write_file", {"path": str(mine / "prices.md")}, mine, cakes) is None
    assert outside("terminal", {"command": "echo x > site/a.txt"}, mine, cakes) is None


def test_a_worker_in_a_copy_cannot_change_the_folder_itself(cakes):
    mine = cakes / ".worktrees" / "mission-1-1"

    found = outside("write_file", {"path": str(cakes / "prices.md")}, mine, cakes)
    assert found is not None and found.path == os.path.normpath(str(cakes / "prices.md"))
    assert os.path.normpath(found.folder) == os.path.normpath(str(mine))
    climbed = outside("write_file", {"path": "../../prices.md"}, mine, cakes)
    assert climbed is not None and climbed.path == os.path.normpath(str(cakes / "prices.md"))
    assert outside("terminal", {"command": f"echo x > {cakes / 'prices.md'}"}, mine, cakes) is not None


def test_a_worker_in_a_copy_cannot_change_another_workers_copy(cakes):
    mine = cakes / ".worktrees" / "mission-1-1"
    theirs = cakes / ".worktrees" / "mission-1-2" / "prices.md"

    assert outside("write_file", {"path": str(theirs)}, mine, cakes) is not None
    assert outside("write_file", {"path": "../mission-1-2/prices.md"}, mine, cakes) is not None
    assert outside("terminal", {"command": f"echo x > {theirs}"}, mine, cakes) is not None


def test_work_in_the_folder_itself_is_held_to_the_folder_as_before(cakes):
    assert outside("write_file", {"path": "site/index.html"}, cakes, cakes) is None
    assert outside("write_file", {"path": str(cakes / ".worktrees" / "mission-1-1" / "a.txt")}, cakes, cakes) is None


def test_the_copys_own_pointer_to_the_history_is_the_history(cakes):
    mine = cakes / ".worktrees" / "mission-1-1"

    found = outside("write_file", {"path": ".git"}, mine, cakes)
    assert found is not None and found.history is True


# ── the guard: the Owner is asked, on a card ────────────────────────────────


@pytest.fixture
def at_work(root, cakes, monkeypatch):
    """frank at work as a worker, in the copy mission-1-1 of the Workspace "Cakes"."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    store = BrainStore(root / "joybot")
    store.create_workspace("Cakes", folder=str(cakes))
    store.close()
    base = str(cakes / ".worktrees" / "mission-1-1")
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(base))
    return base


def write(path):
    return guard.before_tool(tool_name="write_file", args={"path": str(path), "content": "x"}, tool_call_id="t1", session_id="s1")


def test_the_guard_lets_a_worker_change_its_own_copy(at_work):
    assert write("prices.md") is None


def test_the_guard_asks_the_owner_before_a_worker_changes_the_folder(at_work, cakes):
    answer = write(cakes / "prices.md")

    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[0] == "JoyBot: outside the Workspace's folder"


def test_the_guard_asks_the_owner_before_a_worker_changes_another_copy(at_work, cakes):
    answer = write(cakes / ".worktrees" / "mission-1-2" / "prices.md")

    assert answer["action"] == "approve"
