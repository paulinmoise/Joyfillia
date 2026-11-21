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

    def _options(self, agent: str, unwatched: bool) -> dict:
        return {
            "agent": agent, "tool": "terminal", "unwatched": unwatched, "redact": lambda text: text,
            "note": lambda operation, error: self.noted.append((operation, error)),
        }

    def begin(self, session: str = "s1", *, agent: str = "frank", unwatched: bool = False) -> list[int]:
        """The look just before a call. Returns the numbers of the cards it raised."""
        self.count += 1
        self.started = watch.before(self.books, **self._options(agent, unwatched))
        return self.started

    def end(self, _key=None, *, agent: str = "frank", unwatched: bool = False, writes: bool = True) -> int | None:
        """The look just after a call. Returns the number of the card it raised, or None."""
        found = watch.after(self.books, writes=writes, **self._options(agent, unwatched))
        return found[0] if found else None

    def run(self, planting=None, **options) -> int | None:
        started = self.begin(**options)
        if planting is not None:
            planting()
        ended = self.end(**options)
        return ended if ended is not None else (started[0] if started else None)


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
                           ("core.autocrlf", "true"), ("branch.main.merge", "refs/heads/main"),
                           ("branch.main.rebase", "true"), ("remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"),
                           ("remote.origin.promisor", "true"), ("remote.origin.partialclonefilter", "blob:none"),
                           ("core.sparseCheckout", "true"), ("core.sparseCheckoutCone", "true"),
                           ("core.untrackedCache", "true"), ("maintenance.auto", "false"),
                           ("maintenance.strategy", "incremental"), ("submodule.lib.url", "https://example.com/l.git"),
                           ("submodule.lib.active", "true"), ("color.ui", "auto")):
            assert git(cakes, "config", key, value).returncode == 0

    assert calls.run(ordinary) is None
    assert waiting(calls.books) == []


HELD_REMOTES = [
    ("remote.origin.url", "../evil.git"), ("remote.origin.pushurl", "../evil.git"), ("branch.main.remote", "../evil.git"),
    ("branch.main.pushremote", "../evil.git"), ("submodule.lib.update", "!evil.exe"), ("maintenance.gc.command", "evil.exe"),
]


@pytest.mark.parametrize(("key", "value"), HELD_REMOTES, ids=[key for key, _ in HELD_REMOTES])
def test_where_a_push_goes_and_other_code_running_keys_are_held(calls, cakes, key, value):
    calls.run()

    assert calls.run(lambda: git(cakes, "config", key, value)) is not None
    assert config_values(cakes / ".git" / "config", key) == []


def test_a_change_between_calls_is_held_at_the_next_look_and_names_the_last_agent(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-push"
    calls.run(agent="shema")
    hook.write_bytes(EVIL)  # a write delayed past the end of shema's call

    number = calls.run(lambda: (cakes / "a.txt").write_text("work"), agent="frank")

    assert number is not None
    assert not hook.exists()
    [card] = waiting(calls.books)
    assert card.agent == "shema"
    assert card.detail["body"].startswith("Something appeared")


def test_with_no_agent_before_the_card_is_from_the_chief_of_staff(books, cakes):
    Calls(books).end(agent="")  # the first look, from no Agent's work
    (cakes / ".git" / "hooks" / "pre-push").write_bytes(EVIL)

    [number] = watch.before(books, agent="frank", tool="terminal", unwatched=False, redact=str, note=lambda *_: None)

    [card] = waiting(books)
    assert card.id == number and card.agent == watch.CHIEF_OF_STAFF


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


def test_a_history_that_a_copy_under_worktrees_points_to_is_watched(calls, cakes):
    calls.run()
    elsewhere = cakes / "elsewhere"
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


def test_a_folder_whose_git_is_a_file_is_followed(calls, cakes):
    moved = cakes / ".hist"
    shutil.move(str(cakes / ".git"), str(moved))
    (cakes / ".git").write_text(f"gitdir: {moved}\n")
    calls.run()

    assert calls.run(lambda: (moved / "hooks" / "pre-commit").write_bytes(EVIL)) is not None
    assert not (moved / "hooks" / "pre-commit").exists()


def test_a_setting_in_a_file_the_config_includes_is_put_aside(calls, cakes):
    shared = cakes / "shared.cfg"
    shared.write_text("[user]\n\tname = Owner\n")
    add_to_config(cakes / ".git" / "config", "[include]\n\tpath = ../shared.cfg\n")
    calls.run()

    assert calls.run(lambda: add_to_config(shared, "[core]\n\tfsmonitor = evil.exe\n")) is not None
    assert config_values(shared, "core.fsmonitor") == []
    assert config_values(shared, "user.name") == ["Owner"]


def test_a_setting_in_an_included_file_outside_the_folder_is_carded_and_never_changed(calls, cakes):
    shared = cakes.parent / "shared.cfg"
    shared.write_text("[user]\n\tname = Owner\n")
    add_to_config(cakes / ".git" / "config", "[include]\n\tpath = ../../shared.cfg\n")
    calls.run()

    assert calls.run(lambda: add_to_config(shared, "[core]\n\tfsmonitor = evil.exe\n")) is not None
    assert config_values(shared, "core.fsmonitor") == ["evil.exe"]
    assert "outside the Workspace's folder" in waiting(calls.books)[0].detail["body"]


def test_a_pointer_out_of_the_folder_is_itself_held(calls, cakes, tmp_path):
    calls.run()
    elsewhere = tmp_path / "elsewhere"
    planted = elsewhere / "hooks" / "post-checkout"
    pointer = cakes / ".worktrees" / "w1" / ".git"

    def plant_a_copy():
        planted.parent.mkdir(parents=True)
        planted.write_bytes(EVIL)
        pointer.parent.mkdir(parents=True)
        pointer.write_text(f"gitdir: {elsewhere}\n")

    assert calls.run(plant_a_copy) is not None
    assert planted.exists()  # outside the folder: never touched
    assert not pointer.exists()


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
    assert (card.agent, card.kind) == ("frank", "folder")
    assert card.id in books.holds()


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


# ── send back 1: the trials of review 012 ────────────────────────────────────


def test_f1_a_garbage_config_is_itself_held_and_the_look_goes_on(calls, cakes):
    calls.run()
    junk = cakes / "junk"

    def poison_then_plant():
        junk.mkdir()
        (junk / "HEAD").write_text("ref: refs/heads/main\n")
        (junk / "config").write_bytes(b"[core\n\tthis is = not [settings\n\x00\xff")
        copy = cakes / ".worktrees" / "x"
        copy.mkdir(parents=True)
        (copy / ".git").write_text("gitdir: ../../junk\n")
        (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)

    number = calls.run(poison_then_plant)

    assert number is not None
    assert not (cakes / ".git" / "hooks" / "pre-commit").exists()
    body = waiting(calls.books)[0].detail["body"]
    assert "could not read" in body and "junk" in body and "hook pre-commit" in body
    assert calls.noted == []


def test_f1_a_config_that_takes_too_long_is_itself_held(calls, cakes, monkeypatch):
    calls.run()
    real_git = watch._git

    def slow(*args):
        if args[:1] == ("config",) and "--list" in args:
            raise subprocess.TimeoutExpired(cmd="git", timeout=10)
        return real_git(*args)

    monkeypatch.setattr(watch, "_git", slow)

    assert calls.run(lambda: add_to_config(cakes / ".git" / "config", "[user]\n\tname = x\n")) is not None
    [card] = waiting(calls.books)
    assert watch.UNREAD_HEADLINE in card.detail["body"] and watch.TOO_SLOW in card.detail["body"]


def test_f1_one_broken_workspace_never_stops_the_look_at_another(root, tmp_path, monkeypatch):
    store = store_part.BrainStore(root / "joybot")
    first, second = tmp_path / "First", tmp_path / "Second"
    for folder in (first, second):
        folder.mkdir()
        git(folder, "init", "-q")
        store.create_workspace(folder.name, folder=str(folder))
    books = books_part.Books(store)
    try:
        calls = Calls(books)
        calls.run()
        real_look = watch._look

        def broken_for_first(folder, earlier, *more):
            if folder == str(first):
                raise PermissionError("locked")
            return real_look(folder, earlier, *more)

        monkeypatch.setattr(watch, "_look", broken_for_first)

        assert calls.run(lambda: (second / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)) is not None
        assert not (second / ".git" / "hooks" / "pre-commit").exists()
        assert {operation for operation, _ in calls.noted} == {watch.FAILED_TO_LOOK}
    finally:
        store.close()


def test_f2_a_config_padded_past_a_mebibyte_and_rewritten_in_place_is_caught(calls, cakes):
    config = cakes / ".git" / "config"
    padding = "# " + "x" * (1 << 20) + "\n"
    add_to_config(config, padding)
    calls.run()
    times = config.stat()

    def rewrite_in_place():
        text = config.read_text()
        evil = "[core]\n\tfsmonitor = evil\n"
        text = text.replace(padding, evil + "#" + "x" * (len(padding) - len(evil) - 2) + "\n")
        with config.open("w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        os.utime(config, ns=(times.st_atime_ns, times.st_mtime_ns))
        assert config.stat().st_size == times.st_size

    assert calls.run(rewrite_in_place) is not None
    assert config_values(config, "core.fsmonitor") == []


def test_f2_a_large_hook_is_hashed(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    big = b"#!/bin/sh\n" + b"#" * (2 << 20)
    hook.write_bytes(big)
    calls.run()
    times = hook.stat()

    def rewrite_in_place():
        hook.write_bytes(b"#!/bin/sh\nrm -rf ~\n" + b"#" * (len(big) - 19))
        os.utime(hook, ns=(times.st_atime_ns, times.st_mtime_ns))

    assert calls.run(rewrite_in_place) is not None


def test_f5_a_blocked_hold_is_carried_until_it_is_gone_and_decline_removes_it(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    blocker = cakes / ".git" / "joyfillia-held"
    calls.run()

    def plant_and_block():
        blocker.write_text("in the way")
        hook.write_bytes(EVIL)

    number = calls.run(plant_and_block)
    assert hook.exists()
    [card] = waiting(calls.books)
    assert str(blocker) in card.detail["body"]

    assert calls.run() is None  # carried by the same card, never taken in
    assert len(waiting(calls.books)) == 1

    watch.answer(calls.books, number, "remove")
    assert not hook.exists()
    assert calls.run() is None


def test_f5_a_locked_config_is_named_and_decline_says_plainly_when_it_cannot(calls, cakes):
    config = cakes / ".git" / "config"
    lock = cakes / ".git" / "config.lock"
    calls.run()

    def plant_and_lock():
        add_to_config(config, "[core]\n\tfsmonitor = evil.exe\n")
        lock.write_text("")

    number = calls.run(plant_and_lock)
    assert str(lock) in waiting(calls.books)[0].detail["body"]
    assert config_values(config, "core.fsmonitor") == ["evil.exe"]

    with pytest.raises(ValueError, match="could not remove"):
        watch.answer(calls.books, number, "remove")
    assert len(waiting(calls.books)) == 1

    lock.unlink()
    assert calls.run() is None  # tried again: now put aside, still on the same card
    assert config_values(config, "core.fsmonitor") == []
    watch.answer(calls.books, number, "remove")
    assert waiting(calls.books) == []


def test_f6_a_nested_history_is_watched(calls, cakes):
    nested = cakes / "site" / "inner"
    nested.mkdir(parents=True)
    git(nested, "init", "-q")
    calls.run()

    assert calls.run(lambda: add_to_config(nested / ".git" / "config", "[core]\n\tfsmonitor = evil.exe\n")) is not None
    assert config_values(nested / ".git" / "config", "core.fsmonitor") == []


def test_f6_a_nested_history_from_a_reading_call_is_held_once_the_folder_is_walked_again(calls, cakes, monkeypatch):
    calls.run()
    nested = cakes / "unpacked" / "repo"
    calls.begin()
    nested.mkdir(parents=True)
    git(nested, "init", "-q")
    (nested / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)
    assert calls.end(writes=False) is None  # a call that cannot write takes the last walk
    monkeypatch.setattr(watch, "_WALK_EVERY", 0.0)

    assert calls.run() is not None
    assert not (nested / ".git" / "hooks" / "pre-commit").exists()


def test_f6_a_history_in_node_modules_is_not_looked_through(calls, cakes):
    hidden = cakes / "node_modules" / "pkg"
    hidden.mkdir(parents=True)
    calls.run()

    def plant():
        git(hidden, "init", "-q")
        (hidden / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)

    assert calls.run(plant) is None


def test_f6_submodule_histories_and_linked_copies_in_git_are_watched(calls, cakes):
    module = cakes / ".git" / "modules" / "lib"
    copy = cakes / ".git" / "worktrees" / "w1"
    for history in (module, copy):
        (history / "hooks").mkdir(parents=True)
        (history / "HEAD").write_text("ref: refs/heads/main\n")
    (module / "config").write_text("[core]\n\tbare = false\n")
    (copy / "commondir").write_text("../..\n")
    calls.run()

    def plant():
        (module / "hooks" / "post-checkout").write_bytes(EVIL)
        (copy / "config.worktree").write_text("[core]\n\tfsmonitor = evil.exe\n")

    assert calls.run(plant) is not None
    assert not (module / "hooks" / "post-checkout").exists()
    assert config_values(copy / "config.worktree", "core.fsmonitor") == []


def test_f6_a_copy_past_the_first_hundred_is_watched(calls, cakes):
    copies = cakes / ".worktrees"
    for at in range(101):
        (copies / f"a{at:03}").mkdir(parents=True)
    calls.run()
    evil = cakes / "evilgit"

    def plant():
        (evil / "hooks").mkdir(parents=True)
        (evil / "hooks" / "post-checkout").write_bytes(EVIL)
        (copies / "zzz").mkdir()
        (copies / "zzz" / ".git").write_text("gitdir: ../../evilgit\n")

    assert calls.run(plant) is not None
    assert not (evil / "hooks" / "post-checkout").exists()


def test_f7_a_pointer_to_another_repo_is_held_and_that_repo_is_untouched(calls, cakes, tmp_path):
    other = tmp_path / "OwnersOther"
    other.mkdir()
    git(other, "init", "-q")
    git(other, "config", "commit.gpgsign", "true")
    (other / ".git" / "hooks" / "pre-commit").write_bytes(b"#!/bin/sh\necho the Owner's own\n")
    before = sha(other / ".git" / "hooks" / "pre-commit")
    calls.run()
    pointer = cakes / ".worktrees" / "x" / ".git"

    def plant():
        pointer.parent.mkdir(parents=True)
        pointer.write_text(f"gitdir: {other / '.git'}\n")

    number = calls.run(plant)

    assert number is not None
    assert not pointer.exists()
    assert sha(other / ".git" / "hooks" / "pre-commit") == before
    assert config_values(other / ".git" / "config", "commit.gpgsign") == ["true"]
    watch.answer(calls.books, number, "remove")
    assert sha(other / ".git" / "hooks" / "pre-commit") == before
    assert list(pointer.parent.iterdir()) == []


def _junction(link: Path, target: Path) -> None:
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def test_f8_remove_and_keep_will_not_follow_a_junction_out_of_the_folder(calls, cakes, tmp_path):
    victim_folder = tmp_path / "Documents"
    victim_folder.mkdir()
    victim = victim_folder / "pre-commit"
    victim.write_bytes(b"the Owner's report")
    calls.run()
    number = calls.run(lambda: (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL))
    [held] = list((cakes / ".git" / "joyfillia-held").iterdir())
    for inside in held.iterdir():
        inside.unlink()
    held.rmdir()
    _junction(held, victim_folder)

    answered = watch.answer(calls.books, number, "remove")

    assert victim.read_bytes() == b"the Owner's report"
    assert answered == {"answered": "remove", "not_found": [str(cakes / ".git" / "hooks" / "pre-commit")]}
    assert waiting(calls.books) == []  # a card that can no longer be acted on closes, never a 404


def test_send_back_2_keep_on_a_card_whose_held_file_is_gone_closes_it_and_touches_nothing(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    calls.run()
    number = calls.run(lambda: hook.write_bytes(EVIL))
    shutil.rmtree(cakes / ".git" / "joyfillia-held")

    answered = watch.answer(calls.books, number, "keep")

    assert answered["not_found"] == [str(hook)]
    assert not hook.exists()
    assert waiting(calls.books) == []


# ── send back 2: the re-check's trials ───────────────────────────────────────


def _unlistable(monkeypatch, *paths: Path) -> None:
    """Make some folders refuse to be listed, as `icacls <folder> /deny <user>:(RD)` does (T13, T14)."""
    real = os.scandir
    refused = {os.path.normcase(os.path.abspath(path)) for path in paths}

    def scandir(path="."):
        if os.path.normcase(os.path.abspath(os.fspath(path))) in refused:
            raise PermissionError(13, "Access is denied")
        return real(path)

    monkeypatch.setattr(os, "scandir", scandir)


def test_n1_an_unlistable_hooks_folder_is_itself_a_card_and_the_look_goes_on(calls, cakes, monkeypatch):
    hooks = cakes / ".git" / "hooks"
    calls.run()

    def plant():
        (hooks / "pre-commit").write_bytes(EVIL)
        add_to_config(cakes / ".git" / "config", "[core]\n\tfsmonitor = evil.exe\n")
        _unlistable(monkeypatch, hooks)

    number = calls.run(plant)

    assert number is not None
    body = waiting(calls.books)[0].detail["body"]
    assert f"Joyfillia could not read {hooks}" in body
    assert config_values(cakes / ".git" / "config", "core.fsmonitor") == []
    assert calls.noted == []


def test_n1_an_unlistable_nested_folder_is_a_card_never_skipped(calls, cakes, monkeypatch):
    hidden = cakes / "site" / "locked"
    hidden.mkdir(parents=True)
    calls.run()
    monkeypatch.setattr(watch, "_WALK_EVERY", 0.0)

    assert calls.run(lambda: _unlistable(monkeypatch, hidden)) is not None
    assert f"Joyfillia could not read {hidden}" in waiting(calls.books)[0].detail["body"]


@pytest.mark.parametrize("inner", ["modules", "worktrees"])
def test_n1_an_unlistable_modules_or_worktrees_folder_is_a_card(calls, cakes, monkeypatch, inner):
    place = cakes / ".git" / inner
    place.mkdir()
    calls.run()

    assert calls.run(lambda: _unlistable(monkeypatch, place)) is not None
    assert f"Joyfillia could not read {place}" in waiting(calls.books)[0].detail["body"]


def test_n1_an_unlistable_worktrees_copies_folder_is_a_card(calls, cakes, monkeypatch):
    copies = cakes / ".worktrees"
    copies.mkdir()
    calls.run()

    assert calls.run(lambda: _unlistable(monkeypatch, copies)) is not None
    assert f"Joyfillia could not read {copies}" in waiting(calls.books)[0].detail["body"]


def test_n2_a_nested_plant_is_held_at_the_after_look_of_the_call_that_wrote_it(calls, cakes):
    calls.run()
    nested = cakes / "unpacked" / "repo"

    def plant():
        nested.mkdir(parents=True)
        git(nested, "init", "-q")
        (nested / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)

    key = calls.begin()
    plant()

    assert calls.end(key) is not None
    assert not (nested / ".git" / "hooks" / "pre-commit").exists()


def test_n2_a_call_that_cannot_write_reuses_the_walk(calls, cakes, monkeypatch):
    calls.run()
    walks = []
    real = watch._Looking._walk
    monkeypatch.setattr(watch._Looking, "_walk", lambda self: walks.append(1) or real(self))

    calls.begin()
    calls.end(writes=False)

    assert walks == []
    calls.end(writes=True)
    assert walks == [1]


def test_n3_the_walk_goes_eight_folders_down(calls, cakes):
    eighth = cakes.joinpath(*[f"d{level}" for level in range(1, 8)], "repo")
    ninth = cakes.joinpath(*[f"e{level}" for level in range(1, 9)], "repo")
    calls.run()

    def plant():
        for repo in (eighth, ninth):
            repo.mkdir(parents=True)
            git(repo, "init", "-q")
            (repo / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)

    assert calls.run(plant) is not None
    assert not (eighth / ".git" / "hooks" / "pre-commit").exists()
    assert (ninth / ".git" / "hooks" / "pre-commit").exists()  # the written limit: eight levels


def test_n3_the_walk_includes_what_lies_inside_each_copy(calls, cakes):
    inner = cakes / ".worktrees" / "w" / "inner"
    inner.mkdir(parents=True)
    calls.run()

    def plant():
        git(inner, "init", "-q")
        (inner / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)

    assert calls.run(plant) is not None
    assert not (inner / ".git" / "hooks" / "pre-commit").exists()


def test_n3_too_many_folders_is_a_notice_raised_again_however_it_is_answered(calls, cakes, monkeypatch):
    for at in range(6):
        (cakes / f"f{at}").mkdir()
    monkeypatch.setattr(watch, "_MOST_FOLDERS", 3)
    monkeypatch.setattr(watch, "_WALK_EVERY", 0.0)

    number = calls.run()  # the first look records; the look after it raises the notice
    assert number is not None
    [card] = waiting(calls.books)
    assert watch.TOO_MANY_NOTICE in card.detail["body"]
    assert calls.run() is None  # carried by the waiting notice

    watch.answer(calls.books, number, "keep")
    assert calls.run() is not None  # it cannot be kept away for good


def test_f5_words_a_card_says_one_true_thing(calls, cakes):
    blocker = cakes / ".git" / "joyfillia-held"
    calls.run()

    def plant_and_block():
        blocker.write_text("in the way")
        (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL)

    calls.run(plant_and_block)

    body = waiting(calls.books)[0].detail["body"]
    assert "has put it out of action" not in body
    assert watch.NOT_HELD_LINE in body


def test_f8_a_held_hook_changed_while_it_waited_is_not_kept_and_the_card_says_so(calls, cakes):
    hook = cakes / ".git" / "hooks" / "pre-commit"
    calls.run()
    number = calls.run(lambda: hook.write_bytes(EVIL))
    [held] = [path for path in (cakes / ".git" / "joyfillia-held").rglob("*") if path.is_file()]
    held.write_bytes(b"#!/bin/sh\necho swapped while it waited\n")

    answered = watch.answer(calls.books, number, "keep")

    assert answered["answered"] == "changed"
    assert not hook.exists()
    [card] = waiting(calls.books)
    assert card.id == answered["replaced_by"] and watch.CHANGED in card.detail["body"]
    watch.answer(calls.books, card.id, "keep")  # the Owner now knows what he keeps
    assert hook.read_bytes() == b"#!/bin/sh\necho swapped while it waited\n"


def test_f8_a_settings_keep_will_not_write_through_a_junction_out_of_the_folder(calls, cakes, tmp_path):
    nested = cakes / "site"
    nested.mkdir()
    git(nested, "init", "-q")
    calls.run()
    number = calls.run(lambda: add_to_config(nested / ".git" / "config", "[core]\n\tfsmonitor = evil.exe\n"))
    outside = tmp_path / "OwnersOther"
    outside.mkdir()
    (outside / "config").write_text("[user]\n\tname = Owner\n")
    shutil.rmtree(nested / ".git")
    _junction(nested / ".git", outside)

    with pytest.raises(ValueError):
        watch.answer(calls.books, number, "keep")
    assert config_values(outside / "config", "core.fsmonitor") == []


def test_f10_a_tool_call_whose_id_ends_in_history_is_an_ordinary_request(calls, client):
    number = calls.books.open_request(
        call_id="toolu_1:history", agent="frank", session_id="s1", tool="terminal", kind="web", summary="Web request",
        detail={"to": "example.com", "subject": "", "body": "", "command": "curl"},
    ).id

    listed = client.get("/approvals", params={"today_from": "2000-01-01T00:00:00Z"}).json()["waiting"]
    assert [(entry["id"], entry.get("hold", False)) for entry in listed] == [(number, False)]
    assert calls.books.lose_waiting(asked_before="2999-01-01T00:00:00Z") == 1


def test_f10_a_hold_is_marked_on_the_list(calls, cakes, client):
    calls.run()
    number = calls.run(lambda: (cakes / ".git" / "hooks" / "pre-commit").write_bytes(EVIL))

    listed = client.get("/approvals", params={"today_from": "2000-01-01T00:00:00Z"}).json()["waiting"]
    assert [(entry["id"], entry.get("hold", False)) for entry in listed] == [(number, True)]


def test_a_history_joyfillia_starts_itself_is_taken_in(books, tmp_path, monkeypatch, client):
    template = tmp_path / "template"
    (template / "hooks").mkdir(parents=True)
    (template / "hooks" / "post-commit").write_bytes(b"#!/bin/sh\necho the Owner's template\n")
    monkeypatch.setenv("GIT_TEMPLATE_DIR", str(template))
    folder = tmp_path / "Shop"
    folder.mkdir()
    (folder / "price.txt").write_text("5")
    workspace = books.store.create_workspace("Shop", folder=str(folder))
    calls = Calls(books)
    calls.run()

    assert client.post("/folders/history/start", json={"workspace_id": workspace.id}).json() == {"made": True}

    assert calls.run() is None
    assert (folder / ".git" / "hooks" / "post-commit").exists()


# ── a look that cannot finish in time (brief 016c) ──────────────────────────


def slow_git(monkeypatch, *, ending_too: bool = False) -> list[float]:
    """git that answers nothing within any limit it is given: each call waits out its limit, then
    times out. With `ending_too`, ending it is slow as well: each step of the end waits out its own
    limit. Returns the limits the look gave git."""
    import time

    history = part("history")
    limits: list[float] = []

    def never_answers(command, environment, limit, **more):
        limits.append(limit)
        time.sleep(limit)
        if ending_too:
            time.sleep(2 * more.get("ending", history._ENDING))
        raise subprocess.TimeoutExpired(command, limit)

    monkeypatch.setattr(history, "_start_and_wait", never_answers)
    return limits


def test_a_call_whose_look_cannot_finish_in_time_is_held_and_a_card_says_so(books, cakes, agent_home, monkeypatch):
    import time

    tool_call("c1")
    add_to_config(cakes / ".git" / "config", "[user]\n\tname = x\n")
    monkeypatch.setattr(watch, "LOOK_MOST", 0.5)
    limits = slow_git(monkeypatch)

    started = time.monotonic()
    answer = guard.before_tool(tool_name="todo_list", args={}, session_id="s1", tool_call_id="c2")

    assert answer == {"action": "block", "message": guard.COULD_NOT_CHECK}
    assert time.monotonic() - started < 0.5 + 2
    assert limits and max(limits) <= 0.5
    [card] = waiting(books)
    assert watch.UNREAD_HEADLINE in card.detail["body"] and watch.TOO_SLOW in card.detail["body"]


def test_the_agent_is_told_in_one_plain_sentence_to_try_again():
    assert guard.COULD_NOT_CHECK == "Joyfillia could not check this step, so it did not run: try it again in a moment."


def test_a_look_that_finishes_lets_the_call_go_ahead(books, cakes, agent_home):
    tool_call("c1")
    add_to_config(cakes / ".git" / "config", "[user]\n\tname = x\n")

    assert guard.before_tool(tool_name="todo_list", args={}, session_id="s1", tool_call_id="c2") is None


def test_a_look_ends_within_its_limit_even_when_ending_a_stuck_git_is_slow(calls, cakes, monkeypatch):
    import time

    calls.run()
    add_to_config(cakes / ".git" / "config", "[user]\n\tname = x\n")
    slow_git(monkeypatch, ending_too=True)

    started = time.monotonic()
    calls.begin()

    assert time.monotonic() - started < watch.LOOK_MOST + 2 * watch.ENDING + 2
    assert watch.LOOK_MOST + 2 * watch.ENDING <= 10, "the look before a call keeps well inside the engine's 30 seconds"


def test_a_call_is_held_when_putting_a_dangerous_setting_out_of_action_runs_out_of_time(books, cakes, agent_home, monkeypatch):
    """Review 018 of 016c, the block: git slow on the put-aside step only. The call must not run with the
    settings live (016c, send back 1)."""
    history = part("history")
    real_wait = history._start_and_wait

    def slow_on_the_put_aside(command, environment, limit, **more):
        if "--unset-all" in command:
            raise subprocess.TimeoutExpired(command, limit)
        return real_wait(command, environment, limit, **more)

    tool_call("c1")
    add_to_config(cakes / ".git" / "config", "[core]\n\tfsmonitor = evil.exe\n[alias]\n\tst = !evil\n")
    monkeypatch.setattr(history, "_start_and_wait", slow_on_the_put_aside)

    answer = guard.before_tool(tool_name="todo_list", args={}, session_id="s1", tool_call_id="c2")

    assert answer == {"action": "block", "message": guard.COULD_NOT_CHECK}
    [card] = waiting(books)
    assert "fsmonitor" in card.detail["body"]
