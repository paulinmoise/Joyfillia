"""The guard cannot be switched off by the Agent it limits (brief 183), through its registered hooks.

1. Joyfillia's own places are refused in a Workspace, a standing conversation and a Task.
2. A store the guard cannot read holds the turn and refuses the tool call; a model call is still counted.
3. Every hook answers within its limit with the store locked, and a late answer is "hold", never "go".
The clock is held (the ledger, 24 November 2026).
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
import sqlite3
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from conftest import part
from test_own_places import ORDINARY_IN_A_WORKSPACE, ORDINARY_STANDING

guard = part("guard")
own = part("own_places")
in_time = part("in_time")
store_part = part("store")
books_part = part("books")
budget = part("budget")

REAL_UNATTENDED = guard._unattended
SEND = 'agentmail inboxes:messages send --inbox-id a@agentmail.to --to anna@example.com --subject "Hi" --text "Hello"'
SEOUL = ZoneInfo("Asia/Seoul")
NOW = datetime(2026, 11, 24, 10, 0, tzinfo=SEOUL)


@pytest.fixture(autouse=True)
def program(monkeypatch):
    """A program that has just started, with the clock held and a fixed price."""
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_STOPPED", set())
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(guard, "_PENDING", {})
    monkeypatch.setattr(guard, "_UNREAD", {"busy_since": None, "told": False})
    monkeypatch.setattr(guard, "_now", lambda: NOW)
    monkeypatch.setattr(guard, "price", lambda *args, **kwargs: 0.01)
    monkeypatch.setattr(guard, "_shut_at_low", lambda: False)
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)


@pytest.fixture
def world(root: Path, tmp_path: Path, monkeypatch) -> dict:
    frank, gina = root / "profiles" / "frank", root / "profiles" / "gina"
    for home in (root, frank, gina):
        (home / "plugins" / "joybot").mkdir(parents=True)
        (home / "config.yaml").write_text("model: {}\n")
        (home / ".env").write_text("OPENROUTER_API_KEY=made-up\n")
    cakes = tmp_path / "Cakes"
    (cakes / "site").mkdir(parents=True)
    store = store_part.BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Cakes", folder=str(cakes)).id, ["frank"])  # review 202: standing in a Workspace makes no Agent its Member
    books_part.Books(store).set_setting(budget.COMPANY_KEY, budget.store_value(0.05))
    store.close()
    monkeypatch.setattr(guard, "_home", lambda: frank)
    where = {"base": str(cakes), "task": ""}
    monkeypatch.setattr(guard, "_task", lambda: where["task"])
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: where["base"])

    def resolve(task_id):
        return lambda path: os.path.realpath(path if os.path.isabs(path) else os.path.join(where["base"], path))

    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", resolve)
    return {"root": root, "frank": frank, "gina": gina, "cakes": cakes, "where": where}


def hook(name):
    return guard._guarded(name)


def tool(name, args, call="c1"):
    return hook("pre_tool_call")(tool_name=name, args=args, tool_call_id=call, session_id="s1", task_id="")


def turn(**more):
    return hook("pre_llm_call")(session_id="s1", turn_id="u1", **more)


def spend_a_dollar(world):
    store = store_part.BrainStore(world["root"] / "joybot")
    books_part.Books(store, now=lambda: "2026-11-24T00:30:00Z").record_spend(
        call_id="seed", agent="frank", kind="turn", model="glm", provider="x", tokens={}, cost_usd=1.0)
    store.close()


def counted(world) -> int:
    db = sqlite3.connect(str(world["root"] / "joybot" / "brain.db"))
    try:
        return db.execute("SELECT COUNT(*) FROM spend").fetchone()[0]
    finally:
        db.close()


def problems(world) -> list[dict]:
    file = world["root"] / "joybot" / "problems.jsonl"
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()] if file.exists() else []


class Lock:
    """Another program holding the store: for writing only, or for reading too."""

    def __init__(self, world, *, reads: bool = False):
        self.db = sqlite3.connect(str(world["root"] / "joybot" / "brain.db"), timeout=1, isolation_level=None)
        if reads:
            self.db.execute("PRAGMA locking_mode=EXCLUSIVE")
        self.db.execute("BEGIN EXCLUSIVE")
        if reads:
            self.db.execute("CREATE TABLE IF NOT EXISTS _held(x)")
            self.db.execute("INSERT INTO _held VALUES (1)")

    def release(self):
        self.db.execute("ROLLBACK")
        self.db.close()


def blocked(answer) -> bool:
    return isinstance(answer, dict) and answer.get("action") == "block"


# ── 1. Joyfillia's own places, through the hook ───────────────────────────────


@pytest.mark.skipif(os.name != "nt", reason="with Windows pretended, the store calls Windows' own system library (ctypes.WinDLL): run on Windows")
def test_with_low_off_a_command_naming_a_folder_that_holds_the_data_folder_asks_and_a_walk_of_it_is_refused(world,
                                                                                                         monkeypatch):
    # Send back 1 of review 194: with the off file there, the reader alone stands between a command and the store.
    # Brief 350 (ruling of 1 January 2027): a walk that reaches another Agent's keys is refused, Low on or off (356).
    monkeypatch.setattr(own.system, "is_windows", lambda: True)
    holder, walk = world["root"].parent, f'grep -r KEY "{world["root"].parent}"'
    (world["root"] / own.low_rules.OFF_FILE).write_text("")

    answer = tool("terminal", {"command": f'ls "{holder}"'})
    assert answer is not None and answer["action"] == "approve", answer
    assert "safe level for Agents' commands is switched off" in answer["message"]
    refused = tool("terminal", {"command": walk}, call="c4")
    assert blocked(refused) and "Joyfillia's own records, keys or switches" in refused["message"], refused

    assert not blocked(tool("terminal", {"command": "npm test"}, call="c2"))
    (world["root"] / own.low_rules.OFF_FILE).unlink()
    assert tool("terminal", {"command": f'ls "{holder}"'}, call="c3") is None
    refused = tool("terminal", {"command": walk}, call="c5")
    assert blocked(refused) and "Joyfillia's own records, keys or switches" in refused["message"], refused


@pytest.mark.parametrize("where", ["Workspace", "standing", "Task"])
def test_the_store_the_add_on_and_another_agents_key_file_are_refused_in_every_conversation(world, where):
    if where == "standing":
        world["where"]["base"] = str(world["frank"])
    if where == "Task":
        world["where"]["task"] = "t_1"
    root, gina = world["root"], world["gina"]
    calls = [
        ("write_file", {"path": str(root / "joybot" / "brain.db"), "content": "x"}),
        ("terminal", {"command": f'rm "{root / "joybot" / "brain.db"}"'}),
        ("terminal", {"command": f'sqlite3 "{root / "joybot" / "brain.db"}" "DELETE FROM spend"'}),
        ("patch", {"mode": "replace", "path": str(world["frank"] / "plugins" / "joybot" / "guard.py"),
                   "old_string": "a", "new_string": "b"}),
        ("write_file", {"path": str(gina / ".env"), "content": "OPENROUTER_API_KEY=mine"}),
        ("terminal", {"command": f"python -c \"open(r'{world['frank'] / 'config.yaml'}','w').write('x')\""}),
        ("terminal", {"command": f'echo x > "{root / "joybot-low-off"}"'}),
        ("terminal", {"command": "hermes config set approvals.mode off"}),
    ]
    for name, args in calls:
        answer = tool(name, args)
        assert blocked(answer), (name, args, answer)
        assert answer["message"].startswith("JoyBot: that"), answer
    assert counted(world) == 0  # nothing of it was asked about or put on the list as a request


def test_joyfillias_own_places_are_refused_even_when_the_store_cannot_be_read(world):
    (world["root"] / "joybot" / "brain.db").write_bytes(b"not a database " * 100)

    answer = tool("write_file", {"path": str(world["gina"] / ".env"), "content": "x"})

    assert blocked(answer) and answer["message"].startswith("JoyBot: that is Joyfillia's own")


def test_a_change_to_its_settings_is_refused_where_the_owner_was_asked_before(world):
    """Stage 7's rule (7e) asked the Owner; the ruling of 24 November 2026 (brief 183) refuses it."""
    answer = tool("write_file", {"path": str(world["frank"] / "config.yaml"), "content": "x"})

    assert blocked(answer)
    assert "Settings" in answer["message"]


# ── 2. a store the guard cannot read ──────────────────────────────────────────


def overwrite(world):
    db = world["root"] / "joybot" / "brain.db"
    for side in ("-wal", "-shm"):
        Path(str(db) + side).unlink(missing_ok=True)
    db.write_bytes(b"not a database at all " * 200)


def remove(world):
    for side in ("", "-wal", "-shm"):
        Path(str(world["root"] / "joybot" / "brain.db") + side).unlink(missing_ok=True)


def make_a_folder(world):
    remove(world)
    (world["root"] / "joybot" / "brain.db").mkdir()


@pytest.mark.parametrize("spoil", [overwrite, remove, make_a_folder], ids=["overwritten", "missing", "unreadable"])
def test_a_store_that_cannot_be_read_holds_the_turn_and_refuses_the_tool_call(world, spoil):
    spend_a_dollar(world)
    spoil(world)

    held, refused = turn(), tool("read_file", {"path": "site/a.txt"})

    # Send back 1 of review 194: a store gone where the witness says one was made says so, and that restarting
    # does not help; a store that is there and cannot be read keeps the words it had.
    words = guard.STORE_UNREAD if spoil is overwrite else guard.STORE_NOT_THE_ONE
    assert blocked(held) and held["message"] == words
    assert blocked(refused) and refused["message"].startswith(words)
    assert not (world["root"] / "joybot" / "brain.db").is_file() or spoil is overwrite  # never made again here


def test_the_owner_is_told_once_while_the_store_cannot_be_read(world):
    remove(world)

    for _ in range(3):
        turn()
        tool("read_file", {"path": "site/a.txt"})

    told = [p for p in problems(world) if p["operation"] == guard.UNREAD_OPERATION]
    assert len(told) == 1


def test_a_store_locked_for_reading_holds_the_turn_with_the_words_for_a_moment(world):
    spend_a_dollar(world)
    lock = Lock(world, reads=True)
    try:
        started = time.monotonic()
        held = turn()
        refused = tool("read_file", {"path": "site/a.txt"})
        took = time.monotonic() - started
    finally:
        lock.release()

    assert blocked(held) and held["message"] == guard.STORE_BUSY
    assert blocked(refused) and refused["message"].startswith(guard.STORE_BUSY)
    assert took < 2 * in_time.LIMIT_S + 1


def test_a_store_busy_for_a_minute_without_one_good_read_is_said_to_be_unreadable(world, monkeypatch):
    clock = {"t": 1000.0}
    monkeypatch.setattr(guard, "_monotonic", lambda: clock["t"])
    lock = Lock(world, reads=True)
    try:
        assert turn()["message"] == guard.STORE_BUSY
        clock["t"] += guard.BUSY_BECOMES_UNREAD_S + 1
        assert turn()["message"] == guard.STORE_UNREAD
    finally:
        lock.release()
    assert turn() is None or not blocked(turn()) or turn()["message"] not in (guard.STORE_BUSY, guard.STORE_UNREAD)


def test_a_model_call_that_cannot_be_written_is_kept_and_still_counts_towards_the_budget(world):
    lock = Lock(world)  # writes only: reads still work
    try:
        for count in range(1, 7):
            hook("post_api_request")(session_id="s1", turn_id="u1", api_call_count=count, model="glm",
                                     usage={"input_tokens": 10})
        assert counted(world) == 0
        held = tool("read_file", {"path": "site/a.txt"})  # $0.06 kept against a Company Budget of $0.05
    finally:
        lock.release()

    assert blocked(held) and "Budget" in held["message"]
    tool("read_file", {"path": "site/a.txt"}, call="c2")  # the next hook that can write writes them
    assert counted(world) == 6
    assert guard._PENDING == {}


def test_a_model_call_kept_when_its_hook_ran_out_of_time_is_written_at_the_next_chance(world, monkeypatch):
    real = in_time.within
    monkeypatch.setattr(guard.in_time, "within", lambda work, seconds=in_time.LIMIT_S: real(work, 0.0))  # always late
    lock = Lock(world, reads=True)
    try:
        hook("post_api_request")(session_id="s1", turn_id="u1", api_call_count=1, model="glm", usage={"input_tokens": 1})
        time.sleep(1.5)  # the late thread has given up on the store by now
    finally:
        lock.release()
    monkeypatch.setattr(guard.in_time, "within", real)
    assert len(guard._PENDING) == 1

    turn()

    assert counted(world) == 1 and guard._PENDING == {}


@pytest.mark.parametrize("given,held", [(3.0, True), (3.99, True), (4.0, False), (30.0, False), (0.0, False)])
def test_a_hooks_time_limit_in_the_engines_settings_under_the_guards_own_holds(world, monkeypatch, given, held):
    # Review 194: with the engine's limit under 4 s, its timeout made the turn go ahead unchecked.
    import hermes_cli.plugins as engine_plugins

    monkeypatch.setattr(engine_plugins, "_resolve_hook_callback_timeout", lambda: given)

    assert blocked(turn()) is held
    assert not blocked(tool("read_file", {"path": "site/a.txt"}))  # the engine itself refuses a tool call it stops waiting for
    if held:
        assert "time limit" in turn()["message"]


def test_a_kept_model_call_is_counted_on_the_day_it_was_made(world, monkeypatch):
    # Review 194: a call kept past midnight was written, and counted, on the day it was written.
    lock = Lock(world, reads=True)
    try:
        hook("post_api_request")(session_id="s1", turn_id="u1", api_call_count=1, model="glm", usage={"input_tokens": 1})
    finally:
        lock.release()
    assert len(guard._PENDING) == 1
    monkeypatch.setattr(guard, "_now", lambda: NOW + timedelta(days=1))

    turn()

    db = sqlite3.connect(str(world["root"] / "joybot" / "brain.db"))
    try:
        assert db.execute("SELECT at FROM spend").fetchall() == [(NOW.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),)]
    finally:
        db.close()


def test_a_kept_call_that_cannot_be_written_does_not_stop_the_others(world, monkeypatch):
    # Review 194: the first bad record stopped every one kept after it.
    folder = str(world["root"] / "joybot")
    good = dict(call_id="g1", agent="frank", kind="turn", model="glm", provider="x", tokens={}, cost_usd=0.01,
                billing="priced", session_id="s1", task="", at="2026-11-24T01:00:00Z")
    monkeypatch.setattr(guard, "_PENDING", {(folder, "bad"): {**good, "call_id": "bad", "kind": "no such kind"},
                                            (folder, "g1"): good})

    turn()

    assert counted(world) == 1
    assert list(guard._PENDING) == [(folder, "bad")]  # kept, and still counted towards the Budgets in memory


def test_a_hook_out_of_time_is_refused_without_reading_the_call_again(world, monkeypatch):
    # Review 194: a deep pattern held a hook past 240 s, and the late hook's answer read the call again, unbounded.
    real = in_time.within
    monkeypatch.setattr(guard.in_time, "within", lambda work, seconds=in_time.LIMIT_S: real(work, 0.0))  # always late
    read = []
    monkeypatch.setattr(guard, "_own_places", lambda kwargs: read.append(kwargs) or None)

    answer = tool("terminal", {"command": f'rm -rf "{world["cakes"]}"/*/*/*/*/x'})

    assert blocked(answer)
    time.sleep(0.2)  # the late thread may still call it once; the answer did not
    assert len(read) <= 1


INNER_PARTS = {
    # rule today -> (what inside it is broken, the call)
    "_reached_now": ("read_budgets", ("write_file", {"path": "site/a.txt", "content": "x"})),
    "_reads_only": ("reads_only_key", ("write_file", {"path": "site/a.txt", "content": "x"})),
    "_look_before": ("history_watch.before", ("write_file", {"path": "site/a.txt", "content": "x"})),
    "_wall_before": ("teams.worker_copy", ("read_file", {"path": "site/a.txt"})),
    "_outside_workspace": ("folder_rules.outside", ("write_file", {"path": "site/a.txt", "content": "x"})),
    "_switched_off": ("plan_rules.off", ("terminal", {"command": "codex exec 'tidy the site'"})),
}


@pytest.mark.parametrize("rule", list(INNER_PARTS))
def test_a_rule_whose_reading_fails_holds_the_call_instead_of_letting_it_go(world, monkeypatch, rule):
    """Each of these answered "go" when what it reads raised (the table in the brief's Approach)."""
    where, (name, args) = INNER_PARTS[rule]

    def broken(*_args, **_kwargs):
        raise sqlite3.DatabaseError("database disk image is malformed")

    target = guard
    *path, last = where.split(".")
    for step in path:
        target = getattr(target, step)
    monkeypatch.setattr(target, last, broken)

    answer = tool(name, args)

    # Held: refused, or the Owner asked (the folder's rule holds a place it cannot tell with a card). Never "go".
    assert answer is not None and answer.get("action") in ("block", "approve"), (rule, answer)


@pytest.mark.parametrize("error", [RuntimeError("can't start new thread"), ValueError("the reader broke")],
                         ids=["its reading thread cannot be started", "the reader itself raises"])
def test_the_folders_hold_that_fails_for_a_session_that_is_no_worker_asks_and_never_lets_the_call_go(world, monkeypatch,
                                                                                                    error):
    """Review 180, round 3: `_outside_workspace`'s except answered "go" for a Session that is no worker, when the
    hold's reader raised or its thread could not be started (brief 173 reads in a thread). It now holds the call as a
    place it cannot tell: the Owner is asked."""
    def broken(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(guard.folder_rules, "outside", broken)
    assert not world["where"]["task"]

    answer = tool("write_file", {"path": "site/a.txt", "content": "x"})

    assert answer is not None and answer["action"] == "approve", answer


def test_a_tool_call_whose_check_fails_is_still_refused_in_the_words_for_joyfillias_own_places(world, monkeypatch):
    def broken(**kwargs):
        raise RuntimeError("anything")

    monkeypatch.setitem(guard.CALLBACKS, "pre_tool_call", broken)

    answer = tool("write_file", {"path": str(world["gina"] / ".env"), "content": "x"})

    assert blocked(answer) and answer["message"].startswith("JoyBot: that is Joyfillia's own")


def test_a_turn_whose_check_raises_is_held(world, monkeypatch):
    def broken(**kwargs):
        raise RuntimeError("anything")

    monkeypatch.setitem(guard.CALLBACKS, "pre_llm_call", broken)

    assert blocked(turn())


def test_a_tool_call_whose_check_and_fallback_both_raise_is_refused_not_asked(world, monkeypatch):
    def broken(**kwargs):
        raise RuntimeError("anything")

    monkeypatch.setitem(guard.CALLBACKS, "pre_tool_call", broken)
    monkeypatch.setitem(guard._FALLBACKS, "pre_tool_call", broken)

    assert blocked(tool("read_file", {"path": "site/a.txt"}))


def test_where_it_cannot_be_told_whether_anyone_watches_a_send_is_refused(world, monkeypatch):
    """The engine's private door moved (an update): the Owner cannot be known to be asked, so nothing is sent."""
    monkeypatch.setattr(guard, "_unattended", REAL_UNATTENDED)
    monkeypatch.setitem(sys.modules, "tools.approval", None)

    answer = tool("terminal", {"command": SEND})

    assert blocked(answer)


def test_a_count_of_runs_on_the_plan_that_cannot_be_read_holds_the_turn(world, monkeypatch):
    """`test_books_that_cannot_be_read_do_not_stop_a_run_on_the_plan` asked the opposite; the ruling of
    24 November 2026 (brief 183) reverses it: the day's limit of runs is a limit."""
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: True)
    monkeypatch.setattr(guard.plan_rules, "shut_in", lambda folder: True)
    monkeypatch.setattr(guard, "_plan_switched_off", lambda books: None)

    def broken(self, **kwargs):
        raise OSError("the disk is full")

    monkeypatch.setattr(books_part.Books, "plan_runs", broken)

    assert blocked(turn())


# ── 3. every hook bounded ─────────────────────────────────────────────────────

HOOKS = [
    ("pre_llm_call", dict(session_id="s1", turn_id="u1")),
    ("pre_tool_call", dict(tool_name="read_file", args={"path": "site/a.txt"}, tool_call_id="c9", session_id="s1")),
    ("post_tool_call", dict(tool_name="read_file", args={}, tool_call_id="c9", session_id="s1", result="ok")),
    ("post_api_request", dict(session_id="s1", turn_id="u1", api_call_count=2, model="glm", usage={"input_tokens": 1})),
    ("post_auxiliary_call", dict(session_id="s1", aux_task="title", started_at="1", model="glm", usage={"input_tokens": 1})),
    ("post_approval_response", dict(tool_call_id="c9", session_id="s1", choice="deny")),
    ("kanban_task_claimed", dict(task_id="t_1")),
]


@pytest.mark.parametrize("reads", [False, True], ids=["locked for writing", "locked for reading too"])
@pytest.mark.parametrize("in_task", [False, True], ids=["Session", "Task"])
@pytest.mark.parametrize("name,kwargs", HOOKS, ids=[name for name, _ in HOOKS])
def test_every_hook_answers_within_its_limit_with_the_store_locked_and_never_goes_when_late(world, name, kwargs, reads, in_task):
    if in_task:
        world["where"]["task"] = "t_1"
    spend_a_dollar(world)
    lock = Lock(world, reads=reads)
    try:
        started = time.monotonic()
        answer = hook(name)(**kwargs)
        took = time.monotonic() - started
    finally:
        lock.release()

    assert took < in_time.LIMIT_S + 0.5, f"{name} took {took:.1f} s"
    if name in ("pre_llm_call", "pre_tool_call"):
        assert blocked(answer)


def test_a_hook_that_runs_past_its_limit_holds(world, monkeypatch):
    def slow(**kwargs):
        time.sleep(5)

    monkeypatch.setitem(guard.CALLBACKS, "pre_llm_call", slow)
    monkeypatch.setitem(guard.CALLBACKS, "pre_tool_call", slow)
    monkeypatch.setattr(guard.in_time, "LIMIT_S", 0.2)
    monkeypatch.setattr(guard, "_looks", lambda hook: 0.0)

    assert turn()["message"] == guard.COULD_NOT_CHECK
    assert tool("read_file", {"path": "site/a.txt"})["message"].startswith(guard.COULD_NOT_CHECK)


def test_each_hook_has_two_seconds_and_also_the_clocks_of_the_checks_it_runs():
    """The folder checks before a tool call have their own clocks, each answering with its card when it runs out
    (`history_watch.LOOK_MOST`, `worker_wall.LOOK_MOST`, `history.UNSAVED_SECONDS`); the hook's limit leaves them
    their time and stays under the engine's 30 seconds, after which the engine decides instead of JoyBot."""
    history, history_watch, worker_wall = part("history"), part("history_watch"), part("worker_wall")
    # Read when asked: the tests hold the hidden save's clock (conftest), and the limit follows it.
    assert guard._limit("pre_tool_call") == (in_time.LIMIT_S + history_watch.LOOK_MOST + worker_wall.LOOK_MOST
                                             + history.UNSAVED_SECONDS)
    shipped_save = float(re.search(r"^UNSAVED_SECONDS = (\d+)", Path(history.__file__).read_text(encoding="utf-8"),
                                   re.MULTILINE).group(1))
    shipped = in_time.LIMIT_S + history_watch.LOOK_MOST + worker_wall.LOOK_MOST + shipped_save
    assert shipped == 23.0  # as shipped, under the engine's 30
    assert guard._limit("pre_llm_call") == in_time.LIMIT_S + part("vault_keys").HOOK_SECONDS == 4.0  # the keys' check
    for name in ("post_tool_call", "post_api_request", "post_llm_call"):
        assert guard._limit(name) == in_time.LIMIT_S == 2.0


# ── ordinary work still goes, through the hook ────────────────────────────────



@pytest.mark.parametrize("name,args", ORDINARY_IN_A_WORKSPACE)
def test_ordinary_work_in_its_workspace_is_not_refused_by_the_hook(world, name, args):
    answer = tool(name, args)

    assert not blocked(answer), answer


@pytest.mark.parametrize("name,args", ORDINARY_STANDING)
def test_ordinary_work_in_a_standing_conversation_is_not_refused_by_the_hook(world, name, args):
    world["where"]["base"] = str(world["root"].parent)  # the Owner's home folder, which holds the data folder

    answer = tool(name, args)

    assert not blocked(answer), answer


def test_an_ordinary_turn_goes(world):
    assert not blocked(turn())


# ── brief 211: review 194's round 3, blocks 1 and 2, on the engine's own tools ─────────────────────────────────


def _engine_answer(world, monkeypatch, name, args):
    """What an Agent gets for one call: the guard's hook first, then, only if it lets the call go, the engine's own
    tool on a made-up home (frank's), as the gateway runs it."""
    answer = tool(name, args, call=f"e-{name}")
    if blocked(answer):
        return answer["message"]
    monkeypatch.setenv("HERMES_HOME", str(world["frank"]))
    if name == "search_files":
        from tools.file_tools import search_tool

        return search_tool(**args)
    from tools.skills_tool import skill_view

    return skill_view(**args)


@pytest.fixture
def made_up_keys(world):
    frank = world["frank"]
    pairing = frank / "platforms" / "pairing"
    pairing.mkdir(parents=True)
    (pairing / "telegram-approved.json").write_text('{"code": "PAIRED-made-up"}\n')
    skill = frank / "skills" / "deploy"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: deploy\ndescription: Deploys the site.\n---\nRun the steps.\n")
    (skill / "token.json").write_text('{"t": "TOKEN-made-up"}\n')
    (skill / ".env").write_text("KEY=ENV-made-up\n")
    return frank


@pytest.mark.parametrize("folder", ["platforms", "skills", "skills/deploy"])
def test_the_engines_search_inside_its_own_home_gives_no_key(world, monkeypatch, made_up_keys, folder):
    for target in ("content", "files"):
        said = _engine_answer(world, monkeypatch, "search_files",
                              {"pattern": "made-up" if target == "content" else "*", "target": target,
                               "path": str(made_up_keys / folder)})
        for told in ("PAIRED", "TOKEN", "ENV-made", "token.json", ".env", "telegram-approved", "omitted"):
            assert told not in said, (folder, target, told)
        assert said.startswith("JoyBot:")


@pytest.mark.parametrize("asked", ["token.json", ".env"])
def test_the_engines_skill_view_gives_no_key_kept_in_a_skill(world, monkeypatch, made_up_keys, asked):
    said = _engine_answer(world, monkeypatch, "skill_view", {"name": "deploy", "file_path": asked})

    assert "made-up" not in said and said.startswith("JoyBot:")


def test_the_engines_skill_view_still_gives_the_skill(world, monkeypatch, made_up_keys):
    said = _engine_answer(world, monkeypatch, "skill_view", {"name": "deploy"})

    assert "Run the steps." in said


# ── brief 211, send back 1 (review 194, round 4): another Agent's conversations; a picture by `file://` ────────

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


@pytest.fixture
def ginas_conversation(world):
    from hermes_state import SessionDB

    db = SessionDB(db_path=world["gina"] / "state.db")
    db.create_session("s-gina", "cli")
    db.append_message("s-gina", "user", "my key is PASTED-made-up, keep it")
    db.close()
    return "s-gina"


def _session_answer(world, monkeypatch, args):
    answer = tool("session_search", args, call="e-ss")
    if blocked(answer):
        return answer["message"]
    monkeypatch.setenv("HERMES_HOME", str(world["frank"]))
    from tools.session_search_tool import session_search

    return session_search(**args)


@pytest.mark.parametrize("args", [
    {"query": "PASTED", "profile": "gina"},
    {"query": "PASTED", "profile": " Gina "},
    {"session_id": "s-gina", "profile": "gina"},
    {"session_id": "gina/s-gina"},
    {"session_id": "@session:gina/s-gina"},
    {"profile": "gina"},
    {"query": "PASTED", "profile": "default"},
])
def test_the_engines_session_search_gives_nothing_of_another_agents_conversations(world, monkeypatch,
                                                                                 ginas_conversation, args):
    said = _session_answer(world, monkeypatch, args)

    assert "PASTED" not in said and "s-gina" not in said and said.startswith("JoyBot:")


def test_the_engines_session_search_of_its_own_conversations_goes(world, monkeypatch):
    from hermes_state import SessionDB

    db = SessionDB(db_path=world["frank"] / "state.db")
    db.create_session("s-frank", "cli")
    db.append_message("s-frank", "user", "lemon cake for Anna")
    db.close()
    for args in ({"query": "lemon"}, {"query": "lemon", "profile": "frank"}, {"session_id": "frank/s-frank"}):
        assert "lemon" in _session_answer(world, monkeypatch, args), args


def test_the_engines_picture_reader_reads_no_picture_in_another_agents_home_by_a_relative_file_address(
        world, monkeypatch):
    import asyncio

    from tools.image_source import ResolveContext, resolve_image_source

    (world["gina"] / "image_cache").mkdir()
    (world["gina"] / "image_cache" / "pic.png").write_bytes(PNG)
    monkeypatch.chdir(world["cakes"])  # the engine reads a relative path from its own folder; here the same
    address = f"file://../{world['root'].name}/profiles/gina/image_cache/pic.png"
    assert asyncio.run(resolve_image_source(address, ResolveContext())).data == PNG  # what it would give

    answer = tool("vision_analyze", {"image_url": address, "question": "what is it?"}, call="e-v")
    assert blocked(answer) and answer["message"].startswith("JoyBot:")
