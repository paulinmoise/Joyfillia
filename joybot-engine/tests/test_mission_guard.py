"""What the hooks do for Missions: a call made inside a Task is kept with that Task."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part

guard = part("guard")
store_part = part("store")

USAGE = {"input_tokens": 10, "output_tokens": 5}


@pytest.fixture
def at_home(root: Path, monkeypatch) -> Path:
    """frank's own data folder, as the folder Hermes reports for the calling Agent."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard, "price", lambda *_: 0.02)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    return home


def calls(root: Path) -> list[tuple]:
    store = store_part.BrainStore(root / "joybot")
    try:
        return store.read("SELECT call_id, agent, session_id, task FROM spend ORDER BY call_id")
    finally:
        store.close()


def call(request: str, session: str) -> None:
    guard.on_api_request(
        api_request_id=request, session_id=session, turn_id="t1", api_call_count=1, model="m", provider="p",
        base_url="", usage=dict(USAGE),
    )


def test_a_call_made_inside_a_task_is_recorded_with_that_task(root, at_home, monkeypatch):
    call("r1", "s1")
    monkeypatch.setenv("HERMES_KANBAN_TASK", " t_4f2a ")
    call("r2", "w1")
    guard.on_auxiliary_call(session_id="w1", aux_task="title", started_at=7, model="m", provider="p", usage=dict(USAGE))

    assert calls(root) == [
        ("r1", "frank", "s1", ""),
        ("r2", "frank", "w1", "t_4f2a"),
        ("w1:helper:title:7", "frank", "w1", "t_4f2a"),
    ]


# ── a Task of a Mission: held back by a Budget, or stopped by the Owner ──────

board = part("board")
budget = part("budget")
books_part = part("books")
missions = part("missions")
MissionBooks = part("mission_books").MissionBooks

PLAN = {
    "finish_line": "A one-page recommendation with sources.",
    "tasks": [
        {"title": "Find three suppliers", "what": "Search.", "agent": "frank", "finish_line": "Three found."},
        {"title": "Compare the prices", "what": "Compare.", "agent": "shema", "finish_line": "A table.", "after": [1]},
    ],
    "reviewer": "teta",
}


class Board:
    """Stands in for the task board where a test is about the notes, not the board."""

    def create(self, plan, **_):
        return [f"t_{n}" for n in range(1, len(plan.tasks) + 2)]

    def stop(self, board_ids, mission_id=None):
        return len(board_ids)


@pytest.fixture
def mission(root: Path, at_home, monkeypatch) -> list[str]:
    """Mission 1, planned: its Tasks are t_1 (frank), t_2 (shema) and the Review t_3 (teta)."""
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_STOPPED", set())
    store = store_part.BrainStore(root / "joybot")
    try:
        workspace = store.create_workspace("Bakery")
        store.set_members(workspace.id, ["frank", "shema", "teta"])
        kept = MissionBooks(store)
        kept.open("Compare two cake-box suppliers and recommend one", workspace.id, "default", "")
        assert kept.hand_over(1, PLAN, agent="default", session="lead-1", board=Board()).ok
        return [task.board_id for task in kept.tasks(1)]
    finally:
        store.close()


def kept(root: Path, work):
    store = store_part.BrainStore(root / "joybot")
    try:
        return work(MissionBooks(store))
    finally:
        store.close()


def notes(root: Path) -> dict[str, str | None]:
    return kept(root, lambda books: {task.board_id: task.paused_for for task in books.tasks(1)})


def spend_all(root: Path, amount: float = 5.0) -> None:
    """frank has spent more than any Budget allows today."""
    store = store_part.BrainStore(root / "joybot")
    try:
        books_part.Books(store).record_spend(
            call_id="big", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=amount
        )
    finally:
        store.close()


def raise_budgets(root: Path) -> None:
    store = store_part.BrainStore(root / "joybot")
    try:
        for key in (budget.COMPANY_KEY, budget.AGENT_KEY):
            books_part.Books(store).set_setting(key, "100.00")
    finally:
        store.close()


def test_a_turn_refused_inside_a_task_for_a_budget_is_noted_against_that_task(root, mission, monkeypatch):
    spend_all(root)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    refused = guard.before_turn(session_id="w1")

    assert refused["action"] == "block" and "Budget" in refused["message"]
    assert notes(root) == {"t_1": "budget", "t_2": None, "t_3": None}


def test_a_turn_refused_in_a_conversation_is_noted_against_no_task(root, mission):
    spend_all(root)

    assert guard.before_turn(session_id="s1")["action"] == "block"
    assert notes(root) == {"t_1": None, "t_2": None, "t_3": None}


def test_a_turn_refused_inside_a_task_that_is_no_missions_is_only_refused(root, mission, monkeypatch):
    spend_all(root)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_somebody_elses")

    assert guard.before_turn(session_id="w1")["action"] == "block"
    assert notes(root) == {"t_1": None, "t_2": None, "t_3": None}


def test_a_task_that_is_let_through_again_loses_its_note(root, mission, monkeypatch):
    spend_all(root)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    guard.before_turn(session_id="w1")
    raise_budgets(root)

    answer = guard.before_turn(session_id="w1")

    assert answer is None or answer.get("action") != "block"
    assert notes(root)["t_1"] is None


def test_a_note_that_cannot_be_written_never_lets_a_refused_turn_through(root, mission, monkeypatch):
    spend_all(root)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    def broken(*_args, **_kwargs):
        raise RuntimeError("the store moved")

    monkeypatch.setattr(MissionBooks, "note_pause", broken)

    assert guard.before_turn(session_id="w1")["action"] == "block"


def test_no_turn_and_no_tool_call_of_a_stopped_missions_task_is_let_through(root, mission, monkeypatch):
    kept(root, lambda books: books.stop(1, Board()))
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_2")

    turn = guard.before_turn(session_id="w2")
    tool = guard.before_tool(tool_name="read_file", args={"path": "notes.md"}, tool_call_id="c1", session_id="w2")

    assert turn == {"action": "block", "message": guard.MISSION_STOPPED}
    assert tool == {"action": "block", "message": guard.MISSION_STOPPED}
    assert "Owner stopped this Mission" in guard.MISSION_STOPPED and "Hermes" not in guard.MISSION_STOPPED


def test_a_task_of_a_mission_that_was_not_stopped_works_as_any_other(root, mission, monkeypatch):
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    assert guard.before_turn(session_id="w1") is None
    assert guard.before_tool(tool_name="read_file", args={"path": "notes.md"}, tool_call_id="c1", session_id="w1") is None


def test_a_conversation_is_not_touched_by_a_stopped_mission(root, mission):
    kept(root, lambda books: books.stop(1, Board()))

    assert guard.before_turn(session_id="s1") is None
    assert guard.before_tool(tool_name="read_file", args={"path": "notes.md"}, tool_call_id="c1", session_id="s1") is None


def test_a_mission_seen_stopped_stays_stopped_when_the_books_stop_opening(root, mission, monkeypatch):
    kept(root, lambda books: books.stop(1, Board()))
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    assert guard.before_turn(session_id="w1")["action"] == "block"

    def locked(*_args, **_kwargs):
        raise OSError("the store is locked")

    monkeypatch.setattr(guard, "BrainStore", locked)

    assert guard.before_turn(session_id="w1") == {"action": "block", "message": guard.MISSION_STOPPED}
    assert guard.before_tool(tool_name="read_file", args={}, tool_call_id="c2", session_id="w1")["action"] == "block"


def send_from(session: str, call_id: str = "c9"):
    return guard.before_tool(
        tool_name="mcp__agentmail__send_message", tool_call_id=call_id, session_id=session,
        args={"to": "someone@example.com", "subject": "Quote", "text": "Hello"},
    )


def decided(root: Path) -> list[tuple]:
    return kept(root, lambda books: [
        (r.call_id, r.outcome) for r in books_part.Books(books._store).requests(waiting=False, since="2000-01-01T00:00:00Z")
    ])


def test_a_send_from_a_task_is_refused_and_listed_as_asked_from_a_task_not_from_a_schedule(root, mission, monkeypatch):
    """Decision 13: nothing leaves the Company from a Task. Seen on the real app on 17 November:
    the refusal was right and was listed as "asked from a schedule", which a Mission's Task is not."""
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    monkeypatch.setattr(guard, "_unattended", lambda: True)

    refused = send_from("w1")

    assert refused == {"action": "block", "message": guard.IN_A_TASK}
    assert "from a Task" in guard.IN_A_TASK and "schedule" not in guard.IN_A_TASK and "Boss" in guard.IN_A_TASK
    assert decided(root) == [("c9", "in_task")]
    assert kept(root, lambda books: books_part.Books(books._store).requests(waiting=True)) == []


def test_a_send_from_a_task_is_refused_even_if_hermes_were_to_say_somebody_is_watching(root, mission, monkeypatch):
    """That a Task cannot send does not hang on a function Hermes does not publish for add-ons."""
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)

    assert send_from("w1") == {"action": "block", "message": guard.IN_A_TASK}
    assert decided(root) == [("c9", "in_task")]


def test_a_send_from_a_schedule_is_still_listed_as_that(root, mission, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)

    assert send_from("cron-1") == {"action": "block", "message": guard.NOBODY_THERE}
    assert decided(root) == [("c9", "unattended")]


# ── the task board's own hooks ───────────────────────────────────────────────


class Collector:
    def __init__(self) -> None:
        self.hooks: dict[str, object] = {}

    def register_hook(self, name, callback, **_options) -> None:
        self.hooks[name] = callback


def test_the_add_on_listens_to_the_task_board(monkeypatch):
    collector = Collector()

    guard.register_hooks(collector)

    assert {"kanban_task_claimed", "kanban_task_completed", "kanban_task_blocked"} <= set(collector.hooks)
    # The tenth marks a Loop's quiet run (brief 185); the eleventh keeps a refused file out of an answer (brief 212).
    assert len(collector.hooks) == 11


@pytest.mark.parametrize("hook", ["kanban_task_claimed", "kanban_task_completed", "kanban_task_blocked"])
def test_a_task_that_moves_on_the_board_moves_its_mission(root, mission, monkeypatch, hook):
    done = missions.TaskState("done", "frank", None, None, "", "pass", {}, (), None)
    monkeypatch.setattr(board, "states", lambda ids: dict.fromkeys(ids, done))
    collector = Collector()
    guard.register_hooks(collector)

    collector.hooks[hook](task_id="t_3", board="default", assignee="teta", run_id=4, profile_name="teta", summary="pass")

    assert kept(root, lambda books: books.get(1).state) == "for_owner"


def test_a_task_that_is_no_missions_moves_nothing_and_the_board_is_not_read(root, mission, monkeypatch):
    def read(ids):
        raise AssertionError("the board was read for a Task that is no Mission's")

    monkeypatch.setattr(board, "states", read)

    guard.on_task_moved(task_id="t_somebody_elses", board="default", assignee="frank", run_id=1, profile_name="frank")
    guard.on_task_moved()

    assert kept(root, lambda books: books.get(1).state) == "working"


def test_a_board_that_cannot_be_read_from_a_hook_raises_nothing_and_changes_nothing(root, mission, monkeypatch):
    monkeypatch.setattr(board, "states", lambda ids: None)
    collector = Collector()
    guard.register_hooks(collector)

    assert collector.hooks["kanban_task_completed"](task_id="t_1", summary="done") is None
    assert kept(root, lambda books: books.get(1).state) == "working"


def test_a_hook_never_sets_a_parked_task_going(root, mission, monkeypatch):
    """Raising a Budget is the Owner's doing, seen from the Owner's screens. A hook only reads."""
    parked = missions.TaskState("failed", "frank", None, None, "", "", {}, (), "crashed")
    released = []
    monkeypatch.setattr(board, "states", lambda ids: dict.fromkeys(ids, parked))
    monkeypatch.setattr(board, "release", lambda ids: released.append(ids) or len(ids))
    kept(root, lambda books: books.note_pause("t_1", "budget"))

    guard.on_task_moved(task_id="t_1")

    assert released == [] and notes(root)["t_1"] == "budget"


def test_the_leads_email_after_accept_waits_for_the_owner_like_any_other(root, mission, monkeypatch):
    """After Accept the Boss is asked, in its own conversation, to email the result. That is not a
    Task: somebody is watching, so the send is put to the Owner on a card and nothing goes before."""
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.setattr(guard, "_home", lambda: root)             # the Boss of Mission 1 is the first Agent
    lead_session = kept(root, lambda books: books.get(1).lead_session)

    asked = guard.before_tool(
        tool_name="mcp__agentmail__send_message", tool_call_id="c7", session_id=lead_session,
        args={"to": "owner@example.com", "subject": "Mission 1: the recommendation", "text": "Supplier B."},
    )

    assert lead_session == "lead-1" and asked["action"] == "approve" and "owner@example.com" in asked["message"]
    waiting = kept(root, lambda books: books_part.Books(books._store).requests(waiting=True))
    assert [(r.agent, r.session_id, r.kind, r.outcome) for r in waiting] == [("default", "lead-1", "email", None)]


# ── from the fresh review of Stage B: a Task does only its own work ──────────


def board_tool(name: str, session: str = "w1"):
    return guard.before_tool(tool_name=name, args={"title": "More work", "assignee": "shema"}, tool_call_id="c1", session_id=session)


@pytest.mark.parametrize("tool", ["kanban_create", "kanban_schedule", "kanban_link", "kanban_request_review"])
def test_a_missions_task_cannot_make_tasks_put_itself_off_or_ask_for_another_review(root, mission, monkeypatch, tool):
    """Hermes offers these to every Task. A Task made that way is in no Plan, on no page and in no
    Mission's cost, and Stop would not reach it."""
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    assert board_tool(tool) == {"action": "block", "message": guard.OWN_WORK_ONLY}
    assert "summary" in guard.OWN_WORK_ONLY and "Hermes" not in guard.OWN_WORK_ONLY


@pytest.mark.parametrize("tool", ["kanban_complete", "kanban_block", "kanban_show", "kanban_comment", "kanban_heartbeat", "read_file"])
def test_a_missions_task_keeps_the_tools_it_finishes_its_own_work_with(root, mission, monkeypatch, tool):
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    assert board_tool(tool) is None


def test_a_task_that_is_no_missions_and_a_conversation_keep_every_board_tool(root, mission, monkeypatch):
    assert board_tool("kanban_create", session="s1") is None
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_somebody_elses")

    assert board_tool("kanban_create") is None


def test_a_task_that_cannot_be_looked_up_makes_no_tasks_either(root, mission, monkeypatch):
    """A check that cannot be made fails towards stopping."""
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    def locked(*_args, **_kwargs):
        raise OSError("the store is locked")

    monkeypatch.setattr(guard, "BrainStore", locked)

    assert board_tool("kanban_create") == {"action": "block", "message": guard.OWN_WORK_ONLY}
    assert board_tool("kanban_complete") is None
