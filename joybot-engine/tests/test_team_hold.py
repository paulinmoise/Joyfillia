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
    """frank at work as a worker, in the copy mission-1-1 of the Workspace "Cakes", which a Mission gave him: he is
    not a Member, and standing in a copy is not enough to make it his (brief 209, review 202's round 4)."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    store = BrainStore(root / "joybot")
    workspace = store.create_workspace("Cakes", folder=str(cakes))
    books = part("mission_books").MissionBooks(store)
    books.keep_team(books.open_team("Launch week", workspace.id, "teta", "boss-session").id,
                    [("t_frank", "The pricing page", "frank", "mission-1-1")])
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


# ── send back 1: git commands that reach outside the copy (review 018, finding 1) ──


REACHING_OUT = [
    "git -C {folder} checkout -f .",
    "git -C ../.. commit -am x",
    "git --work-tree={folder} checkout -f .",
    "git --work-tree {folder} checkout -f .",
    "GIT_WORK_TREE={folder} git checkout -f .",
    "$env:GIT_WORK_TREE='{folder}'; git checkout -f .",
    "GIT_DIR={folder}/.git git reset --hard",
    "git --git-dir={folder}/.git reset --hard",
    "git -C {theirs} checkout -f .",
    "git branch -f main HEAD",
    "git branch -D joyfillia/mission-1-2",
    "git branch -d joyfillia/mission-1-2",
    "git branch -m joyfillia/mission-1-2 x",
    "git branch --force main HEAD",
    "git update-ref refs/heads/main HEAD",
    "git push . HEAD:main",
    "git push {folder} HEAD:main",
    "git push ../.. HEAD:main",
    "git worktree remove --force {theirs}",
    "git worktree list",
    "git worktree prune",
    "cmd /c git -C {folder} checkout -f .",
]


@pytest.mark.parametrize("command", REACHING_OUT)
def test_a_git_command_that_reaches_outside_the_workers_copy_is_held(cakes, command):
    mine = cakes / ".worktrees" / "mission-1-1"
    theirs = cakes / ".worktrees" / "mission-1-2"

    found = outside("terminal", {"command": command.format(folder=cakes, theirs=theirs)}, mine, cakes)

    assert found is not None, command


@pytest.mark.parametrize("command", [
    "git status", "git add -A", "git commit -m pricing", "git checkout -b mine", "git diff", "git log",
    "git -C site status", "git branch", "git branch -a", "git push origin HEAD", "git stash list", "git stash apply",
    "git tag", "git tag -l", "git tag --list 'v*'", "git -c user.name=Frank commit -m x", "git -c color.ui=never log",
])
def test_ordinary_git_work_in_its_own_copy_is_not_held(cakes, command):
    mine = cakes / ".worktrees" / "mission-1-1"

    assert outside("terminal", {"command": command}, mine, cakes) is None, command


def test_ordinary_git_work_in_the_folder_itself_is_held_as_before(cakes):
    assert outside("terminal", {"command": "git branch -f main HEAD"}, cakes, cakes) is None
    assert outside("terminal", {"command": "git worktree list"}, cakes, cakes) is None


# ── send back 1: a folder reached through a link (finding 2) ──


def junction(link, target) -> bool:
    import subprocess

    return subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=False).returncode == 0


@pytest.mark.skipif(os.name != "nt", reason="a junction is made with Windows' cmd /c mklink /J: only Windows has one")
def test_a_workspace_stored_through_a_junction_still_holds_its_workers(tmp_path):
    real = tmp_path / "real"
    for copy in ("mission-1-1", "mission-1-2"):
        (real / ".worktrees" / copy).mkdir(parents=True)
    linked = tmp_path / "linked"
    if not junction(linked, real):
        pytest.skip("no junction can be made here")
    mine = real / ".worktrees" / "mission-1-1"

    def held(path, base=mine):
        return folder.outside("write_file", {"path": str(path)}, base=str(base), resolve=whole(str(base)),
                              workspaces=[("Cakes", str(linked))])

    assert held(real / "prices.md") is not None
    assert held(linked / "prices.md") is not None
    assert held(real / ".worktrees" / "mission-1-2" / "a.txt") is not None
    assert held(mine / "a.txt") is None
    assert held(linked / ".worktrees" / "mission-1-1" / "a.txt") is None
    # Work that runs in the folder through its other spelling is held to it too.
    assert held(tmp_path / "elsewhere.txt", base=linked / ".worktrees" / "mission-1-1") is not None


# ── send back 1: a worker whose base cannot be found (finding 5) ──


@pytest.fixture
def worker_task(root, cakes, monkeypatch):
    """frank's Task 't_frank' is worker 1 of a team in "Cakes", in the copy mission-1-1."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard, "_task", lambda: "t_frank")
    store = BrainStore(root / "joybot")
    workspace = store.create_workspace("Cakes", folder=str(cakes))
    store.set_members(workspace.id, ["frank"])
    books = part("mission_books").MissionBooks(store)
    mission = books.open_team("Launch week", workspace.id, "teta", "boss-session")
    books.keep_team(mission.id, [("t_frank", "The pricing page", "frank", "mission-1-1")])
    store.close()
    return cakes / ".worktrees" / "mission-1-1"


@pytest.mark.parametrize("base", [None, "elsewhere"])
def test_a_workers_call_is_held_when_where_it_runs_is_not_its_copy(worker_task, cakes, monkeypatch, tmp_path, base):
    where = None if base is None else str(cakes)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: where)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(where or str(tmp_path)))

    answer = guard.before_tool(tool_name="write_file", args={"path": "prices.md", "content": "x"}, tool_call_id="t9", session_id="s1")

    assert answer is not None and answer["action"] == "block"


def test_a_worker_in_its_copy_still_works_freely_with_its_task_known(worker_task, monkeypatch):
    # A team starts only in a folder with a history: give "Cakes" one (016c, send back 2).
    part("history").ensure_history(str(worker_task.parent.parent))
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(worker_task))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(str(worker_task)))

    assert guard.before_tool(tool_name="write_file", args={"path": "prices.md", "content": "x"}, tool_call_id="t9", session_id="s1") is None


# ── send back 2: the rest of the reader (review 018's re-check, finding 1) ──


REACHING_OUT_TOO = [
    'git -C "~/Kigali Cakes" checkout -f .',
    'git -C "$HOME/Kigali Cakes" checkout -f .',
    'git -C "${HOME}/Kigali Cakes" checkout -f .',
    'git -C "%USERPROFILE%/Kigali Cakes" checkout -f .',
    'git -C "$env:USERPROFILE/Kigali Cakes" checkout -f .',
    'git --work-tree="$HOME/Kigali Cakes" checkout -f .',
    'git push "$HOME/Kigali Cakes" HEAD:main',
    'git -c alias.x="!git -C ../.. checkout -f ." x',
    "git -c core.worktree=../.. checkout -f .",
    "git -c core.hooksPath=../../hooks commit -m x",
    "git --config-env=core.worktree=WHERE checkout -f .",
    "git tag -f v1",
    "git tag v1",
    "git tag -d v1",
    "git stash",
    "git stash push -m x",
    "git stash pop",
    "git stash drop",
    "git stash clear",
    "git gc --prune=now",
    "git gc",
    "git prune",
    "git reflog expire --expire=now --all",
    "git fetch . HEAD:main",
    "git remote add mine ../..",
]


@pytest.mark.parametrize("command", REACHING_OUT_TOO)
def test_more_git_commands_that_reach_outside_the_workers_copy_are_held(cakes, command, monkeypatch):
    # The Owner's home holds the folder, as it usually does.
    monkeypatch.setenv("USERPROFILE", str(cakes.parent))
    monkeypatch.setenv("HOME", str(cakes.parent))
    mine = cakes / ".worktrees" / "mission-1-1"

    assert outside("terminal", {"command": command}, mine, cakes) is not None, command


# ── send back 2: an ordinary Session through a link (review 018's re-check, new problem 1) ──


@pytest.mark.skipif(os.name != "nt", reason="a junction is made with Windows' cmd /c mklink /J: only Windows has one")
def test_an_ordinary_session_working_through_a_link_in_its_folder_is_still_held(tmp_path):
    made = tmp_path / "Cakes"
    made.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    if not junction(made / "linkdir", elsewhere):
        pytest.skip("no junction can be made here")
    base = made / "linkdir"
    beside = tmp_path / "beside.txt"

    def held(tool_name, args):
        return folder.outside(tool_name, args, base=str(base), resolve=whole(str(base)), workspaces=[("Cakes", str(made))])

    assert held("write_file", {"path": str(beside)}) is not None
    assert held("terminal", {"command": f'echo x > "{beside}"'}) is not None
    assert held("write_file", {"path": str(made / "prices.md")}) is None


# ── send back 2: the store cannot be read (review 018's re-check, finding 6) ──


def test_a_tasks_call_is_held_when_the_store_cannot_tell_whether_it_is_a_worker(worker_task, monkeypatch):
    import sqlite3

    def locked(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(guard.teams, "worker_copy", locked)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(worker_task))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(str(worker_task)))

    answer = guard.before_tool(tool_name="write_file", args={"path": "../../prices.md", "content": "x"}, tool_call_id="t9", session_id="s1")

    assert answer is not None and answer["action"] == "block"
