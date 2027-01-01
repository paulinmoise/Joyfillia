"""What a Task did, read from the engine's own store (brief 363): `task_work.calls`.

Against real stores, made and written by the engine's own `SessionDB` in temporary folders.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import time
from pathlib import Path

import pytest
from conftest import part

work = part("task_work")
Conversation = part("board").Conversation
UNCHECKED = part("outside").UNCHECKED

CASES = json.loads(
    (Path(__file__).resolve().parents[2] / "apps/desktop/src/plugins/joybot/team/worker-calls.cases.json").read_text(encoding="utf-8")
)["cases"]
MADE_UP_KEY = "sk-proj-" + "madeupmadeup" * 4


@pytest.fixture
def home(tmp_path) -> Path:
    """The folder of the Agent that did the work."""
    made = tmp_path / "profiles" / "frank"
    made.mkdir(parents=True)
    return made


@pytest.fixture
def place(tmp_path) -> str:
    """The folder the Task worked in."""
    made = tmp_path / "Bakery" / ".worktrees" / "mission-1-1"
    made.mkdir(parents=True)
    return str(made)


def store_at(home: Path):
    from hermes_state import SessionDB

    return SessionDB(db_path=home / "state.db")


def written(home: Path, place: str, messages, *, session="try-1", source="kanban", keep_open=False):
    """One conversation as the engine writes it. The store is closed again, unless a test needs it open."""
    db = store_at(home)
    db.create_session(session, source=source, cwd=place)
    for message in messages:
        db.append_message(session, **{"content": None, **message})
    if keep_open:
        return db
    db.close()
    return None


def ran(number: int, command: str, output: object = "", tool: str = "terminal") -> list[dict]:
    content = output if isinstance(output, str) and tool == "exec_command" else json.dumps({"output": output, "exit_code": 0, "error": None})
    return [
        {"role": "assistant", "content": "I say", "tool_calls": [
            {"id": f"c{number}", "type": "function", "function": {"name": tool, "arguments": json.dumps({"command": command})}}]},
        {"role": "tool", "tool_call_id": f"c{number}", "content": content},
    ]


def a_try(home: Path, session="try-1", *, ended=False, store: Path | None = None):
    return Conversation(session, str(store or home / "state.db"), ended=ended)


def files(home: Path) -> list[str]:
    return sorted(entry.name for entry in home.iterdir())


# ── what comes ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_the_commands_come_in_order_with_what_they_printed_and_nothing_else(home, place, case):
    written(home, place, case["messages"])

    assert work.calls([a_try(home, ended=case["ended"])], home=home, place=place) == case["calls"]


@pytest.mark.parametrize("name", ["con", "aux", "nul.old"])
def test_an_agent_whose_name_is_a_devices_on_windows_shows_its_commands(tmp_path, place, name):
    """Seen on the real app on 1 January 2027: an Agent named Con, and a pane that said "It ran no command."."""
    home = tmp_path / "profiles" / name
    home.mkdir(parents=True)
    written(home, place, ran(1, "echo cake", "cake"))

    assert [one["command"] for one in work.calls([a_try(home)], home=home, place=place)] == ["echo cake"]


def test_a_task_not_started_has_no_command_and_needs_no_store(home, place):
    assert work.calls([], home=home, place=place) == []


def test_every_try_is_shown_oldest_first(home, place):
    written(home, place, ran(1, "echo first", "1"))
    written(home, place, ran(1, "echo second", "2"), session="try-2")

    got = work.calls([a_try(home, ended=True), a_try(home, "try-2")], home=home, place=place)

    assert [(one["command"], one["result"]["output"]) for one in got] == [("echo first", "1"), ("echo second", "2")]
    assert len({one["id"] for one in got}) == 2


def test_a_conversation_the_engine_made_shorter_still_shows_all_its_commands_once(home, place):
    db = written(home, place, ran(1, "echo before", "1"), keep_open=True)
    db.archive_and_compact("try-1", [{"role": "user", "content": "What was done so far."}])
    for message in ran(2, "echo after", "2"):
        db.append_message("try-1", **message)
    db.close()

    assert [one["command"] for one in work.calls([a_try(home)], home=home, place=place)] == ["echo before", "echo after"]


def test_a_conversation_that_went_on_in_a_new_one_is_read_to_its_end(home, place):
    db = written(home, place, ran(1, "echo before", "1"), keep_open=True)
    db.end_session("try-1", "compression")
    db.create_session("try-1b", source="kanban", cwd=place, parent_session_id="try-1")
    for message in ran(2, "echo after", "2"):
        db.append_message("try-1b", **message)
    db.close()

    assert [one["command"] for one in work.calls([a_try(home)], home=home, place=place)] == ["echo before", "echo after"]


@pytest.mark.parametrize(("kept", "given"), [
    ({"output": "", "exit_code": -1, "error": "BLOCKED (hardline): never", "status": "blocked", "pattern_key": "rm"},
     {"output": "", "exit_code": -1, "error": "BLOCKED (hardline): never", "status": "blocked"}),
    ({"error": "BLOCKED: Action denied by user."}, {"error": "BLOCKED: Action denied by user."}),
])
def test_a_command_that_was_not_let_through_keeps_the_engines_mark_for_the_window_to_read(home, place, kept, given):
    asked, answered = ran(1, "git push")
    written(home, place, [asked, {**answered, "content": json.dumps(kept)}])

    assert work.calls([a_try(home)], home=home, place=place)[0]["result"] == given


# ── its bounds ───────────────────────────────────────────────────────────────


def test_only_the_last_forty_commands_come(home, place):
    written(home, place, [message for number in range(45) for message in ran(number, f"echo {number}", str(number))])

    got = work.calls([a_try(home)], home=home, place=place)

    assert [one["command"] for one in got] == [f"echo {number}" for number in range(5, 45)]


def test_a_long_command_keeps_its_start_a_long_output_its_end_and_the_whole_has_a_bound(home, place):
    long = "\n".join(f"line {number}" for number in range(5_000))
    written(home, place, [message for number in range(40) for message in ran(number, "echo " + "x" * 5_000, long)])

    got = work.calls([a_try(home)], home=home, place=place)

    assert all(len(one["command"]) <= 1_000 and one["command"].startswith("echo xxx") and one["command"].endswith("…") for one in got)
    assert len(got[-1]["result"]["output"]) == 1_500 and got[-1]["result"]["output"].endswith("line 4999")
    assert got[0]["result"]["output"] == "…"
    assert sum(len(one["result"]["output"]) for one in got) <= 22_000


def test_a_long_wrapped_command_of_the_plans_program_keeps_the_quote_that_closes_it(home, place):
    written(home, place, ran(1, "\"C:\\pwsh.exe\" -Command '" + "x" * 5_000 + "'", "ok", tool="exec_command"))

    command = work.calls([a_try(home)], home=home, place=place)[0]["command"]

    assert len(command) <= 1_000 and command.endswith("…'")


# ── text from a stranger ─────────────────────────────────────────────────────


@pytest.mark.parametrize("tool", ["terminal", "exec_command"])
def test_a_key_in_a_command_or_in_what_it_printed_is_hidden(home, place, tool):
    written(home, place, ran(1, f"curl -H 'Authorization: Bearer {MADE_UP_KEY}'", f"OPENAI_API_KEY={MADE_UP_KEY}", tool=tool))

    got = json.dumps(work.calls([a_try(home)], home=home, place=place))

    assert "curl" in got and "OPENAI_API_KEY" in got and "madeupmadeupmadeup" not in got


def test_a_key_in_an_address_is_hidden_in_the_command_and_in_what_it_printed(home, place):
    """Review 375, 363 S1."""
    address = f"https://api.example/v1?access_token={MADE_UP_KEY[-12:]}abc&page=2"
    written(home, place, ran(1, f"curl '{address}'", f"GET {address}"))

    got = json.dumps(work.calls([a_try(home)], home=home, place=place))

    assert "api.example" in got and "abc&page" not in got and MADE_UP_KEY[-12:] not in got


def test_with_no_way_to_hide_a_key_no_text_is_shown(home, place, monkeypatch):
    written(home, place, ran(1, "echo hello", "hello"))
    monkeypatch.setitem(sys.modules, "agent.redact", None)

    got = work.calls([a_try(home)], home=home, place=place)

    assert (got[0]["command"], got[0]["result"]["output"]) == (UNCHECKED, UNCHECKED)


def test_signs_that_do_not_show_are_written_by_their_code_and_lines_and_tabs_stay(home, place):
    written(home, place, ran(1, "echo a\u202eb", "\x1b[31mred\x1b[0m\r\n1\t2\x07", tool="exec_command"))

    got = work.calls([a_try(home)], home=home, place=place)[0]

    assert got["command"] == "echo a[U+202E]b"
    assert got["result"]["output"] == "[U+001B][31mred[U+001B][0m\n1\t2[U+0007]"


# ── whose conversation ───────────────────────────────────────────────────────


def test_a_chat_with_the_owner_is_never_read_though_the_board_names_it(home, place):
    written(home, place, ran(1, "echo private", "x"), session="chat", source="desktop")

    assert work.calls([a_try(home, "chat")], home=home, place=place) == []


def test_another_tasks_conversation_of_the_same_agent_is_never_read(home, place, tmp_path):
    written(home, str(tmp_path / "Bakery" / ".worktrees" / "mission-2-1"), ran(1, "echo other", "x"), session="other")

    assert work.calls([a_try(home, "other")], home=home, place=place) == []


def test_a_store_the_board_names_that_is_not_this_agents_is_never_opened(home, place, tmp_path):
    other = tmp_path / "profiles" / "shema"
    other.mkdir()
    written(other, place, ran(1, "echo shema", "x"))
    written(home, place, ran(1, "echo frank", "x"))                # its own store has one of that name

    assert work.calls([a_try(home, store=other / "state.db")], home=home, place=place) == []


@pytest.mark.parametrize("name", ["../../shema/state.db", "try-1' OR '1'='1", "%", ""])
def test_a_conversations_name_is_only_ever_a_name(home, place, name):
    written(home, place, ran(1, "echo mine", "x"))

    assert work.calls([a_try(home, name)], home=home, place=place) == []


# ── a store that cannot be read, and what reading leaves ─────────────────────


def test_a_store_that_is_not_there_is_not_known_and_is_not_made(home, place):
    assert work.calls([a_try(home)], home=home, place=place) is None
    assert files(home) == []


def test_a_file_that_is_no_store_is_not_known(home, place):
    (home / "state.db").write_bytes(b"not a store" * 500)

    assert work.calls([a_try(home)], home=home, place=place) is None


@pytest.mark.parametrize("gone", ["module", "way in"])
def test_without_the_engines_part_it_is_not_known(home, place, monkeypatch, gone):
    written(home, place, ran(1, "echo hello", "hello"))
    if gone == "module":
        monkeypatch.setitem(sys.modules, "hermes_state", None)
    else:
        import hermes_state

        monkeypatch.delattr(hermes_state.SessionDB, "_connect_read_only")

    assert work.calls([a_try(home)], home=home, place=place) is None


def test_reading_a_store_nobody_has_open_makes_no_file_beside_it(home, place):
    written(home, place, ran(1, "echo hello", "hello"))
    before = files(home)
    assert "state.db-wal" not in before and "state.db-shm" not in before

    assert len(work.calls([a_try(home)], home=home, place=place)) == 1
    assert files(home) == before


def test_a_store_a_program_has_open_is_read_with_what_it_wrote_last(home, place):
    db = written(home, place, ran(1, "echo hello", "hello"), keep_open=True)
    try:
        before = files(home)
        assert "state.db-wal" in before
        assert [one["command"] for one in work.calls([a_try(home)], home=home, place=place)] == ["echo hello"]
        assert files(home) == before
    finally:
        db.close()


def test_a_working_file_left_alone_beside_the_store_is_not_known_and_none_is_made(home, place):
    written(home, place, ran(1, "echo hello", "hello"))
    (home / "state.db-wal").write_bytes(b"")
    before = files(home)

    assert work.calls([a_try(home)], home=home, place=place) is None
    assert files(home) == before


def test_a_locked_store_is_not_known_after_a_short_wait(home, place):
    written(home, place, ran(1, "echo hello", "hello"))
    held = sqlite3.connect(home / "state.db", isolation_level=None)
    try:
        held.execute("PRAGMA journal_mode=delete")
        held.execute("BEGIN EXCLUSIVE")
        held.execute("CREATE TABLE held (x)")                      # its journal is there: a write is going on
        started = time.monotonic()
        assert work.calls([a_try(home)], home=home, place=place) is None
        assert time.monotonic() - started < 2.0
    finally:
        held.close()


def test_reading_changes_nothing_in_the_store(home, place):
    written(home, place, ran(1, "echo hello", "hello"))
    before = (home / "state.db").read_bytes()

    work.calls([a_try(home)], home=home, place=place)

    assert (home / "state.db").read_bytes() == before
