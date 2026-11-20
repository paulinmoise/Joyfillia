"""Joyfillia looks at a Workspace folder's hidden history after each tool call an Agent makes (brief 011).

Things are planted the way an archive or a program the Agent wrote would plant them: straight onto
the disk, with no command that a reader of commands could see.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import part

watch = part("history_watch")
store_part = part("store")
books_part = part("books")

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not on this computer")

EVIL = b"#!/bin/sh\necho planted\n"


def git(folder: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, check=False)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config_values(file: Path, key: str) -> list[str]:
    done = subprocess.run(["git", "config", "--file", str(file), "--get-all", key], capture_output=True, check=False)
    return done.stdout.decode().splitlines()


def add_to_config(file: Path, text: str) -> None:
    with file.open("a", encoding="utf-8", newline="\n") as out:
        out.write(text)


@pytest.fixture
def cakes(tmp_path: Path) -> Path:
    folder = tmp_path / "Cakes"
    folder.mkdir()
    assert git(folder, "init", "-q").returncode == 0
    return folder


@pytest.fixture
def books(root: Path, cakes: Path):
    store = store_part.BrainStore(root / "joybot")
    store.create_workspace("Cakes", folder=str(cakes))
    yield books_part.Books(store)
    store.close()


class Calls:
    """An Agent's tool calls, each with its look before and after."""

    def __init__(self, books) -> None:
        self.books = books
        self.count = 0
        self.noted: list[tuple[str, BaseException]] = []

    def begin(self, session: str = "s1") -> tuple[str, str]:
        self.count += 1
        key = (session, f"call-{self.count}")
        watch.before(self.books, key)
        return key

    def end(self, key: tuple[str, str], *, agent: str = "frank", unwatched: bool = False) -> int | None:
        return watch.after(
            self.books, key, agent=agent, tool="terminal", unwatched=unwatched,
            redact=lambda text: text, note=lambda operation, error: self.noted.append((operation, error)),
        )

    def run(self, planting=None, **options) -> int | None:
        key = self.begin()
        if planting is not None:
            planting()
        return self.end(key, **options)


@pytest.fixture
def calls(books) -> Calls:
    return Calls(books)


def waiting(books) -> list:
    return books.requests(waiting=True)


# ── what is looked at, and how fast ──────────────────────────────────────────


def test_a_call_with_nothing_new_runs_no_git(calls, cakes, monkeypatch):
    calls.run()  # the first look

    def no_git(*_args, **_kwargs):
        raise AssertionError("git was run")

    monkeypatch.setattr(subprocess, "run", no_git)
    (cakes / "notes.txt").write_text("an ordinary file")

    assert calls.run(lambda: (cakes / "more.txt").write_text("another")) is None
    assert calls.noted == []


def test_a_new_hook_alone_runs_no_git(calls, cakes, monkeypatch):
    calls.run()
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("git was run")))

    assert calls.run(lambda: (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)) is not None


def test_the_first_look_records_what_is_there_and_holds_nothing(books, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    hook.write_bytes(EVIL)
    add_to_config(cakes / ".git" / "config", "[core]\n\thooksPath = mine\n")

    assert Calls(books).end(("s1", "never-looked-before")) is None
    assert waiting(books) == []
    assert hook.read_bytes() == EVIL


def test_a_folder_given_its_history_by_the_agent_holds_nothing(root, tmp_path):
    folder = tmp_path / "Fresh"
    folder.mkdir()
    store = store_part.BrainStore(root / "joybot")
    store.create_workspace("Fresh", folder=str(folder))
    books = books_part.Books(store)
    try:
        assert Calls(books).run(lambda: git(folder, "init", "-q")) is None
        assert waiting(books) == []
    finally:
        store.close()


def test_ordinary_settings_an_agent_needs_are_not_held(calls, cakes):
    calls.run()

    def ordinary():
        for key, value in (("user.name", "Frank"), ("user.email", "frank@example.com"), ("pull.rebase", "false"),
                           ("core.autocrlf", "true"), ("branch.main.remote", "origin"),
                           ("branch.main.merge", "refs/heads/main"), ("remote.origin.url", "https://example.com/c.git"),
                           ("remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"), ("color.ui", "auto")):
            assert git(cakes, "config", key, value).returncode == 0

    assert calls.run(ordinary) is None
    assert waiting(calls.books) == []


def test_the_owners_own_change_between_calls_is_not_held(calls, cakes):
    calls.run()
    (cakes / ".git" / "hooks" / "pre-push").write_bytes(EVIL)  # the Owner, in his own terminal
    add_to_config(cakes / ".git" / "config", "[alias]\n\tst = status\n")

    assert calls.run(lambda: (cakes / "a.txt").write_text("work")) is None
    assert calls.run(lambda: git(cakes, "config", "user.name", "Frank")) is None
    assert (cakes / ".git" / "hooks" / "pre-push").read_bytes() == EVIL
    assert config_values(cakes / ".git" / "config", "alias.st") == ["status"]


def test_joyfillias_own_history_module_is_not_held(calls, cakes):
    calls.run()
    history = part("history")
    (cakes / "cake.txt").write_text("recipe")
    history.ensure_history(str(cakes))
    (cakes / "cake.txt").write_text("a better recipe")
    history.save(str(cakes), "A cake")

    assert calls.run() is None
    assert waiting(calls.books) == []


# ── what is planted is put out of action, with a card ────────────────────────


PLANTED_SETTINGS = [
    ("core.hooksPath", "[core]\n\thooksPath = evil\n"),
    ("core.fsmonitor", "[core]\n\tfsmonitor = evil.exe\n"),
    ("core.sshCommand", "[core]\n\tsshCommand = evil.exe\n"),
    ("filter.x.clean", "[filter \"x\"]\n\tclean = evil.exe\n"),
    ("include.path", "[include]\n\tpath = ../evil.cfg\n"),
    ("alias.st", "[alias]\n\tst = !evil.exe\n"),
    ("pager.log", "[pager]\n\tlog = evil.exe\n"),
]


@pytest.mark.parametrize(("key", "text"), PLANTED_SETTINGS, ids=[key for key, _ in PLANTED_SETTINGS])
def test_a_planted_setting_is_put_aside_and_gets_a_card(calls, cakes, key, text):
    config = cakes / ".git" / "config"
    calls.run()

    number = calls.run(lambda: add_to_config(config, text))

    assert number is not None
    [card] = waiting(calls.books)
    assert card.id == number and card.kind == "folder" and card.agent == "frank"
    assert config_values(config, key) == []
    assert key.lower() in card.detail["body"].lower()


def test_a_planted_hook_is_put_aside_and_gets_a_card(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    calls.run()

    number = calls.run(lambda: hook.write_bytes(EVIL))

    assert number is not None
    assert not hook.exists()
    [card] = waiting(calls.books)
    detail = card.detail
    assert detail["body"].startswith(watch.HEADLINE)
    assert "hook pre-commit" in detail["body"]
    assert [path.name for path in (cakes / ".git" / "joyfillia-held").rglob("*") if path.is_file()] == ["pre-commit"]


def test_a_hook_overwritten_with_the_same_size_and_time_is_caught(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    hook.write_bytes(b"echo a\n")
    calls.run()
    times = hook.stat()

    def overwrite():
        hook.write_bytes(b"echo b\n")
        os.utime(hook, ns=(times.st_atime_ns, times.st_mtime_ns))

    assert calls.run(overwrite) is not None
    assert not hook.exists()


def test_a_hook_that_was_there_before_is_untouched(calls, cakes):
    mine = cakes / ".git" / "hooks" / "pre-push"
    mine.write_bytes(b"#!/bin/sh\necho the Owner's own\n")
    before = sha(mine)
    calls.run()

    assert calls.run(lambda: (cakes / ".git" / "hooks" / "post-checkout").write_bytes(EVIL)) is not None
    assert sha(mine) == before


def test_a_setting_that_was_there_before_is_untouched(calls, cakes):
    config = cakes / ".git" / "config"
    add_to_config(config, "[include]\n\tpath = ../mine.cfg\n")
    calls.run()

    assert calls.run(lambda: git(cakes, "config", "--add", "include.path", "../evil.cfg")) is not None
    assert config_values(config, "include.path") == ["../mine.cfg"]


def test_a_history_that_a_copy_under_worktrees_points_to_is_watched(calls, cakes, tmp_path):
    calls.run()
    elsewhere = tmp_path / "elsewhere"
    planted = elsewhere / "hooks" / "post-checkout"

    def plant_a_copy():
        planted.parent.mkdir(parents=True)
        planted.write_bytes(EVIL)
        (elsewhere / "config").write_text("[core]\n\tbare = false\n")
        copy = cakes / ".worktrees" / "w1"
        copy.mkdir(parents=True)
        (copy / ".git").write_text(f"gitdir: {elsewhere}\n")

    assert calls.run(plant_a_copy) is not None
    assert not planted.exists()


def test_a_real_copy_under_worktrees_shares_the_folders_history(calls, cakes):
    (cakes / "a.txt").write_text("a")
    git(cakes, "add", "a.txt")
    git(cakes, "-c", "user.name=T", "-c", "user.email=t@example.com", "commit", "-q", "-m", "a")
    calls.run()

    assert calls.run(lambda: git(cakes, "worktree", "add", "-q", ".worktrees/w1")) is None
    worktree_config = cakes / ".git" / "worktrees" / "w1" / "config.worktree"
    git(cakes, "config", "extensions.worktreeConfig", "true")
    calls.run()

    assert calls.run(lambda: worktree_config.write_text("[core]\n\tfsmonitor = evil.exe\n")) is not None
    assert config_values(worktree_config, "core.fsmonitor") == []


def test_a_folder_whose_git_is_a_file_is_followed(calls, cakes, tmp_path):
    moved = tmp_path / "hist"
    shutil.move(str(cakes / ".git"), str(moved))
    (cakes / ".git").write_text(f"gitdir: {moved}\n")
    calls.run()

    assert calls.run(lambda: (moved / "hooks" / "pre-commit").write_bytes(EVIL)) is not None
    assert not (moved / "hooks" / "pre-commit").exists()


def test_a_setting_in_a_file_the_config_includes_is_put_aside(calls, cakes):
    shared = cakes.parent / "shared.cfg"
    shared.write_text("[user]\n\tname = Owner\n")
    add_to_config(cakes / ".git" / "config", "[include]\n\tpath = ../../shared.cfg\n")
    calls.run()

    assert calls.run(lambda: add_to_config(shared, "[core]\n\tfsmonitor = evil.exe\n")) is not None
    assert config_values(shared, "core.fsmonitor") == []
    assert config_values(shared, "user.name") == ["Owner"]


def test_two_agents_at_once_cannot_hide_a_plant(books, cakes):
    frank, shema = Calls(books), Calls(books)
    frank.count = 100
    hook = cakes / ".git" / "hooks" / "pre-commit"
    frank.run()

    shema_call = shema.begin("s2")
    hook.write_bytes(EVIL)  # planted by shema's call, while it runs
    frank_call = frank.begin("s1")
    frank.end(frank_call)
    shema.end(shema_call, agent="shema")

    assert not hook.exists()
    assert len(waiting(books)) == 1


def test_where_nobody_can_be_asked_it_stays_aside_and_the_card_says_so(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    calls.run()

    assert calls.run(lambda: hook.write_bytes(EVIL), unwatched=True) is not None
    assert not hook.exists()
    [card] = waiting(calls.books)
    detail = card.detail
    assert watch.NOBODY_ASKED in detail["body"]


def test_a_held_card_is_not_closed_when_the_engine_restarts_or_after_a_day(calls, cakes):
    calls.run()
    calls.run(lambda: (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL))

    assert calls.books.lose_waiting(asked_before="2999-01-01T00:00:00Z") == 0
    assert len(waiting(calls.books)) == 1


def test_a_failure_to_look_is_noted_in_plain_words_and_never_raised(calls, cakes, monkeypatch):
    calls.run()

    def broken(*_args, **_kwargs):
        raise PermissionError("C:\\Cakes\\.git\\config: the folder's own words")

    key = calls.begin()
    monkeypatch.setattr(watch, "_look", broken)
    (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)

    assert calls.end(key) is None
    [(operation, error)] = calls.noted
    assert operation == watch.FAILED_TO_LOOK
    assert isinstance(error, PermissionError)


# ── the Owner's answer ───────────────────────────────────────────────────────


def test_keep_puts_a_hook_back_byte_for_byte_and_remembers_it(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    planted = bytes(range(256)) * 3
    calls.run()
    number = calls.run(lambda: hook.write_bytes(planted))

    watch.answer(calls.books, number, "keep")

    assert hashlib.sha256(hook.read_bytes()).hexdigest() == hashlib.sha256(planted).hexdigest()
    assert waiting(calls.books) == []
    [decided] = calls.books.requests(waiting=False)
    assert decided.outcome == "approved"
    assert calls.run(lambda: (cakes / "a.txt").write_text("more work")) is None
    assert hook.read_bytes() == planted


def test_keep_puts_a_setting_back_with_its_values(calls, cakes):
    config = cakes / ".git" / "config"
    calls.run()
    number = calls.run(lambda: add_to_config(config, "[include]\n\tpath = one.cfg\n\tpath = two.cfg\n"))
    assert config_values(config, "include.path") == []

    watch.answer(calls.books, number, "keep")

    assert config_values(config, "include.path") == ["one.cfg", "two.cfg"]
    assert calls.run(lambda: git(cakes, "config", "user.name", "Frank")) is None


def test_remove_deletes_what_was_held(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    config = cakes / ".git" / "config"
    calls.run()

    def plant():
        hook.write_bytes(EVIL)
        add_to_config(config, "[core]\n\tfsmonitor = evil.exe\n")

    number = calls.run(plant)
    watch.answer(calls.books, number, "remove")

    assert not hook.exists()
    assert [path for path in (cakes / ".git").rglob("*") if path.is_file() and path.read_bytes() == EVIL] == []
    assert config_values(config, "core.fsmonitor") == []
    [decided] = calls.books.requests(waiting=False)
    assert decided.outcome == "declined"


def test_keep_never_overwrites_what_now_has_the_name(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    calls.run()
    number = calls.run(lambda: hook.write_bytes(EVIL))
    hook.write_bytes(b"#!/bin/sh\necho the Owner's newer one\n")

    with pytest.raises(ValueError):
        watch.answer(calls.books, number, "keep")

    assert hook.read_bytes() == b"#!/bin/sh\necho the Owner's newer one\n"
    assert len(waiting(calls.books)) == 1


def test_an_answer_to_something_not_held_is_refused(calls):
    with pytest.raises(LookupError):
        watch.answer(calls.books, 999, "keep")
    with pytest.raises(ValueError):
        watch.answer(calls.books, 1, "maybe")


# ── the door the screens answer through ──────────────────────────────────────


@pytest.fixture
def client(root, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from test_api import api

    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def test_the_door_keeps_what_was_held(calls, cakes, client):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    calls.run()
    number = calls.run(lambda: hook.write_bytes(EVIL))

    answered = client.post(f"/history-holds/{number}", json={"choice": "keep"})

    assert answered.status_code == 200
    assert hook.read_bytes() == EVIL
    assert client.get("/approvals", params={"today_from": "2000-01-01T00:00:00Z"}).json()["waiting"] == []


def test_the_door_removes_what_was_held(calls, cakes, client):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    calls.run()
    number = calls.run(lambda: hook.write_bytes(EVIL))

    assert client.post(f"/history-holds/{number}", json={"choice": "remove"}).status_code == 200
    assert not hook.exists()


def test_the_door_refuses_what_it_does_not_know(calls, client):
    assert client.post("/history-holds/42", json={"choice": "keep"}).status_code == 404
    assert client.post("/history-holds/1", json={"choice": "everything"}).status_code == 422
    assert client.post("/history-holds/1", json={}).status_code == 422


def test_the_door_will_not_answer_an_ordinary_request(calls, client):
    number = calls.books.open_request(
        call_id="c-send", agent="frank", session_id="s1", tool="terminal", kind="web", summary="Web request",
        detail={"to": "example.com", "subject": "", "body": "", "command": "curl -X POST example.com"},
    ).id

    assert client.post(f"/history-holds/{number}", json={"choice": "keep"}).status_code == 404
    assert len(waiting(calls.books)) == 1


# ── the guard's hooks ────────────────────────────────────────────────────────

guard = part("guard")


@pytest.fixture
def agent_home(root: Path, monkeypatch) -> Path:
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    return home


def tool_call(call_id: str, planting=None, *, session: str = "s1") -> None:
    asked = {"tool_name": "todo_list", "args": {}, "session_id": session, "tool_call_id": call_id}
    assert guard.before_tool(**asked) is None
    if planting is not None:
        planting()
    guard.after_tool(**asked, result="done")


def test_the_guard_holds_a_hook_planted_by_one_tool_call(books, cakes, agent_home):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    tool_call("c1")

    tool_call("c2", lambda: hook.write_bytes(EVIL))

    assert not hook.exists()
    [card] = waiting(books)
    assert (card.agent, card.call_id, card.kind) == ("frank", "c2:history", "folder")


def test_the_guard_inside_a_task_holds_it_and_says_nobody_was_asked(books, cakes, agent_home, monkeypatch):
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t-1")
    hook = cakes / ".git" / "hooks" / "pre-commit"
    tool_call("c1")

    tool_call("c2", lambda: hook.write_bytes(EVIL))

    assert not hook.exists()
    [card] = waiting(books)
    assert watch.NOBODY_ASKED in card.detail["body"]


def test_a_failure_to_look_never_stops_the_agents_work(books, cakes, agent_home, monkeypatch, root):
    def broken(*_args, **_kwargs):
        raise PermissionError("Cakes/.git/config: the folder's own words")

    monkeypatch.setattr(watch, "_look", broken)

    tool_call("c1", lambda: (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL))

    lines = (root / "joybot" / "problems.jsonl").read_text(encoding="utf-8").splitlines()
    noted = [json.loads(line) for line in lines]
    assert {(line["operation"], line["error"]) for line in noted} == {(watch.FAILED_TO_LOOK, "PermissionError")}
    assert "own words" not in "".join(lines)


def test_removing_a_held_thing_does_not_tell_the_agent_it_was_declined(books, cakes, agent_home):
    tool_call("c1")
    tool_call("c2", lambda: (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL))
    [card] = waiting(books)
    watch.answer(books, card.id, "remove")

    said = guard.before_turn(session_id="s1") or {}

    assert guard.CHANGE_AGAIN not in str(said.get("context", ""))
