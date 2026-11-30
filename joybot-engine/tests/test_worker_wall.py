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


# ── send back 2: the wall blames no one it cannot know (ledger, 21 November 2026, the second ruling) ──


@pytest.fixture
def books(root):
    store = BrainStore(root / "joybot")
    yield books_part.Books(store)
    store.close()


def after(books, key, worker="Frank"):
    return wall.after_call(books, key, worker=worker, agent=worker.lower(), tool="terminal", unwatched=True, redact=str)


def walls(books) -> list:
    return [request for request in books.requests(waiting=True, limit=100) if request.id in wall.cards(books)]


def test_two_workers_writing_in_their_own_copies_at_the_same_time_raise_no_card(books, cakes):
    wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    wall.before_call(books, "b", str(cakes), str(theirs(cakes)))
    (mine(cakes) / "pricing.html").write_text("Prices\n", encoding="utf-8")
    (theirs(cakes) / "faq.html").write_text("Questions\n", encoding="utf-8")

    assert after(books, "a") is None
    assert after(books, "b", worker="Teta") is None
    assert walls(books) == []


def test_a_siblings_whole_call_inside_a_workers_call_is_not_blamed_on_it(books, cakes):
    wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    wall.before_call(books, "b", str(cakes), str(theirs(cakes)))
    (theirs(cakes) / "faq.html").write_text("Questions\n", encoding="utf-8")
    assert after(books, "b", worker="Teta") is None

    assert after(books, "a") is None


def test_a_change_in_an_idle_siblings_copy_still_counts(books, cakes):
    wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    (theirs(cakes) / "prices.md").write_text("Sponge 99\n", encoding="utf-8")

    assert after(books, "a") is not None


def test_the_owners_edit_in_the_folder_raises_one_card_without_blame_and_later_changes_join_it(books, cakes):
    wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    (cakes / "notes.md").write_text("changed by the Owner\n", encoding="utf-8")
    first = after(books, "a")
    [card] = walls(books)
    assert card.summary.startswith("Something changed outside Frank's copy while it worked")

    wall.before_call(books, "a2", str(cakes), str(theirs(cakes)))
    (cakes / "later.md").write_text("later\n", encoding="utf-8")
    second = after(books, "a2", worker="Teta")

    assert first is not None and second == first
    [card] = walls(books)
    assert card.summary.startswith("Something changed outside the workers' copies while they worked")
    body = card.detail["body"]
    assert "notes.md" in body and "later.md" in body and "Teta" in body
    assert "If it was you or another Agent, nothing needs doing." in body
    assert "A worker changed" not in body


def test_after_the_card_is_answered_a_new_change_opens_a_new_card(books, cakes):
    wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    (cakes / "x").write_text("planted\n", encoding="utf-8")
    first = after(books, "a")
    part("history_watch").answer(books, first, "keep")

    wall.before_call(books, "a2", str(cakes), str(mine(cakes)))
    (cakes / "y").write_text("planted\n", encoding="utf-8")

    assert after(books, "a2") not in (None, first)


def test_a_look_that_takes_too_long_says_the_wall_could_not_watch_that_call(books, cakes, monkeypatch):
    monkeypatch.setattr(wall, "LOOK_MOST", 0)

    wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    number = after(books, "a")

    assert number is not None
    [card] = walls(books)
    assert "could not watch" in card.detail["body"] and "Frank" in card.detail["body"]


def test_a_worker_call_refused_before_it_ran_is_not_left_counted_as_running(worker, cakes):
    answer = guard.before_tool(tool_name="write_file", args={"path": str(cakes / "prices.md"), "content": "x"},
                               tool_call_id="c2", session_id="s1")

    assert answer is not None and answer["action"] == "block"
    store = BrainStore(worker / "joybot")
    try:
        assert wall._with_prefix(books_part.Books(store), "wall_running:") == []
    finally:
        store.close()


def test_the_list_on_approvals_marks_a_card_of_the_wall_so_it_is_not_shown_as_a_history_card(worker, cakes, monkeypatch):
    from test_mission_api import load_api, serve

    monkeypatch.setenv("HERMES_HOME", str(worker))
    call(lambda: (cakes / "x").write_text("planted\n", encoding="utf-8"))

    with serve(load_api("wall_api_under_test")) as client:
        waiting = client.get("/approvals", params={"today_from": "2000-01-01T00:00:00Z"}).json()["waiting"]

    [card] = [request for request in waiting if request.get("wall")]
    assert card["hold"] is True  # still answered through the history check's door, where an answer only closes it
    assert card["summary"].startswith("Something changed outside Frank's copy while it worked")


def test_a_card_left_open_tells_of_its_first_calls_and_counts_the_rest(books, cakes, monkeypatch):
    monkeypatch.setattr(wall, "MOST_CALLS", 1)
    for number in range(3):
        wall.before_call(books, f"a{number}", str(cakes), str(mine(cakes)))
        (cakes / f"x{number}").write_text("planted\n", encoding="utf-8")
        after(books, f"a{number}")

    [card] = walls(books)
    assert "x0" in card.detail["body"] and "x2" not in card.detail["body"]
    assert "And 2 more calls." in card.detail["body"]


# ── a look that cannot finish holds the call (brief 016c) ──────────────────


def test_a_worker_call_whose_wall_cannot_look_is_held_and_a_card_says_so(worker, cakes, monkeypatch):
    monkeypatch.setattr(wall, "LOOK_MOST", 0)

    answer = guard.before_tool(tool_name="terminal", args={"command": "python make.py"}, tool_call_id="c1", session_id="s1")

    assert answer == {"action": "block", "message": guard.COULD_NOT_CHECK}
    [card] = [request for request in waiting(worker) if wall.HEADLINE in request.summary or "wall" in request.detail.get("body", "")]
    assert "held" in card.detail["body"] and "Frank" in card.detail["body"]
    store = BrainStore(worker / "joybot")
    try:
        assert wall._with_prefix(books_part.Books(store), "wall_running:") == []
    finally:
        store.close()


def test_the_walls_look_ends_within_its_limit_even_when_ending_a_stuck_git_is_slow(cakes, monkeypatch, tmp_path):
    import time

    stuck = tmp_path / "stuck_git.py"
    stuck.write_text("import time\ntime.sleep(15)\n", encoding="utf-8")  # past the look's 3 s, and gone soon after
    if os.name == "nt":
        launcher = tmp_path / "stuckgit.cmd"
        launcher.write_text(f'@"{sys.executable}" "{stuck}" %*\r\n', encoding="utf-8")
    else:
        launcher = tmp_path / "stuckgit"
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{stuck}" "$@"\n', encoding="utf-8")
        launcher.chmod(0o755)
    real_run = subprocess.run

    def ending_is_slow(command, *args, **kwargs):
        if "taskkill" in str(command[0]).lower():
            time.sleep(kwargs.get("timeout") or 1)
            raise subprocess.TimeoutExpired(command, kwargs.get("timeout") or 1)
        return real_run(command, *args, **kwargs)

    look_most = wall.LOOK_MOST
    monkeypatch.setattr(subprocess, "run", ending_is_slow)
    monkeypatch.setattr(history, "_PROGRAM", str(launcher))
    monkeypatch.setattr(wall, "LOOK_MOST", 1.0)

    started = time.monotonic()
    with pytest.raises((ValueError, wall._TooSlow)):
        wall.state(str(cakes), str(mine(cakes)))

    assert time.monotonic() - started < 1.0 + 2 * wall.ENDING + 3
    assert look_most + 2 * wall.ENDING <= 12, "the wall keeps well inside the engine's 30 seconds"


def test_a_worker_call_is_held_when_the_walls_git_fails(worker, cakes):
    """Review 018 of 016c, should fix: a broken index in the real folder makes git fail. The wall would be
    blind, so the call is held and the card says so (016c, send back 1)."""
    (cakes / ".git" / "index").write_bytes(b"this is not an index")

    answer = guard.before_tool(tool_name="write_file", args={"path": "pricing.html", "content": "x"}, tool_call_id="c1", session_id="s1")

    assert answer == {"action": "block", "message": guard.COULD_NOT_CHECK}
    [card] = [request for request in waiting(worker) if wall.HEADLINE in request.summary or "wall" in request.detail.get("body", "")]
    assert "held" in card.detail["body"]


def test_a_git_that_fails_is_a_look_that_could_not_be_made(cakes):
    (cakes / ".git" / "index").write_bytes(b"this is not an index")

    with pytest.raises(ValueError):
        wall.state(str(cakes), str(mine(cakes)))


def test_a_worker_call_after_one_that_took_the_history_away_is_held(worker, cakes):
    """Review 018's re-check 2 of 016c: one call moves the folder's `.git` away; every later call must be
    held, not run unwatched (016c, send back 2)."""
    call(lambda: os.rename(cakes / ".git", cakes / ".git-away"))

    answer = guard.before_tool(tool_name="write_file", args={"path": "pricing.html", "content": "x"}, tool_call_id="c2", session_id="s1")

    assert answer == {"action": "block", "message": guard.COULD_NOT_CHECK}


def test_a_folder_with_no_history_of_its_own_is_a_look_that_could_not_be_made(cakes):
    os.rename(cakes / ".git", cakes / ".git-away")

    with pytest.raises(ValueError):
        wall.state(str(cakes), str(mine(cakes)))


# ── brief 279, S5: the wall's own git judges the folder's settings ───────────────────────────────────────────────


def plant_filter(cakes: Path, tmp_path: Path) -> Path:
    """A clean filter in the folder's own settings, named for every file, and a file git must read again: the
    filter would run at the engine's level on the wall's status (brief 279, finding 7). What it would write."""
    ran = tmp_path / "the filter ran"
    git(cakes, "config", "filter.planted.clean", f'touch "{ran.as_posix()}"; cat')
    (cakes / ".gitattributes").write_text("* filter=planted\n", encoding="utf-8")
    os.utime(cakes / "prices.md", (1, 1))
    return ran


def test_a_folder_whose_settings_could_start_a_program_is_never_looked_at_and_the_call_is_held(worker, cakes, tmp_path):
    ran = plant_filter(cakes, tmp_path)

    answer = guard.before_tool(tool_name="terminal", args={"command": "python make.py"}, tool_call_id="c1", session_id="s1")

    assert answer == {"action": "block", "message": guard.COULD_NOT_CHECK}
    [card] = [request for request in waiting(worker) if wall.HEADLINE in request.summary or "wall" in request.detail.get("body", "")]
    assert "The wall could not look before one of Frank's calls, so that call was held and did not run." in card.detail["body"]
    assert not ran.exists()


def test_a_setting_planted_during_a_call_is_told_as_git_could_not_read_the_folder(books, cakes, tmp_path):
    assert wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    ran = plant_filter(cakes, tmp_path)

    assert after(books, "a") is not None

    [card] = walls(books)
    assert "The wall could not watch one of Frank's calls: git could not read the folder or a copy." in card.detail["body"]
    assert not ran.exists()


def test_a_folder_with_husky_hooks_keeps_the_wall(books, cakes):
    """The wall judges by the hidden save's rule: hooks are switched off on its git, so they refuse nothing."""
    git(cakes, "config", "core.hooksPath", ".husky")

    assert wall.before_call(books, "a", str(cakes), str(mine(cakes)))
    assert after(books, "a") is None
