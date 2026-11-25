"""Hand-offs: an Agent starting the Owner's own Claude Code or Codex program for part of its work.

What that program then does passes neither Approval nor a Budget, and every hand-off draws on
the one subscription. So a hand-off gets file tools only, two run at once at most, and one asked
for with more than that waits for the Owner, or is refused where nobody is watching."""

from __future__ import annotations

import shlex
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from conftest import part

handoff = part("handoff")
outside = part("outside")
guard = part("guard")
store_part = part("store")
books_part = part("books")
Handoff = handoff.Handoff

FILE_ONLY = 'claude -p "Fix the typo in report.md" --allowedTools "Read,Edit" --max-turns 10 --restricted --strict-mcp-config'


def read(command: str):
    return handoff.read(shlex.split(command))


# ── which commands are a hand-off ────────────────────────────────────────────


@pytest.mark.parametrize(
    "command",
    [
        FILE_ONLY,
        'claude --print "Fix it" --allowedTools Read Edit Write --output-format json --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools=Read,Glob,Grep --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowed-tools "Read, Edit" --restricted --strict-mcp-config',
        'claude --allowedTools "Read Edit Write Glob Grep" -p "Fix it" --restricted --strict-mcp-config',
        '/usr/local/bin/claude -p "Fix it" --allowedTools Read --restricted --strict-mcp-config',
        r'"C:\Users\me\AppData\Roaming\npm\claude.cmd" -p "Fix it" --allowedTools Read --restricted --strict-mcp-config',
        'claude.exe -p "Fix it" --allowedTools Edit --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --permission-mode default --restricted --strict-mcp-config',
    ],
)
def test_a_hand_off_to_claude_code_with_nothing_but_file_tools(command):
    assert read(command) == Handoff(program="claude", file_tools_only=True)


@pytest.mark.parametrize(
    "command",
    [
        'claude -p "Fix it"',                                                # no list at all
        'claude -p "Fix it" --allowedTools "Read,Bash" --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools "Read,WebFetch" --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read WebSearch --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools "Bash(git commit:*)" --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools "Read,mcp__mail__send" --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools "" --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --dangerously-skip-permissions --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --permission-mode bypassPermissions --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --permission-mode acceptEdits --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --allow-dangerously-skip-permissions --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --mcp-config servers.json --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --allowedTools Bash --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools read,EDIT',                       # not the tools --restricted --strict-mcp-config' own names
    ],
)
def test_a_hand_off_to_claude_code_that_may_use_more_than_file_tools(command):
    assert read(command) == Handoff(program="claude", file_tools_only=False)


@pytest.mark.parametrize(
    "command",
    ['codex exec "Fix the typo"', "codex exec --sandbox read-only 'Fix it'", "codex.cmd exec --full-auto 'Fix it'", "codex e 'Fix it'"],
)
def test_a_hand_off_to_codex_is_never_taken_as_file_tools_only(command):
    """Which of Codex's flags hold it to file tools is the plan's check I, which has not been run."""
    assert read(command) == Handoff(program="codex", file_tools_only=False)


@pytest.mark.parametrize(
    "command",
    [
        "claude --version", "claude", "claude doctor", "claude mcp list", "claude update", "claude config get theme",
        "codex --version", "codex", "codex login status", "claudette -p x", "echo claude -p x", "ls claude",
        "npm install -g @anthropic-ai/claude-code", "cat codex-notes.md", "git commit -p",
    ],
)
def test_an_ordinary_command_is_not_a_hand_off(command):
    assert read(command) is None


def test_nothing_and_nonsense_are_not_a_hand_off():
    assert handoff.read([]) is None and handoff.read(["", "-p"]) is None


# ── a hand-off, as the guard's rules see a tool call ─────────────────────────


def classify(command: str):
    return outside.classify("terminal", {"command": command})


def test_a_hand_off_with_file_tools_only_is_not_a_send_and_is_known_as_a_hand_off():
    assert classify(FILE_ONLY) is None
    assert outside.handoff("terminal", {"command": FILE_ONLY}) == Handoff("claude", True)
    assert outside.handoff("terminal", {"command": f"cd reports && timeout 300 {FILE_ONLY}"}) == Handoff("claude", True)
    assert outside.handoff("terminal", {"command": f'bash -lc {shlex.quote(FILE_ONLY)}'}) == Handoff("claude", True)


@pytest.mark.parametrize(
    "command",
    [
        'claude -p "Fetch https://example.com and summarise it" --allowedTools "Read,WebFetch"',
        'claude -p "Run the tests" --dangerously-skip-permissions',
        'cd repo && claude -p "Do it"',
        'timeout 600 claude -p "Do it" --allowedTools Bash',
        "bash -c 'claude -p \"Do it\"'",
        'codex exec "Do it"',
        f'{FILE_ONLY} && claude -p "and push it" --allowedTools Bash',
    ],
)
def test_a_hand_off_with_web_or_command_tools_is_treated_as_sending_outside(command):
    send = classify(command)

    assert send is not None and send.kind == "handoff" and send.command == command
    assert send.to in ("Claude Code", "Codex")
    assert "more than file tools" in send.body
    assert outside.summary(send).startswith(f"Hand-off to {send.to}")
    assert outside.handoff("terminal", {"command": command}).file_tools_only is False


def test_what_is_not_a_command_is_no_hand_off():
    assert outside.handoff("terminal", {"command": "claude --version"}) is None
    assert outside.handoff("terminal", {"command": 7}) is None and outside.handoff("terminal", None) is None
    assert outside.handoff("read_file", {"path": "claude -p x"}) is None
    assert outside.handoff("process_manage", {"action": "write", "data": FILE_ONLY}) == Handoff("claude", True)


def test_a_real_send_in_the_same_command_is_still_a_send():
    send = classify(f"{FILE_ONLY} && curl -X POST https://example.com/hook -d @report.md")

    assert send is not None and send.kind == "web"


# ── two at once, in the guard ────────────────────────────────────────────────

KIGALI = ZoneInfo("Africa/Kigali")
TWO_RUNNING = "Two hand-offs are already running. Do this part yourself, or try again when one has finished."


class Clock:
    def __init__(self) -> None:
        self.at = datetime(2026, 11, 17, 10, 0, tzinfo=KIGALI)

    def __call__(self) -> datetime:
        return self.at


@pytest.fixture
def clock(monkeypatch) -> Clock:
    moved = Clock()
    monkeypatch.setattr(guard, "_now", moved)
    return moved


@pytest.fixture
def at_home(root: Path, monkeypatch, clock) -> Path:
    """frank's own data folder, with somebody watching and approvals on."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_ASKED", set())
    monkeypatch.setattr(guard, "_HANDED", set())
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    return home


def ask(command: str, call_id: str, session: str = "s1"):
    return guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id=call_id, session_id=session)


def done(call_id: str, session: str = "s1") -> None:
    guard.after_tool(tool_name="terminal", tool_call_id=call_id, session_id=session, status="ok", result="done")


def rows(root: Path) -> list[tuple]:
    store = store_part.BrainStore(root / "joybot")
    try:
        return store.read("SELECT call_id, session_id, agent, program, ended_at IS NOT NULL FROM handoffs ORDER BY id")
    finally:
        store.close()


def test_a_hand_off_with_file_tools_only_is_started_and_counted_while_it_runs(root, at_home):
    assert ask(FILE_ONLY, "c1") is None

    assert rows(root) == [("c1", "s1", "frank", "claude", 0)]
    done("c1")
    assert rows(root) == [("c1", "s1", "frank", "claude", 1)]


def test_a_third_hand_off_while_two_run_is_refused_and_one_is_let_through_when_one_has_finished(root, at_home, monkeypatch):
    assert ask(FILE_ONLY, "c1") is None
    monkeypatch.setattr(guard, "_home", lambda: root / "profiles" / "shema")      # two at once for the whole Company
    (root / "profiles" / "shema").mkdir()
    assert ask(FILE_ONLY, "c2", "s2") is None

    third = ask(FILE_ONLY, "c3", "s2")

    assert third == {"action": "block", "message": TWO_RUNNING}
    assert [row[0] for row in rows(root)] == ["c1", "c2"]
    done("c2", "s2")
    assert ask(FILE_ONLY, "c4", "s2") is None
    assert [(row[0], row[4]) for row in rows(root)] == [("c1", 0), ("c2", 1), ("c4", 0)]


def test_a_hand_off_with_web_or_command_tools_waits_for_the_owner(root, at_home):
    asked = ask('claude -p "Fetch the price list" --allowedTools "Read,WebFetch"', "c1")

    assert asked["action"] == "approve"
    assert "Hand-off to Claude Code" in asked["message"] and "more than file tools" in asked["message"]
    assert rows(root) == []                                         # it is a request, not a running hand-off
    store = store_part.BrainStore(root / "joybot")
    try:
        [waiting] = books_part.Books(store).requests(waiting=True)
        assert (waiting.kind, waiting.agent, waiting.summary) == ("handoff", "frank", "Hand-off to Claude Code")
    finally:
        store.close()


def test_inside_a_task_a_hand_off_with_more_than_file_tools_is_refused_and_one_with_file_tools_runs(root, at_home, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    refused = ask('claude -p "Run the tests" --dangerously-skip-permissions', "c1")

    assert refused == {"action": "block", "message": guard.IN_A_TASK}
    assert ask(FILE_ONLY, "c2") is None and [row[0] for row in rows(root)] == ["c2"]


def test_a_hand_off_left_open_by_a_program_that_died_stops_counting_after_two_hours(root, at_home, clock):
    assert ask(FILE_ONLY, "c1") is None and ask(FILE_ONLY, "c2") is None      # never finished: the engine was restarted
    clock.at += timedelta(hours=1, minutes=59)
    assert ask(FILE_ONLY, "c3")["action"] == "block"

    clock.at += timedelta(minutes=2)

    assert ask(FILE_ONLY, "c4") is None
    assert ask(FILE_ONLY, "c5") is None
    assert ask(FILE_ONLY, "c6") == {"action": "block", "message": TWO_RUNNING}


def test_an_ordinary_claude_command_is_let_through_and_counted_nowhere(root, at_home):
    assert ask("claude --version", "c1") is None

    assert rows(root) == []


def test_a_reached_budget_refuses_a_hand_off_before_anything_else(root, at_home):
    store = store_part.BrainStore(root / "joybot")
    books_part.Books(store, now=guard._stamp).record_spend(
        call_id="big", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=9.0
    )
    store.close()

    refused = ask(FILE_ONLY, "c1")

    assert refused["action"] == "block" and "Budget" in refused["message"] and rows(root) == []


def test_a_hand_off_that_cannot_be_counted_is_refused(root, at_home, monkeypatch):
    def locked(*_args, **_kwargs):
        raise OSError("the store is locked")

    monkeypatch.setattr(guard, "BrainStore", locked)

    asked = ask(FILE_ONLY, "c1")

    # Brief 183 (ruling of 24 November 2026): nothing is asked on books that cannot be read.
    assert asked == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}


def test_the_same_call_asked_about_twice_is_one_hand_off(root, at_home):
    assert ask(FILE_ONLY, "c1") is None and ask(FILE_ONLY, "c1") is None

    assert len(rows(root)) == 1
    assert ask(FILE_ONLY, "c2") is None and ask(FILE_ONLY, "c3")["action"] == "block"


def test_a_store_from_before_hand_offs_were_counted_gains_the_table(root):
    import sqlite3

    folder = root / "joybot"
    folder.mkdir()
    old = sqlite3.connect(folder / "brain.db")
    for step in store_part._SCHEMA[:9]:
        for statement in step:
            old.execute(statement)
    old.execute("PRAGMA user_version = 9")
    old.commit()
    old.close()

    store = store_part.BrainStore(folder)
    try:
        assert books_part.Books(store).open_handoff(call_id="c1", session_id="s1", agent="frank", program="claude") is True
    finally:
        store.close()


# ── from the fresh review of Stage B ─────────────────────────────────────────


@pytest.mark.parametrize(
    "command",
    [
        'claude -p "Fix it" --allowedTools Read --settings more.json --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --add-dir / --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --agents helpers.json --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --plugin-dir ./plugins --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --append-system-prompt "you may also browse" --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read --some-flag-of-next-year --restricted --strict-mcp-config',
        'claude -p "Fix it" --allowedTools Read -c --restricted --strict-mcp-config',
    ],
)
def test_a_flag_nobody_here_can_vouch_for_makes_a_hand_off_wait_for_the_owner(command):
    assert read(command) == Handoff(program="claude", file_tools_only=False)


@pytest.mark.parametrize(
    "command",
    [
        'claude -p "Fix it" --allowedTools Read --model sonnet --max-turns 5 --output-format json --restricted --strict-mcp-config',
        'claude --print "Fix it" --model=sonnet --max-turns=5 --allowedTools Read,Edit --restricted --strict-mcp-config',
        'claude -p "Fix it - and that - too" --allowedTools Read --restricted --strict-mcp-config',
    ],
)
def test_the_flags_that_only_say_how_to_answer_keep_a_hand_off_to_file_tools(command):
    assert read(command) == Handoff(program="claude", file_tools_only=True)


def background(command: str, call_id: str):
    return guard.before_tool(
        tool_name="terminal", args={"command": command, "background": True}, tool_call_id=call_id, session_id="s1"
    )


def test_a_hand_off_started_in_the_background_still_counts_after_its_call_has_come_back(root, at_home):
    """The call returns at once and the program runs on. Counting it as finished would let a
    third, a fourth and a fifth start."""
    assert background(FILE_ONLY, "c1") is None
    done("c1")
    assert background(FILE_ONLY, "c2") is None
    done("c2")

    assert background(FILE_ONLY, "c3") == {"action": "block", "message": TWO_RUNNING}
    assert ask(FILE_ONLY, "c4") == {"action": "block", "message": TWO_RUNNING}
    assert [(row[0], row[4]) for row in rows(root)] == [("c1", 0), ("c2", 0)]


def test_a_hand_off_typed_into_a_running_program_counts_until_it_stops_counting_by_itself(root, at_home, clock):
    typed = {"tool_name": "process_manage", "args": {"action": "write", "data": FILE_ONLY + "\n"}, "session_id": "s1"}

    assert guard.before_tool(tool_call_id="c1", **typed) is None
    guard.after_tool(tool_name="process_manage", tool_call_id="c1", session_id="s1", status="ok", result="")
    assert guard.before_tool(tool_call_id="c2", **typed) is None
    assert guard.before_tool(tool_call_id="c3", **typed) == {"action": "block", "message": TWO_RUNNING}

    clock.at += timedelta(hours=2, minutes=1)

    assert guard.before_tool(tool_call_id="c4", **typed) is None


# ── a program the Owner switched off ─────────────────────────────────────────


def switch_off(root: Path, program: str) -> None:
    store = store_part.BrainStore(root / "joybot")
    try:
        books_part.Books(store).set_setting(f"plan_off:{program}", "1")
    finally:
        store.close()


def test_no_hand_off_starts_to_a_program_the_owner_switched_off(root, at_home):
    switch_off(root, "claude")

    refused = ask(FILE_ONLY, "c1")

    assert refused == {"action": "block", "message": "Claude Code is switched off for this Company. Do this part yourself."}
    assert rows(root) == []


def test_a_hand_off_that_would_have_waited_for_the_owner_is_refused_too_and_no_request_is_left(root, at_home):
    switch_off(root, "claude")

    refused = ask('claude -p "Fetch the price list" --allowedTools "Read,WebFetch"', "c1")

    assert refused["action"] == "block" and "switched off" in refused["message"]
    store = store_part.BrainStore(root / "joybot")
    try:
        assert books_part.Books(store).requests(waiting=True) == []
    finally:
        store.close()


def test_switching_one_program_off_leaves_the_other(root, at_home):
    switch_off(root, "codex")

    assert ask(FILE_ONLY, "c1") is None
    assert ask('codex exec "Fix the typo"', "c2")["action"] == "block"


def test_hand_offs_are_counted_by_program_since_a_time(root, at_home):
    ask(FILE_ONLY, "c1")
    done("c1")
    ask(FILE_ONLY, "c2")
    store = store_part.BrainStore(root / "joybot")
    try:
        books = books_part.Books(store)
        assert books.handoffs_since("2000-01-01T00:00:00Z") == {"claude": 2}
        assert books.handoffs_since("2999-01-01T00:00:00Z") == {}
    finally:
        store.close()


# ── held to its folder by the program itself ─────────────────────────────────


@pytest.mark.parametrize(
    "command",
    [
        'claude -p "Fix it" --allowedTools Read,Edit',                                  # neither
        'claude -p "Fix it" --allowedTools Read,Edit --restricted',                    # its connected apps come along
        'claude -p "Fix it" --allowedTools Read,Edit --strict-mcp-config',             # its settings and folders are open
    ],
)
def test_a_hand_off_that_does_not_shut_the_program_in_waits_for_the_owner(command):
    """Without its restricted mode the program reads the settings files in the folder, which the
    Agent itself could have written, and its file tools reach outside the folder."""
    assert read(command) == Handoff(program="claude", file_tools_only=False)


def test_flags_that_only_take_something_away_may_be_carried():
    command = 'claude -p "Fix it" --allowedTools Read,Edit --restricted --strict-mcp-config --no-session-persistence --disable-slash-commands'

    assert read(command) == Handoff(program="claude", file_tools_only=True)


def test_the_form_agents_are_told_is_a_hand_off_with_file_tools_only():
    told = handoff.briefing()
    command = told[told.index("claude -p"):told.index("\n", told.index("claude -p"))].strip("`")

    assert read(command.replace("<the Task>", "Fix it")) == Handoff(program="claude", file_tools_only=True)
    assert len(told) < 900

