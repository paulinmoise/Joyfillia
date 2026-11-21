"""The wall around a team's worker (016 send back 1, item 2; ledger, 21 November 2026).

Before and after each tool call of a worker, the Workspace folder's own state and each other copy's
state are noted; when anything outside the worker's own copy changed during the call, one card on
Approvals says so, with what and where. Nothing is undone by itself.

Against real git, on temporary folders.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies = part("history_copies")
wall = part("worker_wall")
guard = part("guard")
books_part = part("books")
BrainStore = part("store").BrainStore
MissionBooks = part("mission_books").MissionBooks


def git(folder, *args) -> str:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=30, check=True).stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("[user]\n\tname = Test\n\temail = test@example.com\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def cakes(tmp_path) -> Path:
    """A kept folder with two workers' copies."""
    made = tmp_path / "Kigali Cakes"
    made.mkdir()
    (made / "prices.md").write_text("Sponge 10\n", encoding="utf-8")
    (made / "notes.md").write_text("mine\n", encoding="utf-8")
    history.ensure_history(str(made))
    for name in ("mission-1-1", "mission-1-2"):
        copies.make_copy(str(made), name)
    return made


def mine(cakes: Path) -> Path:
    return cakes / ".worktrees" / "mission-1-1"


def theirs(cakes: Path) -> Path:
    return cakes / ".worktrees" / "mission-1-2"


def changed(cakes: Path, during) -> list[str]:
    before = wall.state(str(cakes), str(mine(cakes)))
    during()
    return wall.differences(before, wall.state(str(cakes), str(mine(cakes))))


def test_work_in_its_own_copy_changes_nothing_outside(cakes):
    def work():
        (mine(cakes) / "pricing.html").write_text("Prices\n", encoding="utf-8")
        git(mine(cakes), "add", "-A")
        git(mine(cakes), "commit", "-qm", "pricing")

    assert changed(cakes, work) == []


def test_a_program_writing_into_the_folder_is_seen(cakes):
    target = cakes / "x"
    found = changed(cakes, lambda: subprocess.run([sys.executable, "-c", f"open({str(target)!r}, 'w')"], check=True))

    assert any(str(target) in line for line in found), found


def test_a_file_already_changed_in_the_folder_and_changed_again_is_seen(cakes):
    (cakes / "notes.md").write_text("changed by the Owner\n", encoding="utf-8")

    found = changed(cakes, lambda: (cakes / "notes.md").write_text("changed again, longer\n", encoding="utf-8"))

    assert any("notes.md" in line for line in found), found


def test_a_change_in_another_workers_copy_is_seen(cakes):
    found = changed(cakes, lambda: (theirs(cakes) / "prices.md").write_text("Sponge 99\n", encoding="utf-8"))

    assert any(str(theirs(cakes)) in line and "prices.md" in line for line in found), found


def test_another_workers_copy_removed_is_seen(cakes):
    found = changed(cakes, lambda: shutil.rmtree(theirs(cakes)))

    assert any(str(theirs(cakes)) in line for line in found), found


def test_a_branch_moved_or_the_folders_history_moved_is_seen(cakes):
    def work():
        git(mine(cakes), "commit", "-q", "--allow-empty", "-m", "x")
        git(mine(cakes), "update-ref", "refs/heads/joyfillia/mission-1-2", "HEAD")

    found = changed(cakes, work)
    assert any("joyfillia/mission-1-2" in line for line in found), found

    found = changed(cakes, lambda: git(cakes, "commit", "-q", "--allow-empty", "-m", "y"))
    assert found, found


# ── the guard: one card, nothing undone ──────────────────────────────────────


@pytest.fixture
def worker(root, cakes, monkeypatch):
    """frank's Task 't_frank' is worker 1 of a team in "Cakes", working in mission-1-1."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard, "_task", lambda: "t_frank")
    store = BrainStore(root / "joybot")
    workspace = store.create_workspace("Cakes", folder=str(cakes))
    store.set_members(workspace.id, ["frank"])
    kept = MissionBooks(store)
    mission = kept.open_team("Launch week", workspace.id, "teta", "boss-session")
    kept.keep_team(mission.id, [("t_frank", "The pricing page", "frank", "mission-1-1")])
    store.close()
    base = str(mine(cakes))
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: lambda path: os.path.join(base, path))
    return root


def waiting(root) -> list:
    store = BrainStore(root / "joybot")
    try:
        return books_part.Books(store).requests(waiting=True, limit=100)
    finally:
        store.close()


def call(during, tool="terminal", command="python make.py"):
    assert guard.before_tool(tool_name=tool, args={"command": command}, tool_call_id="c1", session_id="s1") is None
    during()
    guard.after_tool(tool_name=tool, args={"command": command}, tool_call_id="c1", session_id="s1", result="ok")


def test_a_worker_call_that_changed_the_folder_raises_one_card_and_undoes_nothing(worker, cakes):
    target = cakes / "x"

    call(lambda: target.write_text("planted\n", encoding="utf-8"))

    cards = [request for request in waiting(worker) if wall.HEADLINE in request.summary or wall.HEADLINE in request.detail.get("body", "")]
    assert len(cards) == 1, waiting(worker)
    assert str(target) in cards[0].detail["body"]
    assert target.read_text(encoding="utf-8") == "planted\n"


def test_a_worker_call_inside_its_copy_raises_no_card(worker, cakes):
    call(lambda: (mine(cakes) / "pricing.html").write_text("Prices\n", encoding="utf-8"))

    assert [request for request in waiting(worker) if wall.HEADLINE in request.detail.get("body", "")] == []


def test_the_wall_card_is_answered_like_a_history_card_and_only_closes(worker, cakes):
    call(lambda: (cakes / "x").write_text("planted\n", encoding="utf-8"))
    [card] = [request for request in waiting(worker) if wall.HEADLINE in request.detail.get("body", "")]

    store = BrainStore(worker / "joybot")
    try:
        answer = part("history_watch").answer(books_part.Books(store), card.id, "remove")
    finally:
        store.close()

    assert answer["answered"] == "remove"
    assert (cakes / "x").exists()
    assert [request for request in waiting(worker) if request.id == card.id] == []
